#!/usr/bin/env python
"""Figures for the paper: Fig. 1 (pipeline schematic) and Fig. 2 (example detections of the 1D model on val windows)."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.dataset import WindowDataset, normalize_window  # noqa: E402
from rtcpd.decode import decode_batch  # noqa: E402
from rtcpd.metrics import predict_series  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402

from matplotlib import font_manager
for _f in ("/root/.fonts/times.ttf", str(Path.home() / ".fonts" / "times.ttf")):
    if Path(_f).exists():
        font_manager.fontManager.addfont(_f); break
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 7, "axes.linewidth": 0.5})
OUT = Path(__file__).resolve().parent / "figures"
SHORT = ["V-Top", "V-Bottom", "Double Top", "Double Bottom", "Triple Top", "Triple Bottom", "H&S", "Inv. H&S"]


def fig1():
    fig, ax = plt.subplots(figsize=(3.45, 3.25)); ax.set_xlim(0, 10); ax.set_ylim(0, 13.2); ax.axis("off")
    def box(x, y, w, h, text, fc="#f2f2f2"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fc, ec="black", lw=0.6))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.6, linespacing=1.15)
    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7, lw=0.6, color="black"))
    box(0.4, 11.0, 9.2, 1.9, "Raw OHLC series: 39 assets, 4 timeframes\n(156 series, 5 markets)")
    box(0.4, 8.6, 9.2, 1.9, "3,120 hand-selected pattern instances\nlocated on the raw series (8 classes)")
    box(0.4, 6.2, 9.2, 1.9, "Chronological split per asset\ntrain 70% | validation 15% | test 15%")
    box(0.4, 3.9, 9.2, 1.7, "128-bar windows (sliding, stride 16)")
    box(0.2, 1.3, 4.5, 2.0, "1D CenterNet-style\ndetector on OHLC", "#dfe9f5")
    box(5.3, 1.3, 4.5, 2.0, "Candlestick image\n+ YOLOv8s", "#f7e6d5")
    for y0, y1 in ((11.0, 10.5), (8.6, 8.1), (6.2, 5.6)):
        arrow(5, y0, 5, y1 + 0.0)
    arrow(3.2, 3.9, 2.5, 3.3); arrow(6.8, 3.9, 7.5, 3.3)
    box(0.4, -0.9, 9.2, 1.6, "Boxes (class, start, end, score) -> NMS -> time-IoU AP", "#ffffff")
    arrow(2.5, 1.3, 3.4, 0.7); arrow(7.5, 1.3, 6.6, 0.7)
    ax.set_ylim(-1.1, 13.2)
    fig.savefig(OUT / "fig1_pipeline.png", dpi=300, bbox_inches="tight", pad_inches=0.02); plt.close(fig)


def candles(ax, ohlc):
    for i, (o, h, l, c) in enumerate(ohlc):
        col = "#1a7f37" if c >= o else "#c62828"
        ax.plot([i, i], [l, h], color="black", lw=0.4, zorder=2)
        ax.add_patch(Rectangle((i - 0.32, min(o, c)), 0.64, max(abs(c - o), 1e-12), fc=col, ec="black", lw=0.25, zorder=3))


def fig2(seed=7, n=3, thr=0.3):
    ck = torch.load(ROOT / "results/c64/best.pt", map_location="cpu")
    model = PatternNet(ch=ck["args"]["channels"]); model.load_state_dict(ck["model"]); model.eval()
    ds = WindowDataset(ROOT / "data/raw", ROOT / "labels", 128, "val")
    rng = np.random.default_rng(seed); wins = ds.pattern_windows(rng); rng.shuffle(wins)
    fig, axes = plt.subplots(n, 1, figsize=(3.45, 3.35), sharex=True)
    for ax, (key, w0) in zip(axes, wins[:n]):
        s = ds.series[key]; ohlc = s.ohlc[w0:w0 + 128]
        candles(ax, ohlc)
        full = predict_series(model, ds, key, stride=16, thr=0.05)           # the real pipeline: sliding windows + merging
        keep = (full["score"] >= thr) & (full["end"] >= w0) & (full["start"] < w0 + 128)
        det = {k: (v[keep] - (w0 if k in ("start", "end") else 0)) for k, v in full.items()}
        lo, hi = ohlc[:, 2].min(), ohlc[:, 1].max(); rng_ = hi - lo
        ax.set_ylim(lo - 0.28 * rng_, hi + 0.36 * rng_)
        # both kinds of box use the SAME vertical rule: price range (lowest low, highest high) of the bars inside the time span
        for k, ((b0, b1, c), sp) in enumerate(zip(s.boxes, s.box_split)):
            if sp == "val" and b0 >= w0 and b1 < w0 + 128:
                plo, phi = s.box_prices[k]
                ax.add_patch(Rectangle((b0 - w0 - 0.5, plo), b1 - b0 + 1, phi - plo, fc="#2e7d32", alpha=0.16, ec="#1b5e20", lw=0.6, zorder=1))
                ax.text((b0 + b1) / 2 - w0, plo - 0.03 * rng_, "ground truth: " + SHORT[c], ha="center", va="top", fontsize=5.6, color="#1b5e20")
        for j, (st, en, c, sc) in enumerate(zip(det["start"], det["end"], det["cls"], det["score"])):
            i0, i1 = max(int(round(st)), 0), min(int(round(en)), 127)
            blo, bhi = ohlc[i0:i1 + 1, 2].min(), ohlc[i0:i1 + 1, 1].max()
            ax.add_patch(Rectangle((st - 0.5, blo), en - st + 1, bhi - blo, fill=False, ec="#1565c0", lw=0.7, ls="--", zorder=4))
            ax.text((st + en) / 2, bhi + (0.03 + 0.12 * (j % 2)) * rng_, f"{SHORT[c]} {sc:.2f}", ha="center", va="bottom", fontsize=5.6, color="#0d47a1")
        ax.set_yticks([]); ax.set_xlim(-1, 128); ax.tick_params(axis="x", labelsize=6, length=2)
        ax.set_ylabel(f"{key[1]} {key[2]}", fontsize=6)
        for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    axes[-1].set_xlabel("Bar index within the window", fontsize=6.5)
    fig.tight_layout(pad=0.3, h_pad=0.4)
    fig.savefig(OUT / "fig2_examples.png", dpi=300, bbox_inches="tight", pad_inches=0.02); plt.close(fig)


def fig_arch():
    fig, ax = plt.subplots(figsize=(3.45, 1.55)); ax.set_xlim(0, 17.2); ax.set_ylim(0, 7.6); ax.axis("off")
    def box(x, y, w, h, text, fc="#f2f2f2", fs=6.2):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fc, ec="black", lw=0.6))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.15)
    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=6, lw=0.6, color="black"))
    box(0.1, 2.4, 2.6, 2.8, "Input\n4 x 128\n(O, H, L, C)")
    box(3.4, 2.4, 2.2, 2.8, "Conv\nstem\nk = 3")
    box(6.0, 1.2, 5.0, 5.2, "8 residual blocks\nkernel 5, 64 channels\ndilations\n1, 2, 4, 8, 16, 1, 2, 4", "#dfe9f5", fs=5.4)
    for x0, x1 in ((2.7, 3.4), (5.6, 6.0)):
        arrow(x0, 3.8, x1, 3.8)
    for y, t in ((5.2, "Class heat-map  8 x 128"), (3.0, "Log-width  1 x 128"), (0.8, "Center offset  1 x 128")):
        box(11.6, y, 5.5, 1.7, t, "#f7e6d5", fs=5.8); arrow(11.0, 3.8, 11.6, y + 0.85)
    fig.savefig(OUT / "fig_arch.png", dpi=300, bbox_inches="tight", pad_inches=0.02); plt.close(fig)


if __name__ == "__main__":
    fig1(); fig_arch(); fig2(); print("figures written to", OUT)
