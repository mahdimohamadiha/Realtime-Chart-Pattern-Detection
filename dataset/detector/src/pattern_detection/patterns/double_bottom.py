"""Double Bottom detector.

Bullish Double Bottom: two swing lows of roughly equal depth separated by a peak (the neckline).
Confirmed by a close above the neckline.

Pipeline of this module: candidates -> validation + scoring -> de-duplication -> bar range of the exported image.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..indicators import efficiency_ratio
from .base import PatternSpec

__all__ = ["DoubleBottomConfig", "SPEC"]


@dataclass(frozen=True)
class DoubleBottomConfig:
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

    # ---- double-bottom geometry ------------------------------------------
    tolerance_atr: float = 1.2  # max |Bottom1-Bottom2| in ATRs (relative to the mean price)
    min_peak_height_atr: float = 1.6  # min. (peak - mean(bottoms)) in ATRs
    min_pattern_width: int = 10  # min. bars between Bottom 1 and Bottom 2
    max_pattern_width: int = 40  # max. bars between Bottom 1 and Bottom 2
    require_swing_peak: bool = True  # the middle peak must itself be a detected swing high
    peak_position_range: tuple = (0.25, 0.75)  # the peak must lie within this share of the Bottom1->Bottom2 span
    min_leg_efficiency: float = 0.30  # Kaufman efficiency (net move / path length) of both legs; rejects choppy noise

    # ---- prior downward neckline break (price must come from ABOVE the neckline) ----
    # Before Bottom 1 the price must have been above the neckline and then closed below it
    # (a downward break of the neckline). Without this there is no "fall into the pattern".
    require_prior_neckline_break: bool = True
    prior_trend_lookback: int = 30  # bars looked back from Bottom 1 to find the downward break
    min_prior_fall_atr: float = 2.0  # min fall from the highest body in the lookback to Bottom 1, in ATRs
    downbreak_buffer_atr: float = 0.2  # a break needs a close this many ATRs beyond the neckline

    # ---- proportion rule: pattern height <-> time between the two neckline breaks ----
    # Height = distance of the HIGHER bottom (body) below the neckline. A pattern whose bottoms
    # barely sink below the neckline must also be compact in time: the bars between the
    # downward break (before Bottom 1) and the upward break (after Bottom 2) may not exceed
    #     max_bars_per_height_atr * (higher-bottom height in ATRs)
    min_higher_bottom_height_atr: float = 0.8  # higher bottom must be >= this many ATRs below the neckline
    max_bars_per_height_atr: float | None = 14.0  # None disables the proportion rule

    # ---- neckline-break confirmation -------------------------------------
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after Bottom 2 in which a break must occur
    breakout_buffer_atr: float = 0.2  # close must be > neckline + this many ATRs
    invalidation_buffer_atr: float = 0.4  # pattern dies if a candle BODY goes this many ATRs below min(bottoms) before the break

    # ---- quality ----------------------------------------------------------
    min_score: float = 55.0  # drop patterns whose quality score (0-100) is lower

    # ---- de-duplication ---------------------------------------------------
    max_overlap: float = 0.30  # max. share of the shorter pattern's span that may overlap

    # ---- export of the isolated pattern images ------------------------------
    n_plots: int = 20  # number of patterns listed in the preview table
    export_pad_bars: int = 0  # extra context bars before the downward break / after the breakout (0 = pattern only)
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
        if self.min_peak_height_atr < 0:
            raise ValueError("min_peak_height_atr must be >= 0")
        if not 2 <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 <= min_pattern_width < max_pattern_width")
        lo, hi = self.peak_position_range
        if not 0.0 <= lo < hi <= 1.0:
            raise ValueError("peak_position_range must satisfy 0 <= low < high <= 1")
        if not 0.0 <= self.min_leg_efficiency <= 1.0:
            raise ValueError("min_leg_efficiency must be within [0, 1]")
        if self.require_prior_neckline_break and self.prior_trend_lookback < 1:
            raise ValueError("prior_trend_lookback must be >= 1")
        if min(self.min_prior_fall_atr, self.downbreak_buffer_atr, self.min_higher_bottom_height_atr,
               self.breakout_buffer_atr, self.invalidation_buffer_atr) < 0:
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


def find_double_bottom_candidates(swing_table, atr, tolerance_atr, min_pattern_width, max_pattern_width):
    """Generate Bottom1/Bottom2 candidate pairs from swing lows.

    A pair of swing lows only becomes a *candidate* if
      * the bars between them are within [min_pattern_width, max_pattern_width], and
      * the two trough prices differ by at most `tolerance_atr` x (mean ATR over the pair's span),
        relative to their mean price.
    The pair does NOT have to be consecutive troughs: any pair inside the window is tested
    (a lower trough in between is rejected later by `validate_double_bottom`).
    """
    columns = ["bottom1_bar", "bottom2_bar", "bottom1_price", "bottom2_price", "width", "bottom_diff_pct"]
    lows = swing_table.loc[swing_table["kind"] == "low"]
    bars = lows["bar"].to_numpy(dtype=int)
    prices = lows["price"].to_numpy(dtype=float)
    cum_atr = np.concatenate([[0.0], np.cumsum(atr)])

    rows = []
    for a in range(len(bars)):
        for b in range(a + 1, len(bars)):
            width = int(bars[b] - bars[a])
            if width > max_pattern_width:
                break  # bars are sorted -> every later trough is even farther away
            if width < min_pattern_width:
                continue
            mean_bottom = 0.5 * (prices[a] + prices[b])
            diff = abs(prices[a] - prices[b]) / mean_bottom
            atr_pair = (cum_atr[bars[b] + 1] - cum_atr[bars[a]]) / (width + 1)
            if diff > tolerance_atr * atr_pair:
                continue
            rows.append(
                {
                    "bottom1_bar": int(bars[a]),
                    "bottom2_bar": int(bars[b]),
                    "bottom1_price": float(prices[a]),
                    "bottom2_price": float(prices[b]),
                    "width": width,
                    "bottom_diff_pct": float(diff),
                }
            )
    return pd.DataFrame(rows, columns=columns)


PATTERN_COLUMNS = [
    "downbreak_bar", "downbreak_time", "downbreak_price",
    "bottom1_bar", "bottom1_time", "bottom1_price",
    "peak_bar", "peak_time", "peak_price",
    "bottom2_bar", "bottom2_time", "bottom2_price",
    "bottom_diff_pct", "bottom_similarity",
    "peak_height_pct", "peak_height_price",
    "pattern_width_bars", "pattern_duration",
    "neckline_price", "confirmed",
    "breakout_bar", "breakout_time", "breakout_price", "bars_to_breakout",
    "prior_fall_pct",
    "higher_bottom_height_pct", "breakout_span_bars", "max_breakout_span_bars",
    "atr_pct", "peak_height_atr", "prior_fall_atr", "leg_efficiency", "peak_position",
]


def validate_double_bottom(candidate, body_high, body_low, close, atr, times, swing_high_set, config):
    """Apply every Double Bottom rule to one candidate pair (candle BODIES only, no shadows).

    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason).

    Price definitions: bottom = BodyLow (min(Open, Close)), peak = BodyHigh (max(Open, Close)),
    breaks are decided on the Close. Every `*_atr` threshold is multiplied by the mean ATR
    (fraction of price) over the pattern, `atr_p`.

    Rules (in order):
      1. No candle body between the bottoms may sink below the lower bottom (minus a small buffer).
      2. The peak is the highest body between the bottoms and must be high enough
         (>= min_peak_height_atr). Neckline = peak price. The higher bottom must be
         >= min_higher_bottom_height_atr below the neckline.
      3. The peak must lie in the middle part of the pattern (peak_position_range).
      4. Optionally the peak must be a detected swing high.
      5. Both legs (Bottom1 -> peak, peak -> Bottom2) must be directional (min_leg_efficiency).
      6. DOWNWARD NECKLINE BREAK BEFORE BOTTOM 1: within `prior_trend_lookback` bars before
         Bottom 1 the price must have closed above the neckline and then closed back below it
         (both with an ATR buffer). Between that break and Bottom 1 no body may sink below the
         bottoms. The price must also have fallen >= min_prior_fall_atr into Bottom 1.
      7. UPWARD NECKLINE BREAK AFTER BOTTOM 2: the first Close above the neckline (+ buffer)
         within `confirmation_window` bars after Bottom 2, provided no body first went below the bottoms.
      8. Proportion rule: the bars between the downward and the upward neckline break may not exceed
         max_bars_per_height_atr * (higher-bottom height in ATRs).
      9. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    i1, i2 = int(candidate["bottom1_bar"]), int(candidate["bottom2_bar"])
    p1, p2 = float(candidate["bottom1_price"]), float(candidate["bottom2_price"])
    n = len(body_low)
    mean_bottom, min_bottom = 0.5 * (p1 + p2), min(p1, p2)
    atr_p = float(atr[i1 : i2 + 1].mean())
    invalidation_level = min_bottom * (1.0 - config.invalidation_buffer_atr * atr_p)

    # 1) bottoms must be the lowest bodies of the formation
    between_low = body_low[i1 + 1 : i2]
    if between_low.size == 0:
        return None, "no_bars_between_bottoms"
    if between_low.min() < invalidation_level:
        return None, "lower_low_between_bottoms"

    # 2) peak (highest body between the bottoms) + height
    pk = i1 + 1 + int(np.argmax(body_high[i1 + 1 : i2]))  # first occurrence of the maximum -> deterministic
    peak_price = float(body_high[pk])
    height_price = peak_price - mean_bottom
    height_pct = height_price / mean_bottom
    if height_pct < config.min_peak_height_atr * atr_p:
        return None, "peak_too_shallow"
    neckline = peak_price

    # 2b) the HIGHER bottom must sit below the neckline by a minimum margin
    higher_bottom_height = (neckline - max(p1, p2)) / mean_bottom
    if higher_bottom_height < config.min_higher_bottom_height_atr * atr_p:
        return None, "bottom_too_close_to_neckline"

    # 3) peak must be in the middle part of the pattern
    position = (pk - i1) / (i2 - i1)
    if not config.peak_position_range[0] <= position <= config.peak_position_range[1]:
        return None, "peak_off_center"

    # 4) peak must be a real swing high
    if config.require_swing_peak and pk not in swing_high_set:
        return None, "peak_not_a_swing_high"

    # 5) both legs must be directional, not choppy noise
    leg_eff = min(efficiency_ratio(close[i1 : pk + 1]), efficiency_ratio(close[pk : i2 + 1]))
    if leg_eff < config.min_leg_efficiency:
        return None, "choppy_legs"

    # 6) downward neckline break BEFORE Bottom 1 (price must come from above the neckline)
    start = max(0, i1 - config.prior_trend_lookback)
    prior_high = float(body_high[start : i1 + 1].max())
    prior_fall = (prior_high - p1) / prior_high
    downbreak_bar = None
    if config.require_prior_neckline_break:
        up_level = neckline * (1.0 + config.downbreak_buffer_atr * atr_p)
        was_above = np.flatnonzero(close[start:i1] > up_level) + start
        if was_above.size == 0:
            return None, "no_prior_neckline_break"  # price was never (clearly) above the neckline before Bottom 1
        j = int(was_above[-1])  # LAST bar above the neckline before Bottom 1
        down_level = neckline * (1.0 - config.downbreak_buffer_atr * atr_p)
        below = np.flatnonzero(close[j + 1 : i1 + 1] < down_level) + j + 1
        if below.size == 0:
            return None, "no_prior_neckline_break"  # it never closed (clearly) back below the neckline
        downbreak_bar = int(below[0])  # first close below the neckline after that
        if downbreak_bar < i1 and body_low[downbreak_bar:i1].min() < invalidation_level:
            return None, "lower_low_before_bottom1"
        if prior_fall < config.min_prior_fall_atr * atr_p:
            return None, "no_prior_downtrend"

    # 7) upward neckline break AFTER Bottom 2 (confirmation)
    breakout_bar = None
    for k in range(i2 + 1, min(n, i2 + 1 + config.confirmation_window)):
        if body_low[k] < invalidation_level:  # price escaped downward -> pattern failed
            break
        if close[k] > neckline * (1.0 + config.breakout_buffer_atr * atr_p):
            breakout_bar = k
            break
    confirmed = breakout_bar is not None

    # 8) proportion rule: shallow pattern -> the two neckline breaks must be close together
    breakout_span, max_span = None, None
    if downbreak_bar is not None:
        breakout_span = (breakout_bar if confirmed else i2) - downbreak_bar
        if config.max_bars_per_height_atr is not None:
            max_span = config.max_bars_per_height_atr * higher_bottom_height / atr_p
            if breakout_span > max_span:
                return None, "breakouts_too_far_apart"

    # 9) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, "no_neckline_breakout"

    diff_pct = abs(p1 - p2) / mean_bottom
    pattern = {
        "downbreak_bar": downbreak_bar,
        "downbreak_time": times[downbreak_bar] if downbreak_bar is not None else None,
        "downbreak_price": float(close[downbreak_bar]) if downbreak_bar is not None else None,
        "bottom1_bar": i1,
        "bottom1_time": times[i1],
        "bottom1_price": p1,
        "peak_bar": pk,
        "peak_time": times[pk],
        "peak_price": peak_price,
        "bottom2_bar": i2,
        "bottom2_time": times[i2],
        "bottom2_price": p2,
        "bottom_diff_pct": diff_pct,
        # 1.0 = identical bottoms, 0.0 = difference equals the tolerance
        "bottom_similarity": float(np.clip(1.0 - diff_pct / (config.tolerance_atr * atr_p), 0.0, 1.0)),
        "peak_height_pct": height_pct,
        "peak_height_price": height_price,
        "pattern_width_bars": i2 - i1,
        "pattern_duration": times[i2] - times[i1],
        "neckline_price": neckline,
        "confirmed": confirmed,
        "breakout_bar": breakout_bar,
        "breakout_time": times[breakout_bar] if confirmed else None,
        "breakout_price": float(close[breakout_bar]) if confirmed else None,
        "bars_to_breakout": (breakout_bar - i2) if confirmed else None,
        "prior_fall_pct": prior_fall,
        "higher_bottom_height_pct": higher_bottom_height,
        "breakout_span_bars": breakout_span,
        "max_breakout_span_bars": max_span,
        "atr_pct": atr_p,
        "peak_height_atr": height_pct / atr_p,
        "prior_fall_atr": prior_fall / atr_p,
        "leg_efficiency": leg_eff,
        "peak_position": position,
    }
    return pattern, None


def score_double_bottom(pattern, config):
    """Quality score in [0, 100] (higher = cleaner Double Bottom).

    Weighted blend of: bottom similarity (30 %), peak height relative to the minimum (20 %),
    peak symmetry between the bottoms (15 %), prior-downtrend strength (10 %),
    confirmation (15 %) and compactness of the two neckline breaks (10 %).
    """
    height_part = min(pattern["peak_height_atr"] / (3.0 * max(config.min_peak_height_atr, 1e-12)), 1.0)
    symmetry_part = 1.0 - min(abs(pattern["peak_position"] - 0.5) * 2.0, 1.0)
    trend_part = min(pattern["prior_fall_atr"] / (3.0 * max(config.min_prior_fall_atr, 1e-12)), 1.0)
    span, max_span = pattern["breakout_span_bars"], pattern["max_breakout_span_bars"]
    if span is None or max_span is None or pd.isna(span) or pd.isna(max_span):
        compact_part = 0.5  # rule not applicable -> neutral
    else:
        compact_part = float(np.clip(1.0 - span / max_span, 0.0, 1.0))
    score = (
        0.30 * pattern["bottom_similarity"]
        + 0.20 * height_part
        + 0.15 * symmetry_part
        + 0.10 * trend_part
        + 0.15 * (1.0 if pattern["confirmed"] else 0.0)
        + 0.10 * compact_part
    )
    return round(100.0 * score, 2)


def validate_candidates(cand_table, frame, high_bar_set, config):
    """Run validate_double_bottom + score_double_bottom on every candidate.

    Returns (DataFrame of valid patterns, Series with rejection-reason counts).
    """
    body_high = frame["BodyHigh"].to_numpy(dtype=float)
    body_low = frame["BodyLow"].to_numpy(dtype=float)
    close = frame["Close"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)
    times = frame.index

    rows, reasons = [], {}
    for cand in cand_table.to_dict("records"):
        pattern, reason = validate_double_bottom(
            cand, body_high, body_low, close, atr, times, high_bar_set, config
        )
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_double_bottom(pattern, config)
        if pattern["score"] < config.min_score:
            reasons["low_score"] = reasons.get("low_score", 0) + 1
            continue
        rows.append(pattern)

    table = pd.DataFrame(rows, columns=PATTERN_COLUMNS + ["score"])
    if len(table):
        for _col in ("downbreak_bar", "breakout_bar", "bars_to_breakout", "breakout_span_bars"):
            table[_col] = table[_col].astype("Int64")
    ordered = dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])))
    return table, pd.Series(ordered, dtype="int64", name="rejected")


def deduplicate_patterns(patterns, max_overlap):
    """Remove duplicate / overlapping detections, keeping the highest-scoring one.

    Two patterns conflict if they share a bottom (e.g. in a triple bottom A-B-C the pairs
    A-B, B-C and A-C all conflict) or if their time spans overlap by more than
    `max_overlap` of the shorter span. The span runs from Bottom 1 to the breakout bar
    (or to Bottom 2 when unconfirmed). Greedy selection in order of score (ties: earlier
    Bottom 1, then earlier Bottom 2) is fully deterministic. Result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    work = patterns.copy()
    end_bar = work["breakout_bar"].astype("float64").where(work["confirmed"], work["bottom2_bar"].astype("float64"))
    work["span_end"] = end_bar.astype(int)

    ranked = work.sort_values(
        ["score", "bottom1_bar", "bottom2_bar"], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, e = int(rec["bottom1_bar"]), int(rec["span_end"])
        conflict = False
        for other in kept:
            os_, oe = int(other["bottom1_bar"]), int(other["span_end"])
            shares_bottom = bool(
                {rec["bottom1_bar"], rec["bottom2_bar"]} & {other["bottom1_bar"], other["bottom2_bar"]}
            )
            inter = max(0, min(e, oe) - max(s, os_) + 1)
            shorter = min(e - s + 1, oe - os_ + 1)
            if shares_bottom or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=work.columns)
    result = result.sort_values(["bottom1_bar", "bottom2_bar"], kind="mergesort").reset_index(drop=True)
    for _col in ("downbreak_bar", "breakout_bar", "bars_to_breakout", "breakout_span_bars"):
        result[_col] = result[_col].astype("Int64")
    result = result.drop(columns=["span_end"])
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the downward neckline break before Bottom 1 (or Bottom 1 if there is none) up to the
    breakout bar (or Bottom 2 if the pattern is unconfirmed), plus optional context bars.
    """
    i1, i2 = int(pattern["bottom1_bar"]), int(pattern["bottom2_bar"])
    db = int(pattern["downbreak_bar"]) if pd.notna(pattern["downbreak_bar"]) else i1
    end = int(pattern["breakout_bar"]) if bool(pattern["confirmed"]) else i2
    start = max(0, min(db, i1) - pad_bars)
    stop = min(frame_len, max(end, i2) + pad_bars + 1)
    return start, stop


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner (all detectors share this signature)."""
    return find_double_bottom_candidates(
        swing_table, atr, config.tolerance_atr, config.min_pattern_width, config.max_pattern_width
    )


SPEC = PatternSpec(
    key="double_bottom",
    title="Double Bottom",
    config_cls=DoubleBottomConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="high",
    candidate_column="candidate_pairs",
    default_export_dir="double_bottom_patterns",
    default_summary_csv="double_bottom_summary.csv",
    default_output_csv="double_bottoms_all.csv",
)
