"""Extraction report: how many images / CSV files were exported per pattern, timeframe and symbol.

The numbers are taken from the detector results AND verified against the files that really exist on disk,
so the report also shows if an image has no CSV (or the other way round) or if the numbering has a gap.

Written files (next to the pattern folders, i.e. in ``output/``):

* ``extraction_report.md``                      readable report (also printed by the CLI)
* ``extraction_report_by_pattern.csv``          one row per pattern
* ``extraction_report_by_timeframe.csv``        timeframe x pattern
* ``extraction_report_by_asset_timeframe.csv``  asset x timeframe (all patterns together)
* ``extraction_report_detail.csv``              pattern x asset x timeframe (one row per source CSV file)
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pandas as pd

__all__ = ["tf_sort_key", "build_report_tables", "format_report", "save_report"]

_TF_MINUTES = {"S": 1 / 60, "M": 1, "MIN": 1, "H": 60, "D": 1440, "W": 10080}
_NUMBERED = re.compile(r"^(\d+)_.+\.(png|csv)$")


def tf_sort_key(tf):
    """Sort key for timeframe labels: 15M < 1H < 4H < 1D < 1W (unknown labels go last, alphabetically)."""
    m = re.match(r"^(\d+)([A-Za-z]+)", str(tf))
    if m and m[2].upper() in _TF_MINUTES:
        return (0, int(m[1]) * _TF_MINUTES[m[2].upper()], str(tf))
    return (1, 0.0, str(tf))


def _disk_check(out_dir, csv_dir):
    """Count the numbered images (in `out_dir`) / CSVs (in `csv_dir`) really present and check the numbering."""
    png, csv = {}, {}
    for folder in (Path(out_dir), Path(csv_dir)):
        if folder.is_dir():
            for f in folder.iterdir():
                m = _NUMBERED.match(f.name)
                if m and f.is_file():
                    (png if m[2] == "png" else csv)[int(m[1])] = f.stem
    numbers = sorted(png)
    return {
        "images_on_disk": len(png),
        "csv_on_disk": len(csv),
        "pairs_match": set(png.items()) == set(csv.items()),
        "numbering_ok": numbers == list(range(1, len(numbers) + 1)),
        "last_number": numbers[-1] if numbers else 0,
    }


def build_report_tables(results):
    """Build the report tables.

    `results` is a list of ``(spec, BatchResult)`` pairs (one per pattern type).
    Returns a dict with the DataFrames ``by_pattern``, ``by_timeframe``, ``by_asset_timeframe``, ``detail``.
    """
    pattern_rows, detail_frames = [], []
    for spec, result in results:
        summary = result.summary.copy()
        for col, default in (("images_saved", 0), ("csv_saved", 0), ("patterns_extracted", 0), ("confirmed", 0)):
            if col not in summary:
                summary[col] = default
            summary[col] = summary[col].fillna(0).astype(int)
        for col in ("first_number", "last_number"):
            if col not in summary:
                summary[col] = pd.NA
        ok = summary["status"].eq("ok") if "status" in summary else pd.Series(True, index=summary.index)
        disk = _disk_check(result.out_dir, result.csv_dir)
        n_img, n_csv = int(summary["images_saved"].sum()), int(summary["csv_saved"].sum())
        pattern_rows.append({
            "pattern": spec.title,
            "key": spec.key,
            "csv_files_processed": len(summary),
            "csv_files_with_error": int((~ok).sum()),
            "images": n_img,
            "csv_files_exported": n_csv,
            "confirmed": int(summary["confirmed"].sum()),
            "first_number": 1 if n_img else 0,
            "last_number": disk["last_number"],
            "images_on_disk": disk["images_on_disk"],
            "csv_on_disk": disk["csv_on_disk"],
            "check": "OK" if (disk["images_on_disk"] == disk["csv_on_disk"] == n_img and disk["pairs_match"]
                              and disk["numbering_ok"] and disk["last_number"] == n_img) else "MISMATCH",
            "folder": str(result.out_dir),
            "csv_folder": str(result.csv_dir),
        })
        detail_frames.append(summary.assign(pattern=spec.title)[[
            "pattern", "asset", "timeframe", "file", "patterns_extracted", "confirmed", "images_saved", "csv_saved",
            "first_number", "last_number", "status",
        ]].rename(columns={"file": "source_file", "images_saved": "images", "csv_saved": "csv_files"}))

    by_pattern = pd.DataFrame(pattern_rows)
    detail = pd.concat(detail_frames, ignore_index=True) if detail_frames else pd.DataFrame()
    if detail.empty:
        empty = pd.DataFrame()
        return {"by_pattern": by_pattern, "by_timeframe": empty, "by_asset_timeframe": empty, "detail": detail}

    titles = [spec.title for spec, _ in results]
    tf_order = sorted(detail["timeframe"].unique(), key=tf_sort_key)

    by_timeframe = (detail.pivot_table(index="timeframe", columns="pattern", values="images", aggfunc="sum",
                                       fill_value=0)
                    .reindex(index=tf_order, columns=titles, fill_value=0))
    by_timeframe["Total"] = by_timeframe.sum(axis=1)
    by_timeframe.loc["Total"] = by_timeframe.sum(axis=0)
    by_timeframe = by_timeframe.astype(int).rename_axis("timeframe").reset_index()

    by_asset_tf = (detail.pivot_table(index="asset", columns="timeframe", values="images", aggfunc="sum", fill_value=0)
                   .reindex(columns=tf_order, fill_value=0))
    by_asset_tf["Total"] = by_asset_tf.sum(axis=1)
    by_asset_tf.loc["Total"] = by_asset_tf.sum(axis=0)
    by_asset_tf = by_asset_tf.astype(int).rename_axis("asset").reset_index()

    rank = {tf: i for i, tf in enumerate(tf_order)}
    pattern_rank = {t: i for i, t in enumerate(titles)}
    detail = (detail.assign(_p=detail["pattern"].map(pattern_rank), _t=detail["timeframe"].map(rank))
              .sort_values(["_p", "asset", "_t"], kind="mergesort").drop(columns=["_p", "_t"]).reset_index(drop=True))
    for col in ("first_number", "last_number"):  # whole numbers, empty when a file produced no image
        detail[col] = pd.to_numeric(detail[col], errors="coerce").astype("Int64")
    return {"by_pattern": by_pattern, "by_timeframe": by_timeframe, "by_asset_timeframe": by_asset_tf,
            "detail": detail}


def _md_table(frame):
    """Plain markdown table (no extra dependency)."""
    cols = [str(c) for c in frame.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in frame.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |")
    return "\n".join(lines)


def format_report(tables, generated=None):
    """Render the tables as a markdown report."""
    by_pattern = tables["by_pattern"]
    generated = generated or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_img = int(by_pattern["images"].sum()) if len(by_pattern) else 0
    total_csv = int(by_pattern["csv_files_exported"].sum()) if len(by_pattern) else 0

    out = ["# Pattern extraction report", "", f"Generated: {generated}", ""]
    out += ["## 1. Totals", "",
            f"- Pattern types processed: **{len(by_pattern)}**",
            f"- Images exported: **{total_img}**",
            f"- OHLCV CSV files exported (one per image): **{total_csv}**", ""]

    out += ["## 2. Per pattern", "",
            "Numbering runs over the whole pattern folder (0001, 0002, ...); the **last number equals the total "
            "number of images** of that pattern.", ""]
    cols = ["pattern", "csv_files_processed", "csv_files_with_error", "images", "csv_files_exported", "confirmed",
            "first_number", "last_number", "check"]
    out += [_md_table(by_pattern[cols]), ""]
    bad = by_pattern[by_pattern["check"] != "OK"]
    if len(bad):
        out += ["**Warning:** the files on disk do not match the detector results for: "
                + ", ".join(bad["pattern"]) + " (see `images_on_disk` / `csv_on_disk` in "
                "`extraction_report_by_pattern.csv`).", ""]
    else:
        out += ["Check: image count = CSV count = last image number for every pattern, no gaps in the numbering.", ""]

    if not tables["by_timeframe"].empty:
        out += ["## 3. Images per timeframe and pattern", "", _md_table(tables["by_timeframe"]), "",
                "## 4. Images per symbol (asset) and timeframe, all patterns together", "",
                _md_table(tables["by_asset_timeframe"]), ""]
        detail = tables["detail"]
        out += ["## 5. Detail per pattern, symbol and timeframe", ""]
        for title, group in detail.groupby("pattern", sort=False):
            cols = ["asset", "timeframe", "images", "csv_files", "confirmed", "first_number", "last_number", "status"]
            out += [f"### {title}", "", _md_table(group[cols]), ""]
    return "\n".join(out)


def save_report(results, out_dir, name="extraction_report"):
    """Write the markdown report and the CSV tables into `out_dir`. Returns (markdown text, list of paths)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = build_report_tables(results)
    text = format_report(tables)
    saved = []
    md_path = out_dir / f"{name}.md"
    md_path.write_text(text + "\n", encoding="utf-8")
    saved.append(md_path)
    for key, suffix in (("by_pattern", "by_pattern"), ("by_timeframe", "by_timeframe"),
                        ("by_asset_timeframe", "by_asset_timeframe"), ("detail", "detail")):
        table = tables[key]
        if len(table):
            path = out_dir / f"{name}_{suffix}.csv"
            table.to_csv(path, index=False, lineterminator="\n")
            saved.append(path)
    return text, saved
