"""Build unified box labels from the hand-selected pattern datasets.

A label is one hand-selected pattern located on the raw series of its (asset, timeframe):
  time box  = first / last bar of the exported pattern window (read from the per-image CSV)
  price box = min(Low) / max(High) of those bars
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from .constants import CLASSES, FOLDER_TO_ID, KEY_TO_ID, MARKETS, TF_MINUTES
from .io import raw_path, read_ohlc

_NAME = re.compile(r"^(\d+)_(.+)_([^_]+)$")


def parse_image_name(stem: str) -> tuple[int, str, str]:
    """'0012_AUDCAD_15M' -> (12, 'AUDCAD', '15M')."""
    m = _NAME.match(stem)
    if not m:
        raise ValueError(f"unexpected pattern file name: {stem}")
    return int(m.group(1)), m.group(2), m.group(3)


def _manifest_scores(selected_dir: Path) -> dict[tuple[int, str], float]:
    """(class_id, file_name) -> detector score from the *_selected*.csv manifests."""
    scores = {}
    for f in selected_dir.glob("*_selected*.csv"):
        key = f.name.split("_selected")[0]
        cid = KEY_TO_ID.get(key)
        if cid is None:
            continue
        df = pd.read_csv(f, usecols=lambda c: c in ("file_name", "score"))
        for fn, sc in zip(df["file_name"], df["score"]):
            scores[(cid, str(fn))] = float(sc)
    return scores


def collect_selected(selected_dir, market: str, source: str) -> pd.DataFrame:
    """One row per hand-selected pattern of `selected_dir` (a repo's selected_dataset folder)."""
    selected_dir = Path(selected_dir)
    scores = _manifest_scores(selected_dir)
    rows = []
    for folder, cid in FOLDER_TO_ID.items():
        for f in sorted((selected_dir / "csv" / folder).glob("*.csv")):
            num, asset, tf = parse_image_name(f.stem)
            bars = pd.read_csv(f)
            tcol = bars.columns[0]
            ts = pd.to_datetime(bars[tcol])
            rows.append({
                "market": market, "asset": asset, "tf": tf, "class_id": cid,
                "start_ts": ts.iloc[0], "end_ts": ts.iloc[-1], "n_bars": len(bars),
                "price_lo": float(bars["Low"].min()), "price_hi": float(bars["High"].max()),
                "score": scores.get((cid, f.stem), np.nan),
                "source": source, "file_name": f.stem,
            })
    return pd.DataFrame(rows)


def collect_detections(output_dir, market: str) -> pd.DataFrame:
    """All detector hits (selected or not) as time spans -> used as *ignore regions*, never as labels."""
    output_dir = Path(output_dir)
    rows = []
    for f in sorted(output_dir.glob("*_all.csv")):
        key = f.name.replace("_all.csv", "")
        # file names: v_tops_all, double_tops_all, head_shoulders_all, ... -> class key
        cid = next((KEY_TO_ID[k] for k in sorted(KEY_TO_ID, key=len, reverse=True)
                    if key == k or key == k + "s" or key.rstrip("s") == k.rstrip("s")), None)
        if cid is None:
            continue
        df = pd.read_csv(f)
        tcols = [c for c in df.columns if c.endswith("_time")]
        if not tcols:
            continue
        t = df[tcols].apply(pd.to_datetime, errors="coerce")
        rows.append(pd.DataFrame({
            "market": market, "asset": df["asset"], "tf": df["timeframe"], "class_id": cid,
            "start_ts": t.min(axis=1), "end_ts": t.max(axis=1), "file_name": df["file_name"],
        }))
    out = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    return out.dropna(subset=["start_ts", "end_ts"])


def verify_against_raw(labels: pd.DataFrame, raw_root, rtol: float = 1e-6) -> pd.DataFrame:
    """Check every label against the raw series. Adds columns `found` and `price_ok`."""
    found, price_ok = [], []
    cache: dict[tuple[str, str, str], pd.DataFrame | None] = {}
    for r in labels.itertuples():
        key = (r.market, r.asset, r.tf)
        if key not in cache:
            p = raw_path(raw_root, MARKETS[r.market], r.asset, r.tf)
            cache[key] = read_ohlc(p) if p.is_file() else None
        s = cache[key]
        if s is None:
            found.append(False); price_ok.append(False); continue
        seg = s.loc[r.start_ts:r.end_ts]
        ok_t = r.start_ts in s.index and r.end_ts in s.index and len(seg) == r.n_bars
        found.append(bool(ok_t))
        price_ok.append(bool(ok_t and np.isclose(seg["Low"].min(), r.price_lo, rtol=rtol)
                             and np.isclose(seg["High"].max(), r.price_hi, rtol=rtol)))
    out = labels.copy()
    out["found"], out["price_ok"] = found, price_ok
    return out


def bar_delta(tf: str) -> pd.Timedelta:
    return pd.Timedelta(minutes=TF_MINUTES[tf])
