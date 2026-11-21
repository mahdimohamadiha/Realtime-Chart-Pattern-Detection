"""Tests of the V-Top / V-Bottom detectors on synthetic data (no real market data needed)."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from pattern_detection import PATTERN_KEYS, get_spec, run_batch
from pattern_detection.cli import main as cli_main
from pattern_detection.indicators import compute_atr_fraction, detect_swing_points
from pattern_detection.patterns.v_bottom import VBottomConfig
from pattern_detection.patterns.v_top import VTopConfig
from pattern_detection.timeframe import config_for_timeframe

V_STARTS = (150, 400)  # bars where the planted V patterns begin


def _noise_walk(n, seed):
    rng = np.random.default_rng(seed)
    return 100 + np.cumsum(rng.normal(0, 0.15, n)) * 0.3, rng


def _plant(close, start, legs, rise=0.04, overshoot=0.004):
    """Plant a piece-wise linear path starting at close[start]; `legs` = [(bars, fraction_of_rise), ...] cumulative
    targets, e.g. [(12, 1.0), (12, -overshoot/rise)]. The rest of the series is shifted so it stays continuous."""
    base = close[start]
    close[start - 3 : start] = base * (1 + 0.004 * np.arange(3, 0, -1) / 3)  # short slide into the base: a real swing low
    level, path = base, [base]
    for bars, target in legs:
        end = base * (1 + rise * target)
        path += list(level + (end - level) * np.arange(1, bars + 1) / bars)
        level = end
    path = np.array(path)
    close[start : start + len(path)] = path
    if start + len(path) < len(close):
        close[start + len(path) :] += path[-1] - close[start + len(path)]
    return close


def _to_frame(close, rng, freq="4h"):
    n = len(close)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + np.abs(rng.normal(0, 0.03, n))
    low = np.minimum(open_, close) - np.abs(rng.normal(0, 0.03, n))
    idx = pd.date_range("2024-01-01", periods=n, freq=freq, name="Datetime")
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close}, index=idx)


def v_top_frame(n=600, seed=0, up=12, down=12, starts=V_STARTS):
    close, rng = _noise_walk(n, seed)
    for s in starts:
        _plant(close, s, [(up, 1.0), (down, -0.1)])  # rise 4 %, fall back 4.4 % (a bit below the base)
    return _to_frame(close, rng)


def mirror(frame, pivot=200.0):
    """Mirror image of an OHLC frame: a top becomes a bottom."""
    return pd.DataFrame(
        {"Open": pivot - frame["Open"], "High": pivot - frame["Low"], "Low": pivot - frame["High"],
         "Close": pivot - frame["Close"]}, index=frame.index)


def detect(key, frame, **overrides):
    """Run the complete detector (swings -> candidates -> validation -> de-duplication) on a frame."""
    spec = get_spec(key)
    cfg = spec.config_cls(**overrides)
    df = frame.copy()
    df["BodyHigh"] = df[["Open", "Close"]].max(axis=1)
    df["BodyLow"] = df[["Open", "Close"]].min(axis=1)
    df["ATR"] = compute_atr_fraction(df, cfg.atr_window)
    swings = detect_swing_points(df, cfg.prominence_atr, cfg.swing_distance)
    swing_bars = frozenset(swings.loc[swings["kind"] == spec.swing_kind, "bar"].astype(int))
    cands = spec.find_candidates(swings, df["ATR"].to_numpy(dtype=float), cfg)
    valid, rejections = spec.validate_candidates(cands, df, swing_bars, cfg)
    return spec.deduplicate(valid, cfg.max_overlap), rejections, df


class VTopTests(unittest.TestCase):
    def test_registry_and_order(self):
        self.assertEqual(PATTERN_KEYS[:2], ("v_top", "v_bottom"))
        self.assertEqual(len(PATTERN_KEYS), 8)
        self.assertEqual(get_spec("v_top").config_cls, VTopConfig)
        self.assertEqual(get_spec("v_bottom").config_cls, VBottomConfig)
        self.assertEqual((get_spec("v_top").swing_kind, get_spec("v_bottom").swing_kind), ("low", "high"))

    def test_planted_v_tops_are_found(self):
        pats, _, df = detect("v_top", v_top_frame())
        self.assertEqual(len(pats), len(V_STARTS))
        for rec, start in zip(pats.to_dict("records"), V_STARTS):
            self.assertLess(abs(rec["left_bar"] - start), 25)
            self.assertTrue(rec["confirmed"])
            self.assertLess(rec["left_bar"], rec["peak_bar"])
            self.assertLess(rec["peak_bar"], rec["right_bar"])
            self.assertEqual(rec["right_bar"], rec["breakdown_bar"])
            # geometry: the peak is the highest body of the pattern, the break closes below the neckline
            window = df.iloc[rec["left_bar"] : rec["right_bar"] + 1]
            self.assertEqual(window["BodyHigh"].max(), rec["peak_price"])
            self.assertLess(rec["breakdown_price"], rec["neckline_price"])
            self.assertAlmostEqual(rec["neckline_price"], rec["left_price"])
            self.assertLessEqual(rec["leg_ratio"], VTopConfig().max_leg_ratio)
            self.assertGreaterEqual(rec["score"], VTopConfig().min_score)
        self.assertEqual(pats["pattern_id"].tolist(), [1, 2])

    def test_v_bottom_is_the_mirror_image(self):
        top = v_top_frame()
        t_pats, _, _ = detect("v_top", top)
        b_pats, _, _ = detect("v_bottom", mirror(top))
        self.assertEqual(len(t_pats), len(b_pats))
        self.assertGreater(len(b_pats), 0)
        for t, b in zip(t_pats.to_dict("records"), b_pats.to_dict("records")):
            self.assertEqual((t["left_bar"], t["peak_bar"], t["right_bar"]),
                             (b["left_bar"], b["bottom_bar"], b["right_bar"]))
            self.assertAlmostEqual(t["peak_price"] + b["bottom_price"], 200.0, places=6)
            self.assertAlmostEqual(t["left_price"] + b["left_price"], 200.0, places=6)
            self.assertAlmostEqual(t["score"], b["score"], delta=1.0)
            self.assertGreater(b["breakout_price"], b["neckline_price"])  # bullish: close ABOVE the neckline

    def test_v_bottom_columns(self):
        pats, _, _ = detect("v_bottom", mirror(v_top_frame()))
        for col in ("left_time", "bottom_time", "breakout_time", "bars_to_breakout", "score", "pattern_id"):
            self.assertIn(col, pats.columns)
        self.assertNotIn("peak_time", pats.columns)

    def test_double_top_as_a_whole_is_not_a_v_top(self):
        close, rng = _noise_walk(600, 3)
        for s in V_STARTS:  # up 12, down 8 (valley), up 8 (second top), down 14 -> classic double top
            _plant(close, s, [(12, 1.0), (8, 0.35), (8, 1.0), (14, -0.1)])
        pats, rejections, _ = detect("v_top", _to_frame(close, rng))
        # No V spans both tops: the double top's own left base is never used. Only the second top counts as a small V,
        # measured from the valley (the valley is 20 bars after the start of the planted pattern).
        for rec in pats.to_dict("records"):
            self.assertTrue(any(abs(rec["left_bar"] - (s + 20)) <= 3 for s in V_STARTS), rec["left_bar"])
            self.assertLess(rec["pattern_width_bars"], 20)
        self.assertGreater(rejections.get("choppy_second_leg", 0), 0)

    def test_rounded_top_is_rejected(self):
        close, rng = _noise_walk(600, 4)
        for s in V_STARTS:  # smooth parabola instead of a spike: lots of bars near the extreme
            x = np.linspace(-1, 1, 41)
            base = close[s]
            seg = base * (1 + 0.04 * (1 - x**2)) - base * 0.004 * (np.abs(x) > 0.98)
            close[s : s + 41] = seg
            close[s + 41 :] += seg[-1] - close[s + 41]
        pats, rejections, _ = detect("v_top", _to_frame(close, rng), max_leg_ratio=4.0)
        self.assertEqual(len(pats), 0, rejections.to_dict())

    def test_asymmetric_legs_are_rejected(self):
        close, rng = _noise_walk(600, 5)
        for s in V_STARTS:  # slow rise (20 bars) and a very fast fall (4 bars)
            _plant(close, s, [(20, 1.0), (4, -0.1)])
        frame = _to_frame(close, rng)
        pats, rejections, _ = detect("v_top", frame)
        self.assertEqual(len(pats), 0)
        self.assertIn("asymmetric_legs", rejections.index)
        relaxed, _, _ = detect("v_top", frame, max_leg_ratio=6.0)  # the same data passes with a looser symmetry rule
        self.assertGreater(len(relaxed), 0)

    def test_small_moves_are_rejected_in_noise(self):
        close, rng = _noise_walk(3000, 6)
        pats, rejections, _ = detect("v_top", _to_frame(close, rng))
        self.assertEqual(len(pats), 0)
        self.assertIn("v_too_small", rejections.index)

    def test_unconfirmed_v_needs_confirmation_flag(self):
        close, rng = _noise_walk(600, 7)
        _plant(close, 300, [(12, 1.0), (7, 0.5)])  # the fall stops halfway: neckline never broken
        frame = _to_frame(close, rng).iloc[:340]  # and the data ends soon after
        strict, rejections, _ = detect("v_top", frame)
        self.assertEqual(len(strict), 0)
        self.assertIn("no_neckline_breakdown", rejections.index)
        loose, _, _ = detect("v_top", frame, confirmation_required=False, neckline_retrace=1.0, min_score=0.0,
                             max_leg_ratio=3.0)
        self.assertGreater(len(loose), 0)
        self.assertFalse(loose["confirmed"].any())
        self.assertTrue(loose["breakdown_bar"].isna().all())

    def test_neckline_retrace_accepts_partial_return(self):
        close, rng = _noise_walk(600, 8)
        for s in V_STARTS:
            _plant(close, s, [(12, 1.0), (12, 0.12)])  # falls back to within 12 % of the rise above the base
        frame = _to_frame(close, rng)
        full, _, _ = detect("v_top", frame)
        partial, _, _ = detect("v_top", frame, neckline_retrace=0.8)
        self.assertEqual(len(full), 0)
        self.assertEqual(len(partial), len(V_STARTS))

    def test_deterministic(self):
        frame = v_top_frame(seed=11)
        a, _, _ = detect("v_top", frame)
        b, _, _ = detect("v_top", frame)
        pd.testing.assert_frame_equal(a, b)

    def test_bad_config_values(self):
        for kw in ({"min_pattern_width": 30}, {"max_leg_ratio": 0.5}, {"neckline_retrace": 0.0},
                   {"min_leg_efficiency": 1.5}, {"min_score": 120}, {"plateau_band": 0.0}, {"atr_window": 2}):
            with self.assertRaises(ValueError, msg=str(kw)):
                VTopConfig(**kw)
        with self.assertRaises(TypeError):
            VTopConfig(not_a_parameter=1)

    def test_timeframe_adaptation_works_without_prior_trend_lookback(self):
        cfg = VTopConfig()
        same = config_for_timeframe(cfg, "15M", 15, bar_exponent=0.0)
        self.assertEqual((same.min_pattern_width, same.max_pattern_width), (cfg.min_pattern_width, cfg.max_pattern_width))
        wider = config_for_timeframe(cfg, "15M", 15, bar_exponent=0.25)
        self.assertGreater(wider.max_pattern_width, cfg.max_pattern_width)
        self.assertGreater(wider.confirmation_window, cfg.confirmation_window)
        self.assertFalse(hasattr(wider, "prior_trend_lookback"))


class VBatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.top_csv = self.tmp / "EURUSD_4H.csv"
        self.bottom_csv = self.tmp / "GBPJPY_4H.csv"
        frame = v_top_frame()
        for path, f in ((self.top_csv, frame), (self.bottom_csv, mirror(frame))):
            out = f.reset_index().rename(columns={"Datetime": "Date"})
            out["Date"] = out["Date"].dt.strftime("%Y-%m-%d %H:%M:%S")
            out.to_csv(path, index=False)

    def test_images_csvs_and_image_range(self):
        for key, prefix in (("v_top", "peak"), ("v_bottom", "bottom")):
            spec = get_spec(key)
            res = run_batch(spec, [self.top_csv, self.bottom_csv], spec.config_cls(), self.tmp / f"{key}_patterns")
            self.assertTrue((res.summary["status"] == "ok").all(), key)
            self.assertGreater(res.total_images, 0)
            self.assertEqual(res.total_images, len(res.all_csvs))
            self.assertEqual(res.out_dir.name, f"{key}_patterns")
            self.assertEqual(res.csv_dir.name, f"{key}_patterns_csv")
            numbers = sorted(int(p.name.split("_")[0]) for p in res.all_images)
            self.assertEqual(numbers, list(range(1, res.total_images + 1)))
            for rec in res.patterns.to_dict("records"):
                bars = pd.read_csv(res.csv_dir / f"{rec['file_name']}.csv", parse_dates=["Datetime"])
                self.assertEqual(len(bars), rec["pattern_width_bars"] + 1)  # exactly left base .. right end
                self.assertEqual(bars["Datetime"].iloc[0], rec["left_time"])
                self.assertEqual(bars["Datetime"].iloc[-1], rec["right_time"])
                self.assertIn(rec[f"{prefix}_time"], set(bars["Datetime"]))
            self.assertIn("candidate_pairs", res.summary.columns)

    def test_cli_all_runs_every_pattern_in_dataset_order(self):
        out = self.tmp / "cli_out"
        cli_main(["all", "--csv-dir", str(self.tmp), "--output-dir", str(out), "--quiet", "--set", "min_score=0",
                  "--assets", "EURUSD"])
        for key in PATTERN_KEYS:
            self.assertTrue((out / f"{get_spec(key).default_export_dir}").is_dir(), key)
        report = (out / "extraction_report.md").read_text(encoding="utf-8")
        self.assertLess(report.index("V-Top"), report.index("V-Bottom"))
        self.assertLess(report.index("V-Bottom"), report.index("Double Top"))
        self.assertTrue((out / "v_top_summary.csv").exists())

    def test_cli_v_pattern_only(self):
        out = self.tmp / "only_v"
        cli_main(["v_bottom", "--csv-dir", str(self.tmp), "--output-dir", str(out), "--quiet"])
        self.assertTrue((out / "v_bottom_patterns").is_dir())
        self.assertTrue((out / "v_bottom_patterns_csv").is_dir())
        self.assertTrue((out / "v_bottoms_all.csv").exists())


if __name__ == "__main__":
    unittest.main()
