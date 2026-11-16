#!/usr/bin/env python
"""Latency of the 1D detector on CPU: normalisation + forward pass + peak decoding, per 128-bar window."""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import normalize_window  # noqa: E402
from rtcpd.decode import decode_batch  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--ckpt", required=True); ap.add_argument("--out", default=None)
ap.add_argument("--n", type=int, default=300); ap.add_argument("--threads", type=int, default=4); a = ap.parse_args()
torch.set_num_threads(a.threads)
ck = torch.load(a.ckpt, map_location="cpu"); m = PatternNet(ch=ck["args"]["channels"]); m.load_state_dict(ck["model"]); m.eval()
rng = np.random.default_rng(0); price = 100 + np.cumsum(rng.normal(size=a.n + 512))
def window(i):
    c = price[i:i + 128]; o = np.r_[c[:1], c[:-1]]
    return np.stack([o, np.maximum(o, c) + .3, np.minimum(o, c) - .3, c], 1)
def run(batch):
    x = torch.from_numpy(np.stack([normalize_window(window(i)) for i in range(batch)]))
    with torch.no_grad():
        decode_batch(m(x), torch.zeros(batch, dtype=torch.long))
for _ in range(20): run(1)
t1 = []
for _ in range(a.n):
    t0 = time.perf_counter(); run(1); t1.append((time.perf_counter() - t0) * 1e3)
t0 = time.perf_counter()
for _ in range(10): run(256)
thr = 2560 / (time.perf_counter() - t0)
res = {"device": "cpu", "threads": a.threads, "params": sum(p.numel() for p in m.parameters()), "window_bars": 128,
       "latency_ms_median_batch1": float(np.median(t1)), "latency_ms_p95_batch1": float(np.percentile(t1, 95)),
       "windows_per_second_batch256": float(thr)}
print(json.dumps(res, indent=1))
if a.out:
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))
