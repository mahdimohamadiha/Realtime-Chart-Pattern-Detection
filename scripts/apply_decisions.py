#!/usr/bin/env python
"""Turn the decision CSVs exported by review.html into dataset/test/<reviewer>/ and a complete decision log.

    python scripts/apply_decisions.py --reviewer reviewer_1 decisions_reviewer_1_pilot.csv decisions_reviewer_1_main.csv
    python scripts/apply_decisions.py --reviewer adjudicator decisions_adjudicator_adjudication.csv

Accepted items are copied (image + csv, original names) into dataset/test/<reviewer>/{images,csv}/<class_dir>/ - the same layout that
review_check.py validates. EVERY decision (accept and reject) is written to dataset/manifests/reviews/<reviewer>_decisions.csv, so
the set of items a reviewer has seen is known and agreement can be computed on the items both have judged.
"""
import argparse, shutil, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "dataset"
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.constants import CLASSES  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer", required=True, choices=["reviewer_1", "reviewer_2", "adjudicator"])
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    keys = pd.concat([pd.read_csv(f) for f in (D / "manifests" / "reviews").glob("key_*.csv")], ignore_index=True)
    if keys["id"].duplicated().any():
        sys.exit("duplicate ids in the key files")
    pool = pd.read_csv(D / "manifests" / "test_pool.csv")
    dec = pd.concat([pd.read_csv(f, dtype=str) for f in a.files], ignore_index=True)
    bad = dec[~dec["decision"].isin(["accept", "reject"])]
    if len(bad):
        sys.exit(f"{len(bad)} rows with an invalid decision value")
    dec = dec.drop_duplicates("id", keep="last")
    m = dec.merge(keys, on="id", how="left", suffixes=("", "_key"))
    if m["class_id"].isna().any():
        sys.exit("unknown ids: " + ", ".join(m.loc[m["class_id"].isna(), "id"].head(10)))
    m["class_id"] = m["class_id"].astype(int)
    m = m.merge(pool[["class_id", "file_name", "class_dir", "image", "csv"]], on=["class_id", "file_name"], how="left")

    log_path = D / "manifests" / "reviews" / f"{a.reviewer}_decisions.csv"
    old = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame()
    new = m[["id", "class_id", "file_name", "decision", "set"]].copy()
    log = pd.concat([old, new], ignore_index=True).drop_duplicates("id", keep="last")
    log.to_csv(log_path, index=False)

    dst = D / "test" / a.reviewer
    n = 0
    for r in log[log["decision"] == "accept"].merge(pool, on=["class_id", "file_name"]).itertuples():
        for col, sub in (("image", "images"), ("csv", "csv")):
            s = D / getattr(r, col)
            d = dst / sub / r.class_dir / s.name
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d); n += 1
    print(f"{a.reviewer}: {len(new)} decisions read, log has {len(log)} ({(log['decision'] == 'accept').sum()} accepted); {n} files in {dst}")


if __name__ == "__main__":
    main()
