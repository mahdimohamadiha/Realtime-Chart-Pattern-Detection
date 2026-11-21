"""Head and Shoulders detector.

Bearish Head and Shoulders (top): three swing highs where the middle one (the head) is the highest,
the two outer ones (shoulders) are roughly equal, and the neckline runs through the two troughs between them.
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

__all__ = ["HeadShouldersConfig", "SPEC"]


@dataclass(frozen=True)
class HeadShouldersConfig:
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

    # ---- head-and-shoulders geometry -------------------------------------
    shoulder_tolerance_atr: float = 2.4  # max |LS-RS| in ATRs (relative to the mean price)
    min_head_over_shoulders_atr: float = 0.8  # head must be >= this many ATRs above the HIGHER shoulder
    trough_tolerance_atr: float = 3.2  # max |T1-T2| in ATRs -> limits the neckline slope
    min_pattern_width: int = 10  # min. bars between left shoulder and right shoulder
    max_pattern_width: int = 40  # max. bars between left shoulder and right shoulder
    min_side_width: int = 4  # min. bars LS -> head and head -> RS
    min_head_position: float = 0.25  # head position inside LS..RS (0 = at LS, 1 = at RS)
    max_head_position: float = 0.75
    require_swing_troughs: bool = True  # both troughs must themselves be detected swing lows
    forbid_inner_neckline_break: bool = True  # no close below the neckline between LS and RS
    inner_break_buffer_atr: float = 0.4  # tolerance for the inner-break check (ATRs below the line)
    min_flank_efficiency: float = 0.30  # Kaufman efficiency (net move / path length) of both head flanks; rejects choppy noise

    # ---- minimum heights above the neckline ---------------------------------
    min_head_height_atr: float = 2.0  # head body must be >= this many ATRs above the neckline
    min_shoulder_height_atr: float = 0.8  # the LOWER shoulder must be >= this many ATRs above the neckline

    # ---- prior upward neckline break (price must come from BELOW the neckline) ----
    # Before the left shoulder the price must have been below the (extended) neckline and then
    # closed above it (an upward break). Without this there is no "rise into the pattern".
    require_prior_neckline_break: bool = True
    prior_trend_lookback: int = 30  # bars looked back from the left shoulder to find the upward break
    min_prior_rise_atr: float = 2.0  # min rise from the lowest body in the lookback to the left shoulder, in ATRs
    upbreak_buffer_atr: float = 0.2  # a break needs a close this many ATRs beyond the neckline

    # ---- proportion rule: pattern height <-> time between the two neckline breaks ----
    # Height = distance of the HEAD above the neckline. The bars between the upward break
    # (before the left shoulder) and the downward break (after the right shoulder) may not exceed
    #     max_bars_per_height_atr * (head height in ATRs)
    max_bars_per_height_atr: float | None = 14.0  # None disables the proportion rule

    # ---- neckline-break confirmation -------------------------------------
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after the right shoulder in which a break must occur
    breakdown_buffer_atr: float = 0.2  # close must be < neckline - this many ATRs
    invalidation_buffer_atr: float = 0.4  # pattern dies if a candle BODY goes this many ATRs above the head before the break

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
        if self.shoulder_tolerance_atr <= 0:
            raise ValueError("shoulder_tolerance_atr must be > 0")
        if self.trough_tolerance_atr <= 0:
            raise ValueError("trough_tolerance_atr must be > 0")
        if self.min_head_over_shoulders_atr < 0:
            raise ValueError("min_head_over_shoulders_atr must be >= 0")
        if self.min_side_width < 2:
            raise ValueError("min_side_width must be >= 2")
        if not 2 * self.min_side_width <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 * min_side_width <= min_pattern_width < max_pattern_width")
        if not 0 <= self.min_head_position < self.max_head_position <= 1:
            raise ValueError("need 0 <= min_head_position < max_head_position <= 1")
        if not 0.0 <= self.min_flank_efficiency <= 1.0:
            raise ValueError("min_flank_efficiency must be within [0, 1]")
        if min(self.inner_break_buffer_atr, self.min_head_height_atr, self.min_shoulder_height_atr,
               self.min_prior_rise_atr, self.upbreak_buffer_atr, self.breakdown_buffer_atr,
               self.invalidation_buffer_atr) < 0:
            raise ValueError("the *_atr thresholds must be >= 0")
        if self.require_prior_neckline_break and self.prior_trend_lookback < 1:
            raise ValueError("prior_trend_lookback must be >= 1")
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


def find_head_shoulders_candidates(swing_table, atr, config):
    """Generate (left shoulder, head, right shoulder) candidate triples from swing highs.

    Every pair of swing highs inside the width window is tested as (LS, RS). The head is the
    HIGHEST swing high between them. A triple becomes a *candidate* if
      * the bars LS..RS are within [min_pattern_width, max_pattern_width],
      * the two shoulders differ by at most `shoulder_tolerance_atr` x (mean ATR over LS..RS),
        relative to their mean price,
      * the head is at least `min_head_over_shoulders_atr` ATRs above the higher shoulder,
      * both sides (LS -> head, head -> RS) are at least `min_side_width` bars long and the
        head sits within [min_head_position, max_head_position] of the LS..RS span.
    The pairs do NOT have to be consecutive peaks; lower peaks between are simply ignored here.
    """
    columns = [
        "ls_bar", "head_bar", "rs_bar", "ls_price", "head_price", "rs_price",
        "width", "shoulder_diff_pct",
    ]
    highs = swing_table.loc[swing_table["kind"] == "high"]
    bars = highs["bar"].to_numpy(dtype=int)
    prices = highs["price"].to_numpy(dtype=float)
    cum_atr = np.concatenate([[0.0], np.cumsum(atr)])

    rows = []
    for a in range(len(bars)):
        for b in range(a + 2, len(bars)):  # at least one swing high (the head) in between
            width = int(bars[b] - bars[a])
            if width > config.max_pattern_width:
                break  # bars are sorted -> every later peak is even farther away
            if width < config.min_pattern_width:
                continue
            atr_pair = (cum_atr[bars[b] + 1] - cum_atr[bars[a]]) / (width + 1)
            mean_shoulder = 0.5 * (prices[a] + prices[b])
            diff = abs(prices[a] - prices[b]) / mean_shoulder
            if diff > config.shoulder_tolerance_atr * atr_pair:
                continue
            h = a + 1 + int(np.argmax(prices[a + 1 : b]))  # first occurrence of the maximum -> deterministic
            head_price = prices[h]
            if (head_price - max(prices[a], prices[b])) / head_price < config.min_head_over_shoulders_atr * atr_pair:
                continue
            left_w, right_w = int(bars[h] - bars[a]), int(bars[b] - bars[h])
            if min(left_w, right_w) < config.min_side_width:
                continue
            if not config.min_head_position <= left_w / width <= config.max_head_position:
                continue
            rows.append(
                {
                    "ls_bar": int(bars[a]),
                    "head_bar": int(bars[h]),
                    "rs_bar": int(bars[b]),
                    "ls_price": float(prices[a]),
                    "head_price": float(head_price),
                    "rs_price": float(prices[b]),
                    "width": width,
                    "shoulder_diff_pct": float(diff),
                }
            )
    return pd.DataFrame(rows, columns=columns)


PATTERN_COLUMNS = [
    "upbreak_bar", "upbreak_time", "upbreak_price",
    "ls_bar", "ls_time", "ls_price",
    "trough1_bar", "trough1_time", "trough1_price",
    "head_bar", "head_time", "head_price",
    "trough2_bar", "trough2_time", "trough2_price",
    "rs_bar", "rs_time", "rs_price",
    "shoulder_diff_pct", "shoulder_similarity",
    "head_over_shoulders_pct", "head_height_pct", "shoulder_height_pct",
    "trough_diff_pct", "head_position", "neckline_slope",
    "pattern_width_bars", "pattern_duration",
    "confirmed",
    "breakdown_bar", "breakdown_time", "breakdown_price", "neckline_at_breakdown", "bars_to_breakdown",
    "prior_rise_pct", "breakout_span_bars", "max_breakout_span_bars",
    "atr_pct", "head_height_atr", "head_over_shoulders_atr", "prior_rise_atr", "trough_diff_atr",
    "flank_efficiency",
]


def validate_head_shoulders(candidate, body_high, body_low, close, atr, times, swing_low_set, config):
    """Apply every Head and Shoulders rule to one candidate triple (candle BODIES only, no shadows).

    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason).

    Price definitions: peak = BodyHigh (max(Open, Close)), trough = BodyLow (min(Open, Close)),
    breaks are decided on the Close. Every `*_atr` threshold is multiplied by the mean ATR
    (fraction of price) over the pattern, `atr_p`.

    Rules (in order):
      1. No candle body between LS and RS may rise above the head (plus a small buffer).
      2. Trough 1 = lowest body between LS and head, trough 2 = lowest body between head and RS.
         The troughs must be roughly level (trough_tolerance_atr). NECKLINE = straight line through them.
      3. Head >= min_head_height_atr and the lower shoulder >= min_shoulder_height_atr above the neckline.
      4. Optionally both troughs must be detected swing lows.
      5. Both head flanks (trough 1 -> head, head -> trough 2) must be directional (min_flank_efficiency).
      6. Optionally no close below the neckline between LS and RS (the neckline is intact).
      7. UPWARD NECKLINE BREAK BEFORE THE LEFT SHOULDER: within `prior_trend_lookback` bars before LS
         the price must have closed below the (extended) neckline and then closed back above it
         (both with an ATR buffer). Between that break and LS no body may exceed the head. The price
         must also have risen >= min_prior_rise_atr into the left shoulder.
      8. DOWNWARD NECKLINE BREAK AFTER THE RIGHT SHOULDER: the first Close below the neckline (- buffer)
         within `confirmation_window` bars after RS, provided no body first went above the head.
      9. Proportion rule: bars between the upward and the downward neckline break may not exceed
         max_bars_per_height_atr * head height (in ATRs). Low pattern -> breaks must be close.
     10. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    ls, hd, rs = int(candidate["ls_bar"]), int(candidate["head_bar"]), int(candidate["rs_bar"])
    p_ls, p_hd, p_rs = float(candidate["ls_price"]), float(candidate["head_price"]), float(candidate["rs_price"])
    n = len(body_high)
    mean_shoulder = 0.5 * (p_ls + p_rs)
    atr_p = float(atr[ls : rs + 1].mean())
    head_level = p_hd * (1.0 + config.invalidation_buffer_atr * atr_p)

    # 1) the head must be the highest body of the formation
    if body_high[ls + 1 : rs].max() > head_level:
        return None, "higher_high_than_head"

    # 2) troughs + neckline (straight line through the two troughs)
    t1 = ls + 1 + int(np.argmin(body_low[ls + 1 : hd]))  # first occurrence of the minimum -> deterministic
    t2 = hd + 1 + int(np.argmin(body_low[hd + 1 : rs]))
    q1, q2 = float(body_low[t1]), float(body_low[t2])
    trough_diff = abs(q1 - q2) / (0.5 * (q1 + q2))
    if trough_diff > config.trough_tolerance_atr * atr_p:
        return None, "troughs_not_level"
    slope = (q2 - q1) / (t2 - t1)  # price units per bar (t2 > t1 always)

    def neckline_at(idx):
        return q1 + slope * (np.asarray(idx, dtype=float) - t1)

    # 3) heights above the neckline
    head_height = (p_hd - float(neckline_at(hd))) / p_hd
    if head_height < config.min_head_height_atr * atr_p:
        return None, "head_too_close_to_neckline"
    shoulder_height = min(
        (p_ls - float(neckline_at(ls))) / p_ls,
        (p_rs - float(neckline_at(rs))) / p_rs,
    )
    if shoulder_height < config.min_shoulder_height_atr * atr_p:
        return None, "shoulder_too_close_to_neckline"

    # 4) troughs must be real swing lows
    if config.require_swing_troughs and not (t1 in swing_low_set and t2 in swing_low_set):
        return None, "trough_not_a_swing_low"

    # 5) both head flanks must be directional, not choppy noise
    flank_eff = min(efficiency_ratio(close[t1 : hd + 1]), efficiency_ratio(close[hd : t2 + 1]))
    if flank_eff < config.min_flank_efficiency:
        return None, "choppy_flanks"

    # 6) the neckline must be intact inside the pattern
    if config.forbid_inner_neckline_break:
        ks = np.arange(ls + 1, rs + 1)
        if (close[ks] < neckline_at(ks) * (1.0 - config.inner_break_buffer_atr * atr_p)).any():
            return None, "neckline_broken_inside_pattern"

    # 7) upward neckline break BEFORE the left shoulder (price must come from below the neckline)
    start = max(0, ls - config.prior_trend_lookback)
    prior_low = float(body_low[start : ls + 1].min())
    prior_rise = (p_ls - prior_low) / p_ls
    upbreak_bar = None
    if config.require_prior_neckline_break:
        neck_prior = neckline_at(np.arange(start, ls + 1))  # extended to the left
        low_level = neck_prior[: ls - start] * (1.0 - config.upbreak_buffer_atr * atr_p)
        was_below = np.flatnonzero(close[start:ls] < low_level) + start
        if was_below.size == 0:
            return None, "no_prior_neckline_break"  # price was never (clearly) below the neckline before LS
        j = int(was_below[-1])  # LAST bar below the neckline before LS
        up_level = neck_prior[j + 1 - start : ls + 1 - start] * (1.0 + config.upbreak_buffer_atr * atr_p)
        above = np.flatnonzero(close[j + 1 : ls + 1] > up_level) + j + 1
        if above.size == 0:
            return None, "no_prior_neckline_break"  # it never closed (clearly) back above the neckline
        upbreak_bar = int(above[0])  # first close above the neckline after that
        if upbreak_bar < ls and body_high[upbreak_bar:ls].max() > head_level:
            return None, "higher_high_before_left_shoulder"
        if prior_rise < config.min_prior_rise_atr * atr_p:
            return None, "no_prior_uptrend"

    # 8) downward neckline break AFTER the right shoulder (confirmation)
    breakdown_bar = None
    for k in range(rs + 1, min(n, rs + 1 + config.confirmation_window)):
        if body_high[k] > head_level:  # price escaped upward -> pattern failed
            break
        if close[k] < float(neckline_at(k)) * (1.0 - config.breakdown_buffer_atr * atr_p):
            breakdown_bar = k
            break
    confirmed = breakdown_bar is not None

    # 9) proportion rule: low pattern -> the two neckline breaks must be close together
    breakout_span, max_span = None, None
    if upbreak_bar is not None:
        breakout_span = (breakdown_bar if confirmed else rs) - upbreak_bar
        if config.max_bars_per_height_atr is not None:
            max_span = config.max_bars_per_height_atr * head_height / atr_p
            if breakout_span > max_span:
                return None, "breakouts_too_far_apart"

    # 10) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, "no_neckline_breakdown"

    diff_pct = abs(p_ls - p_rs) / mean_shoulder
    head_over_shoulders = (p_hd - max(p_ls, p_rs)) / p_hd
    pattern = {
        "upbreak_bar": upbreak_bar,
        "upbreak_time": times[upbreak_bar] if upbreak_bar is not None else None,
        "upbreak_price": float(close[upbreak_bar]) if upbreak_bar is not None else None,
        "ls_bar": ls,
        "ls_time": times[ls],
        "ls_price": p_ls,
        "trough1_bar": t1,
        "trough1_time": times[t1],
        "trough1_price": q1,
        "head_bar": hd,
        "head_time": times[hd],
        "head_price": p_hd,
        "trough2_bar": t2,
        "trough2_time": times[t2],
        "trough2_price": q2,
        "rs_bar": rs,
        "rs_time": times[rs],
        "rs_price": p_rs,
        "shoulder_diff_pct": diff_pct,
        # 1.0 = identical shoulders, 0.0 = difference equals the tolerance
        "shoulder_similarity": float(np.clip(1.0 - diff_pct / (config.shoulder_tolerance_atr * atr_p), 0.0, 1.0)),
        "head_over_shoulders_pct": head_over_shoulders,
        "head_height_pct": head_height,
        "shoulder_height_pct": shoulder_height,
        "trough_diff_pct": trough_diff,
        "head_position": (hd - ls) / (rs - ls),
        "neckline_slope": slope,
        "pattern_width_bars": rs - ls,
        "pattern_duration": times[rs] - times[ls],
        "confirmed": confirmed,
        "breakdown_bar": breakdown_bar,
        "breakdown_time": times[breakdown_bar] if confirmed else None,
        "breakdown_price": float(close[breakdown_bar]) if confirmed else None,
        "neckline_at_breakdown": float(neckline_at(breakdown_bar)) if confirmed else None,
        "bars_to_breakdown": (breakdown_bar - rs) if confirmed else None,
        "prior_rise_pct": prior_rise,
        "breakout_span_bars": breakout_span,
        "max_breakout_span_bars": max_span,
        "atr_pct": atr_p,
        "head_height_atr": head_height / atr_p,
        "head_over_shoulders_atr": head_over_shoulders / atr_p,
        "prior_rise_atr": prior_rise / atr_p,
        "trough_diff_atr": trough_diff / atr_p,
        "flank_efficiency": flank_eff,
    }
    return pattern, None


def score_head_shoulders(pattern, config):
    """Quality score in [0, 100] (higher = cleaner Head and Shoulders).

    Weighted blend of: shoulder similarity (25 %), head dominance over the shoulders relative to
    the minimum (20 %), time symmetry of the head position (15 %), confirmation (15 %),
    prior-uptrend strength (10 %), compactness of the two neckline breaks (10 %) and
    flatness of the neckline (5 %).
    """
    head_part = min(
        pattern["head_over_shoulders_atr"] / (3.0 * max(config.min_head_over_shoulders_atr, 1e-12)), 1.0
    )
    symmetry_part = 1.0 - min(abs(pattern["head_position"] - 0.5) * 2.0, 1.0)
    trend_part = min(pattern["prior_rise_atr"] / (3.0 * max(config.min_prior_rise_atr, 1e-12)), 1.0)
    flat_part = 1.0 - min(pattern["trough_diff_atr"] / max(config.trough_tolerance_atr, 1e-12), 1.0)
    span, max_span = pattern["breakout_span_bars"], pattern["max_breakout_span_bars"]
    if span is None or max_span is None or pd.isna(span) or pd.isna(max_span):
        compact_part = 0.5  # rule not applicable -> neutral
    else:
        compact_part = float(np.clip(1.0 - span / max_span, 0.0, 1.0))
    score = (
        0.25 * pattern["shoulder_similarity"]
        + 0.20 * head_part
        + 0.15 * symmetry_part
        + 0.15 * (1.0 if pattern["confirmed"] else 0.0)
        + 0.10 * trend_part
        + 0.10 * compact_part
        + 0.05 * flat_part
    )
    return round(100.0 * score, 2)


def validate_candidates(cand_table, frame, low_bar_set, config):
    """Run validate_head_shoulders + score_head_shoulders on every candidate.

    Returns (DataFrame of valid patterns, Series with rejection-reason counts).
    """
    body_high = frame["BodyHigh"].to_numpy(dtype=float)
    body_low = frame["BodyLow"].to_numpy(dtype=float)
    close = frame["Close"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)
    times = frame.index

    rows, reasons = [], {}
    for cand in cand_table.to_dict("records"):
        pattern, reason = validate_head_shoulders(
            cand, body_high, body_low, close, atr, times, low_bar_set, config
        )
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_head_shoulders(pattern, config)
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

    Two patterns conflict if they share a peak (left shoulder, head or right shoulder) or if
    their time spans overlap by more than `max_overlap` of the shorter span. The span runs from
    the left shoulder to the breakdown bar (or to the right shoulder when unconfirmed).
    Greedy selection in order of score (ties: earlier LS, then earlier RS) is fully
    deterministic. Result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    work = patterns.copy()
    end_bar = work["breakdown_bar"].astype("float64").where(work["confirmed"], work["rs_bar"].astype("float64"))
    work["span_end"] = end_bar.astype(int)

    ranked = work.sort_values(
        ["score", "ls_bar", "rs_bar"], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, e = int(rec["ls_bar"]), int(rec["span_end"])
        peaks = {rec["ls_bar"], rec["head_bar"], rec["rs_bar"]}
        conflict = False
        for other in kept:
            os_, oe = int(other["ls_bar"]), int(other["span_end"])
            shares_peak = bool(peaks & {other["ls_bar"], other["head_bar"], other["rs_bar"]})
            inter = max(0, min(e, oe) - max(s, os_) + 1)
            shorter = min(e - s + 1, oe - os_ + 1)
            if shares_peak or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=work.columns)
    result = result.sort_values(["ls_bar", "rs_bar"], kind="mergesort").reset_index(drop=True)
    for _col in ("upbreak_bar", "breakdown_bar", "bars_to_breakdown", "breakout_span_bars"):
        result[_col] = result[_col].astype("Int64")
    result = result.drop(columns=["span_end"])
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the upward neckline break before the left shoulder (or the left shoulder if there is
    none) up to the breakdown bar (or the right shoulder if unconfirmed), plus optional context bars.
    """
    ls, rs = int(pattern["ls_bar"]), int(pattern["rs_bar"])
    ub = int(pattern["upbreak_bar"]) if pd.notna(pattern["upbreak_bar"]) else ls
    end = int(pattern["breakdown_bar"]) if bool(pattern["confirmed"]) else rs
    start = max(0, min(ub, ls) - pad_bars)
    stop = min(frame_len, max(end, rs) + pad_bars + 1)
    return start, stop


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner (all detectors share this signature)."""
    return find_head_shoulders_candidates(swing_table, atr, config)


SPEC = PatternSpec(
    key="head_and_shoulders",
    title="Head and Shoulders",
    config_cls=HeadShouldersConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="low",
    candidate_column="candidate_triples",
    default_export_dir="head_shoulders_patterns",
    default_summary_csv="head_shoulders_summary.csv",
    default_output_csv="head_shoulders_all.csv",
)
