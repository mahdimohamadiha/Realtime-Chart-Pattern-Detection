#!/usr/bin/env python
"""Latency of the full pipeline for ONE chart (render -> YOLO), in ms, plus batched throughput.

    python scripts/benchmark_speed.py --weights results/yolo-y8s/weights/best.pt [--device cpu|0] [--n 100]
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.render import render_window  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True); ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640); ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import torch
    from ultralytics import YOLO
    dev = a.device or ("0" if torch.cuda.is_available() else "cpu")
    rng = np.random.default_rng(0)
    price = 100 + np.cumsum(rng.normal(size=(a.n + 64) + 200))
    def window(i):
        c = price[i:i + 128]; o = np.r_[c[:1], c[:-1]]
        return np.stack([o, np.maximum(o, c) + .3, np.minimum(o, c) - .3, c], 1)
    m = YOLO(a.weights)
    for i in range(5):                                                    # warm-up
        m.predict(render_window(window(i), a.imgsz)[:, :, ::-1], imgsz=a.imgsz, device=dev, verbose=False)
    t_render, t_total, t_inf = [], [], []
    for i in range(a.n):
        t0 = time.perf_counter(); img = render_window(window(i), a.imgsz)[:, :, ::-1]; t1 = time.perf_counter()
        r = m.predict(img, imgsz=a.imgsz, conf=0.02, device=dev, verbose=False)[0]; t2 = time.perf_counter()
        t_render.append((t1 - t0) * 1e3); t_total.append((t2 - t0) * 1e3); t_inf.append(sum(r.speed.values()))
    res = {"device": dev, "imgsz": a.imgsz, "n": a.n, "render_ms_median": float(np.median(t_render)),
           "yolo_ms_median": float(np.median(t_inf)), "total_ms_median": float(np.median(t_total)),
           "total_ms_p95": float(np.percentile(t_total, 95))}
    imgs = [render_window(window(i), a.imgsz)[:, :, ::-1] for i in range(16)]
    t0 = time.perf_counter(); m.predict(imgs, imgsz=a.imgsz, device=dev, verbose=False); t = time.perf_counter() - t0
    res["batch16_images_per_sec"] = 16 / t
    print(json.dumps(res, indent=1))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
