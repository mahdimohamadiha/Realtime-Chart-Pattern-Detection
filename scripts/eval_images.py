#!/usr/bin/env python
"""Image-level evaluation = what a trader sees: RANDOM windows of the val period (not only windows that contain a
pattern), 2-D IoU (time x price) AP per class, macro-averaged.

    python scripts/eval_images.py --weights results/yolo-y8s/weights/best.pt --n 20000

Rules: ground truth = hand-selected patterns fully inside the window. A detection that touches the image edge is
dropped (the pattern is cut). An unmatched detection whose time span overlaps (IoU>=0.5, same class) an UNSELECTED
detector hit is ignored (probably a real but unlabelled pattern). Only the val split is used.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.decode import iou_1d  # noqa: E402
from rtcpd.metrics import IOU_THRS, average_precision  # noqa: E402
from rtcpd.render import box_to_yolo, render_window  # noqa: E402


def iou_2d(a, b):
    """a: [4] xyxy, b: [N,4] xyxy."""
    ix = np.maximum(0, np.minimum(a[2], b[:, 2]) - np.maximum(a[0], b[:, 0]))
    iy = np.maximum(0, np.minimum(a[3], b[:, 3]) - np.maximum(a[1], b[:, 1]))
    inter = ix * iy
    return inter / np.maximum((a[2] - a[0]) * (a[3] - a[1]) + (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]) - inter, 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--weights", required=True)
    ap.add_argument("--n", type=int, default=20000); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--imgsz", type=int, default=640); ap.add_argument("--conf", type=float, default=0.02)
    ap.add_argument("--batch", type=int, default=32); ap.add_argument("--max-series", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import torch
    from ultralytics import YOLO
    dev = "0" if torch.cuda.is_available() else "cpu"
    ds = WindowDataset(a.raw, "labels", 128, "val", max_series=a.max_series)
    rng = np.random.default_rng(a.seed)
    wins = ds.sliding(1)                                   # every possible window start in val
    pick = [wins[i] for i in rng.choice(len(wins), min(a.n, len(wins)), replace=False)]
    yolo = YOLO(a.weights); size = a.imgsz; px = size // ds.W
    n_gt = np.zeros(8, int); score = [[] for _ in range(8)]; tp = [[[] for _ in IOU_THRS] for _ in range(8)]
    n_imgs_with_gt = 0; t0 = time.time()
    for i in range(0, len(pick), a.batch):
        chunk = pick[i:i + a.batch]
        imgs = [render_window(ds.series[k].ohlc[w:w + ds.W], size)[:, :, ::-1] for k, w in chunk]
        for (key, w0), r in zip(chunk, yolo.predict(imgs, imgsz=size, conf=a.conf, iou=0.6, device=dev, verbose=False)):
            s = ds.series[key]; ohlc = s.ohlc[w0:w0 + ds.W]
            gt, gcls = [], []
            for k, ((b0, b1, c), sp) in enumerate(zip(s.boxes, s.box_split)):
                if sp == "val" and b0 >= w0 and b1 < w0 + ds.W:
                    cx, cy, w, h = np.array(box_to_yolo(b0, b1, *s.box_prices[k], w0, ohlc, size)) * size
                    gt.append([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]); gcls.append(int(c))
            gt = np.array(gt).reshape(-1, 4); gcls = np.array(gcls, int)
            for c in gcls: n_gt[c] += 1
            n_imgs_with_gt += len(gt) > 0
            ign = s.ign[(s.ign[:, 1] >= w0) & (s.ign[:, 0] < w0 + ds.W)] if len(s.ign) else np.zeros((0, 3), int)
            if r.boxes is None or len(r.boxes) == 0:
                continue
            xy = r.boxes.xyxy.cpu().numpy(); cl = r.boxes.cls.cpu().numpy().astype(int); sc = r.boxes.conf.cpu().numpy()
            ok = (xy[:, 0] >= 0.5) & (xy[:, 2] <= size - 0.5); xy, cl, sc = xy[ok], cl[ok], sc[ok]
            used = [np.zeros(len(gt), bool) for _ in IOU_THRS]
            for j in np.argsort(-sc):
                c = cl[j]; same = np.where(gcls == c)[0]
                ious = iou_2d(xy[j], gt[same]) if len(same) else np.zeros(0)
                st, en = w0 + xy[j, 0] / px, w0 + xy[j, 2] / px - 1
                ig = ign[ign[:, 2] == c]
                is_ign = len(ig) > 0 and (iou_1d(st, en, ig[:, 0], ig[:, 1]) >= 0.5).any()
                for ti, t in enumerate(IOU_THRS):
                    cand = [q for q, g in enumerate(same) if ious[q] >= t and not used[ti][g]]
                    if cand:
                        q = max(cand, key=lambda q: ious[q]); used[ti][same[q]] = True; tp[c][ti].append(1.0)
                    else:
                        tp[c][ti].append(None if is_ign else 0.0)
                score[c].append(sc[j])
    ap_t = np.full((8, len(IOU_THRS)), np.nan)
    for c in range(8):
        for ti in range(len(IOU_THRS)):
            keep = [q for q, v in enumerate(tp[c][ti]) if v is not None]
            ap_t[c, ti] = average_precision([score[c][q] for q in keep], [tp[c][ti][q] for q in keep], n_gt[c])
    res = {"images": len(pick), "images_with_pattern": int(n_imgs_with_gt), "n_gt": n_gt.tolist(),
           "AP50": float(np.nanmean(ap_t[:, 0])), "AP75": float(np.nanmean(ap_t[:, 5])), "mAP": float(np.nanmean(ap_t)),
           "ap50_per_class": {CLASSES[c + 1][1]: float(ap_t[c, 0]) for c in range(8)}, "seconds": round(time.time() - t0, 1)}
    print(json.dumps(res, indent=1))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
