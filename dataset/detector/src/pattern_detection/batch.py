"""Batch pipeline: ZIP -> CSV files -> detector -> pattern images + OHLCV CSVs + summary tables.

Used by the command line interface (``python -m pattern_detection``) and available as a plain Python API.
"""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd

from .data import list_csv_files
from .indicators import compute_atr_fraction, detect_swing_points
from .io import preprocess_ohlc, read_csv_flexible
from .patterns.base import PatternSpec
from .rendering import csv_folder_for, export_pattern_csv, pattern_file_stem, render_pattern_image
from .timeframe import (
    DEFAULT_BAR_EXPONENT,
    DEFAULT_REFERENCE_TF,
    config_for_timeframe,
    resolve_timeframe_minutes,
)

__all__ = [
    "BatchResult", "split_asset_timeframe", "extract_csv_files", "filter_csv_files", "process_csv_file",
    "run_batch", "save_tables", "zip_images",
]


def split_asset_timeframe(csv_path):
    """'BTCUSD_1H.csv' -> ('BTCUSD', '1H'). The timeframe is the part after the LAST underscore."""
    stem = csv_path.stem.strip()
    if "_" in stem:
        asset, timeframe = stem.rsplit("_", 1)
    else:
        asset, timeframe = stem, "NA"
    safe = lambda s: re.sub(r"[^A-Za-z0-9\-]+", "-", s).strip("-").upper() or "NA"
    return safe(asset), safe(timeframe)


def extract_csv_files(zip_file, extract_dir):
    """Extract `zip_file` into `extract_dir` and return every CSV inside (sorted, any depth).

    Files that were already extracted by an earlier run (same path and size) are not written again.
    macOS metadata (``__MACOSX``) and hidden files are ignored.
    """
    zip_file, extract_dir = Path(zip_file), Path(extract_dir)
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_file) as zf:
        for member in zf.infolist():
            if member.is_dir() or "__MACOSX" in Path(member.filename).parts:
                continue
            target = extract_dir / member.filename
            if target.is_file() and target.stat().st_size == member.file_size:
                continue  # already there from a previous run
            zf.extract(member, extract_dir)  # extract() sanitises paths (no writing outside extract_dir)
    csv_files = list_csv_files(extract_dir)
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found inside '{zip_file}'.")
    return csv_files


def filter_csv_files(csv_files, assets=None, timeframes=None):
    """Keep only the files whose ASSET / TIMEFRAME (from the file name) is in `assets` / `timeframes`.

    Matching is case-insensitive; ``None`` or an empty list means "no restriction".
    """
    assets = {a.upper() for a in assets or []}
    timeframes = {t.upper() for t in timeframes or []}
    kept = []
    for path in csv_files:
        asset, tf = split_asset_timeframe(Path(path))
        if (not assets or asset in assets) and (not timeframes or tf in timeframes):
            kept.append(Path(path))
    return kept


def process_csv_file(
    spec: PatternSpec,
    csv_path,
    label,
    tf_label,
    base_config,
    datetime_col,
    out_dir,
    reference_tf=DEFAULT_REFERENCE_TF,
    bar_exponent=DEFAULT_BAR_EXPONENT,
    overrides=None,
    start_number=1,
    csv_dir=None,
):
    """Run the complete detector `spec` on ONE csv file and export its pattern images into `out_dir`.

    `base_config` is adapted to the timeframe of this file (`tf_label`, from the file name) first, and the
    volatility (ATR) of the file is measured, so all `*_atr` thresholds refer to this file's own noise level.
    Every pattern is exported as TWO files with the same name, in two sibling folders: the image
    'NNNN_<label>.png' in `out_dir` and the OHLCV bars shown in that image 'NNNN_<label>.csv' in `csv_dir`
    (default: ``csv_folder_for(out_dir)``, e.g. ``double_top_patterns_csv``); label = ASSET_TIMEFRAME,
    e.g. '0001_AUDCAD_1D'.
    NNNN is a running number over the WHOLE batch (it continues from file to file): this file receives the
    numbers `start_number`, `start_number` + 1, ... so no number is used twice in `out_dir`.
    The detector's own per-file number stays in the ``pattern_id`` column; the number used in the file name is
    stored in the extra columns ``image_number`` and ``file_name`` of the returned patterns table.
    Returns (summary dict, patterns DataFrame, list of image paths); the CSV of an image is
    ``csv_dir / (image_path.stem + ".csv")``.
    """
    csv_path, out_dir = Path(csv_path), Path(out_dir)
    csv_dir = Path(csv_dir) if csv_dir is not None else csv_folder_for(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_dir.mkdir(parents=True, exist_ok=True)
    raw = read_csv_flexible(csv_path)
    df, _report = preprocess_ohlc(raw, datetime_col)

    tf_minutes, tf_source = resolve_timeframe_minutes(tf_label, df, reference_tf)
    config = config_for_timeframe(base_config, tf_label, tf_minutes, reference_tf, bar_exponent, overrides)
    df = df.assign(ATR=compute_atr_fraction(df, config.atr_window))

    swings = detect_swing_points(df, config.prominence_atr, config.swing_distance)
    swing_bars = frozenset(swings.loc[swings["kind"] == spec.swing_kind, "bar"].astype(int))
    candidates = spec.find_candidates(swings, df["ATR"].to_numpy(dtype=float), config)
    validated, rejections = spec.validate_candidates(candidates, df, swing_bars, config)
    patterns = spec.deduplicate(validated, config.max_overlap)

    # global running numbers for the file names (pattern_id restarts at 1 in every file, image_number does not)
    numbers = list(range(int(start_number), int(start_number) + len(patterns)))
    patterns = patterns.copy()
    patterns.insert(1, "image_number", numbers)
    patterns.insert(2, "file_name", [pattern_file_stem(n, label) for n in numbers])

    image_files = []
    for rec in patterns.to_dict("records"):
        start, stop = spec.bar_range(len(df), rec, config.export_pad_bars)
        window = df.iloc[start:stop]
        path = out_dir / f"{rec['file_name']}.png"
        render_pattern_image(window, path, config.image_size)
        export_pattern_csv(window, csv_dir / f"{rec['file_name']}.csv")
        image_files.append(path)

    n_confirmed = int(patterns["confirmed"].sum()) if len(patterns) else 0
    summary = {
        "file": csv_path.name,
        "rows": len(df),
        "timeframe_minutes": tf_minutes,
        "tf_source": tf_source,
        "atr_median_pct": round(100.0 * float(df["ATR"].median()), 4),
        "pattern_width_used": f"{config.min_pattern_width}-{config.max_pattern_width}",
        "swing_highs": int((swings["kind"] == "high").sum()),
        "swing_lows": int((swings["kind"] == "low").sum()),
        spec.candidate_column: len(candidates),
        "passed_validation": len(validated),
        "duplicates_removed": len(validated) - len(patterns),
        "patterns_extracted": len(patterns),
        "confirmed": n_confirmed,
        "images_saved": len(image_files),
        "csv_saved": len(image_files),
        "first_number": numbers[0] if numbers else None,
        "last_number": numbers[-1] if numbers else None,
        "mean_score": round(float(patterns["score"].mean()), 1) if len(patterns) else None,
        "top_rejections": ", ".join(f"{k}:{v}" for k, v in rejections.head(3).items()),
        "status": "ok",
    }
    return summary, patterns, image_files


@dataclass
class BatchResult:
    """Outcome of `run_batch`."""

    summary: pd.DataFrame  # one row per CSV file
    patterns: pd.DataFrame  # all detected patterns of all files
    images_by_file: dict = field(default_factory=dict)  # csv file name -> list of image paths
    out_dir: Path = Path(".")  # folder with the images
    csv_dir: Path = Path(".")  # sibling folder with the OHLCV CSV of every image (same file name)

    @property
    def total_patterns(self) -> int:
        return int(self.summary["patterns_extracted"].sum()) if len(self.summary) else 0

    @property
    def total_images(self) -> int:
        """Number of exported images. The last image number in `out_dir` equals this value."""
        return len(self.all_images)

    @property
    def all_images(self) -> list:
        return [f for files in self.images_by_file.values() for f in files]

    @property
    def all_csvs(self) -> list:
        """The OHLCV CSV that belongs to each image (same name, extension .csv, folder `csv_dir`)."""
        return [self.csv_dir / f"{f.stem}.csv" for f in self.all_images]


def run_batch(
    spec: PatternSpec,
    csv_files: Iterable,
    base_config,
    out_dir,
    datetime_col=None,
    reference_tf=DEFAULT_REFERENCE_TF,
    bar_exponent=DEFAULT_BAR_EXPONENT,
    overrides=None,
    progress: Callable[[list], Iterable] | None = None,
    csv_dir=None,
) -> BatchResult:
    """Detect `spec` patterns in every CSV file; all images go into the folder `out_dir`, their OHLCV CSVs (same
    file names) into the sibling folder `csv_dir` (default: ``csv_folder_for(out_dir)``).

    `progress` may wrap the file list, e.g. to report progress: ``lambda files: my_progress_iterator(files)``.
    A broken file never stops the batch: it is reported in the ``status`` column of the summary.
    """
    csv_files = list(csv_files)
    out_dir = Path(out_dir).expanduser()
    csv_dir = Path(csv_dir).expanduser() if csv_dir is not None else csv_folder_for(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_dir.mkdir(parents=True, exist_ok=True)

    # remove pattern files of a previous run (only this exporter's own files: 'NNNN_<label>.png/.csv' with 4 or
    # more digits, and the legacy '<label>_pattern_NNNN.png' names of earlier versions). Older versions wrote the
    # CSVs into the image folder, so those are removed there too.
    own_files = re.compile(r"^(\d{4,}_.+\.(png|csv)|.+_pattern_\d{4}\.png)$")
    for folder in {out_dir, csv_dir}:
        for old in folder.iterdir():
            if old.is_file() and own_files.match(old.name):
                old.unlink()

    summary_rows, pattern_tables, images_by_file = [], [], {}
    used_labels = set()
    next_number = 1  # running image number over all files of this batch: 0001, 0002, ... (last = total images)
    for csv in progress(csv_files) if progress else csv_files:
        asset, tf = split_asset_timeframe(csv)
        label, k = f"{asset}_{tf}", 2
        while label in used_labels:  # two files with the same ASSET_TF name -> keep both
            label = f"{asset}_{tf}-{k}"
            k += 1
        used_labels.add(label)
        try:
            summary, patterns, images = process_csv_file(
                spec, csv, label, tf, base_config, datetime_col, out_dir, reference_tf, bar_exponent, overrides,
                start_number=next_number, csv_dir=csv_dir,
            )
            next_number += len(images)
        except Exception as err:  # one broken file must not stop the whole batch
            summary = {"file": csv.name, "patterns_extracted": 0, "images_saved": 0, "csv_saved": 0,
                       "status": f"ERROR: {type(err).__name__}: {err}"}
            patterns, images = pd.DataFrame(), []
        summary = {"asset": asset, "timeframe": tf, **summary}
        summary_rows.append(summary)
        images_by_file[csv.name] = images
        if len(patterns):
            pattern_tables.append(patterns.assign(asset=asset, timeframe=tf, source_file=csv.name))

    return BatchResult(
        summary=pd.DataFrame(summary_rows),
        patterns=pd.concat(pattern_tables, ignore_index=True) if pattern_tables else pd.DataFrame(),
        images_by_file=images_by_file,
        out_dir=out_dir,
        csv_dir=csv_dir,
    )


def save_tables(result: BatchResult, summary_csv=None, output_csv=None):
    """Write the summary / all-patterns tables next to the image folder (relative names) and return the paths."""
    saved = []
    for name, table in ((summary_csv, result.summary), (output_csv, result.patterns)):
        if name and len(table):
            path = Path(name).expanduser()
            if not path.is_absolute():
                path = result.out_dir.parent / path  # next to the image folder, NOT inside it
            table.to_csv(path, index=False)
            saved.append(path)
    return saved


def zip_images(result: BatchResult):
    """Pack all exported images and their OHLCV CSVs into ``<out_dir>.zip`` (next to the folder); return its path.

    Inside the archive the images are in ``<out_dir name>/`` and the CSVs in ``<csv_dir name>/`` (same two folders
    as on disk).
    """
    zip_path = result.out_dir.parent / f"{result.out_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, files in ((result.out_dir, result.all_images), (result.csv_dir, result.all_csvs)):
            for f in files:
                zf.write(f, arcname=f"{folder.name}/{f.name}")
    return zip_path
