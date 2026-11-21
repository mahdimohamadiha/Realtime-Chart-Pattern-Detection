"""Reading and cleaning OHLC CSV files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

__all__ = [
    "resolve_csv_path", "read_csv_flexible", "parse_datetime_series",
    "detect_datetime_column", "detect_ohlc_columns", "preprocess_ohlc",
]


def resolve_csv_path(csv_path, search_dirs=()):
    """Return an existing file path, trying several sensible locations."""
    p = Path(csv_path).expanduser()
    candidates = [p]
    for d in search_dirs:
        if d is not None:
            candidates += [Path(d) / p, Path(d) / p.name]
    candidates += [Path.cwd() / p.name]
    for c in candidates:
        if c.is_file():
            return c
    tried = "\n  ".join(str(c) for c in candidates)
    raise FileNotFoundError(f"Could not find '{csv_path}'. Tried:\n  {tried}")


def read_csv_flexible(path):
    """Read a CSV; if the default comma parse yields one column, sniff the delimiter."""
    frame = pd.read_csv(path)
    if frame.shape[1] == 1:
        frame = pd.read_csv(path, sep=None, engine="python")
    return frame


def parse_datetime_series(values):
    """Parse a column into datetimes. Returns (datetime Series, description of method).

    Several explicit formats are tried; among those that parse >= 99 % of the rows
    the one that yields the most chronologically ordered series wins. This resolves
    day-first vs. month-first ambiguity (e.g. 04.05.2003) without guessing.
    """
    import warnings

    if pd.api.types.is_datetime64_any_dtype(values):
        return pd.to_datetime(values), "native datetime64"

    if pd.api.types.is_numeric_dtype(values):
        med = float(values.dropna().astype("float64").abs().median())
        unit = "ns" if med > 1e17 else "us" if med > 1e14 else "ms" if med > 1e11 else "s"
        return pd.to_datetime(values, unit=unit, errors="coerce"), f"epoch ({unit})"

    text = values.astype(str).str.strip()
    formats = [
        "%d.%m.%Y %H:%M:%S.%f", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y",
        "%m.%d.%Y %H:%M:%S.%f", "%m.%d.%Y %H:%M:%S", "%m.%d.%Y %H:%M",
        "%Y.%m.%d %H:%M:%S.%f", "%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y.%m.%d",
        "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S%z",
        "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y",
        "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m/%d/%Y",
        "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d",
    ]
    best = None  # ((valid_share, ordered_share), parsed, label)
    for fmt in formats:
        parsed = pd.to_datetime(text, format=fmt, errors="coerce")
        valid = float(parsed.notna().mean())
        if valid < 0.99:
            continue
        steps = parsed.dropna().diff().dropna()
        ordered = float((steps >= pd.Timedelta(0)).mean()) if len(steps) else 1.0
        key = (round(valid, 4), round(ordered, 4))
        if best is None or key > best[0]:  # strict '>' keeps the earlier format on ties
            best = (key, parsed, f"format '{fmt}'")

    if best is None:  # generic fallback
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for dayfirst in (True, False):
                parsed = pd.to_datetime(text, errors="coerce", dayfirst=dayfirst)
                valid = float(parsed.notna().mean())
                steps = parsed.dropna().diff().dropna()
                ordered = float((steps >= pd.Timedelta(0)).mean()) if len(steps) else 1.0
                key = (round(valid, 4), round(ordered, 4))
                if best is None or key > best[0]:
                    best = (key, parsed, f"pandas inference (dayfirst={dayfirst})")
        if best[0][0] < 0.9:
            raise ValueError("Could not parse the datetime column reliably.")
    return best[1], best[2]


def detect_datetime_column(frame, preferred=None):
    """Find the datetime column by name first, then by trying to parse text columns."""
    if preferred is not None:
        if preferred not in frame.columns:
            raise KeyError(f"DATETIME_COL='{preferred}' not found. Columns: {list(frame.columns)}")
        return preferred
    lowered = {str(c).strip().lower(): c for c in frame.columns}
    for name in ("datetime", "date_time", "date/time", "timestamp", "date", "time",
                 "gmt time", "local time", "datetime_utc", "time_utc"):
        if name in lowered:
            return lowered[name]
    for low, original in lowered.items():
        if "date" in low or "time" in low:
            return original
    for col in frame.columns:
        if not pd.api.types.is_numeric_dtype(frame[col]):
            sample = frame[col].dropna().astype(str).head(200)
            try:
                parsed, _ = parse_datetime_series(sample)
            except ValueError:
                continue
            if parsed.notna().mean() >= 0.95:
                return col
    raise ValueError(f"No datetime column found. Columns: {list(frame.columns)}")


def detect_ohlc_columns(frame):
    """Map canonical names (Open/High/Low/Close[/Volume]) to the actual column names."""
    aliases = {
        "Open": ("open", "o", "open_price", "openprice"),
        "High": ("high", "h", "high_price", "highprice"),
        "Low": ("low", "l", "low_price", "lowprice"),
        "Close": ("close", "c", "close_price", "closeprice", "last"),
        "Volume": ("volume", "vol", "tick_volume", "tickvolume", "tick volume"),
    }
    lowered = {str(c).strip().lower(): c for c in frame.columns}
    mapping = {}
    for canonical, options in aliases.items():
        for option in options:
            if option in lowered:
                mapping[canonical] = lowered[option]
                break
    missing = [k for k in ("Open", "High", "Low", "Close") if k not in mapping]
    if missing:
        raise KeyError(f"Missing OHLC columns {missing}. Columns: {list(frame.columns)}")
    return mapping


def preprocess_ohlc(raw_frame, datetime_col=None):
    """Validate and clean raw OHLC data. Returns (clean DataFrame, report dict).

    Steps: detect + parse datetime -> numeric coercion -> drop NaN / non-positive rows
    -> chronological sort -> remove duplicate timestamps (keep last)
    -> repair inconsistent High/Low -> DatetimeIndex.
    """
    work = raw_frame.copy()
    work.columns = [str(c).strip() for c in work.columns]
    report = {"rows_raw": len(work)}

    lowered = {c.lower(): c for c in work.columns}
    if datetime_col is None and "date" in lowered and "time" in lowered:
        # Separate Date and Time columns -> combine them
        work["__datetime__"] = (
            work[lowered["date"]].astype(str).str.strip() + " " + work[lowered["time"]].astype(str).str.strip()
        )
        dt_col = "__datetime__"
    else:
        dt_col = detect_datetime_column(work, datetime_col)
    parsed, method = parse_datetime_series(work[dt_col])
    if getattr(parsed.dt, "tz", None) is not None:  # normalise tz-aware timestamps to naive UTC
        parsed = parsed.dt.tz_convert("UTC").dt.tz_localize(None)
    report["datetime_column"] = str(dt_col)
    report["datetime_parsing"] = method

    cols = detect_ohlc_columns(work)
    clean = pd.DataFrame({"Datetime": parsed})
    for name in ("Open", "High", "Low", "Close"):
        clean[name] = pd.to_numeric(work[cols[name]], errors="coerce")
    if "Volume" in cols:
        clean["Volume"] = pd.to_numeric(work[cols["Volume"]], errors="coerce")

    # --- missing values --------------------------------------------------
    bad_dt = clean["Datetime"].isna()
    bad_px = clean[["Open", "High", "Low", "Close"]].isna().any(axis=1)
    report["rows_dropped_bad_datetime"] = int(bad_dt.sum())
    report["rows_dropped_missing_ohlc"] = int((bad_px & ~bad_dt).sum())
    clean = clean[~(bad_dt | bad_px)]

    nonpos = (clean[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
    report["rows_dropped_non_positive_price"] = int(nonpos.sum())
    clean = clean[~nonpos]

    # --- chronological order ---------------------------------------------
    report["was_sorted_chronologically"] = bool(clean["Datetime"].is_monotonic_increasing)
    clean = clean.sort_values("Datetime", kind="mergesort")  # stable -> deterministic

    # --- duplicate timestamps (keep the last record) ---------------------
    dup = clean["Datetime"].duplicated(keep="last")
    report["duplicate_timestamps_removed"] = int(dup.sum())
    clean = clean[~dup]

    # --- OHLC consistency: High must be the max, Low the min of the bar --
    o, h, l, c = clean["Open"], clean["High"], clean["Low"], clean["Close"]
    true_high = pd.concat([o, h, l, c], axis=1).max(axis=1)
    true_low = pd.concat([o, h, l, c], axis=1).min(axis=1)
    report["bars_with_inconsistent_ohlc_repaired"] = int(((h < true_high) | (l > true_low)).sum())
    clean = clean.assign(High=true_high, Low=true_low)

    clean = clean.set_index("Datetime")
    clean.index.name = "Datetime"
    clean = clean.astype("float64")

    # --- candle BODY prices (shadows are ignored by the detector) ---------
    # bullish candle (Close > Open): body top = Close, body bottom = Open
    # bearish candle (Close < Open): body top = Open,  body bottom = Close
    clean["BodyHigh"] = clean[["Open", "Close"]].max(axis=1)
    clean["BodyLow"] = clean[["Open", "Close"]].min(axis=1)

    # --- descriptive report ----------------------------------------------
    spacing = clean.index.to_series().diff().dropna()
    report["rows_final"] = len(clean)
    report["first_timestamp"] = str(clean.index[0])
    report["last_timestamp"] = str(clean.index[-1])
    report["median_bar_spacing"] = str(spacing.median())
    report["largest_gap"] = str(spacing.max())
    return clean, report
