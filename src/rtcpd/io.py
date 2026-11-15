"""Reading raw OHLC CSV files (comma / tab / semicolon separated)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OHLC = ["Open", "High", "Low", "Close"]


def _sniff_sep(path: Path) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        head = fh.readline()
    for sep in ("\t", ";", ","):
        if sep in head:
            return sep
    return ","


def read_ohlc(path) -> pd.DataFrame:
    """Return a DataFrame indexed by a sorted, unique DatetimeIndex with Open/High/Low/Close(/Volume)."""
    path = Path(path)
    df = pd.read_csv(path, sep=_sniff_sep(path))
    cols = {c.lower(): c for c in df.columns}
    tcol = next((cols[k] for k in ("datetime", "time", "date", "timestamp") if k in cols), df.columns[0])
    out = pd.DataFrame({"Datetime": pd.to_datetime(df[tcol], errors="coerce")})
    for name in OHLC + ["Volume"]:
        if name.lower() in cols:
            out[name] = pd.to_numeric(df[cols[name.lower()]], errors="coerce")
    out = out.dropna(subset=["Datetime"] + OHLC)
    out = out.drop_duplicates("Datetime").sort_values("Datetime").set_index("Datetime")
    return out


def split_name(stem: str) -> tuple[str, str]:
    """'AUDCAD_15M' -> ('AUDCAD', '15M') (timeframe = part after the last underscore)."""
    asset, _, tf = stem.rpartition("_")
    return asset, tf


def raw_path(raw_root, market_dirname: str, asset: str, tf: str) -> Path:
    return Path(raw_root) / market_dirname / f"{asset}_{tf}.csv"
