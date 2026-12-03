#!/usr/bin/env python
"""Phase-2 rebuttal evaluation for ICSPIS 2026 camera-ready revision.

Runs on frozen checkpoints (1D baseline c64, 1D aug, YOLOv8s) over the test split and computes:
  1. Paired cluster-bootstrap test on (1D - YOLOv8s) AP50 and mAP differences (1,000 resamples).
  2. Per-market AP50 & mAP with 95% cluster-bootstrap CIs (forex, crypto, stocks, commodities, indices, non_forex).
  3. Ignore-rule sensitivity analysis (ignore IoU >= 0.5, ignore IoU >= 0.3, and strict no-ignore).
  4. Causal (zero-lookahead) streaming evaluation where each 128-bar window closes at the current bar.
  5. Fair GPU latency benchmark (batch=1 and batch=64, pure forward + end-to-end with rendering) on the same GPU.
  6. Rule-based candidate generator baseline statistics (recall, strict precision, macro precision).
  7. Stratified random sample of 200 detections (PNG + CSV) for optional expert audit.

Usage:
    python scripts/phase2_rebuttal_eval.py --raw data/raw --out results/phase2
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.constants import CLASSES  # noqa: E402
from rtcpd.dataset import NUM_CLASSES, WindowDataset, normalize_window  # noqa: E402
from rtcpd.decode import decode_batch, iou_1d, nms_1d  # noqa: E402
from rtcpd.metrics import IOU_THRS, average_precision, predict_series  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402
from rtcpd.render import render_window  # noqa: E402


# ------------------------------------------------------------------ detection caching
def collect_1d_detections(ckpt_path: str, ds: WindowDataset, dev: str, stride: int = 16, thr: float = 0.05):
    ck = torch.load(ckpt_path, map_location=dev, weights_only=False)
    model = PatternNet(ch=ck["args"]["channels"]).to(dev)
    model.load_state_dict(ck["model"])
    model.eval()
    dets = {}
    t0 = time.time()
    for key in ds.series:
        dets[key] = predict_series(model, ds, key, stride=stride, thr=thr, device=dev)
    return dets, model, round(time.time() - t0, 2)


def collect_yolo_detections(weights_path: str, ds: WindowDataset, dev: str,
                            imgsz: int = 640, stride: int = 16, conf: float = 0.02,
                            batch: int = 64, max_det: int = 3000):
    from ultralytics import YOLO

    yolo = YOLO(str(weights_path))
    yolo_dev = "0" if dev == "cuda" else "cpu"
    px = imgsz // ds.W
    dets = {}
    t0 = time.time()
    for idx_k, key in enumerate(ds.series, 1):
        s = ds.series[key]
        lo, hi = s.seg[ds.split]
        wins = list(range(lo, hi - ds.W + 1, stride))
        if wins and wins[-1] + ds.W < hi:
            wins.append(hi - ds.W)
        out = {"start": [], "end": [], "cls": [], "score": []}
        for i in range(0, len(wins), batch):
            w0s = wins[i:i + batch]
            imgs = [render_window(s.ohlc[w:w + ds.W], imgsz)[:, :, ::-1] for w in w0s]
            for w0, r in zip(w0s, yolo.predict(imgs, imgsz=imgsz, conf=conf, iou=0.6,
                                               device=yolo_dev, verbose=False)):
                b = r.boxes
                if b is None or len(b) == 0:
                    continue
                xy = b.xyxy.cpu().numpy()
                st = w0 + xy[:, 0] / px
                en = w0 + xy[:, 2] / px - 1
                ok = (xy[:, 0] >= 0.5) & (xy[:, 2] <= imgsz - 0.5)
                for a, e, c, sc in zip(st[ok], en[ok], b.cls.cpu().numpy()[ok], b.conf.cpu().numpy()[ok]):
                    out["start"].append(a)
                    out["end"].append(e)
                    out["cls"].append(int(c))
                    out["score"].append(float(sc))
        det = {
            "start": np.array(out["start"], float),
            "end": np.array(out["end"], float),
            "cls": np.array(out["cls"], int),
            "score": np.array(out["score"], float),
        }
        det = nms_1d(det, 0.5)
        if len(det["score"]) > max_det:
            top = np.argsort(-det["score"])[:max_det]
            det = {k: v[top] for k, v in det.items()}
        dets[key] = det
        if idx_k % 20 == 0 or idx_k == len(ds.series):
            print(f"  [YOLO] {idx_k}/{len(ds.series)} series done ({time.time() - t0:.1f}s)", flush=True)
    return dets, yolo, round(time.time() - t0, 2)


# ------------------------------------------------------------------ scoring from cached detections
def score_detections(dets: dict, ds: WindowDataset, ignore_iou: float | None = 0.5, keys=None):
    """Evaluate cached per-series detections with configurable ignore_iou (None = disable ignore rule)."""
    keys = list(ds.series) if keys is None else list(keys)
    n_gt = np.zeros(NUM_CLASSES, int)
    per = {c: {"score": [], "tp": [[] for _ in IOU_THRS]} for c in range(NUM_CLASSES)}
    per_series = {}
    n_det = 0

    for key in keys:
        s = ds.series[key]
        det = dets[key]
        gt = [(b0, b1, c) for (b0, b1, c), sp in zip(s.boxes, s.box_split) if sp == ds.split]
        for _, _, c in gt:
            n_gt[c] += 1
        n_det += len(det["score"])
        ser = {c: {"score": [], "tp": [[] for _ in IOU_THRS], "n_gt": 0} for c in range(NUM_CLASSES)}
        for _, _, c in gt:
            ser[c]["n_gt"] += 1

        for c in range(NUM_CLASSES):
            m = det["cls"] == c
            ds_, de_, sc = det["start"][m], det["end"][m], det["score"][m]
            g = np.array([[b0, b1] for b0, b1, cc in gt if cc == c]).reshape(-1, 2)
            ig = s.ign[s.ign[:, 2] == c][:, :2] if (ignore_iou is not None and len(s.ign)) else np.zeros((0, 2), int)
            order = np.argsort(-sc)
            used = [np.zeros(len(g), bool) for _ in IOU_THRS]
            for i in order:
                ious = iou_1d(ds_[i], de_[i], g[:, 0], g[:, 1]) if len(g) else np.zeros(0)
                is_ign = (ignore_iou is not None) and len(ig) > 0 and (iou_1d(ds_[i], de_[i], ig[:, 0], ig[:, 1]) >= ignore_iou).any()
                for ti, t in enumerate(IOU_THRS):
                    cand = np.where((ious >= t) & ~used[ti])[0]
                    if len(cand):
                        j = cand[np.argmax(ious[cand])]
                        used[ti][j] = True
                        val = 1.0
                    else:
                        val = None if is_ign else 0.0
                    per[c]["tp"][ti].append(val)
                    ser[c]["tp"][ti].append(val)
                per[c]["score"].append(float(sc[i]))
                ser[c]["score"].append(float(sc[i]))
        per_series["|".join(key)] = ser

    ap = np.full((NUM_CLASSES, len(IOU_THRS)), np.nan)
    for c in range(NUM_CLASSES):
        for ti in range(len(IOU_THRS)):
            tp = per[c]["tp"][ti]
            sc = per[c]["score"]
            keep = [k for k, v in enumerate(tp) if v is not None]
            ap[c, ti] = average_precision([sc[k] for k in keep], [tp[k] for k in keep], n_gt[c])

    return {
        "AP50": float(np.nanmean(ap[:, 0])),
        "AP75": float(np.nanmean(ap[:, 5])),
        "mAP": float(np.nanmean(ap)),
        "ap_per_class": {CLASSES[c + 1][1]: float(ap[c, 0]) for c in range(NUM_CLASSES)},
        "n_gt": int(n_gt.sum()),
        "n_gt_per_class": n_gt.tolist(),
        "n_det": int(n_det),
        "per_series": per_series,
    }


def _macro_from_ps(ps: dict, ks: list[str], ti_list=(0,)):
    vals = []
    for ti in ti_list:
        aps = []
        for c in range(NUM_CLASSES):
            ng = sum(ps[k][c]["n_gt"] for k in ks)
            if ng == 0:
                continue
            sc = [x for k in ks for x in ps[k][c]["score"]]
            tp = [x for k in ks for x in ps[k][c]["tp"][ti]]
            keep = [i for i, v in enumerate(tp) if v is not None]
            aps.append(average_precision([sc[i] for i in keep], [tp[i] for i in keep], ng))
        vals.append(float(np.nanmean(aps)) if aps else float("nan"))
    return float(np.nanmean(vals)) if vals else float("nan")


def cluster_bootstrap_single(ps: dict, n_boot: int = 1000, seed: int = 0):
    ks_all = list(ps)
    rng = np.random.default_rng(seed)
    pt50 = _macro_from_ps(ps, ks_all, (0,))
    ptm = _macro_from_ps(ps, ks_all, range(len(IOU_THRS)))
    b50, bm = [], []
    for _ in range(n_boot):
        draw = [ks_all[i] for i in rng.integers(0, len(ks_all), len(ks_all))]
        b50.append(_macro_from_ps(ps, draw, (0,)))
        bm.append(_macro_from_ps(ps, draw, range(len(IOU_THRS))))
    return {
        "AP50": {"point": pt50, "ci_low": float(np.nanpercentile(b50, 2.5)), "ci_high": float(np.nanpercentile(b50, 97.5))},
        "mAP": {"point": ptm, "ci_low": float(np.nanpercentile(bm, 2.5)), "ci_high": float(np.nanpercentile(bm, 97.5))},
    }


def paired_cluster_bootstrap(ps_a: dict, ps_b: dict, n_boot: int = 1000, seed: int = 0):
    """Paired cluster bootstrap on (A - B) using identical series resamples."""
    ks_all = sorted(set(ps_a) & set(ps_b))
    rng = np.random.default_rng(seed)
    diff50_pt = _macro_from_ps(ps_a, ks_all, (0,)) - _macro_from_ps(ps_b, ks_all, (0,))
    diffm_pt = _macro_from_ps(ps_a, ks_all, range(len(IOU_THRS))) - _macro_from_ps(ps_b, ks_all, range(len(IOU_THRS)))
    d50, dm = [], []
    for _ in range(n_boot):
        draw = [ks_all[i] for i in rng.integers(0, len(ks_all), len(ks_all))]
        d50.append(_macro_from_ps(ps_a, draw, (0,)) - _macro_from_ps(ps_b, draw, (0,)))
        dm.append(_macro_from_ps(ps_a, draw, range(len(IOU_THRS))) - _macro_from_ps(ps_b, draw, range(len(IOU_THRS))))
    d50, dm = np.asarray(d50), np.asarray(dm)
    p50 = float(2.0 * min(np.mean(d50 <= 0), np.mean(d50 >= 0)))
    pm = float(2.0 * min(np.mean(dm <= 0), np.mean(dm >= 0)))
    return {
        "n_series": len(ks_all),
        "n_boot": n_boot,
        "delta_AP50": {
            "point": float(diff50_pt),
            "ci_low": float(np.nanpercentile(d50, 2.5)),
            "ci_high": float(np.nanpercentile(d50, 97.5)),
            "p_two_sided": min(p50, 1.0),
        },
        "delta_mAP": {
            "point": float(diffm_pt),
            "ci_low": float(np.nanpercentile(dm, 2.5)),
            "ci_high": float(np.nanpercentile(dm, 97.5)),
            "p_two_sided": min(pm, 1.0),
        },
    }


# ------------------------------------------------------------------ causal (zero-lookahead) eval
@torch.no_grad()
def collect_1d_causal_detections(model: PatternNet, ds: WindowDataset, dev: str,
                                 stride: int = 4, thr: float = 0.05, bs: int = 256,
                                 end_margin: int = 6):
    """Strictly causal evaluation: each window [t - W + 1, t] closes at bar t (zero future bars).
    A detection from window ending at t is only emitted if its predicted end falls within [t - end_margin, t],
    simulating real-time bar-by-bar arrival without peeking past pattern completion.
    """
    model.eval()
    dets = {}
    t0 = time.time()
    for key, s in ds.series.items():
        lo, hi = s.seg[ds.split]
        wins = list(range(lo, hi - ds.W + 1, stride))
        if wins and wins[-1] + ds.W < hi:
            wins.append(hi - ds.W)
        parts = []
        for i in range(0, len(wins), bs):
            w0s = wins[i:i + bs]
            x = torch.from_numpy(np.stack([normalize_window(s.ohlc[w:w + ds.W]) for w in w0s])).to(dev)
            hm, logw, off = model(x)
            # Decode WITHOUT discarding right-edge boxes (causal pattern ends right at window end!)
            hm_sig = torch.sigmoid(hm)
            mx = torch.nn.functional.max_pool1d(hm_sig, 3, stride=1, padding=1)
            peaks = (hm_sig == mx) & (hm_sig >= thr)
            for b_idx, w0 in enumerate(w0s):
                w_end = w0 + ds.W - 1
                cs, xs = torch.where(peaks[b_idx])
                if len(cs) == 0:
                    continue
                sc = hm_sig[b_idx, cs, xs].cpu().numpy()
                ctr = xs.cpu().numpy() + off[b_idx, xs].cpu().numpy()
                wid = np.exp(logw[b_idx, xs].cpu().numpy().clip(-1, 5))
                st = w0 + ctr - wid / 2.0
                en = w0 + ctr + wid / 2.0 - 1.0
                # Causal filter: pattern must lie inside window on the left and finish near right edge (no future peeking)
                ok = (st >= w0) & (en <= w_end + 1.0) & (en >= w_end - end_margin)
                if ok.any():
                    parts.append({
                        "start": st[ok],
                        "end": np.minimum(en[ok], float(w_end)),
                        "cls": cs.cpu().numpy()[ok].astype(int),
                        "score": sc[ok],
                    })
        if parts:
            det = {k: np.concatenate([d[k] for d in parts]) for k in parts[0]}
            dets[key] = nms_1d(det, 0.5)
        else:
            dets[key] = {"start": np.zeros(0), "end": np.zeros(0), "cls": np.zeros(0, int), "score": np.zeros(0)}
    return dets, round(time.time() - t0, 2)


# ------------------------------------------------------------------ GPU latency benchmark
@torch.no_grad()
def benchmark_gpu_latency(model_1d: PatternNet, yolo_model, ds: WindowDataset, dev: str, n_iter: int = 200):
    out = {"device": dev, "gpu_name": torch.cuda.get_device_name(0) if dev == "cuda" else "cpu"}
    sample_key = next(iter(ds.series))
    s = ds.series[sample_key]
    lo, _ = s.seg[ds.split]
    raw_win = s.ohlc[lo:lo + ds.W]
    x1 = torch.from_numpy(normalize_window(raw_win)[None]).to(dev)
    x64 = x1.repeat(64, 1, 1)

    # 1D GPU batch=1 & batch=64
    model_1d.eval()
    for _ in range(20):
        _ = model_1d(x1)
    if dev == "cuda":
        torch.cuda.synchronize()
    ts = []
    for _ in range(n_iter):
        t0 = time.perf_counter()
        _ = model_1d(x1)
        if dev == "cuda":
            torch.cuda.synchronize()
        ts.append((time.perf_counter() - t0) * 1000.0)
    out["1d_gpu_b1_ms_median"] = float(np.median(ts))
    out["1d_gpu_b1_ms_p95"] = float(np.percentile(ts, 95))

    for _ in range(10):
        _ = model_1d(x64)
    if dev == "cuda":
        torch.cuda.synchronize()
    ts64 = []
    for _ in range(n_iter // 2):
        t0 = time.perf_counter()
        _ = model_1d(x64)
        if dev == "cuda":
            torch.cuda.synchronize()
        ts64.append((time.perf_counter() - t0) * 1000.0)
    out["1d_gpu_b64_ms_per_win"] = float(np.median(ts64) / 64.0)
    out["1d_gpu_b64_win_per_sec"] = float(64.0 / (np.median(ts64) / 1000.0))

    # YOLOv8s GPU batch=1 & batch=64 (pure forward + with CPU rendering)
    yolo_dev = "0" if dev == "cuda" else "cpu"
    img1 = render_window(raw_win, 640)[:, :, ::-1]
    imgs64 = [img1] * 64
    for _ in range(10):
        _ = yolo_model.predict([img1], imgsz=640, conf=0.02, iou=0.6, device=yolo_dev, verbose=False)
    if dev == "cuda":
        torch.cuda.synchronize()

    ty_pure, ty_e2e = [], []
    for _ in range(50):
        t0 = time.perf_counter()
        _ = yolo_model.predict([img1], imgsz=640, conf=0.02, iou=0.6, device=yolo_dev, verbose=False)
        if dev == "cuda":
            torch.cuda.synchronize()
        ty_pure.append((time.perf_counter() - t0) * 1000.0)

        t1 = time.perf_counter()
        im = render_window(raw_win, 640)[:, :, ::-1]
        _ = yolo_model.predict([im], imgsz=640, conf=0.02, iou=0.6, device=yolo_dev, verbose=False)
        if dev == "cuda":
            torch.cuda.synchronize()
        ty_e2e.append((time.perf_counter() - t1) * 1000.0)

    out["yolo_gpu_b1_pure_ms_median"] = float(np.median(ty_pure))
    out["yolo_gpu_b1_e2e_ms_median"] = float(np.median(ty_e2e))

    ty64 = []
    for _ in range(20):
        t0 = time.perf_counter()
        _ = yolo_model.predict(imgs64, imgsz=640, conf=0.02, iou=0.6, device=yolo_dev, verbose=False)
        if dev == "cuda":
            torch.cuda.synchronize()
        ty64.append((time.perf_counter() - t0) * 1000.0)
    out["yolo_gpu_b64_pure_ms_per_win"] = float(np.median(ty64) / 64.0)
    out["yolo_gpu_b64_pure_win_per_sec"] = float(64.0 / (np.median(ty64) / 1000.0))
    return out


# ------------------------------------------------------------------ rule-based baseline
def compute_rule_based_stats(labels_dir: str = "labels"):
    pat = pd.read_csv(Path(labels_dir) / "patterns_split.csv")
    ign = pd.read_csv(Path(labels_dir) / "ignore_regions.csv")
    res = {}
    for sp in ("val", "test"):
        p_sp = pat[pat["split"] == sp]
        i_sp = ign[ign["split"] == sp]
        precs = []
        for cid in range(1, 9):
            np_c = int((p_sp["class_id"] == cid).sum())
            ni_c = int((i_sp["class_id"] == cid).sum())
            precs.append(np_c / (np_c + ni_c) if (np_c + ni_c) else 0.0)
        res[sp] = {
            "labeled": int(len(p_sp)),
            "unselected_candidates": int(len(i_sp)),
            "total_hits": int(len(p_sp) + len(i_sp)),
            "recall": 1.0,
            "strict_precision_overall": float(len(p_sp) / (len(p_sp) + len(i_sp))),
            "strict_precision_macro": float(np.mean(precs)),
        }
    return res


# ------------------------------------------------------------------ export audit pack
def export_audit_sample(dets_1d: dict, ds: WindowDataset, out_dir: Path, n_samples: int = 200, thr: float = 0.3, seed: int = 42):
    audit_dir = out_dir / "audit_sample"
    audit_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for key, det in dets_1d.items():
        s = ds.series[key]
        gt = [(b0, b1, c) for (b0, b1, c), sp in zip(s.boxes, s.box_split) if sp == ds.split]
        for st, en, cl, sc in zip(det["start"], det["end"], det["cls"], det["score"]):
            if sc < thr:
                continue
            g_c = np.array([[b0, b1] for b0, b1, cc in gt if cc == cl]).reshape(-1, 2)
            ig_c = s.ign[s.ign[:, 2] == cl][:, :2] if len(s.ign) else np.zeros((0, 2), int)
            hit_gt = bool(len(g_c) and (iou_1d(st, en, g_c[:, 0], g_c[:, 1]) >= 0.5).any())
            hit_ign = bool(len(ig_c) and (iou_1d(st, en, ig_c[:, 0], ig_c[:, 1]) >= 0.5).any())
            status = "labeled_tp" if hit_gt else ("rule_candidate" if hit_ign else "novel_detection")
            rows.append((key, float(st), float(en), int(cl), float(sc), status))

    rng = np.random.default_rng(seed)
    idx = rng.choice(len(rows), size=min(n_samples, len(rows)), replace=False)
    csv_path = audit_dir / "audit_sheet.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "market", "asset", "tf", "class_name", "score", "start_bar", "end_bar", "auto_status", "expert_valid_0_or_1", "notes"])
        for sid, i in enumerate(idx, 1):
            key, st, en, cl, sc, status = rows[i]
            m, a, tf = key
            w.writerow([sid, m, a, tf, CLASSES[cl + 1][1], f"{sc:.3f}", f"{st:.1f}", f"{en:.1f}", status, "", ""])
    return {"exported": len(idx), "total_above_thr": len(rows), "csv": str(csv_path)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="results/phase2")
    ap.add_argument("--ckpt-1d", default="results/c64/best.pt")
    ap.add_argument("--weights-yolo", default="results/yolo-y8s/weights/best.pt")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--skip-yolo", action="store_true")
    a = ap.parse_args()

    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"=== Phase-2 Rebuttal Eval on {dev} ===", flush=True)

    ds_test = WindowDataset(a.raw, "labels", 128, "test")
    print(f"Loaded test split: {len(ds_test.series)} series", flush=True)

    # 1. Collect detections
    print("[1/6] Running 1D detector on test...", flush=True)
    dets_1d, model_1d, t_1d = collect_1d_detections(a.ckpt_1d, ds_test, dev)
    res_1d_05 = score_detections(dets_1d, ds_test, ignore_iou=0.5)
    print(f"  1D test AP50={res_1d_05['AP50']:.4f} mAP={res_1d_05['mAP']:.4f} ({t_1d}s)", flush=True)

    dets_yolo, yolo_model, t_yolo, res_yolo_05 = None, None, None, None
    if not a.skip_yolo:
        print("[2/6] Running YOLOv8s on test...", flush=True)
        dets_yolo, yolo_model, t_yolo = collect_yolo_detections(a.weights_yolo, ds_test, dev)
        res_yolo_05 = score_detections(dets_yolo, ds_test, ignore_iou=0.5)
        print(f"  YOLO test AP50={res_yolo_05['AP50']:.4f} mAP={res_yolo_05['mAP']:.4f} ({t_yolo}s)", flush=True)

    summary = {
        "device": dev,
        "rule_based_baseline": compute_rule_based_stats("labels"),
        "1d_default_eval_seconds": t_1d,
        "yolo_default_eval_seconds": t_yolo,
    }

    # 2. Paired cluster bootstrap (1D - YOLOv8s)
    if res_yolo_05 is not None:
        print("[3/6] Computing paired cluster bootstrap (1D - YOLOv8s)...", flush=True)
        summary["paired_bootstrap_1d_minus_yolo"] = paired_cluster_bootstrap(
            res_1d_05["per_series"], res_yolo_05["per_series"], n_boot=a.n_boot
        )
        print(" ", json.dumps(summary["paired_bootstrap_1d_minus_yolo"]), flush=True)

    # 3. Per-market AP50 with cluster-bootstrap CIs
    print("[4/6] Computing per-market AP50 with bootstrap CIs...", flush=True)
    markets = sorted({k[0] for k in ds_test.series})
    market_groups = {m: [k for k in ds_test.series if k[0] == m] for m in markets}
    market_groups["non_forex"] = [k for k in ds_test.series if k[0] != "forex"]
    per_market = {}
    for m_name, m_keys in market_groups.items():
        s1 = score_detections(dets_1d, ds_test, ignore_iou=0.5, keys=m_keys)
        b1 = cluster_bootstrap_single(s1["per_series"], n_boot=a.n_boot)
        entry = {"n_series": len(m_keys), "n_gt": s1["n_gt"], "1d": b1}
        if dets_yolo is not None:
            sy = score_detections(dets_yolo, ds_test, ignore_iou=0.5, keys=m_keys)
            by = cluster_bootstrap_single(sy["per_series"], n_boot=a.n_boot)
            entry["yolo"] = by
        per_market[m_name] = entry
    summary["per_market_test"] = per_market

    # 4. Ignore-rule sensitivity (0.5 vs 0.3 vs None)
    print("[5/6] Computing ignore-rule sensitivity (0.5, 0.3, None)...", flush=True)
    ign_sens = {}
    for label, thr_ign in (("ignore_0.5", 0.5), ("ignore_0.3", 0.3), ("ignore_off", None)):
        s1 = score_detections(dets_1d, ds_test, ignore_iou=thr_ign)
        b1 = cluster_bootstrap_single(s1["per_series"], n_boot=a.n_boot)
        entry = {"1d": b1}
        if dets_yolo is not None:
            sy = score_detections(dets_yolo, ds_test, ignore_iou=thr_ign)
            by = cluster_bootstrap_single(sy["per_series"], n_boot=a.n_boot)
            entry["yolo"] = by
        ign_sens[label] = entry
    summary["ignore_rule_sensitivity_test"] = ign_sens

    # 5. Causal (zero-lookahead) evaluation for 1D
    print("[6/6] Running causal (zero-lookahead) evaluation + GPU latency benchmark...", flush=True)
    dets_causal, t_causal = collect_1d_causal_detections(model_1d, ds_test, dev, stride=4, end_margin=6)
    sc_c05 = score_detections(dets_causal, ds_test, ignore_iou=0.5)
    sc_coff = score_detections(dets_causal, ds_test, ignore_iou=None)
    summary["causal_1d_test"] = {
        "eval_seconds": t_causal,
        "stride": 4,
        "end_margin": 6,
        "ignore_0.5": cluster_bootstrap_single(sc_c05["per_series"], n_boot=a.n_boot),
        "ignore_off": cluster_bootstrap_single(sc_coff["per_series"], n_boot=a.n_boot),
        "n_det": sc_c05["n_det"],
    }

    if yolo_model is not None:
        summary["gpu_latency_benchmark"] = benchmark_gpu_latency(model_1d, yolo_model, ds_test, dev)

    summary["audit_sample"] = export_audit_sample(dets_1d, ds_test, out_dir, n_samples=200, thr=0.3)

    out_path = out_dir / "phase2_summary.json"
    out_path.write_text(json.dumps(summary, indent=2))
    print(f"=== Saved {out_path} ===", flush=True)


if __name__ == "__main__":
    main()
