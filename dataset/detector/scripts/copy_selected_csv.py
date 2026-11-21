"""Copy the OHLCV CSV of every hand-selected image next to the images (no installation needed).

    python scripts/copy_selected_csv.py                      # selected_dataset/images/<class>/*.png -> selected_dataset/csv/<class>/*.csv
    python scripts/copy_selected_csv.py --restore-names      # images renamed in an older version get their original name back first
    python scripts/copy_selected_csv.py --dataset-dir my_selection --output-dir my_output

You copy the images you like from ``output/<pattern>_patterns/`` into ``selected_dataset/images/<class>/`` BY HAND
(keep the file names!). This script then copies the CSV with the same name from ``output/<pattern>_patterns_csv/`` to
``selected_dataset/csv/<class>/`` and writes the ``*_selected.csv`` manifests. The split reads them afterwards.

It takes the same options as ``python -m pattern_detection copy-csv`` (both run ``src/pattern_detection/selection.py``).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))          # works without `pip install -e .`

from pattern_detection.dataset_cli import main as dataset_main  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    dataset_main(["copy-csv", *argv])


if __name__ == "__main__":
    main()
