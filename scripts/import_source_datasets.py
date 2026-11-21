#!/usr/bin/env python
"""Copy the two source dataset repositories into this repository (one-off import, kept for provenance).

    python scripts/import_source_datasets.py --forex-repo PATH --multi-repo PATH

Result (nothing is modified, files are copied unchanged):
    dataset/source/<market>/{selected_dataset,output,reports,legacy_splits}     market = forex|crypto|stocks|commodities|indices
    dataset/detector/                                                           rule-based detector, its scripts, tests and protocol
    dataset/source/docs/                                                        READMEs and protocol notes of the source repos

`legacy_splits` is the group-disjoint 65/15/20 split of the classification papers; it is NOT the split used here
(see dataset/README.md).
"""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def copy(src: Path, dst: Path):
    if not src.exists():
        print(f"  skip (missing): {src}")
        return
    if dst.exists():
        shutil.rmtree(dst) if dst.is_dir() else dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    (shutil.copytree if src.is_dir() else shutil.copy2)(src, dst)
    n = sum(1 for _ in dst.rglob("*") if _.is_file()) if dst.is_dir() else 1
    print(f"  {src.name:18s} -> {dst.relative_to(ROOT)}  ({n} files)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forex-repo", required=True, help="clone of Financial-Chart-Pattern-Dataset-Generation-Extended")
    ap.add_argument("--multi-repo", required=True, help="clone of Chart-Pattern-Dataset-Generation-Multi-Market")
    a = ap.parse_args()
    fx, mm = Path(a.forex_repo), Path(a.multi_repo)
    out = ROOT / "dataset"

    market_dirs = {"forex": fx, "crypto": mm, "stocks": mm / "markets" / "stocks",
                   "commodities": mm / "markets" / "commodities", "indices": mm / "markets" / "indices"}
    for market, base in market_dirs.items():
        print(market)
        dst = out / "source" / market
        copy(base / "selected_dataset", dst / "selected_dataset")
        copy(base / "output", dst / "output")
        copy(base / "reports", dst / "reports")
        copy(base / "splits", dst / "legacy_splits")

    print("detector (version of the Multi-Market repo, 2.1.0; identical detection code to the Forex repo 2.0.0)")
    det = out / "detector"
    copy(mm / "src" / "pattern_detection", det / "src" / "pattern_detection")
    copy(mm / "scripts", det / "scripts")
    copy(fx / "scripts" / "selection_audit.py", det / "scripts" / "selection_audit.py")
    copy(mm / "tests", det / "tests")
    copy(mm / "DETECTOR_SHA256.txt", det / "DETECTOR_SHA256.txt")
    copy(mm / "SELECTION_PROTOCOL.md", det / "SELECTION_PROTOCOL.md")
    copy(mm / "pyproject.toml", det / "pyproject.toml")
    copy(fx / "reports" / "selection_audit.md", out / "source" / "forex" / "reports" / "selection_audit.md")

    print("docs of the source repositories")
    docs = out / "source" / "docs"
    copy(fx / "README.md", docs / "README_forex_repo.md")
    copy(mm / "README.md", docs / "README_multi_market_repo.md")
    copy(mm / "markets" / "README.md", docs / "README_markets.md")
    copy(fx / "CITATION.cff", docs / "CITATION_forex_repo.cff")
    copy(mm / "CITATION.cff", docs / "CITATION_multi_market_repo.cff")
    copy(fx / "LICENSE", docs / "LICENSE_source_repos")


if __name__ == "__main__":
    main()
