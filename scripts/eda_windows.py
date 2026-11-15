#!/usr/bin/env python
"""EDA of the windowed dataset: window counts, positives per window, ignore share, example plots."""
import argparse, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.dataset import WindowDataset  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--window", type=int, default=128)
    ap.add_argument("--stride", type=int, default=16); ap.add_argument("--plots", type=int, default=6)
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    lines = [f"# Windowed dataset EDA (W={a.window}, stride={a.stride})\n",
             "| split | sliding windows | with >=1 pattern | patterns/window (mean, those >0) | ignored heatmap share | pattern windows (1 per pattern) |",
             "|---|---|---|---|---|---|"]
    examples = None
    for split in ("train", "val", "test"):
        ds = WindowDataset(a.raw, "labels", a.window, split)
        wins = ds.sliding(a.stride)
        npos, ign, ncls = [], [], np.zeros(8, int)
        for k, w in wins[::max(1, len(wins) // 4000)]:          # subsample for speed
            s = ds.get(k, w)
            p = int(s["reg_mask"].sum()); npos.append(p); ign.append(1 - s["hm_mask"].mean())
            ncls += (s["heatmap"].max(1) == 1.0).astype(int)
        npos = np.array(npos)
        pw = ds.pattern_windows(rng)
        lines.append(f"| {split} | {len(wins):,} | {np.mean(npos > 0):.1%} | {npos.mean():.2f}, {npos[npos > 0].mean():.2f} | "
                     f"{np.mean(ign):.1%} | {len(pw):,} |")
        if split == "train":
            examples = (ds, pw)
    lines += ["\nSliding windows are mostly background; training batches must oversample `pattern windows` "
              "(random position, pattern fully inside) next to random sliding windows.\n"]
    Path("reports/windows_eda.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

    if a.plots:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        ds, pw = examples
        sel = [pw[i] for i in rng.choice(len(pw), a.plots, replace=False)]
        fig, ax = plt.subplots(a.plots, 1, figsize=(10, 2.2 * a.plots), sharex=True)
        for axx, (k, w) in zip(ax, sel):
            s = ds.get(k, w); x = s["x"]; t = np.arange(a.window)
            for i in range(a.window):
                axx.plot([i, i], [x[2, i], x[1, i]], "k", lw=.6)
                axx.plot([i, i], [x[0, i], x[3, i]], "tab:green" if x[3, i] >= x[0, i] else "tab:red", lw=2.5)
            for c in range(8):
                if s["heatmap"][c].max() == 1.0:
                    i = int(s["heatmap"][c].argmax()); wd = np.exp(s["logw"][i]); ctr = i + s["offset"][i]
                    axx.axvspan(ctr - wd / 2, ctr + wd / 2, alpha=.15, color="tab:blue")
                    axx.set_title(f"{k[1]} {k[2]}  class {CLASSES[c + 1][1]}  width={wd:.0f}", fontsize=8)
        fig.tight_layout(); fig.savefig("reports/windows_examples.png", dpi=90)
        print("saved reports/windows_examples.png")


if __name__ == "__main__":
    main()
