"""Windowed dataset for 1D fully-convolutional pattern detection (numpy only; torch wrapper comes in step 3).

One sample = a window of W bars of ONE raw series, entirely inside one split segment (no context from another
split) and the dense targets on the W bar positions (CenterNet-1D style):

  heatmap [C, W]  Gaussian (sigma ~ width/6) around the pattern centre, 1.0 at the centre bar, per class
  logw    [W]     log(width in bars) at the centre bar (regression)
  offset  [W]     sub-bar centre offset at the centre bar (regression)
  reg_mask[W]     1 at centre bars of labelled patterns (where regression is trained)
  hm_mask [C, W]  1 = train the heatmap here, 0 = ignore (pattern cut by the window edge, or an unselected
                  detector hit of that class lies there: a real but unlabelled pattern must not count as background)
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .constants import CLASSES, MARKETS
from .io import raw_path, read_ohlc

NUM_CLASSES = len(CLASSES)
SPLITS = ("train", "val", "test")


def normalize_window(ohlc: np.ndarray) -> np.ndarray:
    """[W,4] OHLC -> [4,W] float32: centred on the window mean close, scaled by the mean bar range (ATR-like)."""
    ref = ohlc[:, 3].mean()
    scale = max(float((ohlc[:, 1] - ohlc[:, 2]).mean()), 1e-12 * max(abs(ref), 1.0))
    return ((ohlc - ref) / scale).T.astype(np.float32)


@dataclass
class Series:
    key: tuple                  # (market, asset, tf)
    ohlc: np.ndarray            # [N,4] float64
    index: pd.DatetimeIndex
    seg: dict                   # split -> (first_bar, last_bar_exclusive)
    boxes: np.ndarray           # [P,3] int: start_bar, end_bar_inclusive, class_idx (0-based), labelled patterns of any split
    box_split: list
    box_prices: np.ndarray      # [P,2] price_lo, price_hi of every box (for 2-D boxes)
    ign: np.ndarray             # [Q,3] int: start_bar, end_bar_inclusive, class_idx (unselected detector hits)


class WindowDataset:
    def __init__(self, raw_root, labels_dir="labels", window=128, split="train", use_ignore=True, sigma_div=6.0,
                 max_series=None):
        self.W, self.split, self.sigma_div = window, split, sigma_div
        L = Path(labels_dir)
        pats = pd.read_csv(L / "patterns_split.csv", parse_dates=["start_ts", "end_ts"])
        ign = pd.read_csv(L / "ignore_regions.csv", parse_dates=["start_ts", "end_ts"]) if use_ignore else None
        cut = pd.read_csv(L / "split_cutoffs.csv", parse_dates=["val_start", "test_start"]).set_index(["market", "asset"])
        self.series: dict[tuple, Series] = {}
        groups = list(pats.groupby(["market", "asset", "tf"]))
        if max_series and max_series < len(groups):            # evenly spaced subset (debugging on small machines)
            groups = [groups[int(i)] for i in np.linspace(0, len(groups) - 1, max_series)]
        for (m, a, tf), g in groups:
            df = read_ohlc(raw_path(raw_root, MARKETS[m], a, tf))
            idx = df.index
            v, t = cut.loc[(m, a), "val_start"], cut.loc[(m, a), "test_start"]
            nv, nt = int(idx.searchsorted(v)), int(idx.searchsorted(t))
            seg = {"train": (0, nv), "val": (nv, nt), "test": (nt, len(idx))}
            boxes = np.array([[idx.get_loc(s), idx.get_loc(e), r - 1] for s, e, r in
                              zip(g.start_ts, g.end_ts, g.class_id)], dtype=np.int64)
            q = np.zeros((0, 3), dtype=np.int64)
            if ign is not None:
                gi = ign[(ign.market == m) & (ign.asset == a) & (ign.tf == tf)]
                if len(gi):
                    s = idx.searchsorted(gi.start_ts); e = idx.searchsorted(gi.end_ts, side="right") - 1
                    q = np.stack([s, e, gi.class_id.to_numpy() - 1], 1).astype(np.int64)
            self.series[(m, a, tf)] = Series((m, a, tf), df[["Open", "High", "Low", "Close"]].to_numpy(float), idx,
                                             seg, boxes, g["split"].tolist(), g[["price_lo", "price_hi"]].to_numpy(float), q)

    # ---------------------------------------------------------------- window enumeration
    def sliding(self, stride: int = 16):
        """All (series_key, start_bar) of the split with the window fully inside the split segment."""
        out = []
        for k, s in self.series.items():
            lo, hi = s.seg[self.split]
            out += [(k, w) for w in range(lo, hi - self.W + 1, stride)]
        return out

    def pattern_windows(self, rng: np.random.Generator, margin: int = 2):
        """One window per labelled pattern of the split, at a random position with the pattern fully inside."""
        out = []
        for k, s in self.series.items():
            lo, hi = s.seg[self.split]
            for (b0, b1, _), sp in zip(s.boxes, s.box_split):
                if sp != self.split:
                    continue
                w_lo, w_hi = max(lo, b1 + 1 + margin - self.W), min(hi - self.W, b0 - margin)
                if w_hi >= w_lo:
                    out.append((k, int(rng.integers(w_lo, w_hi + 1))))
        return out

    # ---------------------------------------------------------------- one sample
    def get(self, key, w0: int) -> dict:
        s, W, C = self.series[key], self.W, NUM_CLASSES
        lo, hi = s.seg[self.split]
        assert lo <= w0 and w0 + W <= hi, "window leaves its split segment"
        hm = np.zeros((C, W), np.float32); logw = np.zeros(W, np.float32)
        off = np.zeros(W, np.float32); reg = np.zeros(W, np.float32); hm_mask = np.ones((C, W), np.float32)
        x = np.arange(W, dtype=np.float32)
        for (b0, b1, c), sp in zip(s.boxes, s.box_split):
            if sp != self.split or b1 < w0 or b0 >= w0 + W:
                continue
            if b0 >= w0 and b1 < w0 + W:                       # fully inside -> positive
                width = b1 - b0 + 1
                ctr = (b0 + b1) / 2.0 - w0
                i = int(round(ctr))
                sig = max(1.0, width / self.sigma_div)
                hm[c] = np.maximum(hm[c], np.exp(-((x - i) ** 2) / (2 * sig ** 2)))
                hm[c, i] = 1.0; logw[i] = np.log(width); off[i] = ctr - i; reg[i] = 1.0
            else:                                              # cut by the edge -> do not train as background
                hm_mask[c, max(b0 - w0, 0):min(b1 - w0, W - 1) + 1] = 0.0
        for b0, b1, c in s.ign:                                # unselected real patterns -> ignore
            if b1 >= w0 and b0 < w0 + W:
                hm_mask[c, max(b0 - w0, 0):min(b1 - w0, W - 1) + 1] = 0.0
        pos = hm == 1.0
        hm_mask[pos] = 1.0
        return {"x": normalize_window(s.ohlc[w0:w0 + W]), "heatmap": hm, "logw": logw, "offset": off,
                "reg_mask": reg, "hm_mask": hm_mask, "key": key, "start": w0}
