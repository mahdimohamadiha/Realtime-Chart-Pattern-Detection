"""Evaluation on the raw series: sliding-window inference -> merged detections -> AP over time-IoU."""
from __future__ import annotations

import numpy as np
import torch

from .constants import CLASSES
from .dataset import NUM_CLASSES, WindowDataset
from .decode import decode_batch, iou_1d, nms_1d

IOU_THRS = np.arange(0.5, 0.96, 0.05)


@torch.no_grad()
def predict_series(model, ds: WindowDataset, key, stride=16, bs=256, thr=0.05, device="cpu", nms_iou=0.5):
    """Detections (absolute bar coords) of one series' split segment."""
    wins = [w for k, w in ds.sliding(stride) if k == key]
    s = ds.series[key]
    lo, hi = s.seg[ds.split]
    if hi - lo >= ds.W and wins and wins[-1] + ds.W < hi:      # cover the tail of the segment too
        wins.append(hi - ds.W)
    from .dataset import normalize_window
    parts = []
    model.eval()
    for i in range(0, len(wins), bs):
        w0s = wins[i:i + bs]
        x = torch.from_numpy(np.stack([normalize_window(s.ohlc[w:w + ds.W]) for w in w0s])).to(device)
        parts += decode_batch(model(x), torch.tensor(w0s, device=device), thr=thr)
    if not parts:
        return {"start": np.zeros(0), "end": np.zeros(0), "cls": np.zeros(0, int), "score": np.zeros(0)}
    det = {k: np.concatenate([d[k] for d in parts]) for k in parts[0]}
    return nms_1d(det, nms_iou)


def average_precision(scores, tp, n_gt):
    if n_gt == 0:
        return float("nan")
    if len(scores) == 0:
        return 0.0
    o = np.argsort(-np.asarray(scores)); tp = np.asarray(tp, float)[o]
    ctp, cfp = np.cumsum(tp), np.cumsum(1 - tp)
    rec, prec = ctp / n_gt, ctp / np.maximum(ctp + cfp, 1e-9)
    prec = np.maximum.accumulate(prec[::-1])[::-1]
    r = np.linspace(0, 1, 101)
    idx = np.searchsorted(rec, r, side="left")
    return float(np.mean([prec[i] if i < len(prec) else 0.0 for i in idx]))


def evaluate(model, ds: WindowDataset, stride=16, thr=0.05, device="cpu", keys=None, max_series=None, predict_fn=None):
    """AP per class at IoU 0.5..0.95 over all series of the split.

    `predict_fn(key) -> {start,end,cls,score}` (absolute bars) replaces the built-in 1D model (used for YOLO).
    Detections that overlap (IoU>=0.5, same class) an *unselected detector hit* are ignored (neither TP nor FP):
    those are probably real but unlabelled patterns.
    """
    keys = keys or list(ds.series)
    if max_series:
        keys = keys[:max_series]
    n_gt = np.zeros(NUM_CLASSES, int)
    per = {c: {"score": [], "tp": [[] for _ in IOU_THRS]} for c in range(NUM_CLASSES)}
    loc_err, wid_ratio, n_det = [], [], 0
    per_series = {}
    for key in keys:
        s = ds.series[key]
        det = predict_fn(key) if predict_fn else predict_series(model, ds, key, stride, thr=thr, device=device)
        gt = [(b0, b1, c) for (b0, b1, c), sp in zip(s.boxes, s.box_split) if sp == ds.split]
        for _, _, c in gt:
            n_gt[c] += 1
        n_det += len(det["score"])
        ser = {c: {"score": [], "tp": [], "n_gt": 0} for c in range(NUM_CLASSES)}
        for _, _, c in gt:
            ser[c]["n_gt"] += 1
        for c in range(NUM_CLASSES):
            m = det["cls"] == c
            ds_, de_, sc = det["start"][m], det["end"][m], det["score"][m]
            g = np.array([[b0, b1] for b0, b1, cc in gt if cc == c]).reshape(-1, 2)
            ig = s.ign[s.ign[:, 2] == c][:, :2] if len(s.ign) else np.zeros((0, 2), int)
            order = np.argsort(-sc)
            used = [np.zeros(len(g), bool) for _ in IOU_THRS]
            for i in order:
                ious = iou_1d(ds_[i], de_[i], g[:, 0], g[:, 1]) if len(g) else np.zeros(0)
                is_ign = len(ig) and (iou_1d(ds_[i], de_[i], ig[:, 0], ig[:, 1]) >= 0.5).any()
                for ti, t in enumerate(IOU_THRS):
                    cand = np.where((ious >= t) & ~used[ti])[0]
                    if len(cand):
                        j = cand[np.argmax(ious[cand])]; used[ti][j] = True
                        per[c]["tp"][ti].append(1.0)
                        if ti == 0:
                            loc_err.append(abs((ds_[i] + de_[i]) / 2 - (g[j, 0] + g[j, 1]) / 2))
                            wid_ratio.append((de_[i] - ds_[i] + 1) / (g[j, 1] - g[j, 0] + 1))
                    else:                                   # unmatched: FP, unless it sits on an unlabelled real pattern
                        per[c]["tp"][ti].append(None if is_ign else 0.0)
                per[c]["score"].append(sc[i])
                ser[c]["score"].append(float(sc[i])); ser[c]["tp"].append(per[c]["tp"][0][-1])
        per_series["|".join(key)] = ser
    ap = np.full((NUM_CLASSES, len(IOU_THRS)), np.nan)
    for c in range(NUM_CLASSES):
        for ti in range(len(IOU_THRS)):
            tp = per[c]["tp"][ti]; sc = per[c]["score"]
            keep = [k for k, v in enumerate(tp) if v is not None]
            ap[c, ti] = average_precision([sc[k] for k in keep], [tp[k] for k in keep], n_gt[c])
    return {"AP50": float(np.nanmean(ap[:, 0])), "AP75": float(np.nanmean(ap[:, 5])), "mAP": float(np.nanmean(ap)),
            "ap_per_class": {CLASSES[c + 1][1]: float(ap[c, 0]) for c in range(NUM_CLASSES)},
            "n_gt": n_gt.tolist(), "n_det": n_det,
            "per_series_iou50": per_series,
            "center_err_bars": float(np.median(loc_err)) if loc_err else float("nan"),
            "width_ratio": float(np.median(wid_ratio)) if wid_ratio else float("nan")}


def bootstrap_ap50(per_series: dict, n_boot: int = 1000, seed: int = 0):
    """Cluster bootstrap over series: macro AP50 with a 95% interval (patterns of one series are not independent)."""
    keys = list(per_series); rng = np.random.default_rng(seed); vals = []
    def macro(ks):
        aps = []
        for c in range(NUM_CLASSES):
            sc = [x for k in ks for x in per_series[k][c]["score"]]
            tp = [x for k in ks for x in per_series[k][c]["tp"]]
            keep = [i for i, v in enumerate(tp) if v is not None]
            aps.append(average_precision([sc[i] for i in keep], [tp[i] for i in keep], sum(per_series[k][c]["n_gt"] for k in ks)))
        return np.nanmean(aps)
    point = macro(keys)
    for _ in range(n_boot):
        vals.append(macro([keys[i] for i in rng.integers(0, len(keys), len(keys))]))
    return float(point), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
