"""Turn the dense outputs into boxes (numpy), merge windows with 1D NMS."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F


@torch.no_grad()
def decode_batch(out, w0s, thr: float = 0.05, pool: int = 7, max_det: int = 20):
    """out=(hm_logits[B,C,W], logw[B,W], off[B,W]); w0s: absolute start bar of every window.

    Returns a list of dicts per window: arrays start,end (absolute, float bars, end inclusive), cls (0-based), score.
    Boxes cut by the window edge are dropped (the model never sees complete evidence for them).
    """
    hm, logw, off = out
    p = torch.sigmoid(hm)
    keep = (F.max_pool1d(p, pool, 1, pool // 2) == p) & (p > thr)
    B, C, W = p.shape
    res = []
    for b in range(B):
        c, i = torch.nonzero(keep[b], as_tuple=True)
        sc = p[b, c, i]
        order = sc.argsort(descending=True)[:max_det]
        c, i, sc = c[order], i[order], sc[order]
        ctr = i.float() + off[b, i]
        wd = torch.exp(logw[b, i]).clamp(1, 4 * W)
        s, e = ctr - (wd - 1) / 2, ctr + (wd - 1) / 2
        ok = (s >= -0.5) & (e <= W - 0.5)
        res.append({"start": (s[ok] + w0s[b]).cpu().numpy(), "end": (e[ok] + w0s[b]).cpu().numpy(),
                    "cls": c[ok].cpu().numpy(), "score": sc[ok].cpu().numpy()})
    return res


def iou_1d(s1, e1, s2, e2):
    inter = np.maximum(0.0, np.minimum(e1, e2) - np.maximum(s1, s2) + 1)
    union = (e1 - s1 + 1) + (e2 - s2 + 1) - inter
    return inter / np.maximum(union, 1e-9)


def nms_1d(det: dict, iou_thr: float = 0.5) -> dict:
    """Class-wise temporal NMS (different classes never suppress each other: patterns nest).

    Greedy by score; each kept box suppresses all remaining same-class boxes in one vectorised step,
    so the cost is O(kept * n) instead of O(n^2) Python iterations.
    """
    n = len(det["score"])
    if n == 0:
        return det
    keep = []
    for c in np.unique(det["cls"]):
        idx = np.where(det["cls"] == c)[0]
        idx = idx[np.argsort(-det["score"][idx])]
        st, en = det["start"][idx], det["end"][idx]
        alive = np.ones(len(idx), bool)
        while alive.any():
            i = int(np.argmax(alive))                        # highest-scoring alive box (idx is sorted)
            keep.append(idx[i])
            alive &= iou_1d(st[i], en[i], st, en) < iou_thr
            alive[i] = False
    keep = np.array(sorted(keep), dtype=int)
    return {k: v[keep] for k, v in det.items()}
