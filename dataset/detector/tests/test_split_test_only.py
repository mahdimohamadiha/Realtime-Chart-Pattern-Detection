"""`split` without options builds only splits/images/test/<class>/ and splits/csv/test/<class>/ (all selected patterns)."""

import tempfile
import unittest
from pathlib import Path

from dataset_helpers import make_output
from pattern_detection.cli import main as cli_main
from pattern_detection.selection import CLASSES, build_manifests, copy_selected_csvs


def windows(n):
    return {key: [(f"AS{k}", 20 * i, 20 * i + 10) for i in range(n)] for k, key in enumerate(CLASSES)}


class TestOnlySplitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ds, self.out = make_output(self.tmp, windows(5))
        copy_selected_csvs(self.ds, self.out, per_class=5)
        build_manifests(self.ds, self.out)
        self.split = self.tmp / "splits"

    def test_default_split_is_a_single_test_folder_with_everything(self):
        cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split)])
        self.assertEqual(sorted(p.name for p in (self.split / "images").iterdir()), ["test"])
        self.assertEqual(sorted(p.name for p in (self.split / "csv").iterdir()), ["test"])
        for spec in CLASSES.values():
            images = sorted(p.name for p in (self.split / "images" / "test" / spec.dataset_folder).glob("*.png"))
            csvs = sorted(p.name for p in (self.split / "csv" / "test" / spec.dataset_folder).glob("*.csv"))
            self.assertEqual(len(images), 5)
            self.assertEqual([Path(i).stem for i in images], [Path(c).stem for c in csvs])   # same names, one CSV per image
        self.assertTrue((self.split / "split_manifest.csv").exists())

    def test_explicit_percentages_still_make_a_real_split(self):
        cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split),
                  "--train", "60", "--val", "20", "--test", "20"])
        self.assertEqual(sorted(p.name for p in (self.split / "images").iterdir()), ["test", "train", "val"])


if __name__ == "__main__":
    unittest.main()
