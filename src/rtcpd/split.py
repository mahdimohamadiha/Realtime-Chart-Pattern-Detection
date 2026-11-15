"""Chronological train / val / test split, one set of cut times per asset (shared by all its timeframes)."""
from __future__ import annotations

import pandas as pd

from .constants import MARKETS
from .io import raw_path, read_ohlc
from .labels import bar_delta


def asset_cutoffs(raw_root, assets: pd.DataFrame, train=0.70, val=0.15, mode="intersection") -> pd.DataFrame:
    """Cut times per (market, asset).

    mode='intersection': the range covered by *all* timeframes of the asset (so train/val/test span the same
    calendar periods in every timeframe; older data before that range is train). mode='union': whole range.
    `assets` has columns market, asset, tf (one row per existing raw series).
    """
    rows = []
    for (market, asset), g in assets.groupby(["market", "asset"]):
        firsts, lasts = [], []
        for tf in g["tf"]:
            s = read_ohlc(raw_path(raw_root, MARKETS[market], asset, tf))
            firsts.append(s.index[0]); lasts.append(s.index[-1] + bar_delta(tf))
        lo = max(firsts) if mode == "intersection" else min(firsts)
        hi = min(lasts) if mode == "intersection" else max(lasts)
        span = hi - lo
        rows.append({"market": market, "asset": asset, "range_start": lo, "range_end": hi,
                     "val_start": lo + span * train, "test_start": lo + span * (train + val),
                     "series_start": min(firsts), "series_end": max(lasts)})
    return pd.DataFrame(rows)


def assign_split(df: pd.DataFrame, cutoffs: pd.DataFrame) -> pd.Series:
    """Segment of every box in df (needs market, asset, tf, start_ts, end_ts).

    'train' / 'val' / 'test' when the whole box lies in that segment, 'dropped' when it straddles a cut,
    'no_cutoff' if the asset has no cutoffs.
    """
    c = cutoffs.set_index(["market", "asset"])
    out = []
    for r in df.itertuples():
        try:
            v, t = c.loc[(r.market, r.asset), ["val_start", "test_start"]]
        except KeyError:
            out.append("no_cutoff"); continue
        end = r.end_ts + bar_delta(r.tf)  # exclusive end: the last bar covers its whole period

        def seg(ts):
            return "train" if ts < v else "val" if ts < t else "test"
        a, b = seg(r.start_ts), seg(end - pd.Timedelta(seconds=1))
        out.append(a if a == b else "dropped")
    return pd.Series(out, index=df.index)
