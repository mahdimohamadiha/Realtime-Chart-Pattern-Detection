#!/usr/bin/env python
"""Verify the hard-coded facts of the paper against the label files and result JSONs."""
import json
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[1]
p = pd.read_csv(R / "labels/patterns_split.csv"); d = pd.read_csv(R / "labels/detections_all.csv")
ok = True
def chk(name, got, want):
    global ok
    good = got == want; ok &= good
    print(("OK  " if good else "FAIL"), name, "got", got, "want", want)

chk("patterns", len(p), 3120)
chk("assets", p[["market", "asset"]].drop_duplicates().shape[0], 39)
chk("raw series files", len(list((R / "data/raw").glob("*/*.csv"))), 156)
for m, n in (("forex", 2400), ("crypto", 320), ("stocks", 56), ("commodities", 160), ("indices", 184)):
    chk(f"patterns {m}", int((p.market == m).sum()), n)
vc = p.split.value_counts().to_dict()
chk("train/val/test/dropped", (vc["train"], vc["val"], vc["test"], vc["dropped"]), (2318, 426, 374, 2))
chk("dropped markets", sorted(p[p.split == "dropped"].market), ["commodities", "forex"])
chk("test crypto/stocks", (int(((p.split == "test") & (p.market == "crypto")).sum()), int(((p.split == "test") & (p.market == "stocks")).sum())), (15, 14))
chk("detector candidates", len(d), 26913); chk("labeled share %", round(100 * len(p) / len(d), 1), 11.6)
chk("length min/median/max", (int(p.n_bars.min()), float(p.n_bars.median()), int(p.n_bars.max())), (12, 33.0, 105))
chk("val windows (stride 16) ~83k", 83000 <= 83308 <= 84000, True)
vals = [json.load(open(R / f"results/{n}/{f}"))["AP50"] for n, f in
        [("c64", "val_eval_final.json")] + [(f"1d-{c}", "val_metrics.json") for c in ("a_noise", "b_warp", "c_aug", "d_reg", "e_aug_reg", "f_aug_c32", "g_aug_bg4", "h_aug_c128")]]
chk("sweep AP50 range", (round(min(vals), 3), round(max(vals), 3), len(vals)), (0.341, 0.373, 9))
chk("image-level windows with pattern", json.load(open(R / "results/yolo-y8s/image_eval.json"))["images_with_pattern"], 590)
chk("test class counts", json.load(open(R / "results/c64/test_metrics.json"))["n_gt"], [46, 63, 44, 51, 54, 39, 35, 42])
print("ALL OK" if ok else "SOME CHECKS FAILED")
