"""Inverse Head and Shoulders detector.

Bullish Inverse Head and Shoulders (bottom): three swing lows where the middle one (the head) is the lowest,
the two outer ones (shoulders) are roughly equal, and the neckline runs through the two peaks between them.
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

__all__ = ["InverseHeadShouldersConfig", "SPEC"]


@dataclass(frozen=True)
class InverseHeadShouldersConfig:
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

    # ---- inverse head-and-shoulders geometry -------------------------------------
    shoulder_tolerance_atr: float = 2.4  # max |LS-RS| in ATRs (relative to the mean price)
    min_head_below_shoulders_atr: float = 0.8  # head must be >= this many ATRs below the LOWER shoulder
    peak_tolerance_atr: float = 3.2  # max |P1-P2| in ATRs -> limits the neckline slope
    min_pattern_width: int = 10  # min. bars between left shoulder and right shoulder
    max_pattern_width: int = 40  # max. bars between left shoulder and right shoulder
    min_side_width: int = 4  # min. bars LS -> head and head -> RS
    min_head_position: float = 0.25  # head position inside LS..RS (0 = at LS, 1 = at RS)
    max_head_position: float = 0.75
    require_swing_peaks: bool = True  # both neckline peaks must themselves be detected swing highs
    forbid_inner_neckline_break: bool = True  # no close above the neckline between LS and RS
    inner_break_buffer_atr: float = 0.4  # tolerance for the inner-break check (ATRs above the line)
    min_flank_efficiency: float = 0.30  # Kaufman efficiency (net move / path length) of both head flanks; rejects choppy noise

    # ---- minimum depths below the neckline ----------------------------------
    min_head_depth_atr: float = 2.0  # head body must be >= this many ATRs below the neckline
    min_shoulder_depth_atr: float = 0.8  # the HIGHER shoulder must be >= this many ATRs below the neckline

    # ---- prior downward neckline break (price must come from ABOVE the neckline) ----
    # Before the left shoulder the price must have been above the (extended) neckline and then
    # closed below it (a downward break). Without this there is no "fall into the pattern".
    require_prior_neckline_break: bool = True
    prior_trend_lookback: int = 30  # bars looked back from the left shoulder to find the downward break
    min_prior_fall_atr: float = 2.0  # min fall from the highest body in the lookback to the left shoulder, in ATRs
    downbreak_buffer_atr: float = 0.2  # a break needs a close this many ATRs beyond the neckline

    # ---- proportion rule: pattern depth <-> time between the two neckline breaks ----
    # Depth = distance of the HEAD below the neckline. The bars between the downward break
    # (before the left shoulder) and the upward break (after the right shoulder) may not exceed
    #     max_bars_per_height_atr * (head depth in ATRs)
    max_bars_per_height_atr: float | None = 14.0  # None disables the proportion rule

    # ---- neckline-break confirmation -------------------------------------
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after the right shoulder in which a break must occur
    breakout_buffer_atr: float = 0.2  # close must be > neckline + this many ATRs
    invalidation_buffer_atr: float = 0.4  # pattern dies if a candle BODY goes this many ATRs below the head before the break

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
        if self.shoulder_tolerance_atr <= 0:
            raise ValueError("shoulder_tolerance_atr must be > 0")
        if self.peak_tolerance_atr <= 0:
            raise ValueError("peak_tolerance_atr must be > 0")
        if self.min_head_below_shoulders_atr < 0:
            raise ValueError("min_head_below_shoulders_atr must be >= 0")
        if self.min_side_width < 2:
            raise ValueError("min_side_width must be >= 2")
        if not 2 * self.min_side_width <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 * min_side_width <= min_pattern_width < max_pattern_width")
        if not 0 <= self.min_head_position < self.max_head_position <= 1:
            raise ValueError("need 0 <= min_head_position < max_head_position <= 1")
        if not 0.0 <= self.min_flank_efficiency <= 1.0:
            raise ValueError("min_flank_efficiency must be within [0, 1]")
        if min(self.inner_break_buffer_atr, self.min_head_depth_atr, self.min_shoulder_depth_atr,
               self.min_prior_fall_atr, self.downbreak_buffer_atr, self.breakout_buffer_atr,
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


def find_inverse_hs_candidates(swing_table, atr, config):
    """Generate (left shoulder, head, right shoulder) candidate triples from swing LOWS.

    Every pair of swing lows inside the width window is tested as (LS, RS). The head is the
    LOWEST swing low between them. A triple becomes a *candidate* if
      * the bars LS..RS are within [min_pattern_width, max_pattern_width],
      * the two shoulders differ by at most `shoulder_tolerance_atr` x (mean ATR over LS..RS),
        relative to their mean price,
      * the head is at least `min_head_below_shoulders_atr` ATRs below the lower shoulder,
      * both sides (LS -> head, head -> RS) are at least `min_side_width` bars long and the
        head sits within [min_head_position, max_head_position] of the LS..RS span.
    The pairs do NOT have to be consecutive lows; higher lows between are simply ignored here.
    """
    columns = [
        "ls_bar", "head_bar", "rs_bar", "ls_price", "head_price", "rs_price",
        "width", "shoulder_diff_pct",
    ]
    lows = swing_table.loc[swing_table["kind"] == "low"]
    bars = lows["bar"].to_numpy(dtype=int)
    prices = lows["price"].to_numpy(dtype=float)
    cum_atr = np.concatenate([[0.0], np.cumsum(atr)])

    rows = []
    for a in range(len(bars)):
        for b in range(a + 2, len(bars)):  # at least one swing low (the head) in between
            width = int(bars[b] - bars[a])
            if width > config.max_pattern_width:
                break  # bars are sorted -> every later low is even farther away
            if width < config.min_pattern_width:
                continue
            atr_pair = (cum_atr[bars[b] + 1] - cum_atr[bars[a]]) / (width + 1)
            mean_shoulder = 0.5 * (prices[a] + prices[b])
            diff = abs(prices[a] - prices[b]) / mean_shoulder
            if diff > config.shoulder_tolerance_atr * atr_pair:
                continue
            h = a + 1 + int(np.argmin(prices[a + 1 : b]))  # first occurrence of the minimum -> deterministic
            head_price = prices[h]
            lower_shoulder = min(prices[a], prices[b])
            if (lower_shoulder - head_price) / lower_shoulder < config.min_head_below_shoulders_atr * atr_pair:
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
    "downbreak_bar", "downbreak_time", "downbreak_price",
    "ls_bar", "ls_time", "ls_price",
    "peak1_bar", "peak1_time", "peak1_price",
    "head_bar", "head_time", "head_price",
    "peak2_bar", "peak2_time", "peak2_price",
    "rs_bar", "rs_time", "rs_price",
    "shoulder_diff_pct", "shoulder_similarity",
    "head_below_shoulders_pct", "head_depth_pct", "shoulder_depth_pct",
    "peak_diff_pct", "head_position", "neckline_slope",
    "pattern_width_bars", "pattern_duration",
    "confirmed",
    "breakout_bar", "breakout_time", "breakout_price", "neckline_at_breakout", "bars_to_breakout",
    "prior_fall_pct", "break_span_bars", "max_break_span_bars",
    "atr_pct", "head_depth_atr", "head_below_shoulders_atr", "prior_fall_atr", "peak_diff_atr",
    "flank_efficiency",
]


INT_COLUMNS = ("downbreak_bar", "breakout_bar", "bars_to_breakout", "break_span_bars")


def validate_inverse_hs(candidate, body_high, body_low, close, atr, times, swing_high_set, config):
    """Apply every Inverse Head and Shoulders rule to one candidate triple (candle BODIES only).

    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason).

    Price definitions: low = BodyLow (min(Open, Close)), peak = BodyHigh (max(Open, Close)),
    breaks are decided on the Close. Every `*_atr` threshold is multiplied by the mean ATR
    (fraction of price) over the pattern, `atr_p`.

    Rules (in order):
      1. No candle body between LS and RS may fall below the head (minus a small buffer).
      2. Peak 1 = highest body between LS and head, peak 2 = highest body between head and RS.
         The peaks must be roughly level (peak_tolerance_atr). NECKLINE = straight line through them.
      3. Head >= min_head_depth_atr and the higher shoulder >= min_shoulder_depth_atr below the neckline.
      4. Optionally both peaks must be detected swing highs.
      5. Both head flanks (peak 1 -> head, head -> peak 2) must be directional (min_flank_efficiency).
      6. Optionally no close above the neckline between LS and RS (the neckline is intact).
      7. DOWNWARD NECKLINE BREAK BEFORE THE LEFT SHOULDER: within `prior_trend_lookback` bars before LS
         the price must have closed above the (extended) neckline and then closed back below it
         (both with an ATR buffer). Between that break and LS no body may fall below the head. The
         price must also have fallen >= min_prior_fall_atr into the left shoulder.
      8. UPWARD NECKLINE BREAK AFTER THE RIGHT SHOULDER: the first Close above the neckline (+ buffer)
         within `confirmation_window` bars after RS, provided no body first went below the head.
      9. Proportion rule: bars between the downward and the upward neckline break may not exceed
         max_bars_per_height_atr * head depth (in ATRs). Shallow pattern -> breaks must be close.
     10. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    ls, hd, rs = int(candidate["ls_bar"]), int(candidate["head_bar"]), int(candidate["rs_bar"])
    p_ls, p_hd, p_rs = float(candidate["ls_price"]), float(candidate["head_price"]), float(candidate["rs_price"])
    n = len(body_high)
    mean_shoulder = 0.5 * (p_ls + p_rs)
    atr_p = float(atr[ls : rs + 1].mean())
    head_level = p_hd * (1.0 - config.invalidation_buffer_atr * atr_p)

    # 1) the head must be the lowest body of the formation
    if body_low[ls + 1 : rs].min() < head_level:
        return None, "lower_low_than_head"

    # 2) peaks + neckline (straight line through the two peaks)
    t1 = ls + 1 + int(np.argmax(body_high[ls + 1 : hd]))  # first occurrence of the maximum -> deterministic
    t2 = hd + 1 + int(np.argmax(body_high[hd + 1 : rs]))
    q1, q2 = float(body_high[t1]), float(body_high[t2])
    peak_diff = abs(q1 - q2) / (0.5 * (q1 + q2))
    if peak_diff > config.peak_tolerance_atr * atr_p:
        return None, "peaks_not_level"
    slope = (q2 - q1) / (t2 - t1)  # price units per bar (t2 > t1 always)

    def neckline_at(idx):
        return q1 + slope * (np.asarray(idx, dtype=float) - t1)

    # 3) depths below the neckline
    neck_hd = float(neckline_at(hd))
    head_depth = (neck_hd - p_hd) / neck_hd
    if head_depth < config.min_head_depth_atr * atr_p:
        return None, "head_too_close_to_neckline"
    neck_ls, neck_rs = float(neckline_at(ls)), float(neckline_at(rs))
    shoulder_depth = min((neck_ls - p_ls) / neck_ls, (neck_rs - p_rs) / neck_rs)
    if shoulder_depth < config.min_shoulder_depth_atr * atr_p:
        return None, "shoulder_too_close_to_neckline"

    # 4) peaks must be real swing highs
    if config.require_swing_peaks and not (t1 in swing_high_set and t2 in swing_high_set):
        return None, "peak_not_a_swing_high"

    # 5) both head flanks must be directional, not choppy noise
    flank_eff = min(efficiency_ratio(close[t1 : hd + 1]), efficiency_ratio(close[hd : t2 + 1]))
    if flank_eff < config.min_flank_efficiency:
        return None, "choppy_flanks"

    # 6) the neckline must be intact inside the pattern
    if config.forbid_inner_neckline_break:
        ks = np.arange(ls + 1, rs + 1)
        if (close[ks] > neckline_at(ks) * (1.0 + config.inner_break_buffer_atr * atr_p)).any():
            return None, "neckline_broken_inside_pattern"

    # 7) downward neckline break BEFORE the left shoulder (price must come from above the neckline)
    start = max(0, ls - config.prior_trend_lookback)
    prior_high = float(body_high[start : ls + 1].max())
    prior_fall = (prior_high - p_ls) / prior_high
    downbreak_bar = None
    if config.require_prior_neckline_break:
        neck_prior = neckline_at(np.arange(start, ls + 1))  # extended to the left
        high_level = neck_prior[: ls - start] * (1.0 + config.downbreak_buffer_atr * atr_p)
        was_above = np.flatnonzero(close[start:ls] > high_level) + start
        if was_above.size == 0:
            return None, "no_prior_neckline_break"  # price was never (clearly) above the neckline before LS
        j = int(was_above[-1])  # LAST bar above the neckline before LS
        down_level = neck_prior[j + 1 - start : ls + 1 - start] * (1.0 - config.downbreak_buffer_atr * atr_p)
        below = np.flatnonzero(close[j + 1 : ls + 1] < down_level) + j + 1
        if below.size == 0:
            return None, "no_prior_neckline_break"  # it never closed (clearly) back below the neckline
        downbreak_bar = int(below[0])  # first close below the neckline after that
        if downbreak_bar < ls and body_low[downbreak_bar:ls].min() < head_level:
            return None, "lower_low_before_left_shoulder"
        if prior_fall < config.min_prior_fall_atr * atr_p:
            return None, "no_prior_downtrend"

    # 8) upward neckline break AFTER the right shoulder (confirmation)
    breakout_bar = None
    for k in range(rs + 1, min(n, rs + 1 + config.confirmation_window)):
        if body_low[k] < head_level:  # price fell out downward -> pattern failed
            break
        if close[k] > float(neckline_at(k)) * (1.0 + config.breakout_buffer_atr * atr_p):
            breakout_bar = k
            break
    confirmed = breakout_bar is not None

    # 9) proportion rule: shallow pattern -> the two neckline breaks must be close together
    break_span, max_span = None, None
    if downbreak_bar is not None:
        break_span = (breakout_bar if confirmed else rs) - downbreak_bar
        if config.max_bars_per_height_atr is not None:
            max_span = config.max_bars_per_height_atr * head_depth / atr_p
            if break_span > max_span:
                return None, "breaks_too_far_apart"

    # 10) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, "no_neckline_breakout"

    diff_pct = abs(p_ls - p_rs) / mean_shoulder
    head_below_shoulders = (min(p_ls, p_rs) - p_hd) / min(p_ls, p_rs)
    pattern = {
        "downbreak_bar": downbreak_bar,
        "downbreak_time": times[downbreak_bar] if downbreak_bar is not None else None,
        "downbreak_price": float(close[downbreak_bar]) if downbreak_bar is not None else None,
        "ls_bar": ls,
        "ls_time": times[ls],
        "ls_price": p_ls,
        "peak1_bar": t1,
        "peak1_time": times[t1],
        "peak1_price": q1,
        "head_bar": hd,
        "head_time": times[hd],
        "head_price": p_hd,
        "peak2_bar": t2,
        "peak2_time": times[t2],
        "peak2_price": q2,
        "rs_bar": rs,
        "rs_time": times[rs],
        "rs_price": p_rs,
        "shoulder_diff_pct": diff_pct,
        # 1.0 = identical shoulders, 0.0 = difference equals the tolerance
        "shoulder_similarity": float(np.clip(1.0 - diff_pct / (config.shoulder_tolerance_atr * atr_p), 0.0, 1.0)),
        "head_below_shoulders_pct": head_below_shoulders,
        "head_depth_pct": head_depth,
        "shoulder_depth_pct": shoulder_depth,
        "peak_diff_pct": peak_diff,
        "head_position": (hd - ls) / (rs - ls),
        "neckline_slope": slope,
        "pattern_width_bars": rs - ls,
        "pattern_duration": times[rs] - times[ls],
        "confirmed": confirmed,
        "breakout_bar": breakout_bar,
        "breakout_time": times[breakout_bar] if confirmed else None,
        "breakout_price": float(close[breakout_bar]) if confirmed else None,
        "neckline_at_breakout": float(neckline_at(breakout_bar)) if confirmed else None,
        "bars_to_breakout": (breakout_bar - rs) if confirmed else None,
        "prior_fall_pct": prior_fall,
        "break_span_bars": break_span,
        "max_break_span_bars": max_span,
        "atr_pct": atr_p,
        "head_depth_atr": head_depth / atr_p,
        "head_below_shoulders_atr": head_below_shoulders / atr_p,
        "prior_fall_atr": prior_fall / atr_p,
        "peak_diff_atr": peak_diff / atr_p,
        "flank_efficiency": flank_eff,
    }
    return pattern, None


def score_inverse_hs(pattern, config):
    """Quality score in [0, 100] (higher = cleaner Inverse Head and Shoulders).

    Weighted blend of: shoulder similarity (25 %), head dominance below the shoulders relative to
    the minimum (20 %), time symmetry of the head position (15 %), confirmation (15 %),
    prior-downtrend strength (10 %), compactness of the two neckline breaks (10 %) and
    flatness of the neckline (5 %).
    """
    head_part = min(
        pattern["head_below_shoulders_atr"] / (3.0 * max(config.min_head_below_shoulders_atr, 1e-12)), 1.0
    )
    symmetry_part = 1.0 - min(abs(pattern["head_position"] - 0.5) * 2.0, 1.0)
    trend_part = min(pattern["prior_fall_atr"] / (3.0 * max(config.min_prior_fall_atr, 1e-12)), 1.0)
    flat_part = 1.0 - min(pattern["peak_diff_atr"] / max(config.peak_tolerance_atr, 1e-12), 1.0)
    span, max_span = pattern["break_span_bars"], pattern["max_break_span_bars"]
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


def validate_candidates(cand_table, frame, high_bar_set, config):
    """Run validate_inverse_hs + score_inverse_hs on every candidate.

    Returns (DataFrame of valid patterns, Series with rejection-reason counts).
    """
    body_high = frame["BodyHigh"].to_numpy(dtype=float)
    body_low = frame["BodyLow"].to_numpy(dtype=float)
    close = frame["Close"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)
    times = frame.index

    rows, reasons = [], {}
    for cand in cand_table.to_dict("records"):
        pattern, reason = validate_inverse_hs(
            cand, body_high, body_low, close, atr, times, high_bar_set, config
        )
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_inverse_hs(pattern, config)
        if pattern["score"] < config.min_score:
            reasons["low_score"] = reasons.get("low_score", 0) + 1
            continue
        rows.append(pattern)

    table = pd.DataFrame(rows, columns=PATTERN_COLUMNS + ["score"])
    if len(table):
        for _col in INT_COLUMNS:
            table[_col] = table[_col].astype("Int64")
    ordered = dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])))
    return table, pd.Series(ordered, dtype="int64", name="rejected")


def deduplicate_patterns(patterns, max_overlap):
    """Remove duplicate / overlapping detections, keeping the highest-scoring one.

    Two patterns conflict if they share a low (left shoulder, head or right shoulder) or if
    their time spans overlap by more than `max_overlap` of the shorter span. The span runs from
    the left shoulder to the breakout bar (or to the right shoulder when unconfirmed).
    Greedy selection in order of score (ties: earlier LS, then earlier RS) is fully
    deterministic. Result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    work = patterns.copy()
    end_bar = work["breakout_bar"].astype("float64").where(work["confirmed"], work["rs_bar"].astype("float64"))
    work["span_end"] = end_bar.astype(int)

    ranked = work.sort_values(
        ["score", "ls_bar", "rs_bar"], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, e = int(rec["ls_bar"]), int(rec["span_end"])
        lows = {rec["ls_bar"], rec["head_bar"], rec["rs_bar"]}
        conflict = False
        for other in kept:
            os_, oe = int(other["ls_bar"]), int(other["span_end"])
            shares_low = bool(lows & {other["ls_bar"], other["head_bar"], other["rs_bar"]})
            inter = max(0, min(e, oe) - max(s, os_) + 1)
            shorter = min(e - s + 1, oe - os_ + 1)
            if shares_low or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=work.columns)
    result = result.sort_values(["ls_bar", "rs_bar"], kind="mergesort").reset_index(drop=True)
    for _col in INT_COLUMNS:
        result[_col] = result[_col].astype("Int64")
    result = result.drop(columns=["span_end"])
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the downward neckline break before the left shoulder (or the left shoulder if there is
    none) up to the breakout bar (or the right shoulder if unconfirmed), plus optional context bars.
    """
    ls, rs = int(pattern["ls_bar"]), int(pattern["rs_bar"])
    db = int(pattern["downbreak_bar"]) if pd.notna(pattern["downbreak_bar"]) else ls
    end = int(pattern["breakout_bar"]) if bool(pattern["confirmed"]) else rs
    start = max(0, min(db, ls) - pad_bars)
    stop = min(frame_len, max(end, rs) + pad_bars + 1)
    return start, stop


def find_candidates(swing_table, atr, config):
    """Uniform entry point used by the batch runner (all detectors share this signature)."""
    return find_inverse_hs_candidates(swing_table, atr, config)


SPEC = PatternSpec(
    key="inverse_head_and_shoulders",
    title="Inverse Head and Shoulders",
    config_cls=InverseHeadShouldersConfig,
    find_candidates=find_candidates,
    validate_candidates=validate_candidates,
    deduplicate=deduplicate_patterns,
    bar_range=pattern_bar_range,
    swing_kind="high",
    candidate_column="candidate_triples",
    default_export_dir="inverse_head_shoulders_patterns",
    default_summary_csv="inverse_head_shoulders_summary.csv",
    default_output_csv="inverse_head_shoulders_all.csv",
)
