#!/usr/bin/env python
"""Draw detections of reports/diagnosis/detections.csv on the raw candles (validation split).

    python scripts/plot_detections.py --cat isolated --top 36 --out reports/diagnosis/top_isolated.png
"""
import argparse, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES, MARKETS  # noqa: E402
from rtcpd.io import raw_path, read_ohlc  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--det", default="reports/diagnosis/detections.csv"); ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--cat", default="isolated"); ap.add_argument("--top", type=int, default=36)
    ap.add_argument("--min-score", type=float, default=0.0); ap.add_argument("--random", action="store_true")
    ap.add_argument("--cols", type=int, default=6); ap.add_argument("--pad", type=int, default=25)
    ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    d = pd.read_csv(a.det); d = d[(d.cat == a.cat) & (d.score >= a.min_score)]
    d = d.sample(min(a.top, len(d)), random_state=a.seed) if a.random else d.sort_values("score", ascending=False).head(a.top)
    rows = int(np.ceil(len(d) / a.cols)); fig, axs = plt.subplots(rows, a.cols, figsize=(3.0 * a.cols, 2.4 * rows))
    cache = {}
    for ax, r in zip(np.array(axs).ravel(), d.itertuples()):
        k = (r.market, r.asset, r.tf)
        if k not in cache:
            cache[k] = read_ohlc(raw_path(a.raw, MARKETS[r.market], r.asset, r.tf))
        o = cache[k][["Open", "High", "Low", "Close"]].to_numpy(float)
        lo, hi = max(0, r.start_bar - a.pad), min(len(o), r.end_bar + 1 + a.pad)
        for i in range(lo, hi):
            op, h, l, c = o[i]; col = "#2da44e" if c >= op else "#d1242f"
            ax.plot([i, i], [l, h], color=col, lw=0.6); ax.add_patch(Rectangle((i - 0.35, min(op, c)), 0.7, max(abs(c - op), 1e-9), color=col))
        ylo, yhi = o[lo:hi, 2].min(), o[lo:hi, 1].max()
        ax.add_patch(Rectangle((r.start_bar - 0.5, ylo), r.end_bar - r.start_bar + 1, yhi - ylo, fill=True, alpha=0.12, color="#0969da", lw=0))
        ax.axvline(r.start_bar - 0.5, color="#0969da", lw=0.8); ax.axvline(r.end_bar + 0.5, color="#0969da", lw=0.8)
        ax.set_title(f"{CLASSES[r.cls][1]} {r.score:.2f}  {r.asset} {r.tf}", fontsize=7); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(lo - 1, hi)
    for ax in np.array(axs).ravel()[len(d):]:
        ax.axis("off")
    plt.tight_layout(); Path(a.out).parent.mkdir(parents=True, exist_ok=True); plt.savefig(a.out, dpi=110); print("saved", a.out, len(d))


if __name__ == "__main__":
    main()
