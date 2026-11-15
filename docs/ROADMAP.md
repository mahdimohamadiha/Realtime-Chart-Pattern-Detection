# Roadmap (from 2026-11-15)

Goal: given a chart rendered by our own trading system, detect the 8 patterns fast and accurately
(class + box in time and price). The renderer is ours, so the *input representation* is a design choice.

State: 1D CenterNet baseline (c64: val AP50 0.348, mAP 0.297, time-IoU, sliding windows) and a YOLOv8s fine-tune
on rendered candles (trained 30 epochs; protocol-comparable evaluation `y8s-eval` running). Split 74/14/12 chronological.

## Phase 0 - finish measuring what we have (now)
- [ ] `y8s-eval`: YOLOv8s on the sliding-window protocol (comparable to c64).
- [ ] `scripts/eval_images.py`: image-level protocol = what a trader sees: ~20,000 RANDOM val windows (not only windows
      containing a pattern), 2-D IoU mAP, ignore-handling for unselected detector hits.
- [ ] `scripts/benchmark_speed.py`: ms/image for yolov8n/s on T4 and CPU (batch 1 and batch 16), render time included.

## Phase 1 - input-representation and model-size ablations (2 runs at a time, one per GPU, same budget)
Because we render ourselves, choose the picture that the detector likes best:
- resolution / aspect: 640x640 vs 640x384 vs 416x416 (fewer pixels = faster)
- candle style: px per bar, filled vs hollow, black vs white background, close-line only
- extra channels (still 3 channels so the COCO backbone is reusable): e.g. candles + volume/ATR band
- model: yolov8n vs s vs m (accuracy / latency trade-off)
Select on VAL only (image-level metric + latency). One table for the paper.

## Phase 2 - data
- multi-window training (64 / 96 / 128 / 192 visible bars) so any zoom the UI shows works; patterns are 12-105 bars
- hard negatives from unselected detector hits (decide with user: label them as ignore vs negatives)
- OPTIONAL (needs user approval): pre-train on the ~23.7k unselected detector hits as silver labels, fine-tune on hand-selected
- later: a better split than the current chronological 70/15/15 (user wants to revisit)

## Phase 3 - make it a product
- calibrate per-class confidence thresholds on VAL for a target precision
- export ONNX / TensorRT / OpenVINO, measure latency again
- inference module: bars -> render -> detect -> map pixel boxes back to (bar index, price) -> overlapping-window NMS
- streaming demo: new bar in, new detections out (patterns are confirmed at their neckline break, so detection is available
  when the box ends; "forming" patterns are NOT in the labels)

## Phase 4 - final evaluation and paper
- touch TEST exactly once with the frozen pipeline; bootstrap confidence intervals (classes have only 35-63 test patterns)
- baselines: rule-based detector, 1D CenterNet, YOLO (this work); ablations from Phase 1; per-class results; latency table
- report honestly: labels are hand-selected clean patterns only; unlabeled real patterns exist; class/market counts in test

## Open questions for the user
1. How many bars does the trader normally see on screen? (decides the window sizes)
2. Production hardware and latency target (CPU only? GPU?).
3. Silver-label pre-training allowed?
4. Only confirmed patterns, or also forming ones (would need new labels)?
