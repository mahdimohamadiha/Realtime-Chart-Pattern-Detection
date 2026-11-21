"""Tests for the selected-dataset tools (copy-csv, manifest, overlap check) on tiny synthetic data."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from PIL import Image

from dataset_helpers import make_output
from pattern_detection.cli import main as cli_main
from pattern_detection.overlap import find_overlaps, load_patterns
from pattern_detection.selection import (
    CLASSES, CSV_SUBDIR, build_manifests, copy_selected_csvs, csv_dir, images_dir,
)

WINDOWS = {
    "v_top": [("AS4", 0, 10)],
    "v_bottom": [("AS5", 0, 10)],
    "double_top": [("EURUSD", 0, 10), ("EURUSD", 6, 16)],        # overlap 4h of 10h = 0.4
    "double_bottom": [("AS1", 0, 10), ("AS1", 20, 30)],          # disjoint
    "triple_top": [("AS6", 0, 10)],
    "triple_bottom": [("AS7", 0, 10)],
    "head_shoulders": [("AS2", 0, 10)],
    "inv_head_shoulders": [("AS3", 0, 10)],
}


class DatasetToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ds, self.out = make_output(self.tmp, WINDOWS)
        self.spec = CLASSES["double_top"]

    def test_copy_csv_puts_matching_csvs_next_to_the_images_without_renaming(self):
        res = copy_selected_csvs(self.ds, self.out)
        self.assertEqual({k: v["copied"] for k, v in res.items()},
                         {"v_top": 1, "v_bottom": 1, "double_top": 2, "double_bottom": 2, "triple_top": 1,
                          "triple_bottom": 1, "head_shoulders": 1, "inv_head_shoulders": 1})
        for spec in CLASSES.values():
            images = sorted(p.stem for p in images_dir(self.ds, spec).glob("*.png"))
            csvs = sorted(p.stem for p in csv_dir(self.ds, spec).glob("*.csv"))
            self.assertEqual(images, csvs)                                          # same names, one CSV per image
            for name in csvs:                                                       # byte-identical copy of the original
                self.assertEqual((csv_dir(self.ds, spec) / f"{name}.csv").read_bytes(),
                                 (self.out / spec.export_csv_folder / f"{name}.csv").read_bytes())
        self.assertEqual(sorted(p.name for p in images_dir(self.ds, self.spec).glob("*.png"))[0][:4], "0001")  # untouched
        self.assertTrue((self.out / self.spec.export_csv_folder / "0001_EURUSD_1H.csv").exists())      # source kept

    def test_only_selected_images_get_a_csv(self):
        (images_dir(self.ds, self.spec) / "0002_EURUSD_1H.png").unlink()
        res = copy_selected_csvs(self.ds, self.out)
        self.assertEqual(res["double_top"]["copied"], 1)
        self.assertEqual([p.name for p in csv_dir(self.ds, self.spec).glob("*.csv")], ["0001_EURUSD_1H.csv"])

    def test_stale_csv_is_removed_when_an_image_is_deselected(self):
        copy_selected_csvs(self.ds, self.out)
        (images_dir(self.ds, self.spec) / "0002_EURUSD_1H.png").unlink()
        res = copy_selected_csvs(self.ds, self.out)
        self.assertEqual(res["double_top"]["removed"], 1)
        self.assertEqual([p.name for p in csv_dir(self.ds, self.spec).glob("*.csv")], ["0001_EURUSD_1H.csv"])

    def test_copy_csv_fails_for_image_not_in_output_and_copies_nothing(self):
        Image.new("RGB", (8, 8), (1, 2, 3)).save(images_dir(self.ds, self.spec) / "0099_EURUSD_1H.png")
        with self.assertRaises(ValueError) as ctx:
            copy_selected_csvs(self.ds, self.out)
        self.assertIn("0099_EURUSD_1H.png", str(ctx.exception))
        self.assertFalse((self.ds / CSV_SUBDIR).exists())

    def test_copy_csv_detects_image_of_another_run_with_the_same_name(self):
        Image.new("RGB", (8, 8), (250, 250, 250)).save(images_dir(self.ds, self.spec) / "0001_EURUSD_1H.png")
        with self.assertRaises(ValueError) as ctx:
            copy_selected_csvs(self.ds, self.out)
        self.assertIn("differs", str(ctx.exception))
        copy_selected_csvs(self.ds, self.out, verify=False)                         # explicit opt-out works

    def test_copy_csv_fails_if_the_csv_of_an_image_is_missing(self):
        (self.out / self.spec.export_csv_folder / "0001_EURUSD_1H.csv").unlink()
        with self.assertRaises(ValueError) as ctx:
            copy_selected_csvs(self.ds, self.out)
        self.assertIn("0001_EURUSD_1H.csv", str(ctx.exception))

    def test_class_folders_are_numbered_v_top_first(self):
        self.assertEqual([s.dataset_folder for s in CLASSES.values()],
                         ["1_V_Top", "2_V_Bottom", "3_Double_Top", "4_Double_Bottom", "5_Triple_Top", "6_Triple_Bottom",
                          "7_Head_and_Shoulders", "8_Inverse_Head_and_Shoulders"])
        self.assertEqual(list(CLASSES), ["v_top", "v_bottom", "double_top", "double_bottom", "triple_top",
                                         "triple_bottom", "head_shoulders", "inv_head_shoulders"])

    def test_missing_image_folder_gives_helpful_error(self):
        import shutil
        shutil.rmtree(images_dir(self.ds, self.spec))
        with self.assertRaises(FileNotFoundError) as ctx:
            copy_selected_csvs(self.ds, self.out)
        self.assertIn("3_Double_Top", str(ctx.exception))

    def test_restore_names_renames_old_selection_back(self):
        tmp = Path(tempfile.mkdtemp())
        ds, out = make_output(tmp, WINDOWS, rename_selected=True)                    # 001_EURUSD_1H.png style
        with self.assertRaises(ValueError) as ctx:
            copy_selected_csvs(ds, out)
        self.assertIn("--restore-names", str(ctx.exception))
        res = copy_selected_csvs(ds, out, restore_names=True)
        self.assertEqual(res["double_top"]["renamed"], 2)
        self.assertEqual(sorted(p.name for p in images_dir(ds, self.spec).glob("*.png")),
                         ["0001_EURUSD_1H.png", "0002_EURUSD_1H.png"])
        self.assertEqual(sorted(p.name for p in csv_dir(ds, self.spec).glob("*.csv")),
                         ["0001_EURUSD_1H.csv", "0002_EURUSD_1H.csv"])

    def test_manifest_links_every_image_to_its_row_by_name(self):
        written = build_manifests(self.ds, self.out)
        self.assertEqual(set(written), set(CLASSES))
        table = pd.read_csv(written["double_top"])
        self.assertEqual(table.image.tolist(), ["0001_EURUSD_1H.png", "0002_EURUSD_1H.png"])
        self.assertEqual(table.csv.tolist(), ["0001_EURUSD_1H.csv", "0002_EURUSD_1H.csv"])
        self.assertEqual(table.pattern_id.tolist(), [1, 2])
        self.assertIn("top1_time", table.columns)

    def test_manifest_only_contains_selected_images(self):
        (images_dir(self.ds, self.spec) / "0001_EURUSD_1H.png").unlink()
        table = pd.read_csv(build_manifests(self.ds, self.out, only=["double_top"])["double_top"])
        self.assertEqual(table.image.tolist(), ["0002_EURUSD_1H.png"])
        self.assertEqual(table.image_number.tolist(), [2])

    def test_manifest_fails_for_renamed_image(self):
        tmp = Path(tempfile.mkdtemp())
        ds, out = make_output(tmp, WINDOWS, rename_selected=True)
        with self.assertRaises(ValueError) as ctx:
            build_manifests(ds, out)
        self.assertIn("001_AS4_1H.png", str(ctx.exception))   # first class checked = 1_V_Top

    def test_overlap_values(self):
        build_manifests(self.ds, self.out)
        patterns, missing = load_patterns(self.ds, "image")
        self.assertEqual((len(patterns), missing), (10, []))
        pairs = find_overlaps(patterns)
        self.assertEqual(len(pairs), 1)
        row = pairs.iloc[0]
        self.assertAlmostEqual(row.overlap, 0.4)
        self.assertEqual(row.type, "same class / same timeframe")

    def test_cli_copy_csv_and_overlap_report(self):
        cli_main(["copy-csv", "--dataset-dir", str(self.ds), "--output-dir", str(self.out)])
        self.assertEqual(len(list((self.ds / CSV_SUBDIR).glob("*/*.csv"))), 10)
        self.assertTrue((self.ds / self.spec.manifest_csv).exists())                # manifests are written too
        reports = self.tmp / "reports"
        cli_main(["overlap", "--dataset-dir", str(self.ds), "--report-dir", str(reports), "--threshold", "0.3"])
        text = (reports / "overlap_report.md").read_text(encoding="utf-8")
        self.assertIn("Overlapping pairs (any overlap): **1**", text)
        self.assertIn("0001_EURUSD_1H.png", text)
        self.assertTrue((reports / "overlap_pairs.csv").exists())
        self.assertTrue((reports / "overlap_histogram.png").exists())

    def test_cli_copy_csv_error_is_a_clean_exit(self):
        Image.new("RGB", (8, 8), (1, 2, 3)).save(images_dir(self.ds, self.spec) / "0099_X_1H.png")
        with self.assertRaises(SystemExit) as ctx:
            cli_main(["copy-csv", "--dataset-dir", str(self.ds), "--output-dir", str(self.out)])
        self.assertIn("0099_X_1H.png", str(ctx.exception))

    def test_overlap_without_manifests_gives_helpful_error(self):
        with self.assertRaises(SystemExit) as ctx:
            cli_main(["overlap", "--dataset-dir", str(self.ds), "--report-dir", str(self.tmp / "r")])
        self.assertIn("manifest", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
