"""Time overlap between the selected dataset patterns.

Overlap share of a pair = overlapping time / duration of the *shorter* pattern
(0 = disjoint, 1 = one lies inside the other). Patterns are only compared within the same asset.

Two ways to define the time span of a pattern:

* ``image`` - neckline break before the pattern -> confirming break (what the exported image shows)
* ``core``  - first extreme -> confirming break (what the detector's own de-duplication uses)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .selection import CLASSES

SPAN_MODES = {
    "image": "neckline break before the pattern -> confirming break",
    "core": "first extreme -> confirming break (detector de-duplication span)",
}


def load_patterns(folder, span_mode: str = "image"):
    """Read the eight ``*_selected.csv`` files of ``folder``. Returns (patterns, missing_files)."""
    if span_mode not in SPAN_MODES:
        raise ValueError(f"span_mode must be one of {list(SPAN_MODES)}, got '{span_mode}'")
    frames, missing = [], []
    for key, spec in CLASSES.items():
        path = Path(folder) / spec.manifest_csv
        if not path.exists():
            missing.append(spec.manifest_csv)
            continue
        df = pd.read_csv(path)
        start_cols = ([spec.pre_break] if span_mode == "image" else []) + [spec.first_extreme]
        end_cols = [spec.confirm_break, spec.last_extreme]
        for c in start_cols + end_cols:
            df[c] = pd.to_datetime(df[c], errors="coerce")
        df["start"] = df[start_cols].min(axis=1)
        df["end"] = df[end_cols].max(axis=1)
        df["cls"] = key
        frames.append(df[["cls", "asset", "timeframe", "pattern_id", "image", "start", "end"]]
                      .dropna(subset=["start", "end"]))
    if not frames:
        return pd.DataFrame(), missing
    out = pd.concat(frames, ignore_index=True)
    return out[out.end > out.start].reset_index(drop=True), missing


def find_overlaps(df: pd.DataFrame) -> pd.DataFrame:
    """Sweep line per asset: O(n log n + number of overlapping pairs)."""
    columns = ["asset", "cls_a", "tf_a", "id_a", "img_a", "cls_b", "tf_b", "id_b", "img_b", "overlap"]
    rows = []
    for asset, g in df.groupby("asset"):
        g = g.sort_values("start").reset_index(drop=True)
        s, e = g["start"].to_numpy(), g["end"].to_numpy()
        cls, tf, pid = g["cls"].to_numpy(), g["timeframe"].to_numpy(), g["pattern_id"].to_numpy()
        img = g["image"].to_numpy()
        for i in range(len(g)):
            j = i + 1
            while j < len(g) and s[j] < e[i]:
                inter = min(e[i], e[j]) - s[j]
                shorter = min(e[i] - s[i], e[j] - s[j])
                rows.append((asset, cls[i], tf[i], pid[i], img[i], cls[j], tf[j], pid[j], img[j], inter / shorter))
                j += 1
    pairs = pd.DataFrame(rows, columns=columns)
    if len(pairs):
        pairs["type"] = (
            np.where(pairs.cls_a == pairs.cls_b, "same class", "different class")
            + " / "
            + np.where(pairs.tf_a == pairs.tf_b, "same timeframe", "different timeframe")
        )
    else:
        pairs["type"] = pd.Series(dtype=str)
    return pairs


def summarize(pairs: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """One row per pair type: number of pairs, mean / max overlap and pairs above the threshold."""
    if not len(pairs):
        return pd.DataFrame(columns=["type", "pairs", "mean", "max", "above_threshold"])
    return (
        pairs.groupby("type").overlap
        .agg(pairs="count", mean="mean", max="max", above_threshold=lambda x: int((x > threshold).sum()))
        .round(3).reset_index()
    )


def affected_patterns(pairs: pd.DataFrame, threshold: float | None = None) -> set:
    """Patterns (cls, asset, timeframe, id) that take part in at least one pair (above ``threshold`` if given).

    ``pattern_id`` restarts at 1 in every source file, so the asset must be part of the key; without it patterns
    of different assets with the same class / timeframe / id collapse into one and the count is too low.
    """
    sel = pairs if threshold is None else pairs[pairs.overlap > threshold]
    return (set(zip(sel.cls_a, sel.asset, sel.tf_a, sel.id_a))
            | set(zip(sel.cls_b, sel.asset, sel.tf_b, sel.id_b)))


def plot_histogram(pairs: pd.DataFrame, path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 3.2))
    for name, g in pairs.groupby("type"):
        ax.hist(g.overlap, bins=20, range=(0, 1), alpha=0.6, label=name)
    ax.set_xlabel("overlap share of the shorter pattern")
    ax.set_ylabel("number of pairs")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
                                       for v in row) + " |")
    return "\n".join(lines)


def run_overlap_check(folder, report_dir, span_mode: str = "image", threshold: float = 0.30, top: int = 20,
                      dataset_label: str | None = None) -> dict:
    """Run the check and write ``overlap_report.md``, ``overlap_pairs.csv`` and ``overlap_histogram.png``.

    Returns a dict with the result tables and the written files.
    """
    folder, report_dir = Path(folder), Path(report_dir)
    patterns, missing = load_patterns(folder, span_mode)
    if len(patterns) == 0:
        raise FileNotFoundError(f"No patterns loaded from {folder}. Missing files: {missing}. "
                                f"Create them with: python -m pattern_detection manifest")
    pairs = find_overlaps(patterns)
    summary = summarize(pairs, threshold)
    n = len(patterns)
    n_any = len(affected_patterns(pairs))
    n_thr = len(affected_patterns(pairs, threshold))
    counts = patterns.groupby("cls").size().to_dict()

    report_dir.mkdir(parents=True, exist_ok=True)
    pairs_csv = report_dir / "overlap_pairs.csv"
    pairs.to_csv(pairs_csv, index=False, lineterminator="\n")
    files = {"pairs_csv": pairs_csv}

    md = [
        "# Pattern overlap report",
        "",
        "Time overlap between the **hand-selected dataset patterns** "
        f"({dataset_label or folder}), found by the eight detectors. Patterns are compared within the same asset only.",
        "",
        "Overlap share of a pair = overlapping time / duration of the **shorter** pattern "
        "(0 = disjoint, 1 = one lies inside the other).",
        "",
        "## Settings",
        "",
        f"- Span of a pattern: `{span_mode}` - {SPAN_MODES[span_mode]}",
        f"- Overlap threshold: {threshold:.2f}",
        f"- Patterns loaded: **{n}** " + ", ".join(f"{k}: {v}" for k, v in counts.items()),
    ]
    if missing:
        md += [f"- **Missing files:** {', '.join(missing)}"]
    md += ["", "## Result", ""]
    if len(pairs) == 0:
        md += ["No overlaps at all between any two patterns."]
    else:
        hist_png = report_dir / "overlap_histogram.png"
        plot_histogram(pairs, hist_png)
        files["histogram_png"] = hist_png
        md += [
            f"Overlapping pairs (any overlap): **{len(pairs)}**",
            "",
            _md_table(summary),
            "",
            f"- Patterns with any overlap: **{n_any}** of {n} ({100 * n_any / n:.1f}%)",
            f"- Patterns with overlap above {threshold:.0%}: **{n_thr}** of {n} ({100 * n_thr / n:.1f}%)",
            "",
            f"![Distribution of the overlap share]({hist_png.name})",
            "",
        ]
        worst = (pairs[pairs.overlap > threshold]
                 .sort_values(["overlap", "asset", "img_a", "img_b"], ascending=[False, True, True, True], kind="stable"))
        md += [f"## Pairs above the threshold ({len(worst)}), largest first", ""]
        if len(worst):
            shown = worst.head(top).rename(columns={"img_a": "image_a", "img_b": "image_b"})
            shown = shown[["asset", "cls_a", "image_a", "cls_b", "image_b", "overlap"]].round(3)
            md += [_md_table(shown), ""]
            if len(worst) > top:
                md += [f"Only the first {top} are shown, all {len(pairs)} overlapping pairs are in "
                       f"[`{pairs_csv.name}`]({pairs_csv.name}).", ""]
        else:
            md += ["None.", ""]
        md += [f"All overlapping pairs: [`{pairs_csv.name}`]({pairs_csv.name})", ""]

    report_md = report_dir / "overlap_report.md"
    report_md.write_text("\n".join(md), encoding="utf-8", newline="\n")
    files["report_md"] = report_md
    return {"patterns": patterns, "pairs": pairs, "summary": summary, "n_any": n_any, "n_above": n_thr,
            "missing": missing, "files": files}
