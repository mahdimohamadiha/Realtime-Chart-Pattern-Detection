"""Shared implementation of the Triple Top and Triple Bottom detectors.

* Triple Top    (bearish): three swing highs of roughly equal height, separated by two valleys. The neckline is
  horizontal at the lower valley. Confirmed by a close below the neckline.
* Triple Bottom (bullish): three swing lows of roughly equal depth, separated by two peaks. The neckline is
  horizontal at the higher peak. Confirmed by a close above the neckline.

The Triple Bottom is the exact mirror image of the Triple Top. Every rule is implemented once on "up-oriented"
arrays: for a Triple Top the arrays are used as they are, for a Triple Bottom they are negated
(``orientation.sign == -1``), which turns the bottoms into tops. Results are converted back to real prices before
they are returned, so a Triple Bottom found on a price series is identical to the Triple Top found on the mirrored series.

The rules extend those of the Double Top: a third top, a second valley and the same prior upward neckline break
(price must come from BELOW the neckline), proportion rule and neckline-break confirmation.

Pipeline: candidates -> validation + scoring -> de-duplication -> bar range of the exported image.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`); candle BODIES only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..indicators import efficiency_ratio

__all__ = ["TripleConfig", "TripleOrientation", "TOP", "BOTTOM"]


@dataclass(frozen=True)
class TripleOrientation:
    """Names and sign of one of the two mirror-image patterns.

    sign        +1 = Triple Top (extremes = highest bodies), -1 = Triple Bottom (extremes = lowest bodies)
    ext         column prefix of the three extremes: ``top`` -> top1/top2/top3, ``bottom`` -> bottom1/bottom2/bottom3
    ctr         column prefix of the two counter-extremes between them: ``valley`` / ``peak``
    pre         column prefix of the neckline break BEFORE the pattern: ``upbreak`` / ``downbreak``
    brk         column prefix of the confirming neckline break: ``breakdown`` / ``breakout``
    prior       name of the prior move: ``prior_rise`` / ``prior_fall``
    lower       name of the height of the weakest extreme above / below the neckline
    ext_kind    swing kind of the extremes (``high`` for tops, ``low`` for bottoms)
    """

    sign: int
    ext: str
    ctr: str
    pre: str
    brk: str
    prior: str
    lower: str
    ext_kind: str


TOP = TripleOrientation(+1, "top", "valley", "upbreak", "breakdown", "prior_rise", "lower_top_height", "high")
BOTTOM = TripleOrientation(-1, "bottom", "peak", "downbreak", "breakout", "prior_fall", "higher_bottom_height", "low")


@dataclass(frozen=True)
class TripleConfig:
    """All tunable parameters of the Triple Top / Triple Bottom detectors in one immutable object.

    Parameters ending in `_atr` are multiples of the local ATR (average true range, as a fraction of price,
    rolling over `atr_window` bars). The bar-count parameters (`swing_distance`, `min_side_width`,
    `min_pattern_width`, `max_pattern_width`, `prior_trend_lookback`, `confirmation_window`) refer to the reference
    timeframe and are adapted per timeframe by `pattern_detection.timeframe.config_for_timeframe`.
    """

    # ---- volatility estimate ---------------------------------------------
    atr_window: int = 100  # bars of the rolling ATR (bigger = smoother / more global, smaller = more local)

    # ---- swing-point detection (scipy.signal.find_peaks) -----------------
    prominence_atr: float = 1.0  # min. prominence of a swing, in ATRs
    swing_distance: int = 3  # min. number of bars between two swing points

    # ---- triple geometry ------------------------------------------------
    tolerance_atr: float = 1.5  # max (highest top - lowest top) in ATRs (relative to the mean price)
    min_valley_depth_atr: float = 1.6  # min. depth of the SHALLOWER valley below the mean of the tops, in ATRs
    valley_tolerance_atr: float = 2.0  # max |Valley1 - Valley2| in ATRs (keeps the neckline roughly horizontal)
    min_pattern_width: int = 16  # min. bars between Top 1 and Top 3
    max_pattern_width: int = 60  # max. bars between Top 1 and Top 3
    min_side_width: int = 5  # min. bars between two consecutive tops
    mid_position_range: tuple = (0.30, 0.70)  # Top 2 must lie within this share of the Top1->Top3 span
    require_swing_valleys: bool = True  # both valleys must themselves be detected swing lows
    min_leg_efficiency: float = 0.30  # Kaufman efficiency (net move / path length) of all four legs; rejects choppy noise

    # ---- prior upward neckline break (price must come from BELOW the neckline) ----
    # Before Top 1 the price must have been below the neckline and then closed above it
    # (an upward break of the neckline). Without this there is no "rise into the pattern".
    require_prior_neckline_break: bool = True
    prior_trend_lookback: int = 30  # bars looked back from Top 1 to find the upward break
    min_prior_rise_atr: float = 2.0  # min rise from the lowest body in the lookback to Top 1, in ATRs
    upbreak_buffer_atr: float = 0.2  # a break needs a close this many ATRs beyond the neckline

    # ---- proportion rule: pattern height <-> time between the two neckline breaks ----
    # Height = distance of the LOWEST top above the neckline. The bars between the upward break (before Top 1)
    # and the downward break (after Top 3) may not exceed  max_bars_per_height_atr * (that height in ATRs).
    min_lower_top_height_atr: float = 0.8  # lowest top must be >= this many ATRs above the neckline
    max_bars_per_height_atr: float | None = 22.0  # None disables the proportion rule

    # ---- neckline-break confirmation -------------------------------------
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after Top 3 in which a break must occur
    breakdown_buffer_atr: float = 0.2  # close must be this many ATRs beyond the neckline
    invalidation_buffer_atr: float = 0.4  # pattern dies if a BODY goes this many ATRs beyond the extremes before the break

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
        if self.valley_tolerance_atr <= 0:
            raise ValueError("valley_tolerance_atr must be > 0")
        if self.min_valley_depth_atr < 0:
            raise ValueError("min_valley_depth_atr must be >= 0")
        if self.min_side_width < 2:
            raise ValueError("min_side_width must be >= 2")
        if not 2 * self.min_side_width <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 * min_side_width <= min_pattern_width < max_pattern_width")
        lo, hi = self.mid_position_range
        if not 0.0 <= lo < hi <= 1.0:
            raise ValueError("mid_position_range must satisfy 0 <= low < high <= 1")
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


# --------------------------------------------------------------------------------------------------------------
# columns
# --------------------------------------------------------------------------------------------------------------
def pattern_columns(o: TripleOrientation) -> list:
    """Column order of the pattern table (Triple Top: top1..3 / valley1..2, Triple Bottom: bottom1..3 / peak1..2)."""
    e, c, pre, b = o.ext, o.ctr, o.pre, o.brk
    return [
        f"{pre}_bar", f"{pre}_time", f"{pre}_price",
        f"{e}1_bar", f"{e}1_time", f"{e}1_price",
        f"{c}1_bar", f"{c}1_time", f"{c}1_price",
        f"{e}2_bar", f"{e}2_time", f"{e}2_price",
        f"{c}2_bar", f"{c}2_time", f"{c}2_price",
        f"{e}3_bar", f"{e}3_time", f"{e}3_price",
        f"{e}_spread_pct", f"{e}_similarity",
        f"{c}_diff_pct", f"{c}_similarity",
        f"{c}_depth_pct", f"{c}_depth_price",
        "pattern_width_bars", "pattern_duration",
        "neckline_price", "confirmed",
        f"{b}_bar", f"{b}_time", f"{b}_price", f"bars_to_{b}",
        f"{o.prior}_pct",
        f"{o.lower}_pct", "breakout_span_bars", "max_breakout_span_bars",
        "atr_pct", f"{c}_depth_atr", f"{o.prior}_atr", "leg_efficiency", "mid_position",
    ]


def _int_columns(o: TripleOrientation) -> tuple:
    return (f"{o.pre}_bar", f"{o.brk}_bar", f"bars_to_{o.brk}", "breakout_span_bars")


# --------------------------------------------------------------------------------------------------------------
# 1. candidates
# --------------------------------------------------------------------------------------------------------------
def find_candidates(o: TripleOrientation, swing_table, atr, tolerance_atr, min_pattern_width, max_pattern_width,
                    min_side_width):
    """Generate (Top1, Top2, Top3) candidate triples from the swing points of the extreme kind.

    Every pair of swings inside the width window is tested as (Top 1, Top 3); every swing between them that is at
    least `min_side_width` bars away from both is a possible Top 2. A triple becomes a *candidate* if
      * the bars Top1..Top3 are within [min_pattern_width, max_pattern_width], and
      * the three prices differ by at most `tolerance_atr` x (mean ATR over the span), relative to their mean.
    The tops do NOT have to be consecutive swings (a higher peak in between is rejected later by `validate_triple`).
    """
    columns = ["ext1_bar", "ext2_bar", "ext3_bar", "ext1_price", "ext2_price", "ext3_price", "width", "spread_pct"]
    sw = swing_table.loc[swing_table["kind"] == o.ext_kind]
    bars = sw["bar"].to_numpy(dtype=int)
    prices = sw["price"].to_numpy(dtype=float)
    cum_atr = np.concatenate([[0.0], np.cumsum(atr)])

    rows = []
    for a in range(len(bars)):
        for c in range(a + 2, len(bars)):
            width = int(bars[c] - bars[a])
            if width > max_pattern_width:
                break  # bars are sorted -> every later swing is even farther away
            if width < min_pattern_width:
                continue
            atr_span = (cum_atr[bars[c] + 1] - cum_atr[bars[a]]) / (width + 1)
            for b in range(a + 1, c):
                if bars[b] - bars[a] < min_side_width or bars[c] - bars[b] < min_side_width:
                    continue
                trio = (prices[a], prices[b], prices[c])
                mean_price = sum(trio) / 3.0
                spread = (max(trio) - min(trio)) / abs(mean_price)
                if spread > tolerance_atr * atr_span:
                    continue
                rows.append(
                    {
                        "ext1_bar": int(bars[a]), "ext2_bar": int(bars[b]), "ext3_bar": int(bars[c]),
                        "ext1_price": float(prices[a]), "ext2_price": float(prices[b]), "ext3_price": float(prices[c]),
                        "width": width, "spread_pct": float(spread),
                    }
                )
    return pd.DataFrame(rows, columns=columns)


# --------------------------------------------------------------------------------------------------------------
# 2. validation
# --------------------------------------------------------------------------------------------------------------
def validate_triple(o: TripleOrientation, cand, ext, opp, close, atr, times, swing_set, config):
    """Apply every triple rule to one candidate (candle BODIES only, no shadows).

    `ext`, `opp` and `close` are the ORIENTED arrays (sign already applied): ``ext`` is the series on which the three
    extremes live (BodyHigh for a top, -BodyLow for a bottom), ``opp`` the series of the valleys (BodyLow / -BodyHigh).
    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason). Prices in the dict are real prices.

    Rules (in order):
      1. No candle body between Top 1 and Top 3 may rise above the highest top (plus a small buffer).
      2. Both valleys (lowest body between consecutive tops) must be deep enough (>= min_valley_depth_atr) and level
         with each other (<= valley_tolerance_atr). Neckline = the LOWER valley. The lowest top must be
         >= min_lower_top_height_atr above the neckline.
      3. Top 2 must lie in the middle part of the pattern (mid_position_range).
      4. Optionally both valleys must be detected swing lows.
      5. All four legs must be directional (min_leg_efficiency).
      6. UPWARD NECKLINE BREAK BEFORE TOP 1: within `prior_trend_lookback` bars before Top 1 the price must have closed
         below the neckline and then closed back above it (both with an ATR buffer). Between that break and Top 1 no
         body may exceed the tops. The price must also have risen >= min_prior_rise_atr into Top 1.
      7. DOWNWARD NECKLINE BREAK AFTER TOP 3: the first Close beyond the neckline (+ buffer) within
         `confirmation_window` bars after Top 3, provided no body first went beyond the tops.
      8. Proportion rule: bars between the upward and the downward neckline break may not exceed
         max_bars_per_height_atr * (height of the lowest top in ATRs).
      9. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    s = o.sign
    beyond = "higher" if s > 0 else "lower"  # wording of the rejection reasons (a "higher high" is a "lower low" for bottoms)
    i1, i2, i3 = int(cand["ext1_bar"]), int(cand["ext2_bar"]), int(cand["ext3_bar"])
    tops = [s * float(cand[f"ext{k}_price"]) for k in (1, 2, 3)]  # oriented prices of the three extremes
    n = len(ext)
    ref = float(np.mean([abs(float(cand[f"ext{k}_price"])) for k in (1, 2, 3)]))  # real price level
    mean_top, max_top, min_top = float(np.mean(tops)), max(tops), min(tops)
    atr_p = float(atr[i1 : i3 + 1].mean())
    unit = atr_p * ref  # one ATR in price units
    invalidation_level = max_top + config.invalidation_buffer_atr * unit

    # 1) the three tops must be the highest bodies of the formation
    if ext[i1 + 1 : i3].max() > invalidation_level:
        return None, f"{beyond}_{o.ext}_between_{o.ext}s"

    # 2) valleys + depth + neckline
    v1 = i1 + 1 + int(np.argmin(opp[i1 + 1 : i2]))  # first occurrence of the minimum -> deterministic
    v2 = i2 + 1 + int(np.argmin(opp[i2 + 1 : i3]))
    vp1, vp2 = float(opp[v1]), float(opp[v2])
    depth_price = mean_top - max(vp1, vp2)  # depth of the SHALLOWER valley
    depth_pct = depth_price / ref
    if depth_pct < config.min_valley_depth_atr * atr_p:
        return None, f"{o.ctr}_too_shallow"
    diff_pct = abs(vp1 - vp2) / ref
    if diff_pct > config.valley_tolerance_atr * atr_p:
        return None, f"{o.ctr}s_not_level"
    neckline = min(vp1, vp2)
    lower_height = (min_top - neckline) / ref
    if lower_height < config.min_lower_top_height_atr * atr_p:
        return None, f"{o.ext}_too_close_to_neckline"

    # 3) Top 2 in the middle part
    position = (i2 - i1) / (i3 - i1)
    if not config.mid_position_range[0] <= position <= config.mid_position_range[1]:
        return None, f"middle_{o.ext}_off_center"

    # 4) valleys must be real swings
    if config.require_swing_valleys and (v1 not in swing_set or v2 not in swing_set):
        return None, f"{o.ctr}_not_a_swing"

    # 5) all four legs must be directional, not choppy noise
    leg_eff = min(
        efficiency_ratio(close[i1 : v1 + 1]), efficiency_ratio(close[v1 : i2 + 1]),
        efficiency_ratio(close[i2 : v2 + 1]), efficiency_ratio(close[v2 : i3 + 1]),
    )
    if leg_eff < config.min_leg_efficiency:
        return None, "choppy_legs"

    # 6) upward neckline break BEFORE Top 1 (price must come from below the neckline)
    start = max(0, i1 - config.prior_trend_lookback)
    prior_low = float(opp[start : i1 + 1].min())
    prior_move = (tops[0] - prior_low) / ref
    upbreak_bar = None
    if config.require_prior_neckline_break:
        low_level = neckline - config.upbreak_buffer_atr * unit
        was_below = np.flatnonzero(close[start:i1] < low_level) + start
        if was_below.size == 0:
            return None, "no_prior_neckline_break"  # never (clearly) beyond the neckline before Top 1
        j = int(was_below[-1])  # LAST bar below the neckline before Top 1
        up_level = neckline + config.upbreak_buffer_atr * unit
        above = np.flatnonzero(close[j + 1 : i1 + 1] > up_level) + j + 1
        if above.size == 0:
            return None, "no_prior_neckline_break"  # never closed (clearly) back across the neckline
        upbreak_bar = int(above[0])
        if upbreak_bar < i1 and ext[upbreak_bar:i1].max() > invalidation_level:
            return None, f"{beyond}_{o.ext}_before_{o.ext}1"
        if prior_move < config.min_prior_rise_atr * atr_p:
            return None, "no_prior_trend"

    # 7) neckline break AFTER Top 3 (confirmation)
    break_bar = None
    break_level = neckline - config.breakdown_buffer_atr * unit
    for k in range(i3 + 1, min(n, i3 + 1 + config.confirmation_window)):
        if ext[k] > invalidation_level:  # price escaped beyond the tops -> pattern failed
            break
        if close[k] < break_level:
            break_bar = k
            break
    confirmed = break_bar is not None

    # 8) proportion rule: low pattern -> the two neckline breaks must be close together
    breakout_span, max_span = None, None
    if upbreak_bar is not None:
        breakout_span = (break_bar if confirmed else i3) - upbreak_bar
        if config.max_bars_per_height_atr is not None:
            max_span = config.max_bars_per_height_atr * lower_height / atr_p
            if breakout_span > max_span:
                return None, "breakouts_too_far_apart"

    # 9) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, f"no_neckline_{o.brk}"

    e, c, pre, b = o.ext, o.ctr, o.pre, o.brk
    spread_pct = (max_top - min_top) / ref
    pattern = {
        f"{pre}_bar": upbreak_bar,
        f"{pre}_time": times[upbreak_bar] if upbreak_bar is not None else None,
        f"{pre}_price": float(s * close[upbreak_bar]) if upbreak_bar is not None else None,
        f"{e}1_bar": i1, f"{e}1_time": times[i1], f"{e}1_price": s * tops[0],
        f"{c}1_bar": v1, f"{c}1_time": times[v1], f"{c}1_price": s * vp1,
        f"{e}2_bar": i2, f"{e}2_time": times[i2], f"{e}2_price": s * tops[1],
        f"{c}2_bar": v2, f"{c}2_time": times[v2], f"{c}2_price": s * vp2,
        f"{e}3_bar": i3, f"{e}3_time": times[i3], f"{e}3_price": s * tops[2],
        # 1.0 = identical extremes, 0.0 = spread equals the tolerance
        f"{e}_spread_pct": spread_pct,
        f"{e}_similarity": float(np.clip(1.0 - spread_pct / (config.tolerance_atr * atr_p), 0.0, 1.0)),
        f"{c}_diff_pct": diff_pct,
        f"{c}_similarity": float(np.clip(1.0 - diff_pct / (config.valley_tolerance_atr * atr_p), 0.0, 1.0)),
        f"{c}_depth_pct": depth_pct,
        f"{c}_depth_price": depth_price,
        "pattern_width_bars": i3 - i1,
        "pattern_duration": times[i3] - times[i1],
        "neckline_price": s * neckline,
        "confirmed": confirmed,
        f"{b}_bar": break_bar,
        f"{b}_time": times[break_bar] if confirmed else None,
        f"{b}_price": float(s * close[break_bar]) if confirmed else None,
        f"bars_to_{b}": (break_bar - i3) if confirmed else None,
        f"{o.prior}_pct": prior_move,
        f"{o.lower}_pct": lower_height,
        "breakout_span_bars": breakout_span,
        "max_breakout_span_bars": max_span,
        "atr_pct": atr_p,
        f"{c}_depth_atr": depth_pct / atr_p,
        f"{o.prior}_atr": prior_move / atr_p,
        "leg_efficiency": leg_eff,
        "mid_position": position,
    }
    return pattern, None


def score_triple(o: TripleOrientation, pattern, config):
    """Quality score in [0, 100] (higher = cleaner triple top / bottom).

    Weighted blend of: similarity of the three extremes (25 %), valley depth relative to the minimum (15 %),
    symmetry of the middle extreme (15 %), level valleys (10 %), prior-trend strength (10 %), confirmation (15 %)
    and compactness of the two neckline breaks (10 %).
    """
    c = o.ctr
    depth_part = min(pattern[f"{c}_depth_atr"] / (3.0 * max(config.min_valley_depth_atr, 1e-12)), 1.0)
    symmetry_part = 1.0 - min(abs(pattern["mid_position"] - 0.5) * 2.0, 1.0)
    trend_part = min(pattern[f"{o.prior}_atr"] / (3.0 * max(config.min_prior_rise_atr, 1e-12)), 1.0)
    span, max_span = pattern["breakout_span_bars"], pattern["max_breakout_span_bars"]
    if span is None or max_span is None or pd.isna(span) or pd.isna(max_span):
        compact_part = 0.5  # rule not applicable -> neutral
    else:
        compact_part = float(np.clip(1.0 - span / max_span, 0.0, 1.0))
    score = (
        0.25 * pattern[f"{o.ext}_similarity"]
        + 0.15 * depth_part
        + 0.15 * symmetry_part
        + 0.10 * pattern[f"{c}_similarity"]
        + 0.10 * trend_part
        + 0.15 * (1.0 if pattern["confirmed"] else 0.0)
        + 0.10 * compact_part
    )
    return round(100.0 * score, 2)


def validate_candidates(o: TripleOrientation, cand_table, frame, swing_bar_set, config):
    """Run validate_triple + score_triple on every candidate.

    Returns (DataFrame of valid patterns, Series with rejection-reason counts).
    """
    s = o.sign
    if s > 0:
        ext = frame["BodyHigh"].to_numpy(dtype=float)
        opp = frame["BodyLow"].to_numpy(dtype=float)
    else:
        ext = -frame["BodyLow"].to_numpy(dtype=float)
        opp = -frame["BodyHigh"].to_numpy(dtype=float)
    close = s * frame["Close"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)
    times = frame.index

    rows, reasons = [], {}
    for cand in cand_table.to_dict("records"):
        pattern, reason = validate_triple(o, cand, ext, opp, close, atr, times, swing_bar_set, config)
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_triple(o, pattern, config)
        if pattern["score"] < config.min_score:
            reasons["low_score"] = reasons.get("low_score", 0) + 1
            continue
        rows.append(pattern)

    table = pd.DataFrame(rows, columns=pattern_columns(o) + ["score"])
    if len(table):
        for col in _int_columns(o):
            table[col] = table[col].astype("Int64")
    ordered = dict(sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])))
    return table, pd.Series(ordered, dtype="int64", name="rejected")


# --------------------------------------------------------------------------------------------------------------
# 3. de-duplication
# --------------------------------------------------------------------------------------------------------------
def deduplicate(o: TripleOrientation, patterns, max_overlap):
    """Remove duplicate / overlapping detections, keeping the highest-scoring one.

    Two patterns conflict if they share an extreme (e.g. in four tops A-B-C-D the triples ABC, BCD, ABD and ACD
    all conflict) or if their time spans overlap by more than `max_overlap` of the shorter span. The span runs from
    Top 1 to the break bar (or to Top 3 when unconfirmed). Greedy selection in order of score (ties: earlier Top 1,
    then earlier Top 3) is fully deterministic. The result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    e, b = o.ext, o.brk
    work = patterns.copy()
    end_bar = work[f"{b}_bar"].astype("float64").where(work["confirmed"], work[f"{e}3_bar"].astype("float64"))
    work["span_end"] = end_bar.astype(int)

    ranked = work.sort_values(
        ["score", f"{e}1_bar", f"{e}3_bar"], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, t = int(rec[f"{e}1_bar"]), int(rec["span_end"])
        mine = {rec[f"{e}1_bar"], rec[f"{e}2_bar"], rec[f"{e}3_bar"]}
        conflict = False
        for other in kept:
            os_, ot = int(other[f"{e}1_bar"]), int(other["span_end"])
            shares = bool(mine & {other[f"{e}1_bar"], other[f"{e}2_bar"], other[f"{e}3_bar"]})
            inter = max(0, min(t, ot) - max(s, os_) + 1)
            shorter = min(t - s + 1, ot - os_ + 1)
            if shares or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=work.columns)
    result = result.sort_values([f"{e}1_bar", f"{e}3_bar"], kind="mergesort").reset_index(drop=True)
    for col in _int_columns(o):
        result[col] = result[col].astype("Int64")
    result = result.drop(columns=["span_end"])
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


# --------------------------------------------------------------------------------------------------------------
# 4. image range
# --------------------------------------------------------------------------------------------------------------
def pattern_bar_range(o: TripleOrientation, frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the neckline break before Top 1 (or Top 1 if there is none) up to the confirming break
    (or Top 3 if the pattern is unconfirmed), plus optional context bars.
    """
    e = o.ext
    i1, i3 = int(pattern[f"{e}1_bar"]), int(pattern[f"{e}3_bar"])
    ub = int(pattern[f"{o.pre}_bar"]) if pd.notna(pattern[f"{o.pre}_bar"]) else i1
    end = int(pattern[f"{o.brk}_bar"]) if bool(pattern["confirmed"]) else i3
    start = max(0, min(ub, i1) - pad_bars)
    stop = min(frame_len, max(end, i3) + pad_bars + 1)
    return start, stop
