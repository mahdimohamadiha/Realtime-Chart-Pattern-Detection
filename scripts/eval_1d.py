#!/usr/bin/env python
"""Evaluate the 1D CenterNet checkpoint with the time-IoU protocol (+ bootstrap CI).

    python scripts/eval_1d.py --ckpt results/c64/best.pt --split val
    python scripts/eval_1d.py --ckpt results/c64/best.pt --split test --allow-test     # only for the FINAL numbers
"""
import argparse, json, sys, time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.metrics import bootstrap_ap50, evaluate  # noqa: E402
from rtcpd.model import PatternNet  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--ckpt", required=True)
    ap.add_argument("--split", default="val", choices=["val", "test"]); ap.add_argument("--allow-test", action="store_true")
    ap.add_argument("--max-series", type=int, default=None); ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.split == "test" and not a.allow_test:
        raise SystemExit("test split is reserved for the final evaluation: pass --allow-test explicitly")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    ck = torch.load(a.ckpt, map_location=dev)
    model = PatternNet(ch=ck["args"]["channels"]).to(dev); model.load_state_dict(ck["model"]); model.eval()
    ds = WindowDataset(a.raw, "labels", 128, a.split, max_series=a.max_series)
    t0 = time.time(); m = evaluate(model, ds, device=dev); m["eval_seconds"] = round(time.time() - t0, 1)
    ps = m.pop("per_series_iou50")
    m["AP50_bootstrap"] = dict(zip(("point", "ci_low", "ci_high"), bootstrap_ap50(ps)))
    m["checkpoint_epoch"] = ck.get("epoch"); m["split"] = a.split
    print(json.dumps({k: v for k, v in m.items() if k != "ap_per_class"}, indent=1)); print(json.dumps(m["ap_per_class"]))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
