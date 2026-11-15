#!/usr/bin/env python
"""Train the 1D fully-convolutional pattern detector.

    python scripts/train.py --name baseline --epochs 30                 # GPU is used automatically if present
    python scripts/train.py --name debug --epochs 2 --max-series 6      # tiny CPU smoke run

Model selection uses the VAL split only. The test split is touched once, with --final-test, after training.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.losses import detection_loss  # noqa: E402
from rtcpd.metrics import evaluate  # noqa: E402
from rtcpd.model import PatternNet, count_params  # noqa: E402
from rtcpd.torch_data import TorchWindows  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--name", default="baseline")
    ap.add_argument("--window", type=int, default=128); ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch", type=int, default=64); ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--wd", type=float, default=1e-2); ap.add_argument("--channels", type=int, default=64)
    ap.add_argument("--bg-ratio", type=float, default=2.0, help="background windows per pattern window")
    ap.add_argument("--no-flip", action="store_true"); ap.add_argument("--noise", type=float, default=0.0)
    ap.add_argument("--warp-min", type=float, default=1.0); ap.add_argument("--warp-max", type=float, default=1.0)
    ap.add_argument("--dropout", type=float, default=0.1); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--eval-every", type=int, default=5); ap.add_argument("--max-series", type=int, default=None)
    ap.add_argument("--final-test", action="store_true"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--resume", default=None, help="last.pt to continue from (model, optimiser, schedule, log)")
    ap.add_argument("--stop-after", type=int, default=None, help="stop (and save last.pt) after this epoch; resume later")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path("runs") / a.name; out.mkdir(parents=True, exist_ok=True)

    tr = WindowDataset(a.raw, "labels", a.window, "train", max_series=a.max_series)
    va = WindowDataset(a.raw, "labels", a.window, "val", max_series=a.max_series)
    ttr = TorchWindows(tr, a.bg_ratio, flip=not a.no_flip, seed=a.seed, noise=a.noise, warp=(a.warp_min, a.warp_max))
    tva = TorchWindows(va, a.bg_ratio, flip=False, seed=123)
    model = PatternNet(ch=a.channels, dropout=a.dropout).to(dev)
    print(f"device={dev} params={count_params(model):,} train_windows/epoch={len(ttr)} val_windows={len(tva)}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd)
    steps = a.epochs * ((len(ttr) + a.batch - 1) // a.batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1)
    mk = lambda d, sh: torch.utils.data.DataLoader(d, a.batch, shuffle=sh, num_workers=a.workers, drop_last=False)
    to = lambda b: {k: v.to(dev) for k, v in b.items()}
    log, best, start = [], -1.0, 1
    if a.resume:
        ck = torch.load(a.resume, map_location=dev)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"]); sched.load_state_dict(ck["sched"])
        log, best, start = ck["log"], ck["best"], ck["epoch"] + 1
        print(f"resumed from {a.resume} at epoch {ck['epoch']} (best mAP {best:.4f})", flush=True)
    last_ep = min(a.epochs, a.stop_after or a.epochs)
    for ep in range(start, last_ep + 1):
        t0 = time.time(); ttr.set_epoch(ep); model.train(); tl = []
        for b in mk(ttr, True):
            b = to(b); loss, parts = detection_loss(model(b["x"]), b)
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step(); sched.step(); tl.append(loss.item())
        model.eval(); vl = []
        with torch.no_grad():
            for b in mk(tva, False):
                b = to(b); vl.append(detection_loss(model(b["x"]), b)[0].item())
        rec = {"epoch": ep, "train_loss": float(np.mean(tl)), "val_loss": float(np.mean(vl)), "sec": round(time.time() - t0, 1)}
        if ep % a.eval_every == 0 or ep == a.epochs:
            m = evaluate(model, va, device=dev, max_series=None)
            rec.update({"val_AP50": m["AP50"], "val_AP75": m["AP75"], "val_mAP": m["mAP"]})
            if m["mAP"] > best:
                best = m["mAP"]; torch.save({"model": model.state_dict(), "args": vars(a), "epoch": ep}, out / "best.pt")
                rec["new_best"] = True
                (out / "val_metrics.json").write_text(json.dumps(m, indent=1))
        log.append(rec); print(json.dumps(rec), flush=True)
        (out / "log.json").write_text(json.dumps(log, indent=1))
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(),
                    "epoch": ep, "best": best, "log": log, "args": vars(a)}, out / "last.pt")
    if last_ep < a.epochs:
        print(f"stopped after epoch {last_ep} of {a.epochs}; resume with --resume", flush=True); return
    if a.final_test:
        ck = torch.load(out / "best.pt", map_location=dev); model.load_state_dict(ck["model"])
        te = WindowDataset(a.raw, "labels", a.window, "test", max_series=a.max_series)
        m = evaluate(model, te, device=dev); (out / "test_metrics.json").write_text(json.dumps(m, indent=1))
        print("TEST", json.dumps(m), flush=True)


if __name__ == "__main__":
    main()
