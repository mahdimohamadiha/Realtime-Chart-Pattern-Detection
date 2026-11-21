#!/usr/bin/env python
"""Materialise the dataset folders from the imported sources and the chronological split (run after import_source_datasets.py).

    python scripts/make_dataset_folders.py

Writes
  dataset/train/{images,csv}/<class_dir>/   hand-selected patterns of the TRAIN segment   (kept as in the benchmark, 2,318)
  dataset/val/{images,csv}/<class_dir>/     hand-selected patterns of the VAL segment     (kept as in the benchmark, 426)
  dataset/test/{reviewer_1,reviewer_2,adjudicator,gold}/{images,csv}/   EMPTY (filled by the reviewers, see dataset/README.md)
  dataset/manifests/trainval.csv            one row per train/val pattern (+ image / csv paths)
  dataset/manifests/legacy_test.csv         the 374 patterns of the old test segment (NOT test any more; they are only part of the pool)
  dataset/manifests/test_pool.csv           every detector candidate in the test segment, with original image / csv paths
The old test patterns are not copied to a test folder: the new test set is chosen by the reviewers from the pool.
"""
import argparse, shutil, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.review import EMBARGO_BARS, build_pool  # noqa: E402

D = ROOT / "dataset"


def src_paths(market: str, cid: int, fname: str, selected: bool):
    folder, key, _ = CLASSES[cid]
    base = D / "source" / market
    if selected:
        return base / "selected_dataset" / "images" / folder / f"{fname}.png", base / "selected_dataset" / "csv" / folder / f"{fname}.csv"
    return base / "output" / f"{key}_patterns" / f"{fname}.png", base / "output" / f"{key}_patterns_csv" / f"{fname}.csv"


def rel(p: Path) -> str:
    return p.relative_to(D).as_posix()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=str(ROOT / "labels"))
    ap.add_argument("--embargo-bars", type=int, default=EMBARGO_BARS)
    a = ap.parse_args()
    L = Path(a.labels)
    pats = pd.read_csv(L / "patterns_split.csv", parse_dates=["start_ts", "end_ts"])
    cut = pd.read_csv(L / "split_cutoffs.csv", parse_dates=["val_start", "test_start"])
    (D / "manifests").mkdir(exist_ok=True)

    # ---- train / val: copy the selected images + CSVs unchanged
    rows = []
    for split in ("train", "val"):
        for r in pats[pats["split"] == split].itertuples():
            img, csv = src_paths(r.market, r.class_id, r.file_name, True)
            folder = CLASSES[r.class_id][0]
            di, dc = D / split / "images" / folder / img.name, D / split / "csv" / folder / csv.name
            for s, d in ((img, di), (csv, dc)):
                if not s.is_file():
                    sys.exit(f"missing source file: {s}")
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)
            rows.append({"split": split, "market": r.market, "asset": r.asset, "tf": r.tf, "class_id": r.class_id,
                         "class_dir": folder, "file_name": r.file_name, "start_ts": r.start_ts, "end_ts": r.end_ts,
                         "n_bars": r.n_bars, "price_lo": r.price_lo, "price_hi": r.price_hi, "score": r.score,
                         "image": rel(di), "csv": rel(dc)})
    tv = pd.DataFrame(rows)
    tv.to_csv(D / "manifests" / "trainval.csv", index=False)
    print("train/val copied:", tv["split"].value_counts().to_dict())

    # ---- legacy test (reference only)
    lt = pats[pats["split"].isin(["test", "dropped"])].copy()
    lt["class_dir"] = lt["class_id"].map(lambda i: CLASSES[i][0])
    lt["image"] = [rel(src_paths(m, c, f, True)[0]) for m, c, f in zip(lt["market"], lt["class_id"], lt["file_name"])]
    lt["csv"] = [rel(src_paths(m, c, f, True)[1]) for m, c, f in zip(lt["market"], lt["class_id"], lt["file_name"])]
    lt.to_csv(D / "manifests" / "legacy_test.csv", index=False)

    # ---- pool: every detector candidate (selected or not) with its own exported CSV span
    dets = pd.read_csv(L / "detections_all.csv", parse_dates=["start_ts", "end_ts"])
    sel_keys = set(zip(pats["class_id"], pats["file_name"]))
    recs, miss, span_diff = [], 0, 0
    for r in dets.itertuples():
        selected = (r.class_id, r.file_name) in sel_keys
        img, csv = src_paths(r.market, r.class_id, r.file_name, False)
        if not (img.is_file() and csv.is_file()):
            miss += 1; continue
        b = pd.read_csv(csv, usecols=lambda c: c in ("Datetime", "Time", "High", "Low"))
        t = pd.to_datetime(b.iloc[:, 0])
        span_diff += int(t.iloc[0] != r.start_ts or t.iloc[-1] != r.end_ts)
        recs.append({"market": r.market, "asset": r.asset, "tf": r.tf, "class_id": r.class_id, "file_name": r.file_name,
                     "start_ts": t.iloc[0], "end_ts": t.iloc[-1], "n_bars": len(b),
                     "price_lo": float(b["Low"].min()), "price_hi": float(b["High"].max()),
                     "image": rel(img), "csv": rel(csv)})
    cands = pd.DataFrame(recs)
    print(f"candidates: {len(cands)} readable, {miss} without image/csv, {span_diff} whose CSV span differs from the detector span")
    dup = cands.duplicated(["class_id", "file_name"]).sum()
    if dup:
        sys.exit(f"(class_id, file_name) is not unique across markets: {dup} duplicates")
    pool = build_pool(cands, cut, pats, a.embargo_bars)
    pool.to_csv(D / "manifests" / "test_pool.csv", index=False)
    print(f"test pool: {len(pool)} candidates ({int(pool['legacy_selected'].sum())} legacy-selected, "
          f"{int(pool['in_embargo'].sum())} in the {a.embargo_bars}-bar embargo)")

    # ---- empty test folders
    for who in ("reviewer_1", "reviewer_2", "adjudicator", "gold"):
        for sub in ("images", "csv"):
            p = D / "test" / who / sub
            p.mkdir(parents=True, exist_ok=True)
            (p / ".gitkeep").touch()


if __name__ == "__main__":
    main()
