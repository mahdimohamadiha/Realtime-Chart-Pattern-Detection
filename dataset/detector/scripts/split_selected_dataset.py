"""Plain-Python entry point of the leakage-free train / val / test split (no installation needed).

    python scripts/split_selected_dataset.py                       # 70 / 15 / 15 -> splits/ (manifest, report, images/, csv/)
    python scripts/split_selected_dataset.py --train 80 --val 10 --test 10   # your own percentages (sum = 100)
    python scripts/split_selected_dataset.py --train 60 --val 20             # test = the remainder
    python scripts/split_selected_dataset.py --seed 7 --embargo-hours 24
    python scripts/split_selected_dataset.py --no-copy             # only the manifest and the report

It takes the same options as ``python -m pattern_detection split`` (both run ``src/pattern_detection/split.py``).
The images and the CSVs are copied (original names) into ``splits/images/<split>/<class>/`` and
``splits/csv/<split>/<class>/``; ``selected_dataset/`` stays untouched. If the selected images have no CSVs / manifests
yet, they are created first (same as ``python scripts/copy_selected_csv.py``).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))          # works without `pip install -e .`

from pattern_detection.dataset_cli import main as dataset_main  # noqa: E402
from pattern_detection.selection import CLASSES  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    dataset_dir = Path(argv[argv.index("--dataset-dir") + 1]) if "--dataset-dir" in argv else ROOT / "selected_dataset"
    if not all((dataset_dir / spec.manifest_csv).exists() for spec in CLASSES.values()):
        print("Selected CSVs / manifest files missing - creating them first ...")
        dataset_main(["copy-csv", "--dataset-dir", str(dataset_dir)])
    dataset_main(["split", *argv])


if __name__ == "__main__":
    main()
