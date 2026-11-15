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
                                   n_bars=b - a + 1, split=sp, file_name=f"{a}")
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
