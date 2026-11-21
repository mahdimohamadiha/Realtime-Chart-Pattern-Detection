"""Double Top detector.

Bearish Double Top: two swing highs of roughly equal height separated by a valley (the neckline).
Confirmed by a close below the neckline.

Pipeline of this module: candidates -> validation + scoring -> de-duplication -> bar range of the exported image.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..indicators import efficiency_ratio
from .base import PatternSpec

__all__ = ["DoubleTopConfig", "SPEC"]


@dataclass(frozen=True)
class DoubleTopConfig:
    """All tunable parameters of the detector in one immutable object.

    Parameters ending in `_atr` are multiples of the local ATR (average true range, as a fraction of
    price, rolling over `atr_window` bars). The defaults correspond roughly to the old percentage
    defaults on a market whose ATR is about 0.25 % of price.
    """

    # ---- volatility estimate ---------------------------------------------
    atr_window: int = 100  # bars of the rolling ATR (bigger = smoother / more global, smaller = more local)

    # ---- swing-point detection (scipy.signal.find_peaks) -----------------
    prominence_atr: float = 1.0  # min. prominence of a swing, in ATRs
    swing_distance: int = 3  # min. number of bars between two swing points

    # ---- double-top geometry --------------------------------------------
    tolerance_atr: float = 1.2  # max |Top1-Top2| in ATRs (relative to the mean price)
    min_valley_depth_atr: float = 1.6  # min. (mean(tops) - valley) in ATRs
    min_pattern_width: int = 10  # min. bars between Top 1 and Top 2
    max_pattern_width: int = 40  # max. bars between Top 1 and Top 2
    require_swing_valley: bool = True  # valley must itself be a detected swing low
    valley_position_range: tuple = (0.25, 0.75)  # the valley must lie within this share of the Top1->Top2 span
    min_leg_efficiency: float = 0.30  # Kaufman efficiency (net move / path length) of both legs; rejects choppy noise

    # ---- prior upward neckline break (price must come from BELOW the neckline) ----
    # Before Top 1 the price must have been below the neckline and then closed above it
    # (an upward break of the neckline). Without this there is no "rise into the pattern".
    require_prior_neckline_break: bool = True
    prior_trend_lookback: int = 30  # bars looked back from Top 1 to find the upward break
    min_prior_rise_atr: float = 2.0  # min rise from the lowest body in the lookback to Top 1, in ATRs
    upbreak_buffer_atr: float = 0.2  # a break needs a close this many ATRs beyond the neckline

    # ---- proportion rule: pattern height <-> time between the two neckline breaks ----
    # Height = distance of the LOWER top (body) above the neckline. A pattern whose tops
    # barely rise above the neckline must also be compact in time: the bars between the
    # upward break (before Top 1) and the downward break (after Top 2) may not exceed
    #     max_bars_per_height_atr * (lower-top height in ATRs)
    min_lower_top_height_atr: float = 0.8  # lower top must be >= this many ATRs above the neckline
    max_bars_per_height_atr: float | None = 14.0  # None disables the proportion rule

    # ---- neckline-break confirmation -------------------------------------
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after Top 2 in which a break must occur
    breakdown_buffer_atr: float = 0.2  # close must be < neckline - this many ATRs
    invalidation_buffer_atr: float = 0.4  # pattern dies if a candle BODY goes this many ATRs above max(tops) before the break

    # ---- quality ----------------------------------------------------------
    min_score: float = 55.0  # drop patterns whose quality score (0-100) is lower

    # ---- de-duplication ---------------------------------------------------
    max_overlap: float = 0.30  # max. share of the shorter pattern's span that may overlap

    # ---- export of the isolated pattern images ------------------------------
    n_plots: int = 20  # number of patterns listed in the preview table
    export_pad_bars: int = 0  # extra context bars before the upward break / after the breakdown (0 = pattern only)
    image_size: int = 224  # exported images are image_size x image_size pixels

    def __post_init__(self):
        if self.atr_window < 5:
            raise ValueError("atr_window must be >= 5")
        if self.prominence_atr <= 0:
            raise ValueError("prominence_atr must be > 0")
        if self.swing_distance < 1:
            raise ValueError("swing_distance must be >= 1")
        if self.tolerance_atr <= 0:
            raise ValueError("tolerance_atr must be > 0")
        if self.min_valley_depth_atr < 0:
            raise ValueError("min_valley_depth_atr must be >= 0")
        if not 2 <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 <= min_pattern_width < max_pattern_width")
        lo, hi = self.valley_position_range
        if not 0.0 <= lo < hi <= 1.0:
            raise ValueError("valley_position_range must satisfy 0 <= low < high <= 1")
        if not 0.0 <= self.min_leg_efficiency <= 1.0:
            raise ValueError("min_leg_efficiency must be within [0, 1]")
        if self.require_prior_neckline_break and self.prior_trend_lookback < 1:
            raise ValueError("prior_trend_lookback must be >= 1")
        if min(self.min_prior_rise_atr, self.upbreak_buffer_atr, self.min_lower_top_height_atr,
               self.breakdown_buffer_atr, self.invalidation_buffer_atr) < 0:
            raise ValueError("the *_atr thresholds must be >= 0")
        if self.max_bars_per_height_atr is not None and self.max_bars_per_height_atr <= 0:
            raise ValueError("max_bars_per_height_atr must be > 0 (or None to disable)")
        if self.confirmation_window < 1:
            raise ValueError("confirmation_window must be >= 1")
        if not 0 <= self.min_score <= 100:
            raise ValueError("min_score must be within [0, 100]")
        if not 0 <= self.max_overlap <= 1:
            raise ValueError("max_overlap must be within [0, 1]")
        if self.export_pad_bars < 0:
            raise ValueError("export_pad_bars must be >= 0")
        if self.image_size < 16:
            raise ValueError("image_size must be >= 16")


def find_double_top_candidates(swing_table, atr, tolerance_atr, min_pattern_width, max_pattern_width):
    """Generate Top1/Top2 candidate pairs from swing highs.

    A pair of swing highs only becomes a *candidate* if
      * the bars between them are within [min_pattern_width, max_pattern_width], and
      * the two peak prices differ by at most `tolerance_atr` x (mean ATR over the pair's span),
        relative to their mean price.
    The pair does NOT have to be consecutive peaks: any pair inside the window is tested
    (a higher peak in between is rejected later by `validate_double_top`).
    """
    columns = ["top1_bar", "top2_bar", "top1_price", "top2_price", "width", "top_diff_pct"]
    highs = swing_table.loc[swing_table["kind"] == "high"]
    bars = highs["bar"].to_numpy(dtype=int)
    prices = highs["price"].to_numpy(dtype=float)
    cum_atr = np.concatenate([[0.0], np.cumsum(atr)])

    rows = []
    for a in range(len(bars)):
        for b in range(a + 1, len(bars)):
            width = int(bars[b] - bars[a])
            if width > max_pattern_width:
                break  # bars are sorted -> every later peak is even farther away
            if width < min_pattern_width:
                continue
            mean_top = 0.5 * (prices[a] + prices[b])
            diff = abs(prices[a] - prices[b]) / mean_top
            atr_pair = (cum_atr[bars[b] + 1] - cum_atr[bars[a]]) / (width + 1)
            if diff > tolerance_atr * atr_pair:
                continue
            rows.append(
                {
                    "top1_bar": int(bars[a]),
                    "top2_bar": int(bars[b]),
                    "top1_price": float(prices[a]),
                    "top2_price": float(prices[b]),
                    "width": width,
                    "top_diff_pct": float(diff),
                }
            )
    return pd.DataFrame(rows, columns=columns)


PATTERN_COLUMNS = [
    "upbreak_bar", "upbreak_time", "upbreak_price",
    "top1_bar", "top1_time", "top1_price",
    "valley_bar", "valley_time", "valley_price",
    "top2_bar", "top2_time", "top2_price",
    "top_diff_pct", "top_similarity",
    "valley_depth_pct", "valley_depth_price",
    "pattern_width_bars", "pattern_duration",
    "neckline_price", "confirmed",
    "breakdown_bar", "breakdown_time", "breakdown_price", "bars_to_breakdown",
    "prior_rise_pct",
    "lower_top_height_pct", "breakout_span_bars", "max_breakout_span_bars",
    "atr_pct", "valley_depth_atr", "prior_rise_atr", "leg_efficiency", "valley_position",
]


def validate_double_top(candidate, body_high, body_low, close, atr, times, swing_low_set, config):
    """Apply every Double Top rule to one candidate pair (candle BODIES only, no shadows).

    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason).

    Price definitions: top = BodyHigh (max(Open, Close)), valley = BodyLow (min(Open, Close)),
    breaks are decided on the Close. Every `*_atr` threshold is multiplied by the mean ATR
    (fraction of price) over the pattern, `atr_p`.

    Rules (in order):
      1. No candle body between the tops may rise above the higher top (plus a small buffer).
      2. The valley is the lowest body between the tops and must be deep enough
         (>= min_valley_depth_atr). Neckline = valley price. The lower top must be
         >= min_lower_top_height_atr above the neckline.
      3. The valley must lie in the middle part of the pattern (valley_position_range).
      4. Optionally the valley must be a detected swing low.
      5. Both legs (Top1 -> valley, valley -> Top2) must be directional (min_leg_efficiency).
      6. UPWARD NECKLINE BREAK BEFORE TOP 1: within `prior_trend_lookback` bars before Top 1
         the price must have closed below the neckline and then closed back above it
         (both with an ATR buffer). Between that break and Top 1 no body may exceed the tops.
         The price must also have risen >= min_prior_rise_atr into Top 1.
      7. DOWNWARD NECKLINE BREAK AFTER TOP 2: the first Close below the neckline (- buffer) within
         `confirmation_window` bars after Top 2, provided no body first went above the tops.
      8. Proportion rule: bars between the upward and the downward neckline break may not exceed
         max_bars_per_height_atr * lower-top height (in ATRs).
      9. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    i1, i2 = int(candidate["top1_bar"]), int(candidate["top2_bar"])
    p1, p2 = float(candidate["top1_price"]), float(candidate["top2_price"])
    n = len(body_high)
    mean_top, max_top = 0.5 * (p1 + p2), max(p1, p2)
    atr_p = float(atr[i1 : i2 + 1].mean())
    invalidation_level = max_top * (1.0 + config.invalidation_buffer_atr * atr_p)

    # 1) tops must be the highest bodies of the formation
    between_high = body_high[i1 + 1 : i2]
    if between_high.size == 0:
        return None, "no_bars_between_tops"
    if between_high.max() > invalidation_level:
        return None, "higher_high_between_tops"

    # 2) valley (lowest body between the tops) + depth
    v = i1 + 1 + int(np.argmin(body_low[i1 + 1 : i2]))  # first occurrence of the minimum -> deterministic
    valley_price = float(body_low[v])
    depth_price = mean_top - valley_price
    depth_pct = depth_price / mean_top
    if depth_pct < config.min_valley_depth_atr * atr_p:
        return None, "valley_too_shallow"
    neckline = valley_price

    # 2b) the LOWER top must clear the neckline by a minimum margin
    lower_top_height = (min(p1, p2) - neckline) / mean_top
    if lower_top_height < config.min_lower_top_height_atr * atr_p:
        return None, "top_too_close_to_neckline"

    # 3) valley must be in the middle part of the pattern
    position = (v - i1) / (i2 - i1)
    if not config.valley_position_range[0] <= position <= config.valley_position_range[1]:
        return None, "valley_off_center"

    # 4) valley must be a real swing low
    if config.require_swing_valley and v not in swing_low_set:
        return None, "valley_not_a_swing_low"

    # 5) both legs must be directional, not choppy noise
    leg_eff = min(efficiency_ratio(close[i1 : v + 1]), efficiency_ratio(close[v : i2 + 1]))
    if leg_eff < config.min_leg_efficiency:
        return None, "choppy_legs"

    # 6) upward neckline break BEFORE Top 1 (price must come from below the neckline)
    start = max(0, i1 - config.prior_trend_lookback)
    prior_low = float(body_low[start : i1 + 1].min())
    prior_rise = (p1 - prior_low) / p1
    upbreak_bar = None
    if config.require_prior_neckline_break:
        low_level = neckline * (1.0 - config.upbreak_buffer_atr * atr_p)
        was_below = np.flatnonzero(close[start:i1] < low_level) + start
        if was_below.size == 0:
            return None, "no_prior_neckline_break"  # price was never (clearly) below the neckline before Top 1
        j = int(was_below[-1])  # LAST bar below the neckline before Top 1
        up_level = neckline * (1.0 + config.upbreak_buffer_atr * atr_p)
        above = np.flatnonzero(close[j + 1 : i1 + 1] > up_level) + j + 1
        if above.size == 0:
            return None, "no_prior_neckline_break"  # it never closed (clearly) back above the neckline
        upbreak_bar = int(above[0])  # first close above the neckline after that
        if upbreak_bar < i1 and body_high[upbreak_bar:i1].max() > invalidation_level:
            return None, "higher_high_before_top1"
        if prior_rise < config.min_prior_rise_atr * atr_p:
            return None, "no_prior_uptrend"

    # 7) downward neckline break AFTER Top 2 (confirmation)
    breakdown_bar = None
    for k in range(i2 + 1, min(n, i2 + 1 + config.confirmation_window)):
        if body_high[k] > invalidation_level:  # price escaped upward -> pattern failed
            break
        if close[k] < neckline * (1.0 - config.breakdown_buffer_atr * atr_p):
            breakdown_bar = k
            break
    confirmed = breakdown_bar is not None

    # 8) proportion rule: low pattern -> the two neckline breaks must be close together
    breakout_span, max_span = None, None
    if upbreak_bar is not None:
        breakout_span = (breakdown_bar if confirmed else i2) - upbreak_bar
        if config.max_bars_per_height_atr is not None:
            max_span = config.max_bars_per_height_atr * lower_top_height / atr_p
            if breakout_span > max_span:
                return None, "breakouts_too_far_apart"

    # 9) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, "no_neckline_breakdown"

    diff_pct = abs(p1 - p2) / mean_top
    pattern = {
        "upbreak_bar": upbreak_bar,
        "upbreak_time": times[upbreak_bar] if upbreak_bar is not None else None,
        "upbreak_price": float(close[upbreak_bar]) if upbreak_bar is not None else None,
        "top1_bar": i1,
        "top1_time": times[i1],
        "top1_price": p1,
        "valley_bar": v,
        "valley_time": times[v],
        "valley_price": valley_price,
        "top2_bar": i2,
        "top2_time": times[i2],
        "top2_price": p2,
        "top_diff_pct": diff_pct,
        # 1.0 = identical tops, 0.0 = difference equals the tolerance
        "top_similarity": float(np.clip(1.0 - diff_pct / (config.tolerance_atr * atr_p), 0.0, 1.0)),
        "valley_depth_pct": depth_pct,
        "valley_depth_price": depth_price,
        "pattern_width_bars": i2 - i1,
        "pattern_duration": times[i2] - times[i1],
        "neckline_price": neckline,
        "confirmed": confirmed,
        "breakdown_bar": breakdown_bar,
        "breakdown_time": times[breakdown_bar] if confirmed else None,
        "breakdown_price": float(close[breakdown_bar]) if confirmed else None,
        "bars_to_breakdown": (breakdown_bar - i2) if confirmed else None,
        "prior_rise_pct": prior_rise,
        "lower_top_height_pct": lower_top_height,
        "breakout_span_bars": breakout_span,
        "max_breakout_span_bars": max_span,
        "atr_pct": atr_p,
        "valley_depth_atr": depth_pct / atr_p,
        "prior_rise_atr": prior_rise / atr_p,
        "leg_efficiency": leg_eff,
        "valley_position": position,
    }
    return pattern, None


def score_double_top(pattern, config):
    """Quality score in [0, 100] (higher = cleaner Double Top).

    Weighted blend of: top similarity (30 %), valley depth relative to the minimum (20 %),
    valley symmetry between the tops (15 %), prior-uptrend strength (10 %),
    confirmation (15 %) and compactness of the two neckline breaks (10 %).
    """
    depth_part = min(pattern["valley_depth_atr"] / (3.0 * max(config.min_valley_depth_atr, 1e-12)), 1.0)
    symmetry_part = 1.0 - min(abs(pattern["valley_position"] - 0.5) * 2.0, 1.0)
    trend_part = min(pattern["prior_rise_atr"] / (3.0 * max(config.min_prior_rise_atr, 1e-12)), 1.0)
    span, max_span = pattern["breakout_span_bars"], pattern["max_breakout_span_bars"]
    if span is None or max_span is None or pd.isna(span) or pd.isna(max_span):
        compact_part = 0.5  # rule not applicable -> neutral
    else:
        compact_part = float(np.clip(1.0 - span / max_span, 0.0, 1.0))
    score = (
        0.30 * pattern["top_similarity"]
        + 0.20 * depth_part
        + 0.15 * symmetry_part
        + 0.10 * trend_part
        + 0.15 * (1.0 if pattern["confirmed"] else 0.0)
        + 0.10 * compact_part
    )
    return round(100.0 * score, 2)


def validate_candidates(cand_table, frame, low_bar_set, config):
    """Run validate_double_top + score_double_top on every candidate.

    Returns (DataFrame of valid patterns, Series with rejection-reason counts).
    """
    body_high = frame["BodyHigh"].to_numpy(dtype=float)
    body_low = frame["BodyLow"].to_numpy(dtype=float)
    close = frame["Close"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)
    times = frame.index

    rows, reasons = [], {}
    for cand in cand_table.to_dict("records"):
        pattern, reason = validate_double_top(
            cand, body_high, body_low, close, atr, times, low_bar_set, config
        )
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_double_top(pattern, config)
        if pattern["score"] < config.min_score:
            reasons["low_score"] = reasons.get("low_score", 0) + 1
            continue
        rows.append(pattern)

    table = pd.DataFrame(rows, columns=PATTERN_COLUMNS + ["score"])
    if len(table):
        for _col in ("upbreak_bar", "breakdown_bar", "bars_to_breakdown", "breakout_span_bars"):
            table[_col] = table[_col].astype("Int64")
    ordered = dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])))
    return table, pd.Series(ordered, dtype="int64", name="rejected")


def deduplicate_patterns(patterns, max_overlap):
    """Remove duplicate / overlapping detections, keeping the highest-scoring one.

    Two patterns conflict if they share a top (e.g. in a triple top A-B-C the pairs
    A-B, B-C and A-C all conflict) or if their time spans overlap by more than
    `max_overlap` of the shorter span. The span runs from Top 1 to the breakdown bar
    (or to Top 2 when unconfirmed). Greedy selection in order of score (ties: earlier
    Top 1, then earlier Top 2) is fully deterministic. Result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    work = patterns.copy()
    end_bar = work["breakdown_bar"].astype("float64").where(work["confirmed"], work["top2_bar"].astype("float64"))
    work["span_end"] = end_bar.astype(int)

    ranked = work.sort_values(
        ["score", "top1_bar", "top2_bar"], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, e = int(rec["top1_bar"]), int(rec["span_end"])
        conflict = False
        for other in kept:
            os_, oe = int(other["top1_bar"]), int(other["span_end"])
            shares_top = bool({rec["top1_bar"], rec["top2_bar"]} & {other["top1_bar"], other["top2_bar"]})
            inter = max(0, min(e, oe) - max(s, os_) + 1)
            shorter = min(e - s + 1, oe - os_ + 1)
            if shares_top or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=work.columns)
    result = result.sort_values(["top1_bar", "top2_bar"], kind="mergesort").reset_index(drop=True)
    for _col in ("upbreak_bar", "breakdown_bar", "bars_to_breakdown", "breakout_span_bars"):
        result[_col] = result[_col].astype("Int64")
    result = result.drop(columns=["span_end"])
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the upward neckline break before Top 1 (or Top 1 if there is none) up to the
    breakdown bar (or Top 2 if the pattern is unconfirmed), plus optional context bars.
    """
    i1, i2 = int(pattern["top1_bar"]), int(pattern["top2_bar"])
    ub = int(pattern["upbreak_bar"]) if pd.notna(pattern["upbreak_bar"]) else i1
    end = int(pattern["breakdown_bar"]) if bool(pattern["confirmed"]) else i2
    start = max(0, min(ub, i1) - pad_bars)
    stop = min(frame_len, max(end, i2) + pad_bars + 1)
    return start, stop


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner (all detectors share this signature)."""
    return find_double_top_candidates(
        swing_table, atr, config.tolerance_atr, config.min_pattern_width, config.max_pattern_width
    )


SPEC = PatternSpec(
    key="double_top",
    title="Double Top",
    config_cls=DoubleTopConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="low",
    candidate_column="candidate_pairs",
    default_export_dir="double_top_patterns",
    default_summary_csv="double_top_summary.csv",
    default_output_csv="double_tops_all.csv",
)
