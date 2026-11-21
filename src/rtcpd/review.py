"""Test-set construction by independent reviewers: pool, folder checks, agreement and the gold test set.

Workflow (see dataset/README.md):
  * `dataset/manifests/test_pool.csv` lists every detector candidate that lies in the chronological TEST segment of its asset
    (hand-selected legacy patterns and unselected candidates), with the paths of the original image and CSV.
  * reviewer_1 and reviewer_2 independently COPY the images + CSVs they accept as clean patterns into
    dataset/test/reviewer_k/{images,csv}/<class_dir>/ . The adjudicator copies the ones he accepts among the items
    on which the two reviewers disagree into dataset/test/adjudicator/.
  * gold = (accepted by both) + (accepted by the adjudicator among the disagreements).
Identity of an item = (class_id, file_name); the class folder name carries the class.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .constants import CLASSES, FOLDER_TO_ID
from .labels import bar_delta

KEY = ["class_id", "file_name"]
EMBARGO_BARS = 128          # = detector window length: a test pattern may not start closer than this to the val/test cut


# ------------------------------------------------------------------ pool

def build_pool(cands: pd.DataFrame, cutoffs: pd.DataFrame, selected: pd.DataFrame,
               embargo_bars: int = EMBARGO_BARS) -> pd.DataFrame:
    """Candidates (market, asset, tf, class_id, file_name, start_ts, end_ts, ...) that lie in the test segment.

    Adds `legacy_selected` (hand-selected in the benchmark labels) and `in_embargo` (starts within `embargo_bars` bars
    of the test cut, so its 128-bar context window would reach into validation data).
    """
    from .split import assign_split
    df = cands.copy()
    df["segment"] = assign_split(df, cutoffs)
    c = cutoffs.set_index(["market", "asset"])["test_start"]
    ts = [c.get((m, a), pd.NaT) for m, a in zip(df["market"], df["asset"])]
    df["test_start"] = pd.to_datetime(ts)
    gap = pd.Series([bar_delta(tf) * embargo_bars for tf in df["tf"]], index=df.index)
    df["in_embargo"] = (df["segment"] == "test") & (df["start_ts"] < df["test_start"] + gap)
    sel = set(zip(selected["class_id"], selected["file_name"]))
    df["legacy_selected"] = [k in sel for k in zip(df["class_id"], df["file_name"])]
    df["class_dir"] = df["class_id"].map(lambda i: CLASSES[i][0])
    return df[df["segment"] == "test"].drop(columns=["segment", "test_start"]).reset_index(drop=True)


# ------------------------------------------------------------------ folders

def scan_folder(root: str | Path) -> pd.DataFrame:
    """Items found under root/images/<class_dir>/*.png and root/csv/<class_dir>/*.csv (outer join, nothing is dropped)."""
    root = Path(root)
    rows = {}
    for kind, sub, pat in (("image", "images", "*.png"), ("csv", "csv", "*.csv")):
        for f in sorted((root / sub).glob(f"*/{pat}")) if (root / sub).is_dir() else []:
            cdir = f.parent.name
            rows.setdefault((cdir, f.stem), {"class_dir": cdir, "file_name": f.stem})[kind] = str(f)
    df = pd.DataFrame(list(rows.values()), columns=["class_dir", "file_name", "image", "csv"])
    df["class_id"] = df["class_dir"].map(FOLDER_TO_ID)
    return df


@dataclass
class FolderReport:
    name: str
    items: pd.DataFrame                       # accepted items that are valid (in the pool, eligible, image+csv present)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def check_folder(root: str | Path, pool: pd.DataFrame, trainval: pd.DataFrame | None = None, name: str | None = None
                 ) -> FolderReport:
    """Validate one reviewer folder against the pool.

    Errors: unknown class folder, image without CSV (or the reverse), item not in the pool, item in the embargo zone,
    CSV span different from the pool span, time overlap with a train/val pattern of the same asset.
    """
    root = Path(root)
    rep = FolderReport(name or root.name, pd.DataFrame(columns=list(pool.columns)))
    found = scan_folder(root)
    if found.empty:
        rep.warnings.append("folder is empty")
        return rep
    bad_cls = found[found["class_id"].isna()]
    for r in bad_cls.itertuples():
        rep.errors.append(f"unknown class folder '{r.class_dir}' (expected one of {sorted(FOLDER_TO_ID)})")
    found = found[found["class_id"].notna()].copy()
    found["class_id"] = found["class_id"].astype(int)
    for r in found[found["image"].isna()].itertuples():
        rep.errors.append(f"CSV without image: {r.class_dir}/{r.file_name}")
    for r in found[found["csv"].isna()].itertuples():
        rep.errors.append(f"image without CSV: {r.class_dir}/{r.file_name}")
    found = found.dropna(subset=["image", "csv"])

    found = found.rename(columns={"image": "rev_image", "csv": "rev_csv"}).drop(columns=["class_dir"])
    m = found.merge(pool, on=KEY, how="left", indicator=True)
    m["class_dir"] = m["class_id"].map(lambda i: CLASSES[i][0])
    for r in m[m["_merge"] == "left_only"].itertuples():
        rep.errors.append(f"not in the test pool (wrong segment or unknown file): {r.class_dir}/{r.file_name}")
    m = m[m["_merge"] == "both"].copy()
    for r in m[m["in_embargo"].astype(bool)].itertuples():
        rep.errors.append(f"starts inside the {EMBARGO_BARS}-bar embargo after the val/test cut: {r.class_dir}/{r.file_name}")
    m = m[~m["in_embargo"].astype(bool)]

    # the CSV must really be the pattern window of the pool entry
    keep = []
    for r in m.itertuples():
        try:
            t = pd.to_datetime(pd.read_csv(r.rev_csv).iloc[:, 0])
            same = t.iloc[0] == r.start_ts and t.iloc[-1] == r.end_ts
        except Exception as e:  # unreadable csv
            rep.errors.append(f"unreadable CSV {r.class_dir}/{r.file_name}: {e}")
            continue
        if not same:
            rep.errors.append(f"CSV span {t.iloc[0]} .. {t.iloc[-1]} differs from the pool entry: {r.class_dir}/{r.file_name}")
            continue
        keep.append(r.Index)
    m = m[m.index.isin(keep)]

    if trainval is not None and len(m):
        drop = []
        for r in m.itertuples():
            g = trainval[(trainval["market"] == r.market) & (trainval["asset"] == r.asset)]
            ov = g[(g["start_ts"] <= r.end_ts) & (g["end_ts"] >= r.start_ts)]
            if len(ov):
                rep.errors.append(f"time overlap with {len(ov)} train/val pattern(s) of {r.asset}: {r.class_dir}/{r.file_name}")
                drop.append(r.Index)
        m = m.drop(index=drop)
    rep.items = pool.merge(m[KEY], on=KEY, how="inner").reset_index(drop=True)
    return rep


# ------------------------------------------------------------------ agreement and gold

def _keys(df: pd.DataFrame) -> set[tuple[int, str]]:
    return set(zip(df["class_id"].astype(int), df["file_name"])) if len(df) else set()


def cohens_kappa(a: np.ndarray, b: np.ndarray) -> float:
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    n = len(a)
    if n == 0:
        return float("nan")
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if np.isclose(pe, 1.0) else float((po - pe) / (1 - pe))


def agreement(r1: pd.DataFrame, r2: pd.DataFrame, pool: pd.DataFrame) -> dict:
    """Binary accept/reject agreement of two reviewers over the eligible pool (not in the embargo zone).

    `r1`, `r2`: accepted items. Everything of the pool that is not accepted counts as rejected - the reviewers must go
    through the whole pool for this to be meaningful. Returns counts, Cohen's kappa, the positive-specific agreement
    (2*both / (n1+n2), the F1 between reviewers) and the same per class.
    """
    elig = pool[~pool["in_embargo"]]
    k1, k2 = _keys(r1), _keys(r2)
    ek = list(zip(elig["class_id"].astype(int), elig["file_name"]))
    a = np.array([k in k1 for k in ek]); b = np.array([k in k2 for k in ek])
    out = {"pool": len(ek), "n1": int(a.sum()), "n2": int(b.sum()), "both": int((a & b).sum()),
           "only1": int((a & ~b).sum()), "only2": int((~a & b).sum()), "neither": int((~a & ~b).sum())}
    out["kappa"] = cohens_kappa(a, b)
    out["positive_agreement"] = float(2 * out["both"] / (out["n1"] + out["n2"])) if (out["n1"] + out["n2"]) else float("nan")
    per = {}
    cls = elig["class_id"].astype(int).to_numpy()
    for cid in sorted(set(cls)):
        s = cls == cid
        per[CLASSES[cid][1]] = {"pool": int(s.sum()), "n1": int(a[s].sum()), "n2": int(b[s].sum()),
                                "both": int((a & b)[s].sum()), "kappa": cohens_kappa(a[s], b[s])}
    out["per_class"] = per
    return out


def disagreements(r1: pd.DataFrame, r2: pd.DataFrame, pool: pd.DataFrame) -> pd.DataFrame:
    """Pool items accepted by exactly one reviewer = what the adjudicator decides."""
    k = _keys(r1) ^ _keys(r2)
    m = pool[[x in k for x in zip(pool["class_id"].astype(int), pool["file_name"])]].copy()
    in1 = _keys(r1)
    m["accepted_by"] = ["reviewer_1" if x in in1 else "reviewer_2" for x in zip(m["class_id"].astype(int), m["file_name"])]
    return m.reset_index(drop=True)


def build_gold(r1: pd.DataFrame, r2: pd.DataFrame, adj: pd.DataFrame, pool: pd.DataFrame) -> pd.DataFrame:
    """Gold test set = accepted by both reviewers + accepted by the adjudicator among the disagreements."""
    both = _keys(r1) & _keys(r2)
    dis = _keys(r1) ^ _keys(r2)
    adj_ok = _keys(adj) & dis
    sel = both | adj_ok
    g = pool[[x in sel for x in zip(pool["class_id"].astype(int), pool["file_name"])]].copy()
    g["decision"] = ["both_reviewers" if x in both else "adjudicator" for x in zip(g["class_id"].astype(int), g["file_name"])]
    return g.sort_values(["market", "asset", "tf", "start_ts"]).reset_index(drop=True)


def judged_by_both(pool: pd.DataFrame, log1: pd.DataFrame, log2: pd.DataFrame) -> pd.DataFrame:
    """Pool restricted to the items that both reviewers have a decision for (from their decision logs)."""
    k = set(zip(log1["class_id"].astype(int), log1["file_name"])) & set(zip(log2["class_id"].astype(int), log2["file_name"]))
    return pool[[x in k for x in zip(pool["class_id"].astype(int), pool["file_name"])]].reset_index(drop=True)
