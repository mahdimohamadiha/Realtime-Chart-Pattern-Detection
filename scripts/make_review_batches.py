#!/usr/bin/env python
"""Build blinded review packages (one per reviewer) from the test pool: random order, anonymous ids, no score, no 'legacy_selected'.

    python scripts/make_review_batches.py --out review_package [--seed 42 --pilot 100 --limit N]      # reviewer_1 / reviewer_2
    python scripts/make_review_batches.py --adjudicate --out review_package                             # adjudicator, from manifests/disagreements.csv

Package = review_package/<reviewer>/{review.html, items.js, images/<id>.png}. The reviewer opens review.html, decides, exports the
decisions CSV(s) and sends them back; `scripts/apply_decisions.py` turns them into dataset/test/<reviewer>/ and a decision log.
The id -> (class, file) key is written to dataset/manifests/reviews/key_<name>.csv (keep it away from the reviewers).
Pilot items are a fixed random sample (same for both reviewers); the main set is everything else in a different random order per reviewer.
`--limit N` uses a fixed random subset of N pool items for the main set (reviewers then must finish all of them).
"""
import argparse, shutil, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "dataset"
sys.path.insert(0, str(ROOT / "src"))
from rtcpd.constants import CLASSES  # noqa: E402


def write_package(out: Path, reviewer: str, sets: dict[str, pd.DataFrame]):
    pk = out / reviewer
    if pk.exists():
        shutil.rmtree(pk)
    (pk / "images").mkdir(parents=True)
    js = {}
    for name, df in sets.items():
        js[name] = [{"id": r.id, "cls": CLASSES[r.class_id][0].split("_", 1)[1].replace("_", " "), "img": f"images/{r.id}.png"}
                    for r in df.itertuples()]
        for r in df.itertuples():
            shutil.copy2(D / r.image, pk / "images" / f"{r.id}.png")
    import json
    (pk / "items.js").write_text(f'const REVIEWER = "{reviewer}";\nconst SETS = {json.dumps(js)};\n')
    shutil.copy2(ROOT / "tools" / "review_viewer.html", pk / "review.html")
    shutil.copy2(D / "REVIEW_GUIDELINES.md", pk / "REVIEW_GUIDELINES.md")
    print(f"{reviewer}: " + ", ".join(f"{k} {len(v)}" for k, v in sets.items()) + f" -> {pk}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "review_package"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--pilot", type=int, default=100)
    ap.add_argument("--limit", type=int, default=None, help="random subset of the pool for the main set")
    ap.add_argument("--adjudicate", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    (D / "manifests" / "reviews").mkdir(parents=True, exist_ok=True)

    if a.adjudicate:
        pool = pd.read_csv(D / "manifests" / "disagreements.csv")
        rng = np.random.default_rng(a.seed + 2)
        pool = pool.iloc[rng.permutation(len(pool))].reset_index(drop=True)
        pool["id"] = [f"a{i:04d}" for i in range(len(pool))]
        pool[["id", "class_id", "file_name"]].assign(set="adjudication").to_csv(D / "manifests" / "reviews" / "key_adjudication.csv", index=False)
        write_package(out, "adjudicator", {"adjudication": pool})
        return

    pool = pd.read_csv(D / "manifests" / "test_pool.csv")
    pool = pool[~pool["in_embargo"]].reset_index(drop=True)
    rng = np.random.default_rng(a.seed)
    perm = rng.permutation(len(pool))
    pool = pool.iloc[perm].reset_index(drop=True)
    pool["id"] = [f"{i:05d}" for i in range(len(pool))]          # random ids: carry no information about the pool order
    pilot = pool.iloc[: a.pilot].copy(); main = pool.iloc[a.pilot:].copy()
    if a.limit:
        main = main.iloc[: a.limit]
    pilot["id"] = "p" + pilot["id"]; main["id"] = "m" + main["id"]
    key = pd.concat([pilot.assign(set="pilot"), main.assign(set="main")])[["id", "class_id", "file_name", "set"]]
    key.to_csv(D / "manifests" / "reviews" / f"key_seed{a.seed}.csv", index=False)
    for i, who in enumerate(("reviewer_1", "reviewer_2")):
        m = main.iloc[np.random.default_rng(a.seed + 10 + i).permutation(len(main))]   # other order per reviewer
        write_package(out, who, {"pilot": pilot, "main": m})


if __name__ == "__main__":
    main()
