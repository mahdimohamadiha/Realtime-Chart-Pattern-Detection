#!/usr/bin/env python
"""Classical kernel-regression chart-pattern detector following Lo, Mamaysky, and Wang (J. Finance, 2000),
evaluated under the exact same sliding-window time-IoU protocol and cluster-bootstrap CIs.

Applies Nadaraya-Watson Gaussian kernel smoothing to each sliding window's close prices, extracts alternating
local extrema (E1..E5), and matches canonical geometric definitions for all 8 pattern classes:
  0: V-top, 1: V-bottom, 2: Double top, 3: Double bottom,
  4: Triple top, 5: Triple bottom, 6: Head & shoulders, 7: Inverse H&S.

Usage:
    python scripts/eval_lo_baseline.py --raw data/raw --out results/phase2/lo2000_test_metrics.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.decode import nms_1d  # noqa: E402
from rtcpd.metrics import bootstrap_ap50, evaluate  # noqa: E402


def nadaraya_watson_smooth(y: np.ndarray, h: float = 2.0) -> np.ndarray:
    """Gaussian kernel regression smoother m_hat(t) from Lo et al. (2000)."""
    n = len(y)
    t = np.arange(n, dtype=np.float64)
    diff = (t[:, None] - t[None, :]) / max(h, 0.5)
    w = np.exp(-0.5 * diff * diff)
    w /= w.sum(axis=1, keepdims=True)
    return w @ y


def find_alternating_extrema(m: np.ndarray):
    """Find strict local maxima (+1) and minima (-1) of smoothed curve, enforcing strict alternation."""
    raw = []
    for i in range(1, len(m) - 1):
        if m[i] > m[i - 1] and m[i] >= m[i + 1]:
            raw.append((i, float(m[i]), 1))
        elif m[i] < m[i - 1] and m[i] <= m[i + 1]:
            raw.append((i, float(m[i]), -1))
    # Merge consecutive same-sign extrema by keeping the most extreme point
    alt = []
    for pt in raw:
        if not alt or alt[-1][2] != pt[2]:
            alt.append(pt)
        else:
            if (pt[2] == 1 and pt[1] > alt[-1][1]) or (pt[2] == -1 and pt[1] < alt[-1][1]):
                alt[-1] = pt
    return alt


def detect_window_lo(ohlc: np.ndarray, w0: int, bandwidths=(1.8, 3.0)):
    """Detect Lo et al. (2000) patterns in a 128-bar window across multi-scale kernel bandwidths."""
    close = ohlc[:, 3].astype(np.float64)
    bar_range = max(float((ohlc[:, 1] - ohlc[:, 2]).mean()), 1e-12)
    W = len(close)
    out = {"start": [], "end": [], "cls": [], "score": []}

    def add(st_i, en_i, cls_id, sc):
        span = en_i - st_i + 1
        if 10 <= span <= 115 and st_i > 0 and en_i < W - 1:
            out["start"].append(float(w0 + st_i))
            out["end"].append(float(w0 + en_i))
            out["cls"].append(int(cls_id))
            out["score"].append(float(np.clip(sc, 0.05, 0.99)))

    for h in bandwidths:
        m = nadaraya_watson_smooth(close, h=h)
        ext = find_alternating_extrema(m)
        n = len(ext)

        # 3-point patterns: V-top (min-max-min) and V-bottom (max-min-max)
        for i in range(n - 2):
            (t1, e1, s1), (t2, e2, s2), (t3, e3, s3) = ext[i:i + 3]
            prom_l = abs(e2 - e1) / bar_range
            prom_r = abs(e2 - e3) / bar_range
            prom = min(prom_l, prom_r)
            if prom >= 2.5 and (t3 - t1) <= 60:
                sym = 1.0 - abs(prom_l - prom_r) / (prom_l + prom_r + 1e-9)
                sc = 0.2 + 0.5 * min(prom / 10.0, 1.0) * sym
                if s2 == 1:
                    add(t1, t3, 0, sc)  # V-top
                else:
                    add(t1, t3, 1, sc)  # V-bottom

        # 4-point patterns: Double Top / Double Bottom (Lo et al. 1.5% / ATR-scaled peak similarity)
        for i in range(n - 3):
            (t1, e1, s1), (t2, e2, s2), (t3, e3, s3), (t4, e4, s4) = ext[i:i + 4]
            if s1 == 1 and s2 == -1 and s3 == 1 and s4 == -1:
                height = max(e1, e3) - e2
                if height >= 2.0 * bar_range and abs(e1 - e3) <= 0.25 * height and e4 <= e2 + 0.35 * height:
                    sim = 1.0 - abs(e1 - e3) / (height + 1e-9)
                    add(t1, t4, 2, 0.25 + 0.65 * sim)  # Double top
            elif s1 == -1 and s2 == 1 and s3 == -1 and s4 == 1:
                height = e2 - min(e1, e3)
                if height >= 2.0 * bar_range and abs(e1 - e3) <= 0.25 * height and e4 >= e2 - 0.35 * height:
                    sim = 1.0 - abs(e1 - e3) / (height + 1e-9)
                    add(t1, t4, 3, 0.25 + 0.65 * sim)  # Double bottom

        # 5-point patterns: Head & Shoulders, Inverse H&S, Triple Top, Triple Bottom (Lo et al. Table I)
        for i in range(n - 4):
            (t1, e1, s1), (t2, e2, s2), (t3, e3, s3), (t4, e4, s4), (t5, e5, s5) = ext[i:i + 5]
            if s1 == 1 and s3 == 1 and s5 == 1:
                neck = 0.5 * (e2 + e4)
                height = e3 - neck
                if height >= 2.0 * bar_range and abs(e2 - e4) <= 0.35 * height:
                    # Head & Shoulders: E3 > E1 and E3 > E5, shoulders within 25% of height
                    if e3 > e1 + 0.15 * height and e3 > e5 + 0.15 * height and abs(e1 - e5) <= 0.35 * height:
                        sym = 1.0 - abs(e1 - e5) / (height + 1e-9)
                        add(t1, t5, 6, 0.30 + 0.65 * max(sym, 0.0))  # H&S
                    # Triple Top: E1, E3, E5 roughly equal
                    elif max(e1, e3, e5) - min(e1, e3, e5) <= 0.25 * height:
                        sim = 1.0 - (max(e1, e3, e5) - min(e1, e3, e5)) / (height + 1e-9)
                        add(t1, t5, 4, 0.25 + 0.65 * max(sim, 0.0))  # Triple top
            elif s1 == -1 and s3 == -1 and s5 == -1:
                neck = 0.5 * (e2 + e4)
                height = neck - e3
                if height >= 2.0 * bar_range and abs(e2 - e4) <= 0.35 * height:
                    # Inverse H&S: E3 < E1 and E3 < E5
                    if e3 < e1 - 0.15 * height and e3 < e5 - 0.15 * height and abs(e1 - e5) <= 0.35 * height:
                        sym = 1.0 - abs(e1 - e5) / (height + 1e-9)
                        add(t1, t5, 7, 0.30 + 0.65 * max(sym, 0.0))  # Inverse H&S
                    # Triple Bottom: E1, E3, E5 roughly equal
                    elif max(e1, e3, e5) - min(e1, e3, e5) <= 0.25 * height:
                        sim = 1.0 - (max(e1, e3, e5) - min(e1, e3, e5)) / (height + 1e-9)
                        add(t1, t5, 5, 0.25 + 0.65 * max(sim, 0.0))  # Triple bottom

    return {
        "start": np.array(out["start"], float),
        "end": np.array(out["end"], float),
        "cls": np.array(out["cls"], int),
        "score": np.array(out["score"], float),
    }


def make_lo_predictor(ds: WindowDataset, stride: int = 16):
    def predict(key):
        s = ds.series[key]
        lo, hi = s.seg[ds.split]
        wins = list(range(lo, hi - ds.W + 1, stride))
        if wins and wins[-1] + ds.W < hi:
            wins.append(hi - ds.W)
        parts = [detect_window_lo(s.ohlc[w:w + ds.W], w) for w in wins]
        parts = [p for p in parts if len(p["score"]) > 0]
        if not parts:
            return {"start": np.zeros(0), "end": np.zeros(0), "cls": np.zeros(0, int), "score": np.zeros(0)}
        det = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        return nms_1d(det, 0.5)
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--split", default="test", choices=["val", "test"])
    ap.add_argument("--out", default="results/phase2/lo2000_test_metrics.json")
    a = ap.parse_args()

    ds = WindowDataset(a.raw, "labels", 128, a.split)
    pred = make_lo_predictor(ds, stride=16)
    t0 = time.time()
    m = evaluate(None, ds, predict_fn=pred)
    m["eval_seconds"] = round(time.time() - t0, 2)
    ps = m.pop("per_series_iou50")
    m["AP50_bootstrap"] = dict(zip(("point", "ci_low", "ci_high"), bootstrap_ap50(ps)))
    m["split"] = a.split
    m["method"] = "Lo et al. (2000) Nadaraya-Watson kernel smoothing"

    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(m, indent=2))
    print("Lo et al. (2000):", json.dumps({k: v for k, v in m.items() if k != "ap_per_class"}, indent=2), flush=True)
    print(json.dumps(m["ap_per_class"], indent=2), flush=True)


if __name__ == "__main__":
    main()
