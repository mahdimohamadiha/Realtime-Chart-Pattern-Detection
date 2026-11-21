#!/usr/bin/env python
"""Check the reviewer folders of the new test set and report agreement.

    python scripts/review_check.py                     # checks dataset/test/{reviewer_1,reviewer_2,adjudicator}
    python scripts/review_check.py --write-disagreements   # also writes dataset/manifests/disagreements.csv for the adjudicator

Exit code 1 if any folder has an error (item not in the test pool, in the embargo zone, CSV not matching, one file without
its mate, time overlap with a train/val pattern). Agreement counts every pool item that a reviewer did not copy as rejected,
so run it after both reviewers went through the WHOLE pool (manifests/test_pool.csv).
"""
import argparse, json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.review import agreement, check_folder, disagreements, judged_by_both  # noqa: E402

D = ROOT / "dataset"


def load(path, **kw):
    return pd.read_csv(path, parse_dates=["start_ts", "end_ts"], **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-dir", default=str(D / "test"))
    ap.add_argument("--write-disagreements", action="store_true")
    a = ap.parse_args()
    pool = load(D / "manifests" / "test_pool.csv")
    tv = load(D / "manifests" / "trainval.csv")
    t = Path(a.test_dir)

    reps = {n: check_folder(t / n, pool, tv, n) for n in ("reviewer_1", "reviewer_2", "adjudicator")}
    bad = False
    for n, r in reps.items():
        print(f"[{n}] valid items: {len(r.items)}  errors: {len(r.errors)}  warnings: {len(r.warnings)}")
        for e in r.errors[:50]:
            print("   ERROR  ", e)
        if len(r.errors) > 50:
            print(f"   ... {len(r.errors) - 50} more errors")
        for w in r.warnings:
            print("   warning", w)
        bad |= bool(r.errors)

    r1, r2 = reps["reviewer_1"].items, reps["reviewer_2"].items
    logs = [D / "manifests" / "reviews" / f"reviewer_{i}_decisions.csv" for i in (1, 2)]
    if all(p.exists() for p in logs):          # decision logs exist: compare only on the items both reviewers judged
        pool = judged_by_both(pool, *[pd.read_csv(p) for p in logs])
        print(f"decision logs found: agreement is computed on the {len(pool)} items judged by both reviewers")
    if len(r1) and len(r2):
        ag = agreement(r1, r2, pool)
        print("\nreviewer agreement over the eligible pool:")
        print(json.dumps({k: v for k, v in ag.items() if k != "per_class"}, indent=2))
        print(pd.DataFrame(ag["per_class"]).T.to_string())
        dis = disagreements(r1, r2, pool)
        print(f"\ndisagreements for the adjudicator: {len(dis)}")
        if a.write_disagreements:
            dis.to_csv(D / "manifests" / "disagreements.csv", index=False)
            print("written dataset/manifests/disagreements.csv")
        adj = reps["adjudicator"].items
        if len(adj):
            extra = len(adj) - len(adj.merge(dis, on=["class_id", "file_name"]))
            if extra:
                print(f"warning: {extra} adjudicator item(s) are not disagreements and are ignored for gold")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
