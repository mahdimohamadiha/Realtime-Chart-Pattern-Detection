"""Smoke / regression tests on synthetic data (no real market data needed)."""

import os
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from pattern_detection import (
    PATTERN_KEYS, extract_csv_files, filter_csv_files, find_default_data, get_spec, run_batch, save_tables, zip_images,
)
from pattern_detection.cli import main as cli_main
from pattern_detection.timeframe import config_for_timeframe, parse_timeframe_minutes


def write_synthetic_csv(path, n=5000, seed=0, freq="15min"):
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    close = 100 + (np.cumsum(rng.normal(0, 1, n)) * 0.6 + 8 * np.sin(t / 37.0) + 4 * np.sin(t / 11.0)) * 0.05
    open_ = np.r_[close[0], close[:-1]] + rng.normal(0, 0.02, n)
    high = np.maximum(open_, close) + np.abs(rng.normal(0, 0.03, n))
    low = np.minimum(open_, close) - np.abs(rng.normal(0, 0.03, n))
    idx = pd.date_range("2024-01-01", periods=n, freq=freq)
    pd.DataFrame(
        {"Date": idx.strftime("%Y-%m-%d %H:%M:%S"), "Open": open_, "High": high, "Low": low, "Close": close}
    ).to_csv(path, index=False)


class TimeframeTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_timeframe_minutes("15M"), 15)
        self.assertEqual(parse_timeframe_minutes("1H"), 60)
        self.assertEqual(parse_timeframe_minutes("H4"), 240)
        self.assertEqual(parse_timeframe_minutes("1D"), 1440)
        self.assertIsNone(parse_timeframe_minutes("banana"))

    def test_config_adaptation_is_identity_with_zero_exponent(self):
        for key in PATTERN_KEYS:
            cfg = get_spec(key).config_cls()
            adapted = config_for_timeframe(cfg, "15M", 15, bar_exponent=0.0)
            self.assertEqual(cfg.min_pattern_width, adapted.min_pattern_width)
            self.assertEqual(cfg.swing_distance, adapted.swing_distance)


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.csvs = []
        for i, (name, freq) in enumerate([("EURUSD_15M", "15min"), ("GBPJPY_4H", "4h")]):
            p = self.tmp / f"{name}.csv"
            write_synthetic_csv(p, seed=i, freq=freq)
            self.csvs.append(p)

    def test_every_pattern_runs_and_is_deterministic(self):
        for key in PATTERN_KEYS:
            spec = get_spec(key)
            cfg = spec.config_cls(min_score=0.0, prominence_atr=0.5)
            first = run_batch(spec, self.csvs, cfg, self.tmp / f"{key}_a")
            second = run_batch(spec, self.csvs, cfg, self.tmp / f"{key}_b")
            self.assertTrue((first.summary["status"] == "ok").all(), key)
            self.assertEqual(first.total_patterns, second.total_patterns, key)
            self.assertEqual(first.total_patterns, len(first.all_images), key)
            for img in first.all_images:
                self.assertTrue(img.exists())

    def test_outputs_are_written(self):
        spec = get_spec("double_bottom")
        result = run_batch(spec, self.csvs, spec.config_cls(min_score=0.0), self.tmp / "images")
        saved = save_tables(result, "summary.csv", "all.csv")
        self.assertTrue(all(p.exists() for p in saved))
        self.assertTrue(zip_images(result).exists())

    def test_files_are_named_number_asset_timeframe_with_ohlcv_csv(self):
        import re
        spec = get_spec("double_bottom")
        result = run_batch(spec, self.csvs, spec.config_cls(min_score=0.0, prominence_atr=0.5), self.tmp / "named")
        self.assertGreater(len(result.all_images), 0)
        for img, csv in zip(result.all_images, result.all_csvs):
            self.assertRegex(img.name, r"^\d{4}_(EURUSD_15M|GBPJPY_4H)\.png$")
            self.assertEqual(csv.name, img.stem + ".csv")
            table = pd.read_csv(csv)
            self.assertEqual(list(table.columns), ["Datetime", "Open", "High", "Low", "Close"])
            self.assertGreater(len(table), 5)
            self.assertTrue((table["High"] >= table[["Open", "Close"]].max(axis=1)).all())
        # images and CSVs live in two sibling folders, same file names, nothing in the legacy naming
        image_dir, csv_dir = self.tmp / "named", self.tmp / "named_csv"
        self.assertEqual((result.out_dir, result.csv_dir), (image_dir, csv_dir))
        image_names = sorted(p.name for p in image_dir.iterdir())
        csv_names = sorted(p.name for p in csv_dir.iterdir())
        self.assertEqual(len(image_names), len(result.all_images))
        self.assertTrue(all(n.endswith(".png") for n in image_names))      # no CSV between the images
        self.assertTrue(all(n.endswith(".csv") for n in csv_names))        # no image between the CSVs
        self.assertEqual([n[:-4] for n in image_names], [n[:-4] for n in csv_names])
        self.assertFalse(any("_pattern_" in n for n in image_names + csv_names))
        self.assertEqual(int(result.summary["csv_saved"].sum()), len(result.all_images))
        # re-running removes old files (also CSVs that an older version wrote into the image folder)
        (image_dir / "0001_OLD_1H.csv").write_text("x")
        again = run_batch(spec, self.csvs[:1], spec.config_cls(min_score=0.0, prominence_atr=0.5), self.tmp / "named")
        self.assertEqual(len(list(image_dir.iterdir())), len(again.all_images))
        self.assertEqual(len(list(csv_dir.iterdir())), len(again.all_images))
        # the ZIP contains images and CSVs, in the same two folders
        import zipfile as zf
        with zf.ZipFile(zip_images(again)) as z:
            self.assertEqual(len(z.namelist()), 2 * len(again.all_images))
            self.assertEqual({n.split("/")[0] for n in z.namelist()}, {"named", "named_csv"})
        # an explicit csv_dir is honoured
        spec2 = run_batch(spec, self.csvs[:1], spec.config_cls(min_score=0.0, prominence_atr=0.5), self.tmp / "i2",
                          csv_dir=self.tmp / "elsewhere")
        self.assertEqual(len(list((self.tmp / "elsewhere").glob("*.csv"))), len(spec2.all_images))

    def test_numbers_run_over_all_files_and_last_number_is_the_total(self):
        import re
        spec = get_spec("double_bottom")
        result = run_batch(spec, self.csvs, spec.config_cls(min_score=0.0, prominence_atr=0.5), self.tmp / "numbered")
        per_file = result.summary.set_index("file")["patterns_extracted"]
        self.assertGreater(int(per_file.min()), 0, "both files must contain patterns for this test")  # else weak test
        total = result.total_images
        numbers = sorted(int(re.match(r"^(\d+)_", p.name)[1]) for p in result.all_images)
        self.assertEqual(numbers, list(range(1, total + 1)))          # 1..N, no gap, no duplicate
        self.assertEqual(max(numbers), total)                          # the last image number = number of images
        csv_numbers = sorted(int(re.match(r"^(\d+)_", p.name)[1]) for p in (self.tmp / "numbered_csv").glob("*.csv"))
        self.assertEqual(csv_numbers, numbers)                         # every image has its CSV with the same number
        # the detector table links the file name and the per-file pattern_id
        pats = result.patterns
        self.assertEqual(sorted(pats["image_number"]), numbers)
        self.assertEqual(pats["file_name"].map(lambda n: int(n.split("_")[0])).tolist(), pats["image_number"].tolist())
        for _, group in pats.groupby("source_file"):
            self.assertEqual(group["pattern_id"].tolist(), list(range(1, len(group) + 1)))  # restarts per file
        second = result.summary.iloc[1]
        self.assertEqual(int(second["first_number"]), int(result.summary.iloc[0]["last_number"]) + 1)

    def test_report_counts_images_and_csvs_per_pattern_timeframe_and_symbol(self):
        from pattern_detection.report import build_report_tables, save_report
        runs = []
        for key in ("double_bottom", "double_top"):
            spec = get_spec(key)
            runs.append((spec, run_batch(spec, self.csvs, spec.config_cls(min_score=0.0, prominence_atr=0.5),
                                         self.tmp / f"{key}_patterns")))
        tables = build_report_tables(runs)
        by_pattern = tables["by_pattern"]
        self.assertEqual(by_pattern["images"].tolist(), [r.total_images for _, r in runs])
        self.assertEqual(by_pattern["images"].tolist(), by_pattern["csv_files_exported"].tolist())
        self.assertTrue((by_pattern["check"] == "OK").all())
        self.assertEqual(by_pattern["last_number"].tolist(), by_pattern["images"].tolist())
        grand_total = int(by_pattern["images"].sum())
        tf = tables["by_timeframe"].set_index("timeframe")
        self.assertEqual(int(tf.loc["Total", "Total"]), grand_total)
        self.assertEqual(list(tf.index[:-1]), ["15M", "4H"])          # natural timeframe order
        at = tables["by_asset_timeframe"].set_index("asset")
        self.assertEqual(int(at.loc["Total", "Total"]), grand_total)
        self.assertEqual(int(at.loc["EURUSD", "15M"]) + int(at.loc["GBPJPY", "4H"]), grand_total)
        text, files = save_report(runs, self.tmp)
        self.assertIn("Images exported: **%d**" % grand_total, text)
        self.assertTrue((self.tmp / "extraction_report.md").exists())
        self.assertTrue((self.tmp / "extraction_report_by_timeframe.csv").exists())
        # a missing CSV is noticed
        next(iter(sorted((self.tmp / "double_bottom_patterns_csv").glob("*.csv")))).unlink()
        self.assertIn("MISMATCH", build_report_tables(runs)["by_pattern"]["check"].tolist())

    def test_volume_column_is_kept_when_present(self):
        p = self.tmp / "AUDCAD_1D.csv"
        write_synthetic_csv(p, freq="1D")
        frame = pd.read_csv(p)
        frame["Volume"] = 1000 + np.arange(len(frame))
        frame.to_csv(p, index=False)
        spec = get_spec("double_bottom")
        result = run_batch(spec, [p], spec.config_cls(min_score=0.0, prominence_atr=0.5), self.tmp / "vol")
        self.assertGreater(len(result.all_csvs), 0)
        first = pd.read_csv(result.all_csvs[0])
        self.assertEqual(list(first.columns), ["Datetime", "Open", "High", "Low", "Close", "Volume"])
        self.assertTrue(result.all_csvs[0].name.endswith("_AUDCAD_1D.csv"))

    def test_broken_file_does_not_stop_batch(self):
        bad = self.tmp / "BROKEN_1H.csv"
        bad.write_text("a,b\n1,2\n")
        spec = get_spec("double_top")
        result = run_batch(spec, [bad, *self.csvs], spec.config_cls(), self.tmp / "out")
        statuses = result.summary.set_index("file")["status"]
        self.assertTrue(statuses["BROKEN_1H.csv"].startswith("ERROR"))
        self.assertEqual(statuses["EURUSD_15M.csv"], "ok")

    def test_cli(self):
        archive = self.tmp / "data.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            for p in self.csvs:
                zf.write(p, p.name)
        out = self.tmp / "cli_out"
        cli_main(["double_bottom", "--zip", str(archive), "--output-dir", str(out), "--set", "min_score=0"])
        self.assertTrue((out / "double_bottom_patterns").is_dir())
        self.assertTrue((out / "double_bottom_summary.csv").exists())
        self.assertTrue((out / "extraction_report.md").exists())
        self.assertTrue((out / "extraction_report_by_asset_timeframe.csv").exists())

    def test_extract_csv_files(self):
        archive = self.tmp / "data.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.write(self.csvs[0], "sub/" + self.csvs[0].name)
        files = extract_csv_files(archive, self.tmp / "x")
        self.assertEqual([f.name for f in files], [self.csvs[0].name])

    def test_filter_csv_files(self):
        kept = filter_csv_files(self.csvs, assets=["eurusd"])
        self.assertEqual([p.name for p in kept], ["EURUSD_15M.csv"])
        kept = filter_csv_files(self.csvs, timeframes=["4h"])
        self.assertEqual([p.name for p in kept], ["GBPJPY_4H.csv"])
        self.assertEqual(len(filter_csv_files(self.csvs)), 2)

    def test_extract_skips_files_already_extracted(self):
        archive = self.tmp / "data.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.write(self.csvs[0], self.csvs[0].name)
        first = extract_csv_files(archive, self.tmp / "x")
        mtime = first[0].stat().st_mtime_ns
        second = extract_csv_files(archive, self.tmp / "x")
        self.assertEqual(second[0].stat().st_mtime_ns, mtime)


class AutoDataTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "data").mkdir()
        self.csv = self.root / "EURUSD_1H.csv"
        write_synthetic_csv(self.csv, n=800, freq="1h")

    def _zip(self, path):
        with zipfile.ZipFile(path, "w") as zf:
            zf.write(self.csv, "Financial_Time_Series_Crypto_CSV/EURUSD_1H.csv")

    def test_finds_named_zip(self):
        self._zip(self.root / "data" / "Financial_Time_Series_Crypto_CSV.zip")
        src = find_default_data([self.root])
        self.assertEqual((src.kind, src.path.name), ("zip", "Financial_Time_Series_Crypto_CSV.zip"))

    def test_extracted_folder_preferred_over_zip(self):
        self._zip(self.root / "data" / "Financial_Time_Series_Crypto_CSV.zip")
        folder = self.root / "data" / "Financial_Time_Series_Crypto_CSV"
        folder.mkdir()
        (folder / "EURUSD_1H.csv").write_bytes(self.csv.read_bytes())
        self.assertEqual(find_default_data([self.root]).kind, "dir")

    def test_single_other_zip_is_fallback(self):
        self._zip(self.root / "data" / "whatever.zip")
        self.assertEqual(find_default_data([self.root]).path.name, "whatever.zip")

    def test_missing_data_gives_helpful_error(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            find_default_data([self.root])
        self.assertIn("Financial_Time_Series_Crypto_CSV", str(ctx.exception))

    def test_cli_without_data_arguments(self):
        self._zip(self.root / "data" / "Financial_Time_Series_Crypto_CSV.zip")
        old = Path.cwd()
        try:
            os.chdir(self.root)
            cli_main(["double_bottom", "--set", "min_score=0", "--quiet", "--output-dir", str(self.root / "output")])
        finally:
            os.chdir(old)
        self.assertTrue((self.root / "output" / "double_bottom_patterns").is_dir())
        self.assertTrue((self.root / "output" / "double_bottom_summary.csv").exists())


if __name__ == "__main__":
    unittest.main()
    
