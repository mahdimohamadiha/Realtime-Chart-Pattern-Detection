"""Build an Ultralytics-YOLO detection dataset (images + 2-D box labels) from the windowed series."""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

from .constants import CLASSES
from .dataset import WindowDataset
from .render import box_to_yolo, flip_ohlc, render_window
from .torch_data import FLIP_CLASS

NAMES = [CLASSES[i][1] for i in range(1, 9)]


def _boxes_in_window(s, split, w0, W):
    """(fully inside [(idx, cls)], cut_by_edge: bool) among the labelled boxes of this split."""
    inside, cut = [], False
    for k, ((b0, b1, c), sp) in enumerate(zip(s.boxes, s.box_split)):
        if sp not in (split, "dropped") or b1 < w0 or b0 >= w0 + W:
            continue
        if b0 >= w0 and b1 < w0 + W:
            inside.append((k, int(c)))
        else:
            cut = True
    return inside, cut


def _overlaps_ignore(s, w0, W):
    return bool(len(s.ign) and ((s.ign[:, 1] >= w0) & (s.ign[:, 0] < w0 + W)).any())


def _write(out: Path, split: str, name: str, ohlc, labels, size):
    import cv2
    cv2.imwrite(str(out / "images" / split / f"{name}.png"), render_window(ohlc, size)[:, :, ::-1])
    (out / "labels" / split / f"{name}.txt").write_text("".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for c, x, y, w, h in labels))


def build(raw_root, out_dir, window=128, size=640, n_shift=(2, 1), bg_ratio=1.0, flip=(True, False),
          seed=0, max_series=None, labels_dir="labels", margin=2) -> Path:
    """Write images/{train,val}, labels/{train,val} and data.yaml. Train positives are augmented with
    random shifts and price-mirrored copies; backgrounds are clean windows (no labelled pattern touches them,
    no unselected detector hit overlaps them)."""
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    for sp in ("train", "val"):
        (out / "images" / sp).mkdir(parents=True); (out / "labels" / sp).mkdir(parents=True)
    rng = np.random.default_rng(seed)
    stats = {}
    for si, split in enumerate(("train", "val")):
        ds = WindowDataset(raw_root, labels_dir, window, split, max_series=max_series)
        n_pos = n_bg = 0
        for key, s in ds.series.items():
            lo, hi = s.seg[split]
            tag = "_".join(key)
            for k, ((b0, b1, c), sp) in enumerate(zip(s.boxes, s.box_split)):
                if sp != split:
                    continue
                for r in range(n_shift[si]):
                    w_lo, w_hi = max(lo, b1 + 1 + margin - window), min(hi - window, b0 - margin)
                    if w_hi < w_lo:
                        break
                    for _ in range(20):                           # find a shift where no other pattern is cut by the edge
                        w0 = int(rng.integers(w_lo, w_hi + 1))
                        inside, cut = _boxes_in_window(s, split, w0, window)
                        if not cut:
                            break
                    else:
                        continue
                    ohlc = s.ohlc[w0:w0 + window]
                    fl = flip[si] and rng.random() < 0.5
                    o = flip_ohlc(ohlc) if fl else ohlc
                    labs = []
                    for kk, cc in inside:
                        plo, phi = s.box_prices[kk]
                        if fl:
                            plo, phi, cc = -phi, -plo, FLIP_CLASS[cc]
                        labs.append((cc, *box_to_yolo(s.boxes[kk][0], s.boxes[kk][1], plo, phi, w0, o, size)))
                    _write(out, split, f"{tag}_{w0}{'_f' if fl else ''}_{k}_{r}", o, labs, size)
                    n_pos += 1
        # clean background windows
        want = int(n_pos * bg_ratio)
        cand = ds.sliding(8); rng.shuffle(cand)
        for key, w0 in cand:
            if n_bg >= want:
                break
            s = ds.series[key]
            inside, cut = _boxes_in_window(s, split, w0, window)
            if inside or cut or _overlaps_ignore(s, w0, window):
                continue
            _write(out, split, f"{'_'.join(key)}_{w0}_bg", s.ohlc[w0:w0 + window], [], size)
            n_bg += 1
        stats[split] = (n_pos, n_bg)
    (out / "data.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n" +
                                   "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)))
    print("yolo dataset:", stats, flush=True)
    return out / "data.yaml"
