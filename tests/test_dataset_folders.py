"""Consistency of the committed dataset folders (train/val kept, test folders empty, pool without leakage)."""
from pathlib import Path

import pandas as pd
import pytest

D = Path(__file__).resolve().parents[1] / "dataset"
pytestmark = pytest.mark.skipif(not (D / "manifests" / "test_pool.csv").exists(), reason="dataset folders not built")


def _load(name):
    return pd.read_csv(D / "manifests" / name, parse_dates=["start_ts", "end_ts"])


def test_train_val_kept_as_in_benchmark():
    tv = _load("trainval.csv")
    labels = pd.read_csv(D.parent / "labels" / "patterns_split.csv")
    assert tv["split"].value_counts().to_dict() == {"train": 2318, "val": 426}
    assert tv["split"].value_counts().to_dict() == labels[labels["split"].isin(["train", "val"])]["split"].value_counts().to_dict()
    for col in ("image", "csv"):
        assert all((D / p).is_file() for p in tv[col])
    assert not tv.duplicated(["class_id", "file_name"]).any()


def test_new_test_folders_are_empty_by_default():
    for who in ("reviewer_1", "reviewer_2", "adjudicator", "gold"):
        for sub in ("images", "csv"):
            files = [p for p in (D / "test" / who / sub).rglob("*") if p.is_file() and p.name != ".gitkeep"]
            assert (D / "test" / who / sub).is_dir()
            assert files == [], "test folders must stay empty in git until the reviewers fill them"


def test_pool_is_leakage_free():
    pool, tv = _load("test_pool.csv"), _load("trainval.csv")
    assert len(pool) == 4330 and int(pool["legacy_selected"].sum()) == 374
    assert all((D / p).is_file() for p in pool["image"]) and all((D / p).is_file() for p in pool["csv"])
    cut = pd.read_csv(D.parent / "labels" / "split_cutoffs.csv", parse_dates=["test_start"]).set_index(["market", "asset"])["test_start"]
    ts = pd.Series([cut[(m, a)] for m, a in zip(pool["market"], pool["asset"])], index=pool.index)
    assert (pool["start_ts"] >= ts).all(), "every pool candidate starts in the test segment"
    # no time overlap with any train/val pattern of the same asset (all timeframes)
    for (m, a), g in pool.groupby(["market", "asset"]):
        t = tv[(tv["market"] == m) & (tv["asset"] == a)]
        if t.empty:
            continue
        ov = ((g["start_ts"].values[:, None] <= t["end_ts"].values[None, :]) & (g["end_ts"].values[:, None] >= t["start_ts"].values[None, :]))
        assert not ov.any(), f"pool overlaps train/val for {m}/{a}"
