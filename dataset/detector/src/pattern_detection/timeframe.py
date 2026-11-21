"""Timeframe parsing and per-timeframe adaptation of the bar-count parameters."""

from __future__ import annotations

import re
from dataclasses import replace

import pandas as pd

__all__ = [
    "DEFAULT_REFERENCE_TF", "DEFAULT_BAR_EXPONENT",
    "parse_timeframe_minutes", "resolve_timeframe_minutes", "config_for_timeframe",
]

# Bar-count parameters (swing_distance, min/max_pattern_width, prior_trend_lookback (if the pattern has one), confirmation_window)
# are defined for DEFAULT_REFERENCE_TF and multiplied by  ratio ** (-bar_exponent)  for other timeframes,
# with ratio = minutes(file timeframe) / minutes(reference timeframe).
# bar_exponent = 0 keeps the same number of bars on every timeframe (recommended: the ATR normalisation
# already makes the price scale timeframe-independent); 0.25 = wider windows on lower timeframes.
DEFAULT_REFERENCE_TF = "4H"
DEFAULT_BAR_EXPONENT = 0.0


_UNIT_MINUTES = {
    "M": 1, "MIN": 1,  # 15M -> 15 minutes (monthly bars: use MN / MO / MON)
    "H": 60,
    "D": 1440,
    "W": 10080,
    "MN": 43200, "MO": 43200, "MON": 43200,
}


def parse_timeframe_minutes(label):
    """'15M' -> 15, '1H' -> 60, '4H' -> 240, '1D' -> 1440 (also 'M15', 'H4', 'D1'). None if unknown."""
    m = re.fullmatch(r"(?:(\d+)([A-Z]+)|([A-Z]+)(\d+))", str(label).strip().upper())
    if not m:
        return None
    number, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    if unit not in _UNIT_MINUTES or int(number) <= 0:
        return None
    return int(number) * _UNIT_MINUTES[unit]


def resolve_timeframe_minutes(tf_label, frame, reference_tf=DEFAULT_REFERENCE_TF):
    """Timeframe in minutes. Order: file name -> median bar spacing of the data -> reference timeframe."""
    minutes = parse_timeframe_minutes(tf_label)
    if minutes is not None:
        return float(minutes), "file name"
    spacing = frame.index.to_series().diff().dropna().median()
    if pd.notna(spacing) and spacing > pd.Timedelta(0):
        return float(spacing.total_seconds() / 60.0), "median bar spacing"
    return float(parse_timeframe_minutes(reference_tf)), "reference (fallback)"


def config_for_timeframe(
    base,
    tf_label,
    tf_minutes,
    reference_tf=DEFAULT_REFERENCE_TF,
    bar_exponent=DEFAULT_BAR_EXPONENT,
    overrides=None,
):
    """Return a copy of `base` adapted to the timeframe `tf_label`.

    Price thresholds need no scaling (they are ATR multiples measured on the file itself). Only the
    bar-count parameters are scaled by ratio ** (-bar_exponent); then overrides[tf_label] is applied.
    """
    ratio = float(tf_minutes) / float(parse_timeframe_minutes(reference_tf))
    bf = ratio ** (-bar_exponent)

    def bars(value, floor):
        return max(floor, int(round(value * bf)))

    min_w = bars(base.min_pattern_width, 4)
    changes = {}
    if hasattr(base, "min_side_width"):  # head-and-shoulders: each side needs its own minimum width
        side = bars(base.min_side_width, 2)
        changes["min_side_width"] = side
        min_w = max(min_w, 2 * side)
    changes.update(
        {
            "swing_distance": bars(base.swing_distance, 1),
            "min_pattern_width": min_w,
            "max_pattern_width": max(bars(base.max_pattern_width, 4), min_w + 4),
            "confirmation_window": bars(base.confirmation_window, 5),
        }
    )
    if hasattr(base, "prior_trend_lookback"):  # V-Top / V-Bottom have no prior-trend look-back
        changes["prior_trend_lookback"] = bars(base.prior_trend_lookback, 5)
    changes.update((overrides or {}).get(str(tf_label).upper(), {}))
    return replace(base, **changes)
