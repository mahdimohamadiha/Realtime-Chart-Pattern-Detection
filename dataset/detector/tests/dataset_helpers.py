"""Synthetic detector output + hand-selected images for the dataset-tool tests (no real dataset needed)."""

from pathlib import Path

import pandas as pd
from PIL import Image

from pattern_detection.selection import CLASSES, IMAGES_SUBDIR, images_dir

START = pd.Timestamp("2024-01-01 00:00")


def hours(a, b):
    return START + pd.Timedelta(hours=a), START + pd.Timedelta(hours=b)


def make_output(root: Path, windows: dict, pad_hours: int = 0, select: bool = True, rename_selected: bool = False):
    """windows = {class key: [(asset, start_h, end_h), ...]}  (time in hours after START, timeframe 1H).

    Writes ``output/`` exactly like the detectors do: ``<pattern>_patterns/NNNN_ASSET_1H.png``,
    ``<pattern>_patterns_csv/NNNN_ASSET_1H.csv`` (bars of the pattern plus `pad_hours` on both sides) and
    ``<pattern>_all.csv``. With `select` every image is also copied BY NAME into ``selected_dataset/images/<class>/``
    (what the user does by hand); `rename_selected` mimics an old selection with renamed images.
    Returns (dataset_dir, output_dir).
    """
    out, ds = root / "output", root / "selected_dataset"
    n = 0
    for k, (key, spec) in enumerate(CLASSES.items()):
        export, export_csv = out / spec.export_folder, out / spec.export_csv_folder
        export.mkdir(parents=True, exist_ok=True)
        export_csv.mkdir(parents=True, exist_ok=True)
        sel = images_dir(ds, spec)
        if select:
            sel.mkdir(parents=True, exist_ok=True)
        rows = []
        for i, (asset, a, b) in enumerate(windows[key], 1):
            n += 1
            img = Image.new("RGB", (8, 8), (n % 256, n // 256, 10 + k))     # every pattern has its own bytes
            stem = f"{i:04d}_{asset}_1H"
            img.save(export / f"{stem}.png")
            if select:
                img.save(sel / (f"{i:03d}_{asset}_1H.png" if rename_selected else f"{stem}.png"))
            start, end = hours(a, b)
            bars = pd.date_range(start - pd.Timedelta(hours=pad_hours), end - pd.Timedelta(hours=1 - pad_hours), freq="h")
            pd.DataFrame({"Datetime": bars, "Open": 1.0, "High": 1.1, "Low": 0.9, "Close": 1.0}).to_csv(
                export_csv / f"{stem}.csv", index=False)
            rows.append({"pattern_id": i, "image_number": i, "file_name": stem, spec.pre_break: start,
                         spec.first_extreme: start, spec.last_extreme: end - pd.Timedelta(hours=1),
                         spec.confirm_break: end, "asset": asset, "timeframe": "1H", "score": 70.0})
        pd.DataFrame(rows).to_csv(out / spec.all_csv, index=False)
    return ds, out
