#!/usr/bin/env python
"""Aggregate the hand-selected patterns of both source repos into ONE label table on the raw series.

    python scripts/aggregate_labels.py --forex-repo PATH --multi-repo PATH --raw data/raw

Writes labels/patterns.csv (the labels) and labels/detections_all.csv (every detector hit, only used as
ignore regions - never as labels). Every label is checked against the raw series; mismatches are listed.
"""
import argparse, sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.labels import collect_detections, collect_selected, verify_against_raw  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forex-repo", required=True, help="clone of Financial-Chart-Pattern-Dataset-Generation-Extended")
    ap.add_argument("--multi-repo", required=True, help="clone of Chart-Pattern-Dataset-Generation-Multi-Marke")
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="labels")
    ap.add_argument("--no-verify", action="store_true")
    a = ap.parse_args()
    fx, mm = Path(a.forex_repo), Path(a.multi_repo)

    sources = [("forex", fx / "selected_dataset", fx / "output", "forex_repo"),
               ("crypto", mm / "selected_dataset", mm / "output", "multi_repo")]
    sources += [(m, mm / "markets" / m / "selected_dataset", mm / "markets" / m / "output", "multi_repo")
                for m in ("stocks", "commodities", "indices")]

    sel, det = [], []
    for market, sdir, odir, src in sources:
        s = collect_selected(sdir, market, src); sel.append(s)
        d = collect_detections(odir, market); det.append(d)
        print(f"{market:12s} selected={len(s):5d}  detections={len(d):6d}")
    labels = pd.concat(sel, ignore_index=True)
    dets = pd.concat(det, ignore_index=True)

    if not a.no_verify:
        labels = verify_against_raw(labels, a.raw)
        bad = labels[~labels["found"] | ~labels["price_ok"]]
        print(f"verified: found={labels['found'].mean():.4%}  price_ok={labels['price_ok'].mean():.4%}  mismatches={len(bad)}")
        if len(bad):
            print(bad[["market", "asset", "tf", "file_name", "found", "price_ok"]].head(20).to_string())

    out = Path(a.out); out.mkdir(exist_ok=True)
    labels.sort_values(["market", "asset", "tf", "start_ts"]).to_csv(out / "patterns.csv", index=False)
    dets.sort_values(["market", "asset", "tf", "start_ts"]).to_csv(out / "detections_all.csv", index=False)
    print(labels.groupby(["market", "class_id"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
