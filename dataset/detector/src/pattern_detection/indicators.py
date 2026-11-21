"""Volatility (ATR) and swing-point detection on candle bodies."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import find_peaks

__all__ = ["compute_atr_fraction", "efficiency_ratio", "detect_swing_points"]


def compute_atr_fraction(frame, window):
    """Rolling average true range as a FRACTION of price (one value per bar, > 0).

    TR = max(High-Low, |High-prevClose|, |Low-prevClose|); ATR = rolling mean of TR/Close over `window`
    bars (the first bars use the first available estimate). Measured on the data itself, so it
    automatically reflects the timeframe and the instrument.
    """
    high, low, close = frame["High"], frame["Low"], frame["Close"]
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    tr_frac = tr / close
    atr = tr_frac.rolling(window, min_periods=max(5, window // 5)).mean().bfill()
    atr = atr.fillna(float(tr_frac.mean()))
    return np.maximum(atr.to_numpy(dtype=float), 1e-8)


def efficiency_ratio(path):
    """Kaufman efficiency ratio: |net move| / total path length (1 = straight line, ~0 = pure noise)."""
    steps = np.abs(np.diff(path))
    total = float(steps.sum())
    return float(abs(path[-1] - path[0]) / total) if total > 0 else 0.0


def detect_swing_points(frame, prominence_atr, distance):
    """Detect swing highs / lows on the candle BODIES (not on the shadows).

    Swing highs use BodyHigh = max(Open, Close), swing lows use BodyLow = min(Open, Close).
    The required prominence is `prominence_atr` x local ATR x price, handed to find_peaks as a
    per-bar array, so the threshold follows the volatility of the file (and of the moment).
    Needs the column 'ATR' (see compute_atr_fraction). Deterministic: no randomness.

    Returns a DataFrame with one row per swing point:
    bar (integer position), time, price, kind ('high' / 'low'), prominence (price units).
    """
    high = frame["BodyHigh"].to_numpy(dtype=float)
    low = frame["BodyLow"].to_numpy(dtype=float)
    atr = frame["ATR"].to_numpy(dtype=float)

    hi_idx, hi_props = find_peaks(high, prominence=prominence_atr * atr * high, distance=distance)
    lo_idx, lo_props = find_peaks(-low, prominence=prominence_atr * atr * low, distance=distance)

    highs = pd.DataFrame(
        {"bar": hi_idx, "price": high[hi_idx], "kind": "high", "prominence": hi_props["prominences"]}
    )
    lows = pd.DataFrame(
        {"bar": lo_idx, "price": low[lo_idx], "kind": "low", "prominence": lo_props["prominences"]}
    )
    out = pd.concat([highs, lows], ignore_index=True)
    out["time"] = frame.index[out["bar"].to_numpy(dtype=int)]
    out = out.sort_values(["bar", "kind"], kind="mergesort").reset_index(drop=True)
    return out[["bar", "time", "price", "kind", "prominence"]]
