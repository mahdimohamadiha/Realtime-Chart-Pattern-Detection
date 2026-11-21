"""Sub-commands that work on the hand-selected dataset (``selected_dataset/``).

    python -m pattern_detection copy-csv      # copy the CSV of every hand-selected image next to the images (+ manifests)
    python -m pattern_detection manifest      # only the manifests (selected image -> detector row, *_selected.csv)
    python -m pattern_detection overlap       # overlap check of the selected patterns -> reports/overlap_report.md
    python -m pattern_detection split         # test folder with all selected images + CSVs (default: 100% test; --train/--val/--test in % for a real split)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .data import project_root
from .overlap import SPAN_MODES, run_overlap_check
from .selection import CLASSES, build_manifests, copy_selected_csvs
from .split import SPLIT_SPAN_MODES, TEST_ONLY_RATIOS, resolve_ratios, run_split

SUBCOMMANDS = ("copy-csv", "manifest", "overlap", "split")


def _root() -> Path:
    return project_root() or Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    root = _root()
    p = argparse.ArgumentParser(prog="pattern_detection", description="Tools for the hand-selected dataset.")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--dataset-dir", default=str(root / "selected_dataset"),
                        help="the hand-selected dataset: images/<class>/, csv/<class>/ and the *_selected.csv "
                             "files (default: <repository root>/selected_dataset)")

    c = sub.add_parser("copy-csv",
                       help="copy the OHLCV CSV of every hand-selected image to selected_dataset/csv/<class>/ "
                            "(same file names) and write the manifests")
    common(c)
    c.add_argument("--output-dir", default=str(root / "output"),
                   help="detector output with <pattern>_patterns/ and <pattern>_patterns_csv/ "
                        "(default: <repository root>/output)")
    c.add_argument("--restore-names", action="store_true",
                   help="selected images that were renamed after copying are renamed back to the name of the "
                        "byte-identical image in output/ first")
    c.add_argument("--no-verify", action="store_true",
                   help="do not check that every selected image is byte-identical to the image of the same name in output/")
    c.add_argument("--no-manifest", action="store_true", help="only copy the CSVs, do not write the *_selected.csv files")
    c.add_argument("--per-class", type=int, default=None, metavar="N",
                   help="require exactly N selected images in every class (e.g. 40); nothing is copied otherwise")

    m = sub.add_parser("manifest", help="create the *_selected.csv files (selected image -> detector row)")
    common(m)
    m.add_argument("--output-dir", default=str(root / "output"),
                   help="detector output with <pattern>_patterns/ and <pattern>_all.csv (default: <repository root>/output)")

    o = sub.add_parser("overlap", help="time-overlap check of the selected patterns, writes a report")
    common(o)
    o.add_argument("--report-dir", default=str(root / "reports"),
                   help="where overlap_report.md, overlap_pairs.csv and overlap_histogram.png are written "
                        "(default: <repository root>/reports)")
    o.add_argument("--span", choices=list(SPAN_MODES), default="image",
                   help="time span of a pattern: " + "; ".join(f"{k} = {v}" for k, v in SPAN_MODES.items()))
    o.add_argument("--threshold", type=float, default=0.30, help="overlap share above which a pair counts (default 0.30)")
    o.add_argument("--top", type=int, default=20, help="rows of the worst-pairs table in the report (default 20)")

    sp = sub.add_parser("split", help="copy the selected images + CSVs into splits/images/test/<class>/ and splits/csv/test/<class>/ (default: everything is test); with --train/--val/--test a leakage-free train/val/test split")
    common(sp)
    sp.add_argument("--split-dir", default=str(root / "splits"),
                    help="where split_manifest.csv, split_report.md and the images/ + csv/ folders are written "
                         "(default: <repository root>/splits)")
    sp.add_argument("--train", type=float, metavar="PCT", default=None,
                    help="percent of the patterns for train, e.g. --train 70 (default 0: no train folder)")
    sp.add_argument("--val", type=float, metavar="PCT", default=None,
                    help="percent of the patterns for val, e.g. --val 15 (default 0: no val folder)")
    sp.add_argument("--test", type=float, metavar="PCT", default=None,
                    help="percent of the patterns for test, e.g. --test 20 (default 100). --train/--val/--test must add "
                         "up to 100; if you leave one out it gets the remainder (--train 80 --val 10 -> test = 10). "
                         "Use 0 for a split you do not want (--train 80 --val 0 --test 20)")
    sp.add_argument("--ratios", type=float, nargs=3, metavar=("TRAIN", "VAL", "TEST"), default=None,
                    help="same as --train/--val/--test in one option: three fractions that sum to 1 (0.7 0.15 0.15) or "
                         "three percentages that sum to 100 (70 15 15); cannot be combined with --train/--val/--test. "
                         "Without any of these options the split is test-only (0 / 0 / 100)")
    sp.add_argument("--seed", type=int, default=42, help="random seed (default 42); the same seed gives the same split")
    sp.add_argument("--span", choices=list(SPLIT_SPAN_MODES), default="window",
                    help="time window of a pattern: " + "; ".join(f"{k} = {v}" for k, v in SPLIT_SPAN_MODES.items()))
    sp.add_argument("--min-overlap", type=float, default=0.0,
                    help="two patterns are linked if their overlap share of the shorter window is above this value "
                         "(default 0 = any overlap, the safe setting)")
    sp.add_argument("--embargo-hours", type=float, default=0.0,
                    help="also link patterns of the same asset whose windows are closer than this many hours (default 0)")
    sp.add_argument("--no-copy", action="store_true",
                    help="only write split_manifest.csv and split_report.md; by default the images and their CSVs are "
                         "copied to <split-dir>/images/{train,val,test}/<class>/ and <split-dir>/csv/... "
                         "(the folders images/ and csv/ inside --split-dir are replaced)")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    dataset_dir = Path(args.dataset_dir).expanduser()
    if not dataset_dir.is_dir():
        raise SystemExit(f"Dataset folder not found: {dataset_dir}")

    if args.command == "copy-csv":
        try:
            res = copy_selected_csvs(dataset_dir, Path(args.output_dir).expanduser(), verify=not args.no_verify,
                                     restore_names=args.restore_names, per_class=args.per_class)
            written = {} if args.no_manifest else build_manifests(dataset_dir, Path(args.output_dir).expanduser())
        except (FileNotFoundError, ValueError) as err:
            raise SystemExit(str(err)) from None
        for key, r in res.items():
            extra = "".join([f", {r['renamed']} image(s) renamed back to the original name" if r["renamed"] else "",
                             f", {r['removed']} stale CSV(s) removed" if r["removed"] else ""])
            print(f"  {key:<20} {r['images']:>5} images -> {r['copied']:>5} CSVs copied{extra}")
        for key, path in written.items():
            print(f"  manifest {key:<20} -> {path}")
        print(f"{sum(r['copied'] for r in res.values())} CSVs copied to {dataset_dir / 'csv'}")
        return

    if args.command == "manifest":
        try:
            written = build_manifests(dataset_dir, Path(args.output_dir).expanduser())
        except (FileNotFoundError, ValueError) as err:
            raise SystemExit(str(err)) from None
        for key, path in written.items():
            print(f"  {key:<20} -> {path}")
        print(f"{len(written)}/{len(CLASSES)} manifests written")
        return

    if args.command == "split":
        try:
            given = any(v is not None for v in (args.train, args.val, args.test, args.ratios))
            ratios = resolve_ratios(args.train, args.val, args.test, args.ratios) if given else TEST_ONLY_RATIOS
            res = run_split(dataset_dir, Path(args.split_dir).expanduser(), ratios, args.seed, args.span,
                            args.min_overlap, args.embargo_hours, copy_files=not args.no_copy)
        except (FileNotFoundError, ValueError) as err:
            raise SystemExit(str(err)) from None
        df = res["split"]
        print("requested split (train/val/test): " + " / ".join(f"{r:.1%}" for r in ratios))
        print(f"{len(df)} patterns in {df['group_id'].nunique()} groups "
              f"({int((df.drop_duplicates('group_id')['group_size'] > 1).sum())} groups with more than one pattern)")
        for name in ("train", "val", "test"):
            part = df[df["split"] == name]
            print(f"  {name:<5} {len(part):>5}  ({len(part) / len(df):.1%})  " +
                  "  ".join(f"{k}={v}" for k, v in part["cls"].value_counts().sort_index().items()))
        print(f"leakage check passed: {res['check']['overlapping_pairs']} overlapping pairs, all inside one split")
        for path in res["files"].values():
            print(f"  saved: {path}")
        return

    try:
        res = run_overlap_check(dataset_dir, Path(args.report_dir).expanduser(), args.span, args.threshold, args.top,
                                dataset_label=f"`{dataset_dir.name}/`")
    except FileNotFoundError as err:
        raise SystemExit(str(err)) from None
    n = len(res["patterns"])
    print(f"{n} patterns, {len(res['pairs'])} overlapping pairs (span={args.span})")
    print(f"patterns with any overlap: {res['n_any']} / {n}; above {args.threshold:.0%}: {res['n_above']} / {n}")
    for path in res["files"].values():
        print(f"  saved: {path}")
