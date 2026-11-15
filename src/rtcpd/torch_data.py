"""torch Dataset over WindowDataset: positives (pattern windows) mixed with random background windows."""
from __future__ import annotations

import numpy as np
import torch

from .dataset import WindowDataset

# class swap under a price flip (V-Top<->V-Bottom, Double Top<->Double Bottom, ...): the patterns are exact mirrors
FLIP_CLASS = [1, 0, 3, 2, 5, 4, 7, 6]


def flip_prices(sample: dict) -> dict:
    x = sample["x"]                                   # [O,H,L,C] normalised
    out = dict(sample)
    out["x"] = np.stack([-x[0], -x[2], -x[1], -x[3]]).astype(np.float32)
    out["heatmap"] = sample["heatmap"][FLIP_CLASS]
    out["hm_mask"] = sample["hm_mask"][FLIP_CLASS]
    return out


class TorchWindows(torch.utils.data.Dataset):
    def __init__(self, ds: WindowDataset, bg_ratio: float = 1.0, flip: bool = False, seed: int = 0, stride: int = 8):
        self.ds, self.bg_ratio, self.flip, self.seed = ds, bg_ratio, flip, seed
        self.sliding = ds.sliding(stride)
        self.items: list = []
        self.set_epoch(0)

    def set_epoch(self, epoch: int):
        rng = np.random.default_rng(self.seed + epoch)
        pos = self.ds.pattern_windows(rng)
        n_bg = int(len(pos) * self.bg_ratio)
        bg = [self.sliding[i] for i in rng.choice(len(self.sliding), n_bg, replace=False)] if n_bg else []
        self.items = pos + bg
        self.flips = rng.random(len(self.items)) < 0.5 if self.flip else np.zeros(len(self.items), bool)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        key, w0 = self.items[i]
        s = self.ds.get(key, w0)
        if self.flips[i]:
            s = flip_prices(s)
        return {k: torch.from_numpy(s[k]) for k in ("x", "heatmap", "logw", "offset", "reg_mask", "hm_mask")}
