"""Tests of the Triple Top / Triple Bottom detectors on synthetic data (no real market data needed)."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from pattern_detection import PATTERN_KEYS, get_spec, run_batch
from pattern_detection.cli import main as cli_main
from pattern_detection.patterns.triple_bottom import TripleBottomConfig
from pattern_detection.patterns.triple_top import TripleTopConfig
from pattern_detection.timeframe import config_for_timeframe

from test_v_patterns import _noise_walk, _plant, _to_frame, detect, mirror

STARTS = (150, 450)  # bars where the planted patterns begin
RISE = 0.05  # all leg targets are fractions of this price move (5 %)

# base level 0.0 -> dip to -0.5 (below the neckline) -> top1 (1.0) -> valley (0.3) -> top2 -> valley -> top3 -> breakdown
TRIPLE_TOP = [(8, -0.5), (14, 1.0), (9, 0.3), (9, 1.0), (9, 0.3), (9, 1.0), (12, -0.3)]
DOUBLE_TOP = [(8, -0.5), (14, 1.0), (9, 0.3), (9, 1.0), (12, -0.3)]
# same, but Top 2 hugs Top 3 (Top 2 at ~75 % of the Top1 -> Top3 span)
LOPSIDED = [(8, -0.5), (14, 1.0), (12, 0.3), (6, 1.0), (3, 0.3), (3, 1.0), (12, -0.3)]
# Top 2 clearly lower than the other two
UNEQUAL_TOPS = [(8, -0.5), (14, 1.0), (9, 0.3), (9, 0.55), (9, 0.3), (9, 1.0), (12, -0.3)]
# Valley 2 far below Valley 1 (neckline not horizontal)
SLOPING_VALLEYS = [(8, -0.5), (14, 1.0), (9, 0.3), (9, 1.0), (9, -0.1), (9, 1.0), (12, -0.5)]
# the price starts ABOVE the neckline: no upward neckline break before Top 1
NO_PRIOR_BREAK = [(6, 1.0), (9, -0.3), (9, 1.0), (9, -0.3), (9, 1.0), (12, -0.6)]


def frame(legs=TRIPLE_TOP, seed=0, n=700, starts=STARTS):
    close, rng = _noise_walk(n, seed)
    for s in starts:
        _plant(close, s, legs, rise=RISE)
    return _to_frame(close, rng)


class TripleTopTests(unittest.TestCase):
    def test_registry_and_order(self):
        self.assertEqual(PATTERN_KEYS, ("v_top", "v_bottom", "double_top", "double_bottom", "triple_top",
                                        "triple_bottom", "head_and_shoulders", "inverse_head_and_shoulders"))
        self.assertEqual(get_spec("triple_top").config_cls, TripleTopConfig)
        self.assertEqual(get_spec("triple_bottom").config_cls, TripleBottomConfig)
        self.assertEqual((get_spec("triple_top").swing_kind, get_spec("triple_bottom").swing_kind), ("low", "high"))
        self.assertEqual(get_spec("triple_top").candidate_column, "candidate_triples")

    def test_planted_triple_tops_are_found(self):
        pats, _, df = detect("triple_top", frame())
        self.assertEqual(len(pats), len(STARTS))
        for rec, start in zip(pats.to_dict("records"), STARTS):
            self.assertLess(abs(rec["top1_bar"] - (start + 22)), 6)
            self.assertTrue(rec["confirmed"])
            order = [rec["upbreak_bar"], rec["top1_bar"], rec["valley1_bar"], rec["top2_bar"], rec["valley2_bar"],
                     rec["top3_bar"], rec["breakdown_bar"]]
            self.assertEqual(order, sorted(order))
            self.assertEqual(len(set(order)), len(order))
            # the three tops are the highest bodies of the pattern, the break closes below the neckline
            window = df.iloc[rec["top1_bar"] : rec["top3_bar"] + 1]
            self.assertEqual(window["BodyHigh"].max(), max(rec["top1_price"], rec["top2_price"], rec["top3_price"]))
            self.assertAlmostEqual(rec["neckline_price"], min(rec["valley1_price"], rec["valley2_price"]))
            self.assertLess(rec["breakdown_price"], rec["neckline_price"])
            self.assertGreaterEqual(rec["score"], TripleTopConfig().min_score)
            self.assertGreater(rec["top_similarity"], 0.5)
        self.assertEqual(pats["pattern_id"].tolist(), [1, 2])

    def test_triple_bottom_is_the_mirror_image(self):
        top = frame()
        t_pats, _, _ = detect("triple_top", top)
        b_pats, _, _ = detect("triple_bottom", mirror(top))
        self.assertEqual(len(t_pats), len(b_pats))
        self.assertGreater(len(b_pats), 0)
        for t, b in zip(t_pats.to_dict("records"), b_pats.to_dict("records")):
            self.assertEqual(
                (t["upbreak_bar"], t["top1_bar"], t["valley1_bar"], t["top2_bar"], t["valley2_bar"], t["top3_bar"],
                 t["breakdown_bar"]),
                (b["downbreak_bar"], b["bottom1_bar"], b["peak1_bar"], b["bottom2_bar"], b["peak2_bar"],
                 b["bottom3_bar"], b["breakout_bar"]))
            self.assertAlmostEqual(t["top2_price"] + b["bottom2_price"], 200.0, places=6)
            self.assertAlmostEqual(t["neckline_price"] + b["neckline_price"], 200.0, places=6)
            self.assertAlmostEqual(t["score"], b["score"], delta=1.0)
            self.assertGreater(b["breakout_price"], b["neckline_price"])  # bullish: close ABOVE the neckline
            self.assertEqual(b["neckline_price"], max(b["peak1_price"], b["peak2_price"]))  # the HIGHER peak

    def test_triple_bottom_columns(self):
        pats, _, _ = detect("triple_bottom", mirror(frame()))
        for col in ("downbreak_time", "bottom1_time", "peak1_time", "bottom2_time", "peak2_time", "bottom3_time",
                    "breakout_time", "bars_to_breakout", "prior_fall_pct", "higher_bottom_height_pct", "score"):
            self.assertIn(col, pats.columns)
        for col in ("top1_time", "valley1_time", "breakdown_time"):
            self.assertNotIn(col, pats.columns)

    def test_double_top_is_not_a_triple_top(self):
        pats, rejections, _ = detect("triple_top", frame(DOUBLE_TOP))
        self.assertEqual(len(pats), 0, rejections.to_dict())
        # ... and a triple top is not a double top-only world: the V / double detectors are independent
        self.assertGreater(len(detect("double_top", frame(DOUBLE_TOP))[0]), 0)

    def test_lopsided_middle_top_is_rejected(self):
        data = frame(LOPSIDED)
        pats, rejections, _ = detect("triple_top", data)
        self.assertEqual(len(pats), 0, rejections.to_dict())
        self.assertIn("middle_top_off_center", rejections.index)
        relaxed, _, _ = detect("triple_top", data, mid_position_range=(0.1, 0.9))  # position is the only blocker
        self.assertEqual(len(relaxed), len(STARTS))

    def test_unequal_tops_are_not_candidates(self):
        data = frame(UNEQUAL_TOPS)
        pats, rejections, _ = detect("triple_top", data)
        self.assertEqual(len(pats), 0, rejections.to_dict())
        relaxed, _, _ = detect("triple_top", data, tolerance_atr=40.0)  # the tolerance on the tops is what excludes it
        self.assertGreater(len(relaxed), 0)

    def test_valleys_must_be_level(self):
        pats, rejections, _ = detect("triple_top", frame(SLOPING_VALLEYS))
        self.assertEqual(len(pats), 0)
        self.assertIn("valleys_not_level", rejections.index)

    def test_prior_upward_neckline_break_is_required(self):
        data = frame(NO_PRIOR_BREAK)
        strict, rejections, _ = detect("triple_top", data)
        self.assertEqual(len(strict), 0)
        self.assertIn("no_prior_neckline_break", rejections.index)
        relaxed, _, _ = detect("triple_top", data, require_prior_neckline_break=False)
        self.assertEqual(len(relaxed), len(STARTS))
        self.assertTrue(relaxed["upbreak_bar"].isna().all())

    def test_unconfirmed_triple_needs_confirmation_flag(self):
        close, rng = _noise_walk(700, 7)
        _plant(close, 300, TRIPLE_TOP[:-1] + [(5, 0.8)], rise=RISE)  # after Top 3 the price never reaches the neckline
        data = _to_frame(close, rng).iloc[:400]
        strict, rejections, _ = detect("triple_top", data)
        self.assertEqual(len(strict), 0)
        self.assertIn("no_neckline_breakdown", rejections.index)
        loose, _, _ = detect("triple_top", data, confirmation_required=False, min_score=0.0)
        self.assertGreater(len(loose), 0)
        self.assertFalse(loose["confirmed"].any())
        self.assertTrue(loose["breakdown_bar"].isna().all())

    def test_deterministic(self):
        data = frame(seed=11)
        a, _, _ = detect("triple_top", data)
        b, _, _ = detect("triple_top", data)
        pd.testing.assert_frame_equal(a, b)

    def test_bad_config_values(self):
        for kw in ({"min_pattern_width": 8}, {"min_side_width": 1}, {"mid_position_range": (0.7, 0.3)},
                   {"tolerance_atr": 0}, {"valley_tolerance_atr": -1}, {"min_leg_efficiency": 2},
                   {"min_score": 101}, {"max_bars_per_height_atr": 0}, {"atr_window": 3}):
            with self.assertRaises(ValueError, msg=str(kw)):
                TripleTopConfig(**kw)
        with self.assertRaises(TypeError):
            TripleTopConfig(not_a_parameter=1)

    def test_timeframe_adaptation_scales_the_triple_widths(self):
        cfg = TripleTopConfig()
        same = config_for_timeframe(cfg, "15M", 15, bar_exponent=0.0)
        self.assertEqual((same.min_pattern_width, same.max_pattern_width, same.min_side_width),
                         (cfg.min_pattern_width, cfg.max_pattern_width, cfg.min_side_width))
        wider = config_for_timeframe(cfg, "15M", 15, bar_exponent=0.25)
        self.assertGreater(wider.max_pattern_width, cfg.max_pattern_width)
        self.assertGreaterEqual(wider.min_side_width, cfg.min_side_width)
        self.assertGreater(wider.prior_trend_lookback, cfg.prior_trend_lookback)


class TripleBatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        data = frame()
        for name, f in (("EURUSD_4H", data), ("GBPJPY_4H", mirror(data))):
            out = f.reset_index().rename(columns={"Datetime": "Date"})
            out["Date"] = out["Date"].dt.strftime("%Y-%m-%d %H:%M:%S")
            out.to_csv(self.tmp / f"{name}.csv", index=False)
        self.csvs = [self.tmp / "EURUSD_4H.csv", self.tmp / "GBPJPY_4H.csv"]

    def test_images_csvs_and_image_range(self):
        for key, first, pre, brk in (("triple_top", "top1", "upbreak", "breakdown"),
                                     ("triple_bottom", "bottom1", "downbreak", "breakout")):
            spec = get_spec(key)
            res = run_batch(spec, self.csvs, spec.config_cls(), self.tmp / f"{key}_patterns")
            self.assertTrue((res.summary["status"] == "ok").all(), key)
            self.assertGreater(res.total_images, 0)
            self.assertIn("candidate_triples", res.summary.columns)
            self.assertEqual(res.out_dir.name, f"{key}_patterns")
            self.assertEqual(res.csv_dir.name, f"{key}_patterns_csv")
            numbers = sorted(int(p.name.split("_")[0]) for p in res.all_images)
            self.assertEqual(numbers, list(range(1, res.total_images + 1)))
            for rec in res.patterns.to_dict("records"):
                bars = pd.read_csv(res.csv_dir / f"{rec['file_name']}.csv", parse_dates=["Datetime"])
                self.assertEqual(bars["Datetime"].iloc[0], rec[f"{pre}_time"])   # image starts at the prior neckline break
                self.assertEqual(bars["Datetime"].iloc[-1], rec[f"{brk}_time"])  # ... and ends at the confirming break
                self.assertIn(rec[f"{first}_time"], set(bars["Datetime"]))

    def test_selection_class_spec_columns_exist_in_the_detector_output(self):
        from pattern_detection.selection import CLASSES
        for key in ("triple_top", "triple_bottom"):
            spec, cls = get_spec(key), CLASSES[key]
            res = run_batch(spec, self.csvs, spec.config_cls(), self.tmp / f"{key}_cols")
            for col in (cls.first_extreme, cls.pre_break, cls.confirm_break, cls.last_extreme):
                self.assertIn(col, res.patterns.columns, (key, col))
            self.assertEqual((cls.export_folder, cls.all_csv), (spec.default_export_dir, spec.default_output_csv))

    def test_cli_triple_only_and_all(self):
        out = self.tmp / "only"
        cli_main(["triple_top", "--csv-dir", str(self.tmp), "--output-dir", str(out), "--quiet"])
        self.assertTrue((out / "triple_top_patterns").is_dir())
        self.assertTrue((out / "triple_top_patterns_csv").is_dir())
        self.assertTrue((out / "triple_tops_all.csv").exists())
        self.assertTrue((out / "triple_top_summary.csv").exists())
        out_all = self.tmp / "all"
        cli_main(["all", "--csv-dir", str(self.tmp), "--output-dir", str(out_all), "--quiet", "--set", "min_score=0",
                  "--assets", "EURUSD"])
        report = (out_all / "extraction_report.md").read_text(encoding="utf-8")
        order = [report.index(title) for title in ("V-Top", "V-Bottom", "Double Top", "Double Bottom", "Triple Top",
                                                   "Triple Bottom", "Head and Shoulders", "Inverse Head and Shoulders")]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
