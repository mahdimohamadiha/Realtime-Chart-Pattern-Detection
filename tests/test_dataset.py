import numpy as np
import pandas as pd

from rtcpd.dataset import NUM_CLASSES, WindowDataset, normalize_window


def _make(tmp_path):
    n = 1000
    idx = pd.date_range("2020-01-01", periods=n, freq="1h")
    p = 100 + np.cumsum(np.random.default_rng(0).normal(size=n))
    d = tmp_path / "raw" / "Financial_Time_Series_Forex_CSV_v2"; d.mkdir(parents=True)
    pd.DataFrame({"Time": idx, "Open": p, "High": p + 1, "Low": p - 1, "Close": p + .1, "Volume": 1}).to_csv(
        d / "AAA_1H.csv", sep="\t", index=False)
    L = tmp_path / "labels"; L.mkdir()
    pat = lambda a, b, c, sp: dict(market="forex", asset="AAA", tf="1H", class_id=c, start_ts=idx[a], end_ts=idx[b],
                                   n_bars=b - a + 1, split=sp, file_name=f"{a}", price_lo=99.0, price_hi=101.0)
    pd.DataFrame([pat(100, 129, 3, "train"), pat(300, 340, 7, "train"), pat(800, 830, 1, "test")]).to_csv(
        L / "patterns_split.csv", index=False)
    pd.DataFrame([dict(market="forex", asset="AAA", tf="1H", class_id=4, start_ts=idx[150], end_ts=idx[170],
                       file_name="x", split="train")]).to_csv(L / "ignore_regions.csv", index=False)
    pd.DataFrame([dict(market="forex", asset="AAA", val_start=idx[700], test_start=idx[750])]).to_csv(
        L / "split_cutoffs.csv", index=False)
    return tmp_path / "raw", L


def test_targets(tmp_path):
    raw, L = _make(tmp_path)
    ds = WindowDataset(raw, L, window=128, split="train")
    k = ("forex", "AAA", "1H")
    s = ds.get(k, 80)                                  # window 80..207: pattern 100-129 inside, 300-340 not
    assert s["x"].shape == (4, 128) and np.isfinite(s["x"]).all()
    assert s["heatmap"][2].max() == 1.0 and s["heatmap"][2, int(round(114.5 - 80))] == 1.0   # class 3 -> index 2
    assert s["reg_mask"].sum() == 1 and np.isclose(s["logw"].sum(), np.log(30))
    assert s["hm_mask"][3, 150 - 80:171 - 80].sum() == 0                                      # ignore region, class 4
    s2 = ds.get(k, 120)                                # pattern 100-129 cut by left edge -> ignored, no positive
    assert s2["heatmap"].max() == 0 and s2["hm_mask"][2, :10].sum() == 0
    assert all(w + 128 <= 700 for _, w in ds.sliding(16))                                      # stays inside train segment
    rng = np.random.default_rng(1)
    for _, w in ds.pattern_windows(rng):
        assert ds.get(k, w)["reg_mask"].sum() >= 1


def test_normalize():
    ohlc = np.cumsum(np.random.default_rng(0).normal(size=(128, 4)), 0) * 1000 + 5
    ohlc[:, 1] += 3; ohlc[:, 2] -= 3
    assert abs(normalize_window(ohlc)[3].mean()) < 1e-5


def test_flip_matches_normalised_flipped_prices(tmp_path):
    from rtcpd.torch_data import FLIP_CLASS, flip_prices
    raw, L = _make(tmp_path)
    ds = WindowDataset(raw, L, window=128, split="train")
    s = ds.get(("forex", "AAA", "1H"), 80)
    f = flip_prices(s)
    ser = ds.series[("forex", "AAA", "1H")]
    seg = ser.ohlc[80:208]
    neg = np.stack([-seg[:, 0], -seg[:, 2], -seg[:, 1], -seg[:, 3]], 1)      # flipped O,H,L,C
    assert np.allclose(normalize_window(neg), f["x"], atol=1e-4)
    assert f["heatmap"][FLIP_CLASS.index(2)].max() == 1.0                    # class 3 (double top) -> 4 (double bottom)


def test_nms_1d():
    from rtcpd.decode import nms_1d
    det = {"start": np.array([0., 1., 50., 0.]), "end": np.array([30., 31., 80., 30.]),
           "cls": np.array([0, 0, 0, 1]), "score": np.array([.9, .8, .7, .6])}
    out = nms_1d(det)
    assert set(zip(out["cls"].tolist(), out["score"].tolist())) == {(0, .9), (0, .7), (1, .6)}   # near-duplicate removed, other class kept


def test_time_warp_scales_boxes(tmp_path):
    raw, L = _make(tmp_path)
    ds = WindowDataset(raw, L, window=128, split="train")
    k = ("forex", "AAA", "1H")
    plain, same = ds.get(k, 80), ds.get(k, 80, 128)
    assert np.allclose(plain["x"], same["x"]) and np.allclose(plain["heatmap"], same["heatmap"])      # span=W is a no-op
    w = ds.get(k, 80, 256)                              # twice as many source bars -> everything half as wide
    i = int(np.argmax(w["reg_mask"]))
    assert w["reg_mask"].sum() == 1 and i == 17 and np.isclose(np.exp(w["logw"][i]), 15.0)   # pattern 100..129 (30 bars)
    rng = np.random.default_rng(0)
    for k_, w0, span in ds.pattern_windows(rng, warp=(0.8, 1.25)):
        assert 102 <= span <= 160 and ds.get(k_, w0, span)["reg_mask"].sum() >= 1
