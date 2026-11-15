#!/usr/bin/env python
"""Where do the errors come from? Class-agnostic AP50, recall at fixed confidence, class confusion (val only)."""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.decode import iou_1d  # noqa: E402
from rtcpd.metrics import average_precision, predict_series  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--ckpt", required=True); ap.add_argument("--raw", default="data/raw")
ap.add_argument("--out", default=None); a = ap.parse_args()
ck = torch.load(a.ckpt, map_location="cpu")
model = PatternNet(ch=ck["args"]["channels"]); model.load_state_dict(ck["model"]); model.eval()
ds = WindowDataset(a.raw, "labels", 128, "val")
names = [CLASSES[i][1] for i in range(1, 9)]
scores, tp_any, n_gt = [], [], 0
conf = np.zeros((8, 9), int)                       # rows: GT class, cols: predicted class of the best-matching det (8 = missed)
rec_t = {t: [0, 0, 0] for t in (0.1, 0.2, 0.3, 0.5)}   # detected (any class), detected with right class, total
n_det_t = {t: 0 for t in rec_t}; tp_t = {t: 0 for t in rec_t}; valid_t = {t: 0 for t in rec_t}   # valid = matches a selected GT or an unselected detector hit
for key, s in ds.series.items():
    det = predict_series(model, ds, key)
    gt = np.array([[b0, b1, c] for (b0, b1, c), sp in zip(s.boxes, s.box_split) if sp == "val"]).reshape(-1, 3)
    n_gt += len(gt)
    ign_all = s.ign if len(s.ign) else np.zeros((0, 3), int)
    used = np.zeros(len(gt), bool)
    for i in np.argsort(-det["score"]):
        ious = iou_1d(det["start"][i], det["end"][i], gt[:, 0], gt[:, 1]) if len(gt) else np.zeros(0)
        cand = np.where((ious >= 0.5) & ~used)[0]
        if len(cand):
            j = cand[np.argmax(ious[cand])]; used[j] = True; scores.append(det["score"][i]); tp_any.append(1.0)
            conf[gt[j, 2], det["cls"][i]] += 1
            for t in rec_t:
                if det["score"][i] >= t:
                    rec_t[t][0] += 1; rec_t[t][1] += int(det["cls"][i] == gt[j, 2]); tp_t[t] += 1; valid_t[t] += 1
        else:
            ig = ign_all[ign_all[:, 2] == det["cls"][i]]
            near_unselected = bool(len(ig) and (iou_1d(det["start"][i], det["end"][i], ig[:, 0], ig[:, 1]) >= 0.5).any())
            for t in rec_t:
                valid_t[t] += int(near_unselected and det["score"][i] >= t)
            scores.append(det["score"][i]); tp_any.append(None if near_unselected else 0.0)
        for t in rec_t:
            n_det_t[t] += int(det["score"][i] >= t)
    for j in np.where(~used)[0]:
        conf[gt[j, 2], 8] += 1
for t in rec_t:
    rec_t[t][2] = n_gt
keep = [i for i, v in enumerate(tp_any) if v is not None]
res = {"class_agnostic_AP50": average_precision([scores[i] for i in keep], [tp_any[i] for i in keep], n_gt), "n_gt": n_gt,
       "at_confidence": {str(t): {"recall_any_class": r[0] / n_gt, "recall_right_class": r[1] / n_gt,
                                  "class_accuracy_of_found": r[1] / max(r[0], 1), "detections": n_det_t[t],
                                  "precision_any_class": tp_t[t] / max(n_det_t[t], 1),
                                  "precision_vs_selected_or_detector_hit": valid_t[t] / max(n_det_t[t], 1)} for t, r in rec_t.items()},
       "confusion_gt_rows_pred_cols(last=missed)": {names[i]: dict(zip(names + ["missed"], conf[i].tolist())) for i in range(8)}}
print(json.dumps({k: v for k, v in res.items() if not k.startswith("confusion")}, indent=1))
for i in range(8):
    print(f"{names[i]:24s}", conf[i].tolist())
if a.out:
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))
