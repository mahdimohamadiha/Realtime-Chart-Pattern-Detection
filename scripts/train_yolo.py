#!/usr/bin/env python
"""Fine-tune a (pretrained) Ultralytics YOLO on rendered candlestick windows, then evaluate it with the SAME
time-IoU AP protocol as the 1D model (sliding windows over the raw val series -> merged boxes -> AP).

    python scripts/train_yolo.py --name y8s --model yolov8s.pt --epochs 40 [--stop-after 20] [--resume]
    python scripts/train_yolo.py --name dbg --model yolov8n.yaml --epochs 1 --max-series 6     # CPU smoke test

Only the val split is used here. The test split is never touched by this script.
"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtcpd.dataset import WindowDataset  # noqa: E402
from rtcpd.decode import nms_1d  # noqa: E402
from rtcpd.metrics import bootstrap_ap50, evaluate  # noqa: E402
from rtcpd.render import render_window  # noqa: E402
from rtcpd.yolo_data import build  # noqa: E402


def make_predictor(yolo, ds, size, stride, conf, batch, device, max_det=3000):
    px = size // ds.W
    prog = {"n": 0, "t0": time.time()}

    def predict(key):
        s = ds.series[key]; lo, hi = s.seg[ds.split]
        wins = list(range(lo, hi - ds.W + 1, stride))
        if wins and wins[-1] + ds.W < hi:
            wins.append(hi - ds.W)
        out = {"start": [], "end": [], "cls": [], "score": []}
        for i in range(0, len(wins), batch):
            w0s = wins[i:i + batch]
            imgs = [render_window(s.ohlc[w:w + ds.W], size)[:, :, ::-1] for w in w0s]          # BGR for ultralytics
            for w0, r in zip(w0s, yolo.predict(imgs, imgsz=size, conf=conf, iou=0.6, device=device, verbose=False)):
                b = r.boxes
                if b is None or len(b) == 0:
                    continue
                xy = b.xyxy.cpu().numpy(); st = w0 + xy[:, 0] / px; en = w0 + xy[:, 2] / px - 1
                ok = (xy[:, 0] >= 0.5) & (xy[:, 2] <= size - 0.5)                          # drop boxes cut by the image edge
                for a, e, c, sc in zip(st[ok], en[ok], b.cls.cpu().numpy()[ok], b.conf.cpu().numpy()[ok]):
                    out["start"].append(a); out["end"].append(e); out["cls"].append(int(c)); out["score"].append(float(sc))
        det = {"start": np.array(out["start"]), "end": np.array(out["end"]), "cls": np.array(out["cls"], int), "score": np.array(out["score"])}
        prog["n"] += 1
        print(f"  eval series {prog['n']}/{len(ds.series)} {key} windows={len(wins)} dets={len(det['score'])} elapsed={time.time() - prog['t0']:.0f}s", flush=True)
        det = nms_1d(det, 0.5)
        if len(det["score"]) > max_det:                                                    # keep the evaluation tractable
            top = np.argsort(-det["score"])[:max_det]; det = {k: v[top] for k, v in det.items()}
        return det
    return predict


def run_eval(weights, a, dev, outdir, split="val"):
    from ultralytics import YOLO
    t0 = time.time()
    va = WindowDataset(a.raw, "labels", 128, split, max_series=a.max_series)
    pred = make_predictor(YOLO(str(weights)), va, a.imgsz, a.eval_stride, a.conf, 64, dev, a.max_det)
    m = evaluate(None, va, predict_fn=pred, max_series=a.eval_max_series)
    m["eval_seconds"] = round(time.time() - t0, 1)
    ps = m.pop("per_series_iou50")
    m["AP50_bootstrap"] = dict(zip(("point", "ci_low", "ci_high"), bootstrap_ap50(ps)))
    m["split"] = split
    Path(outdir).mkdir(parents=True, exist_ok=True)
    (Path(outdir) / f"{split}_metrics.json").write_text(json.dumps(m, indent=1))
    print(split.upper(), json.dumps({k: v for k, v in m.items() if k != "ap_per_class"}), flush=True)
    print(json.dumps(m["ap_per_class"]), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw"); ap.add_argument("--name", default="yolo")
    ap.add_argument("--model", default="yolov8s.pt"); ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--stop-after", type=int, default=None); ap.add_argument("--resume", default=None, help="path to runs/yolo/<name>/resume.ckpt written at the end of a segment")
    ap.add_argument("--imgsz", type=int, default=640); ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--n-shift", type=int, default=2); ap.add_argument("--bg-ratio", type=float, default=1.0)
    ap.add_argument("--max-series", type=int, default=None); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--data-dir", default="/tmp/yolo_data"); ap.add_argument("--reuse-data", action="store_true")
    ap.add_argument("--no-eval", action="store_true"); ap.add_argument("--eval-only", action="store_true"); ap.add_argument("--split", default="val", choices=["val", "test"]); ap.add_argument("--allow-test", action="store_true"); ap.add_argument("--weights", default=None); ap.add_argument("--eval-stride", type=int, default=16)
    ap.add_argument("--eval-max-series", type=int, default=None)
    ap.add_argument("--conf", type=float, default=0.02); ap.add_argument("--max-det", type=int, default=3000); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    import torch
    from ultralytics import YOLO
    dev = "0" if torch.cuda.is_available() else "cpu"
    project = Path("runs/yolo").resolve()
    if a.split == "test" and not a.allow_test:
        raise SystemExit("test split is reserved for the final evaluation: pass --allow-test explicitly")
    if a.eval_only:
        run_eval(a.weights, a, dev, project / a.name, a.split)
        sys.stdout.flush(); os._exit(0)                      # make sure no worker thread keeps the process alive
    if not (a.reuse_data and (Path(a.data_dir) / "data.yaml").exists()):
        yaml = build(a.raw, a.data_dir, n_shift=(a.n_shift, 1), bg_ratio=a.bg_ratio, seed=a.seed, max_series=a.max_series)
    else:
        yaml = Path(a.data_dir) / "data.yaml"

    def stop_cb(trainer):
        """End a segment after `--stop-after` epochs. Ultralytics strips the optimiser from last.pt when training ends,
        so a full copy (resume.pt) is kept for --resume; last.pt of this epoch has just been saved."""
        if a.stop_after and trainer.epoch + 1 == a.stop_after and trainer.epoch + 1 < trainer.epochs:   # (the hook fires once more after final_eval, with a stripped last.pt)
            trainer.stop = True
            import shutil
            shutil.copy(trainer.last, Path(trainer.save_dir) / "resume.ckpt")       # *.pt in weights/ are all stripped at the end
    if a.resume:                                          # bring the saved state back into the run folder, then continue
        import shutil
        src = Path(a.resume); wdir0 = project / a.name / "weights"; wdir0.mkdir(parents=True, exist_ok=True)
        if (src.parent / "weights" / "best.pt").exists():
            shutil.copy(src.parent / "weights" / "best.pt", wdir0 / "best.pt")
        shutil.copy(src, wdir0 / "resume_full.pt")
        model = YOLO(str(wdir0 / "resume_full.pt")); model.add_callback("on_fit_epoch_end", stop_cb)
        model.train(resume=True)
    else:
        model = YOLO(a.model); model.add_callback("on_fit_epoch_end", stop_cb)
        # candle semantics: no flips (a vertical flip swaps top/bottom classes; time reversal is invalid), no colour jitter,
        # no mosaic (it would rescale the time axis); price-mirrored copies are already in the dataset
        model.train(data=str(yaml), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=dev, workers=a.workers, project=str(project),
                    name=a.name, exist_ok=True, mosaic=0.0, flipud=0.0, fliplr=0.0, hsv_h=0.0, hsv_s=0.0, hsv_v=0.0, degrees=0.0,
                    translate=0.05, scale=0.1, erasing=0.0, plots=False, patience=1000, seed=a.seed, amp=dev != "cpu")
    wdir = project / a.name / "weights"
    last_ep = json.loads(json.dumps(getattr(model.trainer, "epoch", -1) + 1)) if getattr(model, "trainer", None) else -1
    print(f"training segment ended at epoch {last_ep}", flush=True)
    if a.no_eval or (a.stop_after and last_ep < a.epochs):
        return
    run_eval(wdir / "best.pt", a, dev, project / a.name)
    sys.stdout.flush(); os._exit(0)

if __name__ == "__main__":
    main()
