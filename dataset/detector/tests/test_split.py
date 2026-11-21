"""Tests of the leakage-free split on synthetic data (no real dataset needed)."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from PIL import Image

from dataset_helpers import make_output
from pattern_detection.cli import main as cli_main
from pattern_detection.overlap import find_overlaps
from pattern_detection.selection import CLASSES, IMAGES_SUBDIR, build_manifests, copy_selected_csvs, csv_dir, images_dir
from pattern_detection.split import (
    DEFAULT_RATIOS, assign_splits, bar_window, build_groups, load_selected, resolve_ratios, run_split,
    verify_no_leakage,
)


def make_dataset(root: Path, windows: dict, pad_hours: int = 0):
    """windows = {class key: [(asset, start_h, end_h), ...]}. Writes output/ like the detectors, 'selects' every image
    by hand (copy with the original name), copies the CSVs next to them and writes the manifests."""
    ds, out = make_output(root, windows, pad_hours=pad_hours)
    copy_selected_csvs(ds, out)
    build_manifests(ds, out)
    return ds, out


def big_windows(n_chain=30, n_single=30):
    """Per class: n_chain patterns on EURUSD that overlap the other classes' patterns (one group per chain slot, all eight classes) and n_single
    isolated patterns on GBPUSD."""
    w = {}
    for c, key in enumerate(CLASSES):
        chain = [("EURUSD", 100 * k + 3 * c, 100 * k + 3 * c + 10) for k in range(n_chain)]
        single = [("GBPUSD", 1000 * k + 100 * c, 1000 * k + 100 * c + 10) for k in range(n_single)]
        w[key] = chain + single
    return w


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ds, self.out = make_dataset(self.tmp, big_windows())
        self.split_dir = self.tmp / "splits"

    def run_it(self, **kw):
        return run_split(self.ds, self.split_dir, **kw)

    def test_no_overlapping_pair_crosses_a_split(self):
        df = self.run_it()["split"]
        pairs = find_overlaps(load_selected(self.ds, "window"))
        self.assertGreater(len(pairs), 0)
        split_of = dict(zip(df.uid, df.split))
        for r in pairs.itertuples():
            self.assertEqual(split_of[f"{r.cls_a}/{r.img_a}"], split_of[f"{r.cls_b}/{r.img_b}"])

    def test_groups_are_whole(self):
        df = self.run_it()["split"]
        self.assertTrue((df.groupby("group_id").split.nunique() == 1).all())
        self.assertEqual(df.group_size.max(), len(CLASSES))           # one pattern of each class per chain slot

    def test_ratios_overall_and_per_class(self):
        df = self.run_it()["split"]
        n = len(df)
        for name, ratio in zip(("train", "val", "test"), DEFAULT_RATIOS):
            self.assertAlmostEqual((df.split == name).sum() / n, ratio, delta=0.02)
        per_class = df.groupby(["cls", "split"]).size().unstack()
        self.assertTrue((per_class > 0).all().all())                  # every class in every split
        for cls_key, row in per_class.iterrows():
            self.assertAlmostEqual(row["train"] / row.sum(), 0.70, delta=0.04)

    def test_deterministic_and_seed_dependent(self):
        a = self.run_it(seed=1)["split"].set_index("uid").split
        b = self.run_it(seed=1)["split"].set_index("uid").split
        c = self.run_it(seed=2)["split"].set_index("uid").split
        self.assertTrue(a.equals(b))
        self.assertFalse(a.equals(c.reindex(a.index)))

    def test_exact_image_window_is_used_not_only_detector_span(self):
        """Detector spans are disjoint, but the exported images contain 8 padding bars -> the images overlap."""
        tmp = Path(tempfile.mkdtemp())
        windows = {k: [("EURUSD", 500 * c, 500 * c + 10)] for c, k in enumerate(CLASSES)}
        windows["double_top"] = [("EURUSD", 0, 10)]
        windows["double_bottom"] = [("EURUSD", 14, 24)]                # starts 4 h after the first one ends
        windows["head_shoulders"] = [("EURUSD", 2000, 2010)]
        windows["inv_head_shoulders"] = [("EURUSD", 3000, 3010)]
        windows["v_top"] = [("EURUSD", 4000, 4010)]
        windows["v_bottom"] = [("EURUSD", 5000, 5010)]
        windows["triple_top"] = [("EURUSD", 6000, 6010)]
        windows["triple_bottom"] = [("EURUSD", 7000, 7010)]
        ds, out = make_dataset(tmp, windows, pad_hours=8)
        g_window = build_groups(load_selected(ds, "window"))
        g_image = build_groups(load_selected(ds, "image"))
        self.assertEqual(g_window.group_size.max(), 2)
        self.assertEqual(g_image.group_size.max(), 1)

    def test_bar_window_includes_duration_of_last_bar(self):
        p = self.tmp / "d.csv"
        pd.DataFrame({"Datetime": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]), "Open": 1}).to_csv(p, index=False)
        start, end = bar_window(p, "1D")
        self.assertEqual((start, end), (pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-04")))

    def test_embargo_links_close_patterns(self):
        tmp = Path(tempfile.mkdtemp())
        windows = {k: [("EURUSD", 1000 * c, 1000 * c + 10)] for c, k in enumerate(CLASSES)}
        windows["double_bottom"] = [("EURUSD", 14, 24)]                # 4 h gap to the double top (0-10)
        windows["double_top"] = [("EURUSD", 0, 10)]
        windows["v_top"] = [("EURUSD", 8000, 8010)]
        windows["v_bottom"] = [("EURUSD", 9000, 9010)]
        ds, out = make_dataset(tmp, windows)
        patterns = load_selected(ds, "window")
        self.assertEqual(build_groups(patterns).group_size.max(), 1)
        self.assertEqual(build_groups(patterns, embargo_hours=6).group_size.max(), 2)

    def test_verify_detects_leakage(self):
        df = self.run_it()["split"].copy()
        multi = df[df.group_size > 1].iloc[0]
        flip = {"train": "test", "val": "test", "test": "train"}
        df.loc[df.uid == multi.uid, "split"] = flip[multi.split]
        with self.assertRaises(ValueError) as ctx:
            verify_no_leakage(df)
        self.assertIn("LEAKAGE", str(ctx.exception))

    def test_identical_images_in_two_splits_are_rejected(self):
        df = self.run_it()["split"].copy()
        a, b = df[df.split == "train"].iloc[0], df[df.split == "test"].iloc[0]
        (self.ds / IMAGES_SUBDIR / b.dataset_folder / b.image).write_bytes(
            (self.ds / IMAGES_SUBDIR / a.dataset_folder / a.image).read_bytes())
        with self.assertRaises(ValueError):
            verify_no_leakage(df, dataset_dir=self.ds)

    def test_bad_ratios(self):
        for bad in ((0.5, 0.2, 0.2), (0.8, 0.3, -0.1), (1.0, 0.0)):
            with self.assertRaises(ValueError):
                assign_splits(build_groups(load_selected(self.ds)), bad)

    def test_missing_manifest_and_missing_csv(self):
        (self.ds / CLASSES["double_top"].manifest_csv).unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_it()
        build_manifests(self.ds, self.out)
        next(csv_dir(self.ds, CLASSES["double_top"]).glob("*.csv")).unlink()       # CSV of a selected image is gone
        with self.assertRaises(FileNotFoundError) as ctx:
            self.run_it()
        self.assertIn("copy-csv", str(ctx.exception))
        self.run_it(span="image", copy_files=False)                   # fallback without the per-image csv works

    def test_cli_copies_images_and_csvs_with_original_names_and_keeps_selected_dataset(self):
        before = sorted(p.relative_to(self.ds).as_posix() for p in self.ds.rglob("*") if p.is_file())
        cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split_dir)])
        manifest = pd.read_csv(self.split_dir / "split_manifest.csv")
        self.assertEqual(len(manifest), 480)
        self.assertTrue((self.split_dir / "split_report.md").exists())
        for rec in manifest.itertuples():
            folder = CLASSES[rec.cls].dataset_folder
            self.assertTrue((self.split_dir / "images" / rec.split / folder / rec.image).exists())
            self.assertTrue((self.split_dir / "csv" / rec.split / folder / rec.csv).exists())
            self.assertEqual(rec.csv, Path(rec.image).stem + ".csv")                # same names as in the selection
            self.assertEqual((self.split_dir / "csv" / rec.split / folder / rec.csv).read_bytes(),
                             (csv_dir(self.ds, CLASSES[rec.cls]) / rec.csv).read_bytes())
        self.assertEqual(sum(1 for _ in self.split_dir.glob("images/*/*/*.png")), 480)   # every image exactly once
        self.assertEqual(sum(1 for _ in self.split_dir.glob("csv/*/*/*.csv")), 480)
        after = sorted(p.relative_to(self.ds).as_posix() for p in self.ds.rglob("*") if p.is_file())
        self.assertEqual(before, after)                                             # dataset 2 is untouched

    def test_rerun_replaces_old_split_and_no_copy_skips_files(self):
        self.run_it(seed=1)
        stale = self.split_dir / "images" / "train" / "old.png"
        stale.parent.mkdir(parents=True, exist_ok=True)
        stale.write_bytes(b"x")
        self.run_it(seed=2)
        self.assertFalse(stale.exists())
        self.assertEqual(sum(1 for _ in self.split_dir.glob("images/*/*/*.png")), 480)
        tmp = Path(tempfile.mkdtemp())
        run_split(self.ds, tmp / "s", copy_files=False)
        self.assertTrue((tmp / "s" / "split_manifest.csv").exists())
        self.assertFalse((tmp / "s" / "images").exists())

    def test_broken_selection_does_not_destroy_the_previous_split(self):
        self.run_it()
        next(csv_dir(self.ds, CLASSES["double_top"]).glob("*.csv")).unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_it()
        self.assertEqual(sum(1 for _ in self.split_dir.glob("images/*/*/*.png")), 480)


    # ---- split sizes chosen on the command line (percent) ------------------------------------------------------
    def test_resolve_ratios(self):
        self.assertEqual(resolve_ratios(), DEFAULT_RATIOS)
        for got, want in ((resolve_ratios(80, 10, 10), (0.8, 0.1, 0.1)),
                          (resolve_ratios(train=60, val=20), (0.6, 0.2, 0.2)),        # test = remainder
                          (resolve_ratios(val=10, test=10), (0.8, 0.1, 0.1)),         # train = remainder
                          (resolve_ratios(train=80, test=20), (0.8, 0.0, 0.2)),
                          (resolve_ratios(ratios=(0.7, 0.2, 0.1)), (0.7, 0.2, 0.1)),   # fractions
                          (resolve_ratios(ratios=(70, 20, 10)), (0.7, 0.2, 0.1))):     # percentages
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b)

    def test_resolve_ratios_rejects_bad_input(self):
        for kw in (dict(train=80, val=10, test=20), dict(train=70), dict(train=90, val=20),
                   dict(train=110, val=-5, test=-5), dict(ratios=(50, 30, 30)), dict(ratios=(0.5, 0.2, 0.2)),
                   dict(train=70, val=15, test=15, ratios=(0.7, 0.15, 0.15))):
            with self.assertRaises(ValueError, msg=str(kw)):
                resolve_ratios(**kw)

    def test_cli_percentages_are_followed_without_overlap(self):
        for flags, want in ((["--train", "60", "--val", "20", "--test", "20"], (0.6, 0.2, 0.2)),
                            (["--train", "80", "--val", "10"], (0.8, 0.1, 0.1)),
                            (["--ratios", "50", "25", "25"], (0.5, 0.25, 0.25))):
            cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split_dir), *flags])
            manifest = pd.read_csv(self.split_dir / "split_manifest.csv")
            self.assertEqual(len(manifest), 480)
            for name, ratio in zip(("train", "val", "test"), want):
                self.assertAlmostEqual((manifest.split == name).mean(), ratio, delta=0.03)
            split_of = dict(zip(manifest.cls + "/" + manifest.image, manifest.split))
            for r in find_overlaps(load_selected(self.ds, "window")).itertuples():   # still leakage-free
                self.assertEqual(split_of[f"{r.cls_a}/{r.img_a}"], split_of[f"{r.cls_b}/{r.img_b}"])

    def test_cli_zero_percent_split_is_empty(self):
        cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split_dir),
                  "--train", "80", "--val", "0", "--test", "20"])
        manifest = pd.read_csv(self.split_dir / "split_manifest.csv")
        self.assertEqual(set(manifest.split), {"train", "test"})
        self.assertFalse((self.split_dir / "images" / "val").exists())

    def test_cli_wrong_percentages_exit_with_a_message(self):
        for flags in (["--train", "70", "--val", "20", "--test", "20"], ["--train", "70"],
                      ["--train", "70", "--ratios", "0.7", "0.15", "0.15"]):
            with self.assertRaises(SystemExit) as ctx:
                cli_main(["split", "--dataset-dir", str(self.ds), "--split-dir", str(self.split_dir), *flags])
            self.assertTrue(str(ctx.exception))                      # a readable message, not a traceback


if __name__ == "__main__":
    unittest.main()
