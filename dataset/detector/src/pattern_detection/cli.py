"""Command line interface.

    python -m pattern_detection double_top            # data is found automatically in ./data
    python -m pattern_detection all
    python -m pattern_detection double_bottom --assets EURUSD GBPJPY --timeframes 1H 4H
    python -m pattern_detection --list                # show which data would be used

    python -m pattern_detection copy-csv              # selected dataset: copy the CSV of every selected image
    python -m pattern_detection manifest              # selected dataset: link images to the detector output
    python -m pattern_detection overlap               # selected dataset: overlap check -> reports/
    python -m pattern_detection split                 # selected dataset: leakage-free train/val/test split -> splits/
"""

from __future__ import annotations

import argparse
import ast
import os
import sys
import time
from pathlib import Path

from . import __version__, dataset_cli
from .batch import extract_csv_files, filter_csv_files, run_batch, save_tables, split_asset_timeframe
from .data import DataSource, find_default_data, list_csv_files, project_root
from .hf_data import download_hf_csvs
from .io import resolve_csv_path
from .patterns import PATTERN_KEYS, get_spec
from .report import save_report
from .timeframe import DEFAULT_BAR_EXPONENT, DEFAULT_REFERENCE_TF


def _parse_overrides(pairs):
    out = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit(f"--set expects NAME=VALUE, got '{item}'")
        name, raw = item.split("=", 1)
        try:
            out[name.strip()] = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            out[name.strip()] = raw
    return out


def build_parser():
    p = argparse.ArgumentParser(
        prog="pattern_detection",
        description="Detect chart patterns in OHLC CSV files and export them as candlestick images. "
        "Without --zip / --csv-dir the dataset is found automatically in the 'data' folder of the repository. "
        "Other commands: 'copy-csv', 'manifest', 'overlap' and 'split' (see README, section 'Selected dataset').",
    )
    p.add_argument("pattern", nargs="?", choices=[*PATTERN_KEYS, "all"], help="pattern to detect, or 'all'")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    src = p.add_argument_group("input (optional - default: auto-detect in ./data)")
    exclusive = src.add_mutually_exclusive_group()
    exclusive.add_argument("--zip", help="ZIP archive with CSV files named ASSET_TIMEFRAME.csv")
    exclusive.add_argument("--csv-dir", help="folder that already contains the CSV files")
    exclusive.add_argument("--hf-repo", default=None, metavar="USER/NAME",
                           help="download the CSV files from this Hugging Face repository "
                                "(default: environment variable HF_DATASET_REPO, if set)")
    src.add_argument("--hf-token", default=None,
                     help="Hugging Face access token (better: set the environment variable HF_TOKEN)")
    src.add_argument("--hf-repo-type", choices=["dataset", "model", "space"], default="dataset")
    src.add_argument("--hf-revision", default="main", help="branch / tag / commit of the repository (default: main)")
    src.add_argument("--assets", nargs="+", metavar="ASSET", help="only these assets, e.g. --assets EURUSD GBPJPY")
    src.add_argument("--timeframes", nargs="+", metavar="TF", help="only these timeframes, e.g. --timeframes 1H 4H")
    src.add_argument("--list", action="store_true", help="show the data source and the selected files, then exit")

    out = p.add_argument_group("output")
    out.add_argument("--output-dir", default=None,
                     help="base output folder (default: <repository root>/output, independent of the current folder)")
    out.add_argument("--quiet", action="store_true", help="no per-file progress output")

    det = p.add_argument_group("detection")
    det.add_argument("--datetime-col", default=None, help="name of the datetime column (default: auto-detect)")
    det.add_argument("--reference-tf", default=DEFAULT_REFERENCE_TF,
                     help=f"timeframe the bar-count parameters are defined for (default: {DEFAULT_REFERENCE_TF})")
    det.add_argument("--bar-exponent", type=float, default=DEFAULT_BAR_EXPONENT,
                     help="0 = same bar counts on every timeframe; 0.25 = wider windows on lower timeframes")
    det.add_argument("--set", action="append", metavar="NAME=VALUE",
                     help="override a config field, e.g. --set min_score=65 --set prominence_atr=1.5")
    return p


def _select_csv_files(args, out_base):
    """Resolve the input (explicit option or auto-detection) and return (source description, csv files)."""
    hf_repo = args.hf_repo or (None if (args.zip or args.csv_dir) else os.environ.get("HF_DATASET_REPO"))
    if hf_repo:
        folder = out_base / "hf_csv" / hf_repo.replace("/", "__")
        try:
            download_hf_csvs(hf_repo, folder, args.hf_token, args.hf_repo_type, args.hf_revision,
                             progress=None if args.quiet else lambda m: print(m, file=sys.stderr, flush=True))
        except (RuntimeError, FileNotFoundError, ValueError) as err:
            raise SystemExit(str(err)) from None
        source = DataSource("dir", folder)
    elif args.zip:
        source = DataSource("zip", resolve_csv_path(args.zip))
    elif args.csv_dir:
        folder = Path(args.csv_dir).expanduser()
        if not folder.is_dir():
            raise SystemExit(f"--csv-dir '{args.csv_dir}' is not a folder")
        source = DataSource("dir", folder)
    else:
        try:
            source = find_default_data()
        except FileNotFoundError as err:
            raise SystemExit(str(err)) from None

    if source.kind == "zip":
        csv_files = extract_csv_files(source.path, out_base / "extracted_csv")
    else:
        csv_files = list_csv_files(source.path)
    if not csv_files:
        raise SystemExit(f"No CSV files found in {source}")

    selected = filter_csv_files(csv_files, args.assets, args.timeframes)
    if not selected:
        raise SystemExit(
            f"No CSV file matches --assets {args.assets or '*'} --timeframes {args.timeframes or '*'}. "
            f"Available: {', '.join(p.name for p in csv_files[:8])}{' ...' if len(csv_files) > 8 else ''}"
        )
    return source, selected


def _progress_printer(title, quiet):
    """Returns a function that wraps the file list and prints one progress line per file to stderr."""
    if quiet:
        return None

    def wrap(files):
        total = len(files)
        started = time.time()
        for i, path in enumerate(files, 1):
            print(f"  [{i:>{len(str(total))}}/{total}] {title}: {path.name}", file=sys.stderr, flush=True)
            yield path
        print(f"  done in {time.time() - started:.1f}s", file=sys.stderr, flush=True)

    return wrap


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv and argv[0] in dataset_cli.SUBCOMMANDS:
        return dataset_cli.main(argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.pattern and not args.list:
        parser.error("a pattern is required (one of: " + ", ".join([*PATTERN_KEYS, "all"]) + ") unless --list is used")

    out_base = Path(args.output_dir).expanduser() if args.output_dir else (project_root() or Path.cwd()) / "output"
    source, csv_files = _select_csv_files(args, out_base)
    print(f"Data source: {source}")
    print(f"{len(csv_files)} CSV files selected")
    if args.list:
        for path in csv_files:
            asset, tf = split_asset_timeframe(path)
            print(f"  {path.name:<28} asset={asset:<8} timeframe={tf}")
        return

    overrides = _parse_overrides(args.set)
    finished = []  # (spec, BatchResult) of every pattern processed in this run -> extraction report
    for key in PATTERN_KEYS if args.pattern == "all" else [args.pattern]:
        spec = get_spec(key)
        try:
            config = spec.config_cls(**overrides)
        except TypeError as err:
            raise SystemExit(f"Invalid --set option for {spec.title}: {err}") from None
        result = run_batch(spec, csv_files, config, out_base / spec.default_export_dir,
                           args.datetime_col, args.reference_tf, args.bar_exponent,
                           progress=_progress_printer(spec.title, args.quiet))
        saved = save_tables(result, spec.default_summary_csv, spec.default_output_csv)
        print(f"\n{spec.title}: {result.total_patterns} patterns in {len(result.summary)} files")
        for row in result.summary.to_dict("records"):
            note = "" if row["status"] == "ok" else f"   <-- {row['status']}"
            print(f"  {row['file']:<28} {row['patterns_extracted']:>6} patterns{note}")
        for path in saved:
            print(f"  saved: {path}")
        finished.append((spec, result))

    report_text, report_files = save_report(finished, out_base)
    print("\n" + report_text)
    for path in report_files:
        print(f"  saved: {path}")


if __name__ == "__main__":
    main()