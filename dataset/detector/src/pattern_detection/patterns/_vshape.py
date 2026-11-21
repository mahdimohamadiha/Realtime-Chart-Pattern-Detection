"""Shared implementation of the V-Top and V-Bottom detectors.

A V-shaped reversal (also called spike reversal) is a sharp, nearly symmetric move into ONE extreme
followed by an equally sharp move back:

* V-Top    (bearish): left base (swing low) -> sharp rise -> single peak -> sharp fall back to the base level.
* V-Bottom (bullish): left base (swing high) -> sharp fall -> single trough -> sharp rise back to the base level.

In contrast to Double Top / Double Bottom there is only ONE extreme (no second test of the level) and in contrast to
the head-and-shoulders patterns there is no shoulder structure: both legs are steep, straight and of similar length.

The V-Bottom is the exact mirror image of the V-Top. Instead of writing everything twice, every rule is
implemented once on "up-oriented" arrays: for a V-Top the arrays are used as they are, for a V-Bottom they are negated
(``orientation.sign == -1``), which turns a trough into a peak. Results are converted back to real prices before they
are returned, so a V-Bottom detected on a price series is identical to the V-Top detected on the mirrored series.

Pipeline: candidates -> validation + scoring -> de-duplication -> bar range of the exported image.
Every price threshold is a multiple of the local ATR (see `pattern_detection.indicators`); candle BODIES only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..indicators import efficiency_ratio

__all__ = ["VShapeConfig", "Orientation", "TOP", "BOTTOM"]


@dataclass(frozen=True)
class Orientation:
    """Names and sign of one of the two mirror-image patterns.

    sign        +1 = V-Top (extreme = highest body), -1 = V-Bottom (extreme = lowest body)
    extreme     column prefix of the extreme: ``peak`` / ``bottom``
    brk         column prefix of the confirming neckline break: ``breakdown`` / ``breakout``
    extreme_kind swing kind of the extreme (``high`` for a top, ``low`` for a bottom)
    base_kind   swing kind of the left base (the opposite)
    """

    sign: int
    extreme: str
    brk: str
    extreme_kind: str
    base_kind: str


TOP = Orientation(+1, "peak", "breakdown", "high", "low")
BOTTOM = Orientation(-1, "bottom", "breakout", "low", "high")


@dataclass(frozen=True)
class VShapeConfig:
    """All tunable parameters of the V-Top / V-Bottom detectors in one immutable object.

    Parameters ending in `_atr` are multiples of the local ATR (average true range, as a fraction of price,
    rolling over `atr_window` bars). The bar-count parameters (`swing_distance`, `min_pattern_width`,
    `max_pattern_width`, `confirmation_window`) refer to the reference timeframe and are adapted per timeframe
    by `pattern_detection.timeframe.config_for_timeframe`.
    """

    # ---- volatility estimate ---------------------------------------------
    atr_window: int = 100  # bars of the rolling ATR (bigger = smoother / more global, smaller = more local)

    # ---- swing-point detection (scipy.signal.find_peaks) -----------------
    prominence_atr: float = 1.0  # min. prominence of a swing, in ATRs
    swing_distance: int = 3  # min. number of bars between two swing points

    # ---- V geometry ------------------------------------------------------
    min_pattern_width: int = 5  # min. bars of the first leg (left base -> extreme)
    max_pattern_width: int = 25  # max. bars of the first leg (left base -> extreme)
    min_height_atr: float = 5.0  # min. height of the V (extreme - left base) in ATRs
    min_leg_efficiency: float = 0.45  # Kaufman efficiency (net move / path length) of BOTH legs; legs must be straight
    max_leg_ratio: float = 2.5  # the longer leg may be at most this many times the shorter one (symmetry)
    max_peak_plateau_share: float = 0.30  # max. share of the bars that may sit near the extreme (rejects rounded tops)
    plateau_band: float = 0.15  # "near the extreme" = within this fraction of the V height

    # ---- neckline-break confirmation -------------------------------------
    # The neckline is horizontal at the level of the left base (neckline_retrace = 1.0), i.e. the price has to give
    # back the whole move. A smaller value (e.g. 0.8) accepts a V that only returns 80 % of its height.
    neckline_retrace: float = 1.0
    confirmation_required: bool = True  # True -> only keep confirmed patterns
    confirmation_window: int = 30  # bars after the extreme in which the neckline break must occur
    break_buffer_atr: float = 0.2  # the close must be this many ATRs beyond the neckline
    invalidation_buffer_atr: float = 0.4  # a body this many ATRs beyond the extreme (or the left base) kills the V

    # ---- quality ----------------------------------------------------------
    min_score: float = 55.0  # drop patterns whose quality score (0-100) is lower

    # ---- de-duplication ---------------------------------------------------
    max_overlap: float = 0.30  # max. share of the shorter pattern's span that may overlap

    # ---- export of the isolated pattern images ------------------------------
    n_plots: int = 20  # number of patterns listed in the preview table
    export_pad_bars: int = 0  # extra context bars before the left base / after the breakout (0 = pattern only)
    image_size: int = 224  # exported images are image_size x image_size pixels

    def __post_init__(self):
        if self.atr_window < 5:
            raise ValueError("atr_window must be >= 5")
        if self.prominence_atr <= 0:
            raise ValueError("prominence_atr must be > 0")
        if self.swing_distance < 1:
            raise ValueError("swing_distance must be >= 1")
        if not 2 <= self.min_pattern_width < self.max_pattern_width:
            raise ValueError("need 2 <= min_pattern_width < max_pattern_width")
        if self.min_height_atr < 0:
            raise ValueError("min_height_atr must be >= 0")
        if not 0.0 <= self.min_leg_efficiency <= 1.0:
            raise ValueError("min_leg_efficiency must be within [0, 1]")
        if self.max_leg_ratio < 1.0:
            raise ValueError("max_leg_ratio must be >= 1")
        if not 0.0 <= self.max_peak_plateau_share <= 1.0:
            raise ValueError("max_peak_plateau_share must be within [0, 1]")
        if not 0.0 < self.plateau_band <= 1.0:
            raise ValueError("plateau_band must be within (0, 1]")
        if not 0.0 < self.neckline_retrace <= 1.0:
            raise ValueError("neckline_retrace must be within (0, 1]")
        if self.confirmation_window < 1:
            raise ValueError("confirmation_window must be >= 1")
        if min(self.break_buffer_atr, self.invalidation_buffer_atr) < 0:
            raise ValueError("the *_atr buffers must be >= 0")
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
def pattern_columns(o: Orientation) -> list:
    """Column order of the pattern table (the V-Top uses peak_*/breakdown_*, the V-Bottom bottom_*/breakout_*)."""
    e, b = o.extreme, o.brk
    return [
        "left_bar", "left_time", "left_price",
        f"{e}_bar", f"{e}_time", f"{e}_price",
        "right_bar", "right_time", "right_price",
        "neckline_price", "confirmed",
        f"{b}_bar", f"{b}_time", f"{b}_price", f"bars_to_{b}",
        "up_width_bars", "down_width_bars", "leg_ratio", "pattern_width_bars", "pattern_duration",
        "height_pct", "height_price", "height_atr", "atr_pct",
        "up_efficiency", "down_efficiency", "plateau_share",
    ]


def _int_columns(o: Orientation) -> tuple:
    return (f"{o.brk}_bar", f"bars_to_{o.brk}")


# --------------------------------------------------------------------------------------------------------------
# 1. candidates
# --------------------------------------------------------------------------------------------------------------
def find_candidates(o: Orientation, swing_table, atr, min_pattern_width, max_pattern_width):
    """Generate (left base, extreme) pairs from the swing points.

    A pair becomes a *candidate* if the swing of kind `o.base_kind` (left base) lies before the swing of kind
    `o.extreme_kind` (extreme), the extreme is on the correct side of the base (above it for a top, below it for a
    bottom), and the first leg is between `min_pattern_width` and `max_pattern_width` bars long. The base does NOT
    have to be the closest swing: every base inside the window is tested (the cleanest V is chosen later by score and
    by the de-duplication, which keeps one V per extreme).
    """
    columns = ["left_bar", "extreme_bar", "left_price", "extreme_price", "up_width"]
    extremes = swing_table.loc[swing_table["kind"] == o.extreme_kind]
    bases = swing_table.loc[swing_table["kind"] == o.base_kind]
    e_bars = extremes["bar"].to_numpy(dtype=int)
    e_prices = extremes["price"].to_numpy(dtype=float)
    b_bars = bases["bar"].to_numpy(dtype=int)
    b_prices = bases["price"].to_numpy(dtype=float)

    rows = []
    for e_bar, e_price in zip(e_bars, e_prices):
        lo = np.searchsorted(b_bars, e_bar - max_pattern_width, side="left")
        hi = np.searchsorted(b_bars, e_bar - min_pattern_width, side="right")
        for b_bar, b_price in zip(b_bars[lo:hi], b_prices[lo:hi]):
            if o.sign * (e_price - b_price) <= 0:  # the extreme must lie beyond the base
                continue
            rows.append(
                {
                    "left_bar": int(b_bar),
                    "extreme_bar": int(e_bar),
                    "left_price": float(b_price),
                    "extreme_price": float(e_price),
                    "up_width": int(e_bar - b_bar),
                }
            )
    return pd.DataFrame(rows, columns=columns)


# --------------------------------------------------------------------------------------------------------------
# 2. validation
# --------------------------------------------------------------------------------------------------------------
def validate_v(o: Orientation, candidate, ext, opp, close, atr, times, config):
    """Apply every V rule to one candidate (candle BODIES only, no shadows).

    `ext`, `opp` and `close` are the ORIENTED arrays (sign already applied): ``ext`` is the series on which the
    extreme lives (BodyHigh for a top, -BodyLow for a bottom), ``opp`` the series of the base (BodyLow / -BodyHigh).
    Returns (pattern_dict, None) when valid, otherwise (None, rejection_reason). Prices in the dict are real prices.

    Rules (in order):
      1. The left base must be the lowest oriented body of the first leg (no deeper low, small buffer).
      2. The extreme must be the highest oriented body of the first leg (no higher high, small buffer).
      3. The V must be tall enough: height >= min_height_atr ATRs.
      4. The first leg must be straight (Kaufman efficiency >= min_leg_efficiency).
      5. CONFIRMATION: the first close beyond the neckline (left base level, or `neckline_retrace` of the height)
         within `confirmation_window` bars after the extreme. If a body first exceeds the extreme (plus buffer) the
         V has failed. Without a break the second leg ends at the lowest body of the window (unconfirmed V).
      6. The second leg must be straight too (efficiency) and of similar length (leg_ratio <= max_leg_ratio).
      7. The extreme must be sharp: at most `max_peak_plateau_share` of the bars of the V may sit within
         `plateau_band` x height of the extreme (rejects rounded / flat tops).
      8. If `confirmation_required`, unconfirmed patterns are rejected.
    """
    s = o.sign
    lb, eb = int(candidate["left_bar"]), int(candidate["extreme_bar"])
    n = len(ext)
    left_val = s * float(candidate["left_price"])  # oriented price of the left base
    ext_val = s * float(candidate["extreme_price"])  # oriented price of the extreme
    ref = abs(float(candidate["extreme_price"]))  # real price level, used to turn ATR fractions into price units
    atr_p = float(atr[lb : eb + 1].mean())
    buf = config.invalidation_buffer_atr * atr_p * ref

    # 1) / 2) the first leg must contain neither a deeper base nor a higher extreme
    if eb - lb < 2:
        return None, "no_bars_between_base_and_extreme"
    if opp[lb + 1 : eb + 1].min() < left_val - buf:
        return None, "lower_base_in_first_leg"
    if ext[lb : eb].max() > ext_val + buf:
        return None, "higher_extreme_in_first_leg"

    # 3) height
    height = ext_val - left_val
    height_pct = height / ref
    if height_pct < config.min_height_atr * atr_p:
        return None, "v_too_small"

    # 4) first leg directional
    up_eff = efficiency_ratio(close[lb : eb + 1])
    if up_eff < config.min_leg_efficiency:
        return None, "choppy_first_leg"

    # 5) confirmation: close beyond the neckline after the extreme
    neckline = ext_val - config.neckline_retrace * height  # oriented neckline level
    break_level = neckline - config.break_buffer_atr * atr_p * ref
    stop = min(n, eb + 1 + config.confirmation_window)
    break_bar = None
    for k in range(eb + 1, stop):
        if ext[k] > ext_val + buf:  # price escaped beyond the extreme -> V failed
            return None, "higher_extreme_after_peak"
        if close[k] < break_level:
            break_bar = k
            break
    confirmed = break_bar is not None
    if confirmed:
        right_bar = break_bar
    else:
        if stop <= eb + 1:
            return None, "no_bars_after_extreme"
        right_bar = eb + 1 + int(np.argmin(opp[eb + 1 : stop]))  # lowest oriented body of the window (first occurrence)
    if right_bar <= eb:
        return None, "no_bars_after_extreme"

    # 6) second leg directional + symmetric
    down_eff = efficiency_ratio(close[eb : right_bar + 1])
    if down_eff < config.min_leg_efficiency:
        return None, "choppy_second_leg"
    up_w, down_w = eb - lb, right_bar - eb
    leg_ratio = max(up_w, down_w) / max(1, min(up_w, down_w))
    if leg_ratio > config.max_leg_ratio:
        return None, "asymmetric_legs"

    # 7) sharp extreme, not a rounded / flat top
    band_level = ext_val - config.plateau_band * height
    plateau_share = float(np.mean(ext[lb : right_bar + 1] >= band_level))
    if plateau_share > config.max_peak_plateau_share:
        return None, "rounded_extreme"

    # 8) confirmation filter
    if config.confirmation_required and not confirmed:
        return None, f"no_neckline_{o.brk}"

    e, b = o.extreme, o.brk
    pattern = {
        "left_bar": lb,
        "left_time": times[lb],
        "left_price": s * left_val,
        f"{e}_bar": eb,
        f"{e}_time": times[eb],
        f"{e}_price": s * ext_val,
        "right_bar": right_bar,
        "right_time": times[right_bar],
        "right_price": float(s * close[right_bar]),
        "neckline_price": s * neckline,
        "confirmed": confirmed,
        f"{b}_bar": break_bar,
        f"{b}_time": times[break_bar] if confirmed else None,
        f"{b}_price": float(s * close[break_bar]) if confirmed else None,
        f"bars_to_{b}": (break_bar - eb) if confirmed else None,
        "up_width_bars": up_w,
        "down_width_bars": down_w,
        "leg_ratio": leg_ratio,
        "pattern_width_bars": right_bar - lb,
        "pattern_duration": times[right_bar] - times[lb],
        "height_pct": height_pct,
        "height_price": height,
        "height_atr": height_pct / atr_p,
        "atr_pct": atr_p,
        "up_efficiency": up_eff,
        "down_efficiency": down_eff,
        "plateau_share": plateau_share,
    }
    return pattern, None


def score_v(pattern, config):
    """Quality score in [0, 100] (higher = cleaner V).

    Weighted blend of: symmetry of the two legs (30 %), straightness of the legs (20 %), height relative to the
    minimum (20 %), sharpness of the extreme (15 %) and confirmation (15 %).
    """
    ratio_span = max(config.max_leg_ratio - 1.0, 1e-12)
    symmetry = float(np.clip(1.0 - (pattern["leg_ratio"] - 1.0) / ratio_span, 0.0, 1.0))
    eff_floor = config.min_leg_efficiency
    eff = min(pattern["up_efficiency"], pattern["down_efficiency"])
    straight = float(np.clip((eff - eff_floor) / max(1.0 - eff_floor, 1e-12), 0.0, 1.0))
    height = min(pattern["height_atr"] / (3.0 * max(config.min_height_atr, 1e-12)), 1.0)
    sharp = float(np.clip(1.0 - pattern["plateau_share"] / max(config.max_peak_plateau_share, 1e-12), 0.0, 1.0))
    score = (
        0.30 * symmetry
        + 0.20 * straight
        + 0.20 * height
        + 0.15 * sharp
        + 0.15 * (1.0 if pattern["confirmed"] else 0.0)
    )
    return round(100.0 * score, 2)


def validate_candidates(o: Orientation, cand_table, frame, config):
    """Run validate_v + score_v on every candidate.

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
        pattern, reason = validate_v(o, cand, ext, opp, close, atr, times, config)
        if pattern is None:
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        pattern["score"] = score_v(pattern, config)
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
def deduplicate(o: Orientation, patterns, max_overlap):
    """Remove duplicate / overlapping detections, keeping the highest-scoring one.

    Two V patterns conflict if they share the extreme or the left base, or if their time spans (left base -> right
    end) overlap by more than `max_overlap` of the shorter span. Greedy selection in order of score (ties: earlier
    left base, then earlier extreme) is fully deterministic. The result is sorted chronologically.
    """
    if patterns.empty:
        return patterns.copy()

    e = f"{o.extreme}_bar"
    ranked = patterns.sort_values(
        ["score", "left_bar", e], ascending=[False, True, True], kind="mergesort"
    ).to_dict("records")

    kept = []
    for rec in ranked:
        s, t = int(rec["left_bar"]), int(rec["right_bar"])
        conflict = False
        for other in kept:
            os_, ot = int(other["left_bar"]), int(other["right_bar"])
            shares = rec[e] == other[e] or rec["left_bar"] == other["left_bar"]
            inter = max(0, min(t, ot) - max(s, os_) + 1)
            shorter = min(t - s + 1, ot - os_ + 1)
            if shares or inter / shorter > max_overlap:
                conflict = True
                break
        if not conflict:
            kept.append(rec)

    result = pd.DataFrame(kept, columns=patterns.columns)
    result = result.sort_values(["left_bar", e], kind="mergesort").reset_index(drop=True)
    for col in _int_columns(o):
        result[col] = result[col].astype("Int64")
    result.insert(0, "pattern_id", np.arange(1, len(result) + 1))
    return result


# --------------------------------------------------------------------------------------------------------------
# 4. image range
# --------------------------------------------------------------------------------------------------------------
def pattern_bar_range(frame_len, pattern, pad_bars=0):
    """Bar range [start, stop) of the pattern itself.

    From the left base up to the neckline break (or the lowest point of the second leg if unconfirmed), plus
    optional context bars.
    """
    start = max(0, int(pattern["left_bar"]) - pad_bars)
    stop = min(frame_len, int(pattern["right_bar"]) + pad_bars + 1)
    return start, stop
