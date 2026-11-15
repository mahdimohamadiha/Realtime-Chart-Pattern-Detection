import numpy as np
import pandas as pd

from rtcpd.labels import parse_image_name
from rtcpd.split import asset_cutoffs, assign_split


def _write(tmp, market_dir, asset, tf, start, n, freq):
    d = tmp / market_dir; d.mkdir(exist_ok=True, parents=True)
    idx = pd.date_range(start, periods=n, freq=freq)
    p = np.linspace(1, 2, n)
    pd.DataFrame({"Time": idx, "Open": p, "High": p + .1, "Low": p - .1, "Close": p, "Volume": 1}).to_csv(
        d / f"{asset}_{tf}.csv", sep="\t", index=False)


def test_parse_image_name():
    assert parse_image_name("0012_AUDCAD_15M") == (12, "AUDCAD", "15M")


def test_cutoffs_and_assignment(tmp_path):
    _write(tmp_path, "Financial_Time_Series_Forex_CSV_v2", "AAA", "1D", "2020-01-01", 1000, "1D")
    _write(tmp_path, "Financial_Time_Series_Forex_CSV_v2", "AAA", "1H", "2021-01-01", 24 * 365, "1h")
    series = pd.DataFrame({"market": ["forex"] * 2, "asset": ["AAA"] * 2, "tf": ["1D", "1H"]})
    cut = asset_cutoffs(tmp_path, series)
    r = cut.iloc[0]
    assert r.range_start == pd.Timestamp("2021-01-01")          # intersection of the two timeframes
    assert r.range_start < r.val_start < r.test_start < r.range_end

    t = lambda s: pd.Timestamp(s)
    boxes = pd.DataFrame([
        dict(market="forex", asset="AAA", tf="1H", start_ts=t("2020-06-01"), end_ts=t("2020-06-02")),   # before range -> train
        dict(market="forex", asset="AAA", tf="1H", start_ts=r.val_start + pd.Timedelta("1D"), end_ts=r.val_start + pd.Timedelta("2D")),
        dict(market="forex", asset="AAA", tf="1H", start_ts=r.test_start + pd.Timedelta("1D"), end_ts=r.test_start + pd.Timedelta("2D")),
        dict(market="forex", asset="AAA", tf="1H", start_ts=r.val_start - pd.Timedelta("1D"), end_ts=r.val_start + pd.Timedelta("1D")),   # straddles
        dict(market="forex", asset="BBB", tf="1H", start_ts=t("2021-01-01"), end_ts=t("2021-01-02")),
    ])
    assert list(assign_split(boxes, cut)) == ["train", "val", "test", "dropped", "no_cutoff"]
