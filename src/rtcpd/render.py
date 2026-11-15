"""Render a window of OHLC bars as a candlestick image + 2-D YOLO boxes (time x price) for pattern labels."""
from __future__ import annotations

import numpy as np

GREEN, RED = np.array([0, 150, 0], np.uint8), np.array([210, 0, 0], np.uint8)


def price_range(ohlc: np.ndarray):
    lo, hi = float(ohlc[:, 2].min()), float(ohlc[:, 1].max())
    pad = 0.05 * max(hi - lo, 1e-12)
    return lo - pad, hi + pad


def render_window(ohlc: np.ndarray, size: int = 640) -> np.ndarray:
    """[W,4] OHLC -> [size,size,3] uint8, white background, `size // W` pixels per bar (W=128 -> 5 px)."""
    W = len(ohlc); px = size // W
    lo, hi = price_range(ohlc)
    y = lambda p: np.clip(np.rint((hi - p) / (hi - lo) * (size - 1)), 0, size - 1).astype(int)
    img = np.full((size, size, 3), 255, np.uint8)
    yo, yh, yl, yc = y(ohlc[:, 0]), y(ohlc[:, 1]), y(ohlc[:, 2]), y(ohlc[:, 3])
    for i in range(W):
        col = GREEN if ohlc[i, 3] >= ohlc[i, 0] else RED
        x0 = i * px
        img[yh[i]:yl[i] + 1, x0 + px // 2] = col                                  # wick
        a, b = min(yo[i], yc[i]), max(yo[i], yc[i])
        img[a:b + 1, x0 + 1:x0 + px - 1] = col                                    # body (>= 1 px high)
    return img


def box_to_yolo(b0, b1, price_lo, price_hi, w0, ohlc, size: int = 640):
    """Pattern box (bars b0..b1 inclusive, absolute) -> normalised (cx, cy, w, h) in the window image."""
    W = len(ohlc); px = size // W
    lo, hi = price_range(ohlc)
    x0, x1 = (b0 - w0) * px, (b1 - w0 + 1) * px
    ytop = (hi - price_hi) / (hi - lo) * (size - 1)
    ybot = (hi - price_lo) / (hi - lo) * (size - 1)
    x0, x1 = np.clip([x0, x1], 0, size); ytop, ybot = np.clip([ytop, ybot], 0, size)
    return ((x0 + x1) / 2 / size, (ytop + ybot) / 2 / size, (x1 - x0) / size, max(ybot - ytop, 1.0) / size)


def flip_ohlc(ohlc: np.ndarray) -> np.ndarray:
    """Mirror the price axis (patterns are exact mirrors: top <-> bottom classes)."""
    return np.stack([-ohlc[:, 0], -ohlc[:, 2], -ohlc[:, 1], -ohlc[:, 3]], 1)
