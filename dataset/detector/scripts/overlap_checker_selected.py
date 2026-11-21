"""Plain-Python version of the overlap checker for the selected patterns (no marimo needed).

Run it from anywhere, no installation required:

    python scripts/overlap_checker_selected.py
    python scripts/overlap_checker_selected.py --threshold 0.5 --span core

It takes the same options as ``python -m pattern_detection overlap`` (both run the same code,
``src/pattern_detection/overlap.py``) and writes the report to ``reports/``.
If the ``*_selected.csv`` files do not exist yet, they are created first.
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
        print("Manifest files missing - creating them first ...")
        dataset_main(["copy-csv", "--dataset-dir", str(dataset_dir)])
    dataset_main(["overlap", *argv])


if __name__ == "__main__":
    main()
