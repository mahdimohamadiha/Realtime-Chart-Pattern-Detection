"""The hand-selected dataset: copy the matching CSVs next to the images and link every image to its detection.

Three datasets, each with an image side and a CSV side (file names are NEVER changed, they stay exactly as the
detectors created them, e.g. ``0001_AUDCAD_1D.png`` / ``0001_AUDCAD_1D.csv``)::

    output/<pattern>_patterns/<name>.png         \\  1. everything the detectors found
    output/<pattern>_patterns_csv/<name>.csv     /     (written by ``python -m pattern_detection <pattern>``)

    selected_dataset/images/<class>/<name>.png   \\  2. the hand-selected images (copied BY HAND) and their
    selected_dataset/csv/<class>/<name>.csv      /     CSVs (copied by ``python -m pattern_detection copy-csv``)

    splits/images/<train|val|test>/<class>/...   \\  3. the leakage-free split of dataset 2
    splits/csv/<train|val|test>/<class>/...      /     (written by ``python -m pattern_detection split``)

This module does the step *1 -> 2*: ``copy_selected_csvs`` finds the CSV of every selected image (same file name)
and ``build_manifests`` joins every selected image with its row of ``output/<pattern>_all.csv`` (one
``<class>_selected.csv`` per class, which the overlap check and the split read).
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

IMAGES_SUBDIR = "images"   # selected_dataset/images/<class>/
CSV_SUBDIR = "csv"         # selected_dataset/csv/<class>/


@dataclass(frozen=True)
class ClassSpec:
    """Where one pattern class lives in the dataset and in the detector output."""

    key: str                # class name used by the overlap check
    dataset_folder: str     # class folder name inside selected_dataset/images/ and selected_dataset/csv/
    export_folder: str      # folder with all exported images, inside output/
    all_csv: str            # table of all detections, inside output/
    manifest_csv: str       # file written to selected_dataset/
    first_extreme: str      # first extreme of the pattern (start of the "core" span)
    pre_break: str          # neckline break before the pattern (start of the "image" span)
    confirm_break: str      # confirming break (end of the span)
    last_extreme: str       # last extreme (second top / bottom / right shoulder)

    @property
    def export_csv_folder(self) -> str:
        """Folder with the OHLCV CSVs of all exported images, inside output/ (``<export_folder>_csv``)."""
        return f"{self.export_folder}_csv"


CLASSES: dict[str, ClassSpec] = {
    s.key: s
    for s in (
        ClassSpec("v_top", "1_V_Top", "v_top_patterns", "v_tops_all.csv",
                  "v_top_selected.csv", "peak_time", "left_time", "breakdown_time", "peak_time"),
        ClassSpec("v_bottom", "2_V_Bottom", "v_bottom_patterns", "v_bottoms_all.csv",
                  "v_bottom_selected.csv", "bottom_time", "left_time", "breakout_time", "bottom_time"),
        ClassSpec("double_top", "3_Double_Top", "double_top_patterns", "double_tops_all.csv",
                  "double_top_selected.csv", "top1_time", "upbreak_time", "breakdown_time", "top2_time"),
        ClassSpec("double_bottom", "4_Double_Bottom", "double_bottom_patterns", "double_bottoms_all.csv",
                  "double_bottom_selected.csv", "bottom1_time", "downbreak_time", "breakout_time", "bottom2_time"),
        ClassSpec("triple_top", "5_Triple_Top", "triple_top_patterns", "triple_tops_all.csv",
                  "triple_top_selected.csv", "top1_time", "upbreak_time", "breakdown_time", "top3_time"),
        ClassSpec("triple_bottom", "6_Triple_Bottom", "triple_bottom_patterns", "triple_bottoms_all.csv",
                  "triple_bottom_selected.csv", "bottom1_time", "downbreak_time", "breakout_time", "bottom3_time"),
        ClassSpec("head_shoulders", "7_Head_and_Shoulders", "head_shoulders_patterns", "head_shoulders_all.csv",
                  "head_shoulders_selected.csv", "ls_time", "upbreak_time", "breakdown_time", "rs_time"),
        ClassSpec("inv_head_shoulders", "8_Inverse_Head_and_Shoulders", "inverse_head_shoulders_patterns",
                  "inverse_head_shoulders_all.csv", "inverse_head_shoulders_selected.csv",
                  "ls_time", "downbreak_time", "breakout_time", "rs_time"),
    )
}


def images_dir(dataset_dir, spec: ClassSpec) -> Path:
    """``<dataset_dir>/images/<class folder>``: the hand-selected images of one class."""
    return Path(dataset_dir) / IMAGES_SUBDIR / spec.dataset_folder


def csv_dir(dataset_dir, spec: ClassSpec) -> Path:
    """``<dataset_dir>/csv/<class folder>``: the OHLCV CSVs of the selected images of one class."""
    return Path(dataset_dir) / CSV_SUBDIR / spec.dataset_folder


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _selected_pngs(dataset_dir, spec: ClassSpec) -> list[Path]:
    folder = images_dir(dataset_dir, spec)
    if not folder.is_dir():
        raise FileNotFoundError(
            f"{folder} not found. Copy the hand-selected images of this class into it "
            f"(layout: {Path(dataset_dir) / IMAGES_SUBDIR}/<class folder>/, class folders: "
            + ", ".join(s.dataset_folder for s in CLASSES.values()) + ").")
    return sorted(folder.glob("*.png"))


# --------------------------------------------------------------------------------------------------------------
# selected images -> matching CSVs
# --------------------------------------------------------------------------------------------------------------
def _restore_names(pngs: list[Path], export_dir: Path) -> int:
    """Rename selected images whose name is not in `export_dir` back to the name of the byte-identical original."""
    unknown = [p for p in pngs if not (export_dir / p.name).exists()]
    if not unknown or not export_dir.is_dir():
        return 0
    by_hash: dict[str, list[str]] = {}
    for f in sorted(export_dir.glob("*.png")):
        by_hash.setdefault(_md5(f), []).append(f.name)
    renamed = 0
    for png in unknown:
        matches = by_hash.get(_md5(png), [])
        target = png.with_name(matches[0]) if len(matches) == 1 else None
        if target is not None and not target.exists():
            png.rename(target)
            renamed += 1
    return renamed


def count_selected(dataset_dir, only=None) -> dict[str, int]:
    """Number of hand-selected images per class (class key -> count)."""
    return {key: len(_selected_pngs(dataset_dir, spec)) for key, spec in CLASSES.items() if not only or key in only}


def check_per_class(dataset_dir, expected: int, only=None) -> dict[str, int]:
    """Raise ValueError unless every class has exactly `expected` selected images; returns the counts."""
    counts = count_selected(dataset_dir, only)
    wrong = {k: n for k, n in counts.items() if n != expected}
    if wrong:
        raise ValueError(f"expected exactly {expected} selected images per class, nothing was copied: "
                         + ", ".join(f"{k} has {n}" for k, n in wrong.items()))
    return counts


def copy_selected_csvs(dataset_dir, output_dir, verify: bool = True, restore_names: bool = False,
                       only=None, per_class: int | None = None) -> dict[str, dict]:
    """Copy the CSV of every hand-selected image into ``<dataset_dir>/csv/<class>/`` (same file name).

    For ``selected_dataset/images/<class>/0007_EURUSD_1H.png`` the file ``output/<pattern>_patterns_csv/0007_EURUSD_1H.csv``
    is copied to ``selected_dataset/csv/<class>/0007_EURUSD_1H.csv``. Nothing is renamed.

    * ``verify``: the selected image must be byte-identical to the image of the same name in ``output/`` (catches
      images from another detector run, where the same number belongs to a different pattern).
    * ``restore_names``: images that were renamed after copying (the old ``001_EURUSD_1H.png`` style) are renamed back
      to the name of the byte-identical image in ``output/`` first.
    * CSVs in the destination that have no selected image any more are removed, so both sides always match.
    * ``per_class``: if given, every class must contain exactly this many selected images (e.g. 100), otherwise
      nothing is copied.

    Nothing is copied unless every selected image of every class can be matched. Returns, per class,
    ``{"images", "copied", "removed", "renamed"}``; raises ValueError (listing the problems) or FileNotFoundError.
    """
    dataset_dir, output_dir = Path(dataset_dir), Path(output_dir)
    if per_class is not None:
        check_per_class(dataset_dir, per_class, only)
    plan, problems = {}, []
    for key, spec in CLASSES.items():
        if only and key not in only:
            continue
        pngs = _selected_pngs(dataset_dir, spec)
        export_dir, export_csv_dir = output_dir / spec.export_folder, output_dir / spec.export_csv_folder
        for folder in (export_dir, export_csv_dir):
            if not folder.is_dir():
                raise FileNotFoundError(f"{folder} not found - run the detector first (python -m pattern_detection ...)")
        renamed = _restore_names(pngs, export_dir) if restore_names else 0
        if renamed:
            pngs = sorted(images_dir(dataset_dir, spec).glob("*.png"))
        if not pngs:
            problems.append(f"{spec.key}: no .png images in {images_dir(dataset_dir, spec)}")
        pairs = []
        for png in pngs:
            original, source_csv = export_dir / png.name, export_csv_dir / f"{png.stem}.csv"
            if not original.exists():
                problems.append(f"{spec.key}/{png.name}: no image with this name in {export_dir.name}/ "
                                f"(images must keep their original names; renamed images: use --restore-names)")
            elif verify and _md5(png) != _md5(original):
                problems.append(f"{spec.key}/{png.name}: differs from {export_dir.name}/{png.name} "
                                f"(image from another detector run?)")
            elif not source_csv.exists():
                problems.append(f"{spec.key}/{png.name}: {export_csv_dir.name}/{source_csv.name} not found")
            else:
                pairs.append((png, source_csv))
        plan[key] = (spec, pairs, renamed)
    if problems:
        shown = "\n  ".join(problems[:10])
        more = f"\n  ... and {len(problems) - 10} more" if len(problems) > 10 else ""
        raise ValueError(f"{len(problems)} selected image(s) cannot be matched, nothing was copied:\n  {shown}{more}")

    result = {}
    for key, (spec, pairs, renamed) in plan.items():
        dst = csv_dir(dataset_dir, spec)
        dst.mkdir(parents=True, exist_ok=True)
        wanted = {src.name for _, src in pairs}
        removed = 0
        for old in dst.glob("*.csv"):
            if old.name not in wanted:
                old.unlink()
                removed += 1
        for _, src in pairs:
            shutil.copy2(src, dst / src.name)
        result[key] = {"images": len(pairs), "copied": len(pairs), "removed": removed, "renamed": renamed}
    return result


# --------------------------------------------------------------------------------------------------------------
# selected images -> rows of the detector tables (manifests)
# --------------------------------------------------------------------------------------------------------------
def build_manifest(spec: ClassSpec, dataset_dir: Path, output_dir: Path) -> pd.DataFrame:
    """Return the detector rows of the selected images of one class (one row per selected image).

    The link is the file name: ``0007_EURUSD_1H.png`` <-> row with ``file_name == '0007_EURUSD_1H'`` in
    ``output/<pattern>_all.csv``.
    """
    all_csv = Path(output_dir) / spec.all_csv
    if not all_csv.exists():
        raise FileNotFoundError(f"{all_csv} not found - run the detector first")
    pngs = _selected_pngs(dataset_dir, spec)
    if not pngs:
        raise ValueError(f"{spec.key}: no .png images in {images_dir(dataset_dir, spec)}")

    detections = pd.read_csv(all_csv)
    if "file_name" not in detections.columns:
        raise ValueError(f"{all_csv.name} has no 'file_name' column (output of an old version) - re-run the detector")
    keys = pd.DataFrame({"image": [p.name for p in pngs], "csv": [f"{p.stem}.csv" for p in pngs],
                         "file_name": [p.stem for p in pngs]})
    merged = keys.merge(detections, on="file_name", how="left", validate="one_to_one", indicator=True)
    lost = merged[merged["_merge"] != "both"]
    if len(lost):
        raise ValueError(f"{spec.key}: {len(lost)} selected image(s) have no row in {all_csv.name}, e.g. "
                         f"{lost['image'].iloc[0]} (images must keep their original names)")
    merged = merged.drop(columns="_merge").sort_values("image", kind="mergesort").reset_index(drop=True)
    first = ["image", "csv", "asset", "timeframe", "pattern_id", "image_number"]
    first = [c for c in first if c in merged.columns]
    return merged[first + [c for c in merged.columns if c not in first]]


def build_manifests(dataset_dir, output_dir, only=None) -> dict[str, Path]:
    """Write ``<class>_selected.csv`` for every class into ``dataset_dir``. Returns {class: file}."""
    dataset_dir, output_dir = Path(dataset_dir), Path(output_dir)
    written = {}
    for key, spec in CLASSES.items():
        if only and key not in only:
            continue
        table = build_manifest(spec, dataset_dir, output_dir)
        path = dataset_dir / spec.manifest_csv
        table.to_csv(path, index=False, lineterminator="\n")
        written[key] = path
    return written


def main(argv=None):
    """Command line entry point, so the file can be run directly: ``python src/pattern_detection/selection.py``."""
    import argparse

    root = Path(__file__).resolve().parents[2]       # <repo>/src/pattern_detection/selection.py -> <repo>
    p = argparse.ArgumentParser(description="Create selected_dataset/<class>_selected.csv from the detector output.")
    p.add_argument("--dataset-dir", default=str(root / "selected_dataset"))
    p.add_argument("--output-dir", default=str(root / "output"))
    args = p.parse_args(argv)
    try:
        written = build_manifests(args.dataset_dir, args.output_dir)
    except (FileNotFoundError, ValueError) as err:
        raise SystemExit(str(err)) from None
    for key, path in written.items():
        print(f"  {key:<20} -> {path}")
    print(f"{len(written)}/{len(CLASSES)} manifests written")


if __name__ == "__main__":
    main()
