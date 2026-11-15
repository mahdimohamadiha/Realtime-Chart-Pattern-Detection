#!/usr/bin/env python
"""Chronological 70 / 15 / 15 split per asset (all timeframes of an asset share the same cut times).

    python scripts/make_split.py --raw data/raw [--train 0.70 --val 0.15] [--range intersection|union]

Reads labels/patterns.csv + labels/detections_all.csv, writes
  labels/split_cutoffs.csv   cut times per asset
  labels/patterns_split.csv  labels with column `split` (train|val|test|dropped)
  labels/ignore_regions.csv  unselected detector hits with `split` (windows touching them are not background)
  reports/split_report.md
"""
import argparse, sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.split import asset_cutoffs, assign_split  # noqa: E402


def md(df):
    cols = list(df.columns); rows = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--labels", default="labels")
    ap.add_argument("--train", type=float, default=0.70); ap.add_argument("--val", type=float, default=0.15)
    ap.add_argument("--range", dest="mode", default="intersection", choices=["intersection", "union"])
    a = ap.parse_args()
    L = Path(a.labels)
    pats = pd.read_csv(L / "patterns.csv", parse_dates=["start_ts", "end_ts"])
    dets = pd.read_csv(L / "detections_all.csv", parse_dates=["start_ts", "end_ts"])

    series = pats[["market", "asset", "tf"]].drop_duplicates()
    cut = asset_cutoffs(a.raw, series, a.train, a.val, a.mode)
    cut.to_csv(L / "split_cutoffs.csv", index=False)

    pats["split"] = assign_split(pats, cut)
    selected = set(zip(pats["market"], pats["file_name"], pats["class_id"]))
    dets["selected"] = [k in selected for k in zip(dets["market"], dets["file_name"], dets["class_id"])]
    ign = dets[~dets["selected"]].copy()
    ign["split"] = assign_split(ign, cut)
    pats.to_csv(L / "patterns_split.csv", index=False)
    ign.drop(columns="selected").to_csv(L / "ignore_regions.csv", index=False)

    order = ["train", "val", "test", "dropped"]
    byc = pats.assign(cls=pats.class_id.map(lambda i: CLASSES[i][1])).pivot_table(
        index="cls", columns="split", values="file_name", aggfunc="count", fill_value=0)
    byc = byc.reindex(columns=[c for c in order if c in byc]).reset_index()
    bym = pats.pivot_table(index="market", columns="split", values="file_name", aggfunc="count", fill_value=0)
    bym = bym.reindex(columns=[c for c in order if c in bym]).reset_index()
    bytf = pats.pivot_table(index="tf", columns="split", values="file_name", aggfunc="count", fill_value=0)
    bytf = bytf.reindex(columns=[c for c in order if c in bytf]).reset_index()
    ign_n = ign["split"].value_counts().reindex(order, fill_value=0).to_frame("unselected detections").T.reset_index(drop=True)

    kept = pats[pats.split.isin(["train", "val", "test"])]
    rep = [f"# Split report\n\nChronological split per asset: train {a.train:.0%} / val {a.val:.0%} / test {1-a.train-a.val:.0%}, "
           f"range mode `{a.mode}`. All timeframes of one asset use the same cut times. A pattern whose box crosses a cut is `dropped`.\n",
           f"Patterns: {len(pats)} total, {len(kept)} used, {int((pats.split=='dropped').sum())} dropped "
           f"({(pats.split=='dropped').mean():.1%}).\n",
           "## By class\n", md(byc), "\n## By market\n", md(bym), "\n## By timeframe\n", md(bytf),
           "\n## Unselected detector hits (ignore regions)\n", md(ign_n), "\n## Cut times per asset\n", md(cut.round({}).astype(str))]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/split_report.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep[:2])); print(byc.to_string(index=False)); print(bym.to_string(index=False))


if __name__ == "__main__":
    main()
