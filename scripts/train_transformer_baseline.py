#!/usr/bin/env python
"""Train a 1D Transformer Encoder baseline (ActionFormer-style self-attention with CenterNet-1D heads)
under the EXACT same dataset, split, loss, and evaluation protocol as the 1D CNN detector.

Usage:
    python scripts/train_transformer_baseline.py --raw data/raw --epochs 100 --out results/phase2/transformer
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import NUM_CLASSES, WindowDataset  # noqa: E402
from rtcpd.losses import detection_loss  # noqa: E402
from rtcpd.metrics import bootstrap_ap50, evaluate  # noqa: E402
from rtcpd.model import count_params  # noqa: E402
from rtcpd.torch_data import TorchWindows  # noqa: E402


class PatternTransformer1D(nn.Module):
    """Lightweight 1D Transformer encoder (~210k params) matching PatternNet's input/output interface."""

    def __init__(self, in_ch: int = 4, d_model: int = 64, nhead: int = 4, num_layers: int = 4,
                 dim_ff: int = 192, dropout: float = 0.1, max_len: int = 256):
        super().__init__()
        self.stem = nn.Sequential(
            nn.Conv1d(in_ch, d_model, kernel_size=3, padding=1),
            nn.BatchNorm1d(d_model),
            nn.GELU(),
        )
        pe = torch.zeros(max_len, d_model)
        pos = torch.arange(0, max_len, dtype=torch.float32).unsqueeze(1)
        div = torch.exp(torch.arange(0, d_model, 2, dtype=torch.float32) * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(pos * div)
        pe[:, 1::2] = torch.cos(pos * div)
        self.register_buffer("pe", pe.unsqueeze(0))  # [1, max_len, d_model]

        enc_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=dim_ff,
            dropout=dropout, activation="gelu", batch_first=True, norm_first=True
        )
        self.encoder = nn.TransformerEncoder(enc_layer, num_layers=num_layers)
        self.norm = nn.LayerNorm(d_model)
        self.hm = nn.Conv1d(d_model, NUM_CLASSES, 1)
        self.reg = nn.Conv1d(d_model, 2, 1)
        nn.init.constant_(self.hm.bias, -2.19)

    def forward(self, x):
        # x: [B, 4, W]
        h = self.stem(x).transpose(1, 2)             # [B, W, D]
        h = h + self.pe[:, :h.size(1), :]
        h = self.norm(self.encoder(h)).transpose(1, 2)  # [B, D, W]
        r = self.reg(h)
        return self.hm(h), r[:, 0], r[:, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="results/phase2/transformer")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1.5e-3)
    ap.add_argument("--wd", type=float, default=1e-2)
    ap.add_argument("--d-model", type=int, default=64)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--nhead", type=int, default=4)
    ap.add_argument("--eval-every", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    tr = WindowDataset(a.raw, "labels", 128, "train")
    va = WindowDataset(a.raw, "labels", 128, "val")
    ttr = TorchWindows(tr, bg_ratio=2.0, flip=True, seed=a.seed)
    tva = TorchWindows(va, bg_ratio=2.0, flip=False, seed=123)

    model = PatternTransformer1D(d_model=a.d_model, nhead=a.nhead, num_layers=a.layers).to(dev)
    n_params = count_params(model)
    print(f"[Transformer1D] device={dev} params={n_params:,} train_wins={len(ttr)}", flush=True)

    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd)
    steps = a.epochs * ((len(ttr) + a.batch - 1) // a.batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1)

    mk = lambda d, sh: torch.utils.data.DataLoader(d, a.batch, shuffle=sh, num_workers=2, drop_last=False)
    to = lambda b: {k: v.to(dev) for k, v in b.items()}

    log, best = [], -1.0
    for ep in range(1, a.epochs + 1):
        t0 = time.time()
        ttr.set_epoch(ep)
        model.train()
        tl = []
        for b in mk(ttr, True):
            b = to(b)
            loss, _ = detection_loss(model(b["x"]), b)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step()
            sched.step()
            tl.append(loss.item())
        rec = {"epoch": ep, "train_loss": float(np.mean(tl)), "sec": round(time.time() - t0, 1)}
        if ep % a.eval_every == 0 or ep == a.epochs:
            m = evaluate(model, va, device=dev)
            rec.update({"val_AP50": m["AP50"], "val_AP75": m["AP75"], "val_mAP": m["mAP"]})
            if m["mAP"] > best:
                best = m["mAP"]
                torch.save({"model": model.state_dict(), "args": vars(a), "epoch": ep, "params": n_params}, out / "best.pt")
                rec["new_best"] = True
                m_save = {k: v for k, v in m.items() if k != "per_series_iou50"}
                (out / "val_metrics.json").write_text(json.dumps(m_save, indent=2))
        log.append(rec)
        if ep % 10 == 0 or rec.get("new_best"):
            print(json.dumps(rec), flush=True)
    (out / "log.json").write_text(json.dumps(log, indent=2))

    # Evaluate frozen best checkpoint ONCE on test split
    ck = torch.load(out / "best.pt", map_location=dev, weights_only=False)
    model.load_state_dict(ck["model"])
    model.eval()
    te = WindowDataset(a.raw, "labels", 128, "test")
    t0 = time.time()
    m_te = evaluate(model, te, device=dev)
    m_te["eval_seconds"] = round(time.time() - t0, 2)
    ps = m_te.pop("per_series_iou50")
    m_te["AP50_bootstrap"] = dict(zip(("point", "ci_low", "ci_high"), bootstrap_ap50(ps)))
    m_te["params"] = n_params
    m_te["checkpoint_epoch"] = ck["epoch"]
    m_te["split"] = "test"
    (out / "test_metrics.json").write_text(json.dumps(m_te, indent=2))
    print("TEST Transformer1D:", json.dumps({k: v for k, v in m_te.items() if k != "ap_per_class"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
