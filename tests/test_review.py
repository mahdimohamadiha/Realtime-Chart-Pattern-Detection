import numpy as np
import pandas as pd
import pytest

from rtcpd.review import (agreement, build_gold, build_pool, check_folder, cohens_kappa, disagreements, scan_folder)

T0 = pd.Timestamp("2022-06-01")


def _cands():
    rows = []
    for i in range(6):
        s = T0 + pd.Timedelta(days=10 * i)
        rows.append(dict(market="forex", asset="AAA", tf="1H", class_id=1 + i % 2, file_name=f"{i:04d}_AAA_1H",
                         start_ts=s, end_ts=s + pd.Timedelta(hours=20), n_bars=21, price_lo=1.0, price_hi=2.0))
    return pd.DataFrame(rows)


def _cut():
    return pd.DataFrame([dict(market="forex", asset="AAA", val_start=pd.Timestamp("2022-01-01"), test_start=T0 - pd.Timedelta(days=1))])


def _write(root, row, ts=None):
    from rtcpd.constants import CLASSES
    d = CLASSES[row.class_id][0]
    for sub, ext in (("images", "png"), ("csv", "csv")):
        p = root / sub / d; p.mkdir(parents=True, exist_ok=True)
        f = p / f"{row.file_name}.{ext}"
        if ext == "png":
            f.write_bytes(b"x")
        else:
            idx = pd.date_range(row.start_ts, row.end_ts, freq="h") if ts is None else ts
            pd.DataFrame({"Datetime": idx, "Open": 1, "High": 2, "Low": 1, "Close": 1, "Volume": 1}).to_csv(f, index=False)


@pytest.fixture()
def pool():
    c = _cands()
    c["image"] = "x.png"; c["csv"] = "x.csv"
    sel = c.iloc[:2]
    return build_pool(c, _cut(), sel, embargo_bars=128)


def test_pool_embargo_and_selected(pool):
    # embargo = 128 h = 5.3 days after the cut (T0 - 1 day) -> the candidate at T0 (day 0) is inside, the next ones are not
    assert len(pool) == 6
    assert pool.loc[pool.file_name == "0000_AAA_1H", "in_embargo"].item()
    assert not pool.loc[pool.file_name == "0001_AAA_1H", "in_embargo"].item()
    assert pool["legacy_selected"].sum() == 2


def test_check_folder_ok_and_errors(tmp_path, pool):
    ok = pool[pool.file_name == "0002_AAA_1H"].iloc[0]
    _write(tmp_path, ok)
    rep = check_folder(tmp_path, pool)
    assert rep.ok and len(rep.items) == 1

    emb = pool[pool.file_name == "0000_AAA_1H"].iloc[0]
    _write(tmp_path, emb)                                          # embargo
    (tmp_path / "images" / "2_V_Bottom").mkdir(parents=True)
    (tmp_path / "images" / "2_V_Bottom" / "9999_AAA_1H.png").write_bytes(b"x")   # unknown + image without csv
    bad_span = pool[pool.file_name == "0003_AAA_1H"].iloc[0]
    _write(tmp_path, bad_span, ts=pd.date_range("2030-01-01", periods=3, freq="h"))
    rep = check_folder(tmp_path, pool)
    msgs = " | ".join(rep.errors)
    assert "embargo" in msgs and "image without CSV" in msgs and "differs from the pool" in msgs
    assert list(rep.items["file_name"]) == ["0002_AAA_1H"]          # only the valid one survives


def test_overlap_with_trainval_is_error(tmp_path, pool):
    r = pool[pool.file_name == "0004_AAA_1H"].iloc[0]
    _write(tmp_path, r)
    tv = pd.DataFrame([dict(market="forex", asset="AAA", start_ts=r.start_ts - pd.Timedelta(hours=1), end_ts=r.start_ts + pd.Timedelta(hours=1))])
    rep = check_folder(tmp_path, pool, tv)
    assert any("overlap" in e for e in rep.errors) and rep.items.empty


def test_unknown_item_and_wrong_class_folder(tmp_path, pool):
    r = pool[pool.file_name == "0002_AAA_1H"].iloc[0].copy()
    r["file_name"] = "0777_AAA_1H"
    _write(tmp_path, r)
    (tmp_path / "images" / "99_Foo").mkdir(parents=True)
    (tmp_path / "images" / "99_Foo" / "a.png").write_bytes(b"x")
    rep = check_folder(tmp_path, pool)
    assert any("not in the test pool" in e for e in rep.errors) and any("unknown class folder" in e for e in rep.errors)


def test_kappa_and_agreement_gold(pool):
    assert cohens_kappa(np.array([1, 1, 0, 0]), np.array([1, 1, 0, 0])) == 1.0
    assert cohens_kappa(np.array([1, 0, 1, 0]), np.array([0, 1, 0, 1])) == -1.0
    elig = pool[~pool.in_embargo]
    r1, r2 = elig.iloc[[0, 1, 2]], elig.iloc[[1, 2, 3]]
    ag = agreement(r1, r2, pool)
    assert (ag["both"], ag["only1"], ag["only2"], ag["neither"], ag["pool"]) == (2, 1, 1, 1, 5)
    dis = disagreements(r1, r2, pool)
    assert set(dis.file_name) == {elig.iloc[0].file_name, elig.iloc[3].file_name}
    adj = elig.iloc[[3]]                                             # adjudicator keeps one disagreement
    gold = build_gold(r1, r2, adj, pool)
    assert set(gold.file_name) == set(elig.iloc[[1, 2, 3]].file_name)
    assert dict(zip(gold.file_name, gold.decision))[elig.iloc[3].file_name] == "adjudicator"
    # an adjudicator pick that is not a disagreement changes nothing
    assert len(build_gold(r1, r2, elig.iloc[[1]], pool)) == 2


def test_scan_empty(tmp_path):
    assert scan_folder(tmp_path / "nope").empty


def test_judged_by_both(pool):
    from rtcpd.review import judged_by_both
    a = pool.iloc[[0, 1, 2]][["class_id", "file_name"]]; b = pool.iloc[[1, 2, 3]][["class_id", "file_name"]]
    assert set(judged_by_both(pool, a, b).file_name) == set(pool.iloc[[1, 2]].file_name)
