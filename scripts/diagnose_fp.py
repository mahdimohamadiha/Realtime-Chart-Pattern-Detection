#!/usr/bin/env python
"""Where do the false positives of the 1D detector come from? (validation split only)

    python scripts/diagnose_fp.py --ckpt results/c64/best.pt --out reports/diagnosis

Every detection with score >= thr is put into one category (first match wins; time IoU, same class unless stated):
  TP          matches an unused labelled pattern (IoU >= 0.5)
  ignored     matches an unselected detector candidate (the protocol ignores it)
  duplicate   IoU >= 0.5 with a labelled pattern that is already matched (second box on the same pattern)
  wrong_class IoU >= 0.5 with a labelled pattern or detector candidate of ANOTHER class
  partial     0.1 <= IoU < 0.5 with a labelled pattern or detector candidate (same class): boundary / nesting mismatch
  other_part  0.1 <= IoU < 0.5 with another class' pattern/candidate
  isolated    no overlap (IoU < 0.1) with any labelled pattern or detector candidate: the detector fires where nothing is known
Writes detections.csv (all val detections with category) and category counts per threshold / class.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.decode import iou_1d  # noqa: E402
from rtcpd.metrics import predict_series  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402

CATS = ["TP", "ignored", "duplicate", "wrong_class", "partial", "other_part", "isolated"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="results/c64/best.pt"); ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="reports/diagnosis"); ap.add_argument("--thr", type=float, default=0.1)
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu")
    model = PatternNet(ch=ck["args"]["channels"]); model.load_state_dict(ck["model"]); model.eval()
    ds = WindowDataset(a.raw, "labels", 128, "val")
    rows = []
    for key, s in ds.series.items():
        det = predict_series(model, ds, key, thr=a.thr)
        gt = np.array([[b0, b1, c] for (b0, b1, c), sp in zip(s.boxes, s.box_split) if sp == "val"]).reshape(-1, 3)
        ign = s.ign if len(s.ign) else np.zeros((0, 3), int)
        known = np.concatenate([gt, ign]) if len(ign) else gt
        used = np.zeros(len(gt), bool)
        for i in np.argsort(-det["score"]):
            st, en, c = det["start"][i], det["end"][i], int(det["cls"][i])
            def best(arr, same):
                m = arr[:, 2] == c if same else arr[:, 2] != c
                if not len(arr) or not m.any():
                    return 0.0, -1
                io = iou_1d(st, en, arr[m, 0], arr[m, 1]); k = np.where(m)[0]
                return float(io.max()), int(k[io.argmax()])
            g_io = iou_1d(st, en, gt[:, 0], gt[:, 1]) if len(gt) else np.zeros(0)
            cand = np.where((g_io >= 0.5) & (gt[:, 2] == c) & ~used)[0] if len(gt) else []
            io_gs, _ = best(gt, True); io_is, _ = best(ign, True)
            io_go, _ = best(gt, False); io_io, _ = best(ign, False)
            if len(cand):
                used[cand[np.argmax(g_io[cand])]] = True; cat = "TP"
            elif io_is >= 0.5:
                cat = "ignored"
            elif io_gs >= 0.5:
                cat = "duplicate"
            elif max(io_go, io_io) >= 0.5:
                cat = "wrong_class"
            elif max(io_gs, io_is) >= 0.1:
                cat = "partial"
            elif max(io_go, io_io) >= 0.1:
                cat = "other_part"
            else:
                cat = "isolated"
            rows.append({"market": key[0], "asset": key[1], "tf": key[2], "start_bar": int(st), "end_bar": int(en), "cls": c + 1,
                         "score": float(det["score"][i]), "cat": cat, "len": int(en - st + 1),
                         "start_ts": s.index[int(st)], "end_ts": s.index[int(min(en, len(s.index) - 1))]})
    df = pd.DataFrame(rows)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "detections.csv", index=False)
    res = {}
    for t in (0.1, 0.3, 0.5, 0.7):
        d = df[df.score >= t]
        res[str(t)] = {"n": len(d), **{c: float((d.cat == c).mean()) for c in CATS}}
    print(json.dumps(res, indent=1))
    print(pd.crosstab(df[df.score >= 0.3].cls.map(lambda i: CLASSES[i][1]), df[df.score >= 0.3].cat).reindex(columns=CATS, fill_value=0).to_string())
    (out / "category_shares.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
