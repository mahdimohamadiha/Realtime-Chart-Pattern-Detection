#!/usr/bin/env python
"""Blind audit of model detections (validation split): are the high-confidence 'false positives' real patterns?

    python scripts/diagnose_fp.py                                   # writes reports/diagnosis/detections.csv first
    python scripts/make_audit_package.py --n 40 --out review_package/audit
    # the judge opens review.html, exports decisions_audit_audit.csv; then
    python scripts/analyze_audit.py decisions_audit_audit.csv

Four groups of --n random detections, mixed and shuffled (the judge never sees the group):
  tp            score >= 0.5, matches a labelled pattern            (control: should be accepted often)
  ignored       score >= 0.5, matches an unselected detector candidate
  isolated      score >= 0.5, no overlap with any labelled pattern or detector candidate   <- the suspicious 'false positives'
  low_isolated  0.1 <= score < 0.2, isolated                       (negative control: should be accepted rarely)
Each image is the detected time span as candles, labelled with the predicted class, in the style of the dataset images.
"""
import argparse, json, shutil, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.constants import CLASSES, MARKETS  # noqa: E402
from rtcpd.io import raw_path, read_ohlc  # noqa: E402


def render(o: np.ndarray, path: Path):
    fig = plt.figure(figsize=(2.24, 2.24), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    for i, (op, h, l, c) in enumerate(o):
        col = "#2da44e" if c >= op else "#d1242f"
        ax.plot([i, i], [l, h], color=col, lw=0.7); ax.add_patch(Rectangle((i - 0.35, min(op, c)), 0.7, max(abs(c - op), 1e-9 * max(1, abs(c))), color=col))
    pad = 0.03 * (o[:, 1].max() - o[:, 2].min() + 1e-12)
    ax.set_xlim(-1, len(o)); ax.set_ylim(o[:, 2].min() - pad, o[:, 1].max() + pad)
    fig.savefig(path); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--det", default="reports/diagnosis/detections.csv"); ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--n", type=int, default=40); ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default="review_package/audit"); ap.add_argument("--name", default="audit")
    a = ap.parse_args()
    d = pd.read_csv(a.det)
    groups = {"tp": d[(d.cat == "TP") & (d.score >= 0.5)], "ignored": d[(d.cat == "ignored") & (d.score >= 0.5)],
              "isolated": d[(d.cat == "isolated") & (d.score >= 0.5)],
              "low_isolated": d[(d.cat == "isolated") & (d.score >= 0.1) & (d.score < 0.2)]}
    sel = pd.concat([g.sample(min(a.n, len(g)), random_state=a.seed).assign(group=k) for k, g in groups.items()])
    sel = sel.sample(frac=1, random_state=a.seed).reset_index(drop=True)
    sel["id"] = [f"u{i:03d}" for i in range(len(sel))]
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    cache, items = {}, []
    for r in sel.itertuples():
        k = (r.market, r.asset, r.tf)
        if k not in cache:
            cache[k] = read_ohlc(raw_path(a.raw, MARKETS[r.market], r.asset, r.tf))[["Open", "High", "Low", "Close"]].to_numpy(float)
        render(cache[k][r.start_bar:r.end_bar + 1], out / "images" / f"{r.id}.png")
        items.append({"id": r.id, "cls": CLASSES[r.cls][0].split("_", 1)[1].replace("_", " "), "img": f"images/{r.id}.png"})
    (out / "items.js").write_text(f'const REVIEWER = "{a.name}";\nconst SETS = {json.dumps({a.name: items})};\n')
    shutil.copy2(ROOT / "tools" / "review_viewer.html", out / "review.html")
    key = Path("reports/diagnosis") / f"{a.name}_key.csv"
    sel[["id", "group", "market", "asset", "tf", "cls", "score", "start_ts", "end_ts"]].to_csv(key, index=False)
    print(f"{len(sel)} images in {out}; key (do not show the judge): {key}")


if __name__ == "__main__":
    main()
