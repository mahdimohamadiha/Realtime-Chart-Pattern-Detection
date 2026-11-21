#!/usr/bin/env python
"""Build the gold test set from the reviewer folders: both reviewers + adjudicated disagreements.

    python scripts/build_gold.py            # refuses to run if a reviewer folder has errors

Writes dataset/test/gold/{images,csv}/<class_dir>/ (copies), labels/gold_test.csv (one row per gold pattern with
decision = both_reviewers | adjudicator) and reports/gold_report.md (agreement, counts per class / market / timeframe).
"""
import argparse, shutil, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.review import agreement, build_gold, check_folder, judged_by_both  # noqa: E402

D = ROOT / "dataset"


def md(df):
    cols = list(df.columns); rows = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    return "\n".join(rows + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-dir", default=str(D / "test"))
    a = ap.parse_args()
    t = Path(a.test_dir)
    pool = pd.read_csv(D / "manifests" / "test_pool.csv", parse_dates=["start_ts", "end_ts"])
    tv = pd.read_csv(D / "manifests" / "trainval.csv", parse_dates=["start_ts", "end_ts"])
    reps = {n: check_folder(t / n, pool, tv, n) for n in ("reviewer_1", "reviewer_2", "adjudicator")}
    errs = [f"{n}: {e}" for n, r in reps.items() for e in r.errors]
    if errs:
        sys.exit("fix these first (python scripts/review_check.py):\n" + "\n".join(errs[:30]))
    r1, r2, adj = (reps[n].items for n in ("reviewer_1", "reviewer_2", "adjudicator"))
    if r1.empty or r2.empty:
        sys.exit("reviewer_1 and reviewer_2 must both contain items")

    gold = build_gold(r1, r2, adj, pool)
    g = t / "gold"
    for sub in ("images", "csv"):
        if (g / sub).exists():
            shutil.rmtree(g / sub)
        (g / sub).mkdir(parents=True)
        (g / sub / ".gitkeep").touch()
    for r in gold.itertuples():
        for col, sub in (("image", "images"), ("csv", "csv")):
            src = D / getattr(r, col)
            dst = g / sub / r.class_dir / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    out = gold.drop(columns=["in_embargo"]).copy()
    out["split"] = "test"
    out.to_csv(ROOT / "labels" / "gold_test.csv", index=False)

    logs = [D / "manifests" / "reviews" / f"reviewer_{i}_decisions.csv" for i in (1, 2)]
    apool = judged_by_both(pool, *[pd.read_csv(p) for p in logs]) if all(p.exists() for p in logs) else pool
    ag = agreement(r1, r2, apool)
    lines = ["# Gold test set report", "",
             f"Gold patterns: {len(gold)} ({(gold['decision'] == 'both_reviewers').sum()} accepted by both reviewers, "
             f"{(gold['decision'] == 'adjudicator').sum()} by the adjudicator).", "",
             f"Reviewer agreement over the {ag['pool']} eligible pool items: both {ag['both']}, only reviewer 1 {ag['only1']}, "
             f"only reviewer 2 {ag['only2']}, neither {ag['neither']}; Cohen's kappa {ag['kappa']:.3f}; "
             f"positive agreement {ag['positive_agreement']:.3f}.", ""]
    for title, col in (("class", gold["class_id"].map(lambda i: CLASSES[i][1])), ("market", gold["market"]), ("timeframe", gold["tf"])):
        lines += [f"## By {title}", "", md(col.value_counts().rename_axis(title).reset_index(name="patterns")), ""]
    (ROOT / "reports" / "gold_report.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
