"""Tests for the per-class count check (--per-class) on tiny synthetic data."""

import tempfile
import unittest
from pathlib import Path

from dataset_helpers import make_output
from pattern_detection.cli import main as cli_main
from pattern_detection.selection import CLASSES, check_per_class, copy_selected_csvs, count_selected, csv_dir


def windows(n_per_class):
    """n disjoint patterns per class (asset AS<k>, 20 h apart)."""
    return {key: [(f"AS{k}", 20 * i, 20 * i + 10) for i in range(n_per_class)] for k, key in enumerate(CLASSES)}


class PerClassTests(unittest.TestCase):
    def test_manifest_names_are_generic(self):
        for spec in CLASSES.values():
            self.assertTrue(spec.manifest_csv.endswith("_selected.csv"), spec.manifest_csv)
            self.assertNotIn("300", spec.manifest_csv)

    def test_count_and_check(self):
        ds, _ = make_output(Path(tempfile.mkdtemp()), windows(3))
        self.assertEqual(set(count_selected(ds).values()), {3})
        self.assertEqual(set(check_per_class(ds, 3).values()), {3})
        with self.assertRaises(ValueError) as ctx:
            check_per_class(ds, 100)
        self.assertIn("v_top has 3", str(ctx.exception))

    def test_copy_csv_with_wrong_count_copies_nothing(self):
        ds, out = make_output(Path(tempfile.mkdtemp()), windows(3))
        with self.assertRaises(ValueError):
            copy_selected_csvs(ds, out, per_class=4)
        for spec in CLASSES.values():
            self.assertFalse(csv_dir(ds, spec).exists())
        res = copy_selected_csvs(ds, out, per_class=3)                       # the right count passes
        self.assertEqual({v["copied"] for v in res.values()}, {3})

    def test_cli_per_class(self):
        ds, out = make_output(Path(tempfile.mkdtemp()), windows(2))
        with self.assertRaises(SystemExit) as ctx:
            cli_main(["copy-csv", "--dataset-dir", str(ds), "--output-dir", str(out), "--per-class", "5"])
        self.assertIn("expected exactly 5", str(ctx.exception))
        cli_main(["copy-csv", "--dataset-dir", str(ds), "--output-dir", str(out), "--per-class", "2"])
        self.assertTrue((ds / "v_top_selected.csv").exists())


if __name__ == "__main__":
    unittest.main()
