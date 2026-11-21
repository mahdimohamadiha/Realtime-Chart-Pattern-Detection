"""Leakage-free train / val / test split of the hand-selected dataset.

Why a plain random split is not enough
--------------------------------------
Every pattern is a window of one price history. Patterns found in the *same asset* can show the same candles:

* the same market period found on different timeframes (a 1D pattern and a 15M pattern inside it),
* a double top that lies inside a head and shoulders (different class, same period),
* neighbouring patterns whose image windows (pre-break + pattern + padding bars) intersect.

If one of two such patterns lands in ``train`` and the other in ``test``, the model has seen the test period
during training - that is data leakage and it inflates every test metric.

What this module does
---------------------
1. Reads the ``<class>_selected.csv`` manifests (created by ``python -m pattern_detection copy-csv`` or
   ``manifest``) and the CSVs in ``selected_dataset/csv/<class>/``.
2. Gives every pattern a **time window**. Default (``window``): the exact bars drawn in the image, read from the
   OHLCV CSV of that image in ``selected_dataset/csv/<class>/`` (the end includes the duration of the last bar, so a
   1D candle covers its whole day).
3. Links all patterns of the same asset whose windows overlap (optionally also windows that are closer than an
   *embargo*) and takes the connected components: a **group** is a set of patterns that share market data.
4. Splits **whole groups**, never single patterns, with a seeded greedy algorithm that keeps the target ratios
   (default 70 / 15 / 15) overall *and* inside every class (stratified).
5. Re-checks the result independently of step 3 and raises an error if any overlapping pair or any identical
   image crosses a split boundary.

Output (``splits/`` by default): ``split_manifest.csv``, ``split_report.md`` and the third dataset: the images in
``splits/images/{train,val,test}/<class>/`` (ready for ``torchvision.datasets.ImageFolder``) and their CSVs in
``splits/csv/{train,val,test}/<class>/``. The files are COPIES with their original names; ``selected_dataset/``
(dataset 2, still unsplit) is not touched.
"""

from __future__ import annotations

import hashlib
import random
import shutil
from pathlib import Path

import pandas as pd

from .overlap import _md_table, find_overlaps
from .selection import CLASSES, CSV_SUBDIR, IMAGES_SUBDIR, csv_dir
from .timeframe import parse_timeframe_minutes

SPLITS = ("train", "val", "test")
DEFAULT_RATIOS = (0.70, 0.15, 0.15)
TEST_ONLY_RATIOS = (0.0, 0.0, 1.0)   # default of the `split` command in this repository: every selected pattern goes to test/

SPLIT_SPAN_MODES = {
    "window": "exact bars drawn in the image (from the per-image OHLCV CSV in selected_dataset/csv/) - safest, default",
    "image": "neckline break before the pattern -> confirming break (detector columns; ignores the padding bars)",
    "core": "first extreme -> confirming break (the span of the detector's own de-duplication)",
}


# --------------------------------------------------------------------------------------------------------------
# 1. time window of every selected pattern
# --------------------------------------------------------------------------------------------------------------
def bar_window(csv_path, timeframe):
    """(start, end) of the bars in a per-image OHLCV CSV. ``end`` = open of the last bar + one bar duration."""
    dt = pd.read_csv(csv_path, usecols=["Datetime"], parse_dates=["Datetime"])["Datetime"]
    if dt.empty:
        raise ValueError(f"{csv_path} has no bars")
    minutes = parse_timeframe_minutes(timeframe)
    if minutes is not None:
        bar = pd.Timedelta(minutes=minutes)
    else:  # unusual timeframe label: use the median spacing of the bars themselves
        spacing = dt.diff().dropna().median()
        bar = spacing if pd.notna(spacing) else pd.Timedelta(0)
    return dt.min(), dt.max() + bar


def load_selected(dataset_dir, span: str = "window") -> pd.DataFrame:
    """All selected patterns (one manifest per class) with ``cls``, ``start`` and ``end``; one row per selected image."""
    if span not in SPLIT_SPAN_MODES:
        raise ValueError(f"span must be one of {list(SPLIT_SPAN_MODES)}, got '{span}'")
    dataset_dir = Path(dataset_dir)
    missing = [s.manifest_csv for s in CLASSES.values() if not (dataset_dir / s.manifest_csv).exists()]
    if missing:
        raise FileNotFoundError(f"Missing manifest file(s) in {dataset_dir}: {', '.join(missing)}. "
                                f"Create them with: python -m pattern_detection copy-csv")
    frames = []
    for key, spec in CLASSES.items():
        df = pd.read_csv(dataset_dir / spec.manifest_csv)
        df["cls"], df["dataset_folder"] = key, spec.dataset_folder
        if span == "window":
            starts, ends = [], []
            for name, tf in zip(df["csv"], df["timeframe"]):
                csv = csv_dir(dataset_dir, spec) / name
                if not csv.exists():
                    raise FileNotFoundError(
                        f"{csv} not found. The exact image window is read from the OHLCV CSV of every selected image "
                        f"in {Path(dataset_dir) / CSV_SUBDIR}/. Create the CSVs with: python -m pattern_detection "
                        f"copy-csv (or use --span image).")
                s, e = bar_window(csv, tf)
                starts.append(s)
                ends.append(e)
            df["start"], df["end"] = starts, ends
        else:
            start_cols = ([spec.pre_break] if span == "image" else []) + [spec.first_extreme]
            end_cols = [spec.confirm_break, spec.last_extreme]
            for c in start_cols + end_cols:
                df[c] = pd.to_datetime(df[c], errors="coerce")
            df["start"], df["end"] = df[start_cols].min(axis=1), df[end_cols].max(axis=1)
        frames.append(df)
    out = pd.concat(frames, ignore_index=True).copy()  # defragment: the manifests have many columns (avoids a pandas PerformanceWarning)
    bad = out[out["start"].isna() | out["end"].isna() | (out["end"] <= out["start"])]
    if len(bad):  # a pattern without a valid window cannot be checked for leakage -> never skip it silently
        raise ValueError(f"{len(bad)} pattern(s) have no valid time window, e.g. {bad['image'].iloc[0]}")
    out["uid"] = out["cls"] + "/" + out["image"]
    if out["uid"].duplicated().any():
        raise ValueError("duplicate image names inside a class: " + ", ".join(out.loc[out["uid"].duplicated(), "uid"].head()))
    return out


# --------------------------------------------------------------------------------------------------------------
# 2. groups = connected components of the overlap graph
# --------------------------------------------------------------------------------------------------------------
def _overlap_pairs(patterns: pd.DataFrame, min_overlap: float, embargo_hours: float) -> pd.DataFrame:
    """Pairs of the same asset whose windows overlap (windows are widened by the embargo at their end)."""
    work = patterns.assign(end=patterns["end"] + pd.Timedelta(hours=embargo_hours))
    pairs = find_overlaps(work)
    if min_overlap > 0:
        pairs = pairs[pairs["overlap"] > min_overlap]
    pairs = pairs.assign(uid_a=pairs["cls_a"] + "/" + pairs["img_a"], uid_b=pairs["cls_b"] + "/" + pairs["img_b"])
    return pairs.reset_index(drop=True)


def build_groups(patterns: pd.DataFrame, min_overlap: float = 0.0, embargo_hours: float = 0.0) -> pd.DataFrame:
    """Add ``group_id`` and ``group_size``. Patterns that (transitively) overlap share one group."""
    pairs = _overlap_pairs(patterns, min_overlap, embargo_hours)
    parent = {u: u for u in patterns["uid"]}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # path halving
            x = parent[x]
        return x

    for a, b in zip(pairs["uid_a"], pairs["uid_b"]):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)  # deterministic root

    out = patterns.copy()
    out["_root"] = [find(u) for u in out["uid"]]
    roots = sorted(out["_root"].unique())
    ids = {r: f"g{i:04d}" for i, r in enumerate(roots, 1)}
    out["group_id"] = out["_root"].map(ids)
    out["group_size"] = out.groupby("group_id")["uid"].transform("size")
    return out.drop(columns="_root")


# --------------------------------------------------------------------------------------------------------------
# 3. stratified grouped split
# --------------------------------------------------------------------------------------------------------------
def check_ratios(ratios):
    ratios = tuple(float(r) for r in ratios)
    if len(ratios) != len(SPLITS) or any(r < 0 for r in ratios) or abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError(f"ratios must be {len(SPLITS)} non-negative numbers that sum to 1, got {ratios}")
    return ratios


def resolve_ratios(train=None, val=None, test=None, ratios=None):
    """Turn the split sizes given by the user into validated ratios ``(train, val, test)`` that sum to 1.

    Two ways to give them (not both):

    * ``train`` / ``val`` / ``test`` in **percent** (e.g. 70, 15, 15). If exactly one of the three is left out, it
      gets the remainder (``100 - the other two``); if all three are given they must sum to 100.
    * ``ratios`` = a sequence of three numbers, either fractions that sum to 1 (0.7 0.15 0.15) or percentages that sum
      to 100 (70 15 15); the scale is detected from the sum.

    With nothing given, ``DEFAULT_RATIOS`` is returned. Raises ``ValueError`` on anything that does not add up.
    """
    named = {"train": train, "val": val, "test": test}
    given = {k: v for k, v in named.items() if v is not None}
    if given and ratios is not None:
        raise ValueError("use either --train/--val/--test or --ratios, not both")
    if given:
        if any(v < 0 for v in given.values()):
            raise ValueError(f"percentages must not be negative, got {given}")
        if len(given) == 2:                                   # the missing one is the remainder
            missing = next(k for k in named if k not in given)
            rest = 100.0 - sum(given.values())
            if rest < -1e-9:
                raise ValueError(f"{' + '.join(given)} already exceed 100% ({sum(given.values()):g}%)")
            named[missing] = max(rest, 0.0)
        elif len(given) == 1:
            raise ValueError("give at least two of --train, --val, --test (the third is the remainder), or all three")
        total = sum(named.values())
        if abs(total - 100.0) > 1e-6:
            raise ValueError(f"train + val + test must add up to 100%, got {named['train']:g} + {named['val']:g} "
                             f"+ {named['test']:g} = {total:g}")
        return check_ratios([named[s] / 100.0 for s in SPLITS])
    if ratios is None:
        return DEFAULT_RATIOS
    ratios = [float(r) for r in ratios]
    total = sum(ratios)
    if abs(total - 100.0) <= 1e-6:                            # percentages -> fractions
        ratios = [r / 100.0 for r in ratios]
    elif abs(total - 1.0) > 1e-6:
        raise ValueError(f"--ratios must add up to 1 (or to 100 if given as percentages), got {total:g}")
    return check_ratios(ratios)


def assign_splits(grouped: pd.DataFrame, ratios=DEFAULT_RATIOS, seed: int = 42) -> pd.DataFrame:
    """Assign every GROUP to train / val / test (greedy, seeded, stratified by class).

    Groups are processed largest first (ties in seeded random order). Each group goes to the split where it brings
    the per-class counts closest to the targets (squared deviation relative to the target size of that split/class),
    so the many single-pattern groups at the end fine-tune the ratios.
    """
    ratios = check_ratios(ratios)
    rng = random.Random(seed)
    classes = sorted(grouped["cls"].unique())
    totals = grouped.groupby("cls").size()
    target = {s: {c: r * totals[c] for c in classes} for s, r in zip(SPLITS, ratios)}
    cur = {s: {c: 0 for c in classes} for s in SPLITS}

    groups = [(gid, g["cls"].value_counts().to_dict()) for gid, g in grouped.groupby("group_id")]
    rng.shuffle(groups)
    groups.sort(key=lambda x: -sum(x[1].values()))  # stable: random order inside equal sizes

    where = {}
    for gid, counts in groups:
        best, best_delta = None, None
        for s, r in zip(SPLITS, ratios):
            if r == 0:
                continue
            delta = sum(((cur[s][c] + n - target[s][c]) ** 2 - (cur[s][c] - target[s][c]) ** 2) / max(target[s][c], 1.0)
                        for c, n in counts.items())
            if best is None or delta < best_delta - 1e-12:
                best, best_delta = s, delta
        where[gid] = best
        for c, n in counts.items():
            cur[best][c] += n
    out = grouped.copy()
    out["split"] = out["group_id"].map(where)
    return out


# --------------------------------------------------------------------------------------------------------------
# 4. independent leakage check
# --------------------------------------------------------------------------------------------------------------
def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def verify_no_leakage(split_df: pd.DataFrame, min_overlap: float = 0.0, embargo_hours: float = 0.0,
                      dataset_dir=None) -> dict:
    """Re-check the finished split without using the groups. Raises ValueError on any leakage.

    * no overlapping pair (same asset, same rule as the grouping) has its two patterns in different splits
    * no pattern appears twice
    * (if ``dataset_dir`` is given and the images exist) no identical image content appears in two splits
    """
    pairs = _overlap_pairs(split_df, min_overlap, embargo_hours)
    split_of = dict(zip(split_df["uid"], split_df["split"]))
    crossing = pairs[pairs["uid_a"].map(split_of) != pairs["uid_b"].map(split_of)]
    problems = []
    if len(crossing):
        ex = crossing.iloc[0]
        problems.append(f"{len(crossing)} overlapping pair(s) cross a split boundary, e.g. {ex.uid_a} "
                        f"({split_of[ex.uid_a]}) <-> {ex.uid_b} ({split_of[ex.uid_b]})")

    dup_content = 0
    if dataset_dir is not None:
        by_hash: dict[str, set] = {}
        for rec in split_df.itertuples():
            path = Path(dataset_dir) / IMAGES_SUBDIR / rec.dataset_folder / rec.image
            if path.exists():
                by_hash.setdefault(_md5(path), set()).add(rec.split)
        dup_content = sum(1 for v in by_hash.values() if len(v) > 1)
        if dup_content:
            problems.append(f"{dup_content} identical image(s) appear in more than one split")
    if problems:
        raise ValueError("DATA LEAKAGE in the split: " + "; ".join(problems))
    return {"overlapping_pairs": len(pairs), "crossing_pairs": 0, "duplicate_images_across_splits": dup_content}


# --------------------------------------------------------------------------------------------------------------
# 5. orchestration, files, report
# --------------------------------------------------------------------------------------------------------------
MANIFEST_COLUMNS = ["split", "cls", "image", "csv", "asset", "timeframe", "pattern_id", "image_number",
                    "score", "group_id", "group_size", "start", "end"]


def _count_table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    t = df.pivot_table(index="split", columns=by, values="uid", aggfunc="size", fill_value=0).reindex(
        [s for s in SPLITS if s in set(df["split"])])
    t.insert(0, "total", t.sum(axis=1))
    return t.reset_index()


def write_report(path: Path, split_df: pd.DataFrame, settings: dict, check: dict, ratios) -> None:
    n = len(split_df)
    md = ["# Train / val / test split (leakage-free)", "",
          "Patterns that share market data (same asset, overlapping time window) are kept **together** in one split.", "",
          "## Settings", ""]
    md += [f"- {k}: {v}" for k, v in settings.items()]
    md += ["", "## Size of the splits", ""]
    rows = []
    for s, r in zip(SPLITS, ratios):
        got = int((split_df["split"] == s).sum())
        rows.append({"split": s, "target": f"{r:.0%}", "patterns": got, "share": f"{got / n:.1%}"})
    md += [_md_table(pd.DataFrame(rows)), "", "### Per class", "", _md_table(_count_table(split_df, "cls")), ""]

    g = split_df.drop_duplicates("group_id")
    multi = g[g["group_size"] > 1]
    in_multi = int(split_df["group_size"].gt(1).sum())
    md += ["## Groups", "",
           f"- groups: **{len(g)}** ({len(multi)} with more than one pattern, {len(g) - len(multi)} single patterns)",
           f"- patterns that had to be kept together with others: **{in_multi}** of {n} ({in_multi / n:.1%})",
           f"- largest group: **{int(g['group_size'].max())}** patterns", ""]
    smallest = min((r for r in ratios if r > 0), default=1.0) * n
    if g["group_size"].max() > smallest:
        md += [f"> **Warning:** the largest group is bigger than the smallest split ({smallest:.0f} patterns) - the "
               "target ratios cannot be reached exactly. Lower `--embargo-hours` / use a higher `--min-overlap`.", ""]
    md += ["## Leakage check (independent of the grouping)", "",
           f"- overlapping pairs in the dataset: {check['overlapping_pairs']} - **all inside the same split**",
           "- pairs across a split boundary: **0**",
           f"- identical images in more than one split: **{check['duplicate_images_across_splits']}**", "",
           "## Distribution", "", "### Timeframe", "", _md_table(_count_table(split_df, "timeframe")), "",
           "### Asset", "", _md_table(_count_table(split_df, "asset")), ""]
    path.write_text("\n".join(md), encoding="utf-8", newline="\n")


def run_split(dataset_dir, split_dir, ratios=DEFAULT_RATIOS, seed: int = 42, span: str = "window",
              min_overlap: float = 0.0, embargo_hours: float = 0.0, copy_files: bool = True) -> dict:
    """Build the leakage-free split of ``dataset_dir`` and write ``split_manifest.csv`` / ``split_report.md``.

    With ``copy_files`` (default) the images and their CSVs are also copied, with their original names, to
    ``<split_dir>/images/<split>/<class>/`` and ``<split_dir>/csv/<split>/<class>/``. Only those two folders are
    replaced on a re-run; ``dataset_dir`` itself is never modified.
    """
    ratios = check_ratios(ratios)
    dataset_dir, split_dir = Path(dataset_dir), Path(split_dir)
    patterns = load_selected(dataset_dir, span)
    grouped = build_groups(patterns, min_overlap, embargo_hours)
    result = assign_splits(grouped, ratios, seed)
    check = verify_no_leakage(result, min_overlap, embargo_hours, dataset_dir)   # raises on leakage

    result["_order"] = result["split"].map({s: i for i, s in enumerate(SPLITS)})
    result = result.sort_values(["_order", "cls", "image"], kind="mergesort").drop(columns="_order")
    result = result.reset_index(drop=True)

    split_dir.mkdir(parents=True, exist_ok=True)
    cols = [c for c in MANIFEST_COLUMNS if c in result.columns]
    manifest = split_dir / "split_manifest.csv"
    result[cols].to_csv(manifest, index=False, lineterminator="\n")

    settings = {"seed": seed, "ratios (train/val/test)": "/".join(f"{r:.0%}" for r in ratios),
                "window of a pattern": f"`{span}` - {SPLIT_SPAN_MODES[span]}",
                "linked if overlap share of the shorter window is above": min_overlap,
                "embargo (hours; windows closer than this are linked)": embargo_hours,
                "patterns": len(result)}
    report = split_dir / "split_report.md"
    write_report(report, result, settings, check, ratios)
    files = {"manifest": manifest, "report": report}

    if copy_files:
        # every file must exist BEFORE the old split is deleted, so a broken selection never destroys a good split
        jobs = []
        for rec in result.itertuples():
            for sub, name in ((IMAGES_SUBDIR, rec.image), (CSV_SUBDIR, rec.csv)):
                src = dataset_dir / sub / rec.dataset_folder / name
                if not src.is_file():
                    raise FileNotFoundError(f"{src} not found")
                jobs.append((src, split_dir / sub / rec.split / rec.dataset_folder / name))
        for sub in (IMAGES_SUBDIR, CSV_SUBDIR):
            if (split_dir / sub).exists():
                shutil.rmtree(split_dir / sub)        # only our own folders, so a re-run never leaves stale files
        for src, dst in jobs:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        files["image_folders"] = split_dir / IMAGES_SUBDIR
        files["csv_folders"] = split_dir / CSV_SUBDIR
    return {"split": result, "check": check, "files": files}
