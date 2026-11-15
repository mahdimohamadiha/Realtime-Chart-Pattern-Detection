# Model selection record (written BEFORE the test split was evaluated)

Date: 2026-11-15 17:20 EST.

Selection used the VAL split only (time-IoU AP, stride-16 sliding windows):

| config | val AP50 | val mAP |
|---|---|---|
| c64 (baseline, no augmentation) | 0.348 | 0.297 |
| a_noise | 0.341 | 0.289 |
| b_warp | 0.366 | 0.315 |
| **c_aug (noise 0.03 + time-warp 0.8-1.25)** | **0.373** | **0.318** |
| d_reg | 0.366 | 0.303 |
| e_aug_reg | 0.371 | 0.315 |
| f_aug_c32 | 0.355 | 0.298 |
| g_aug_bg4 | 0.366 | 0.312 |
| h_aug_c128 | 0.362 | 0.315 |

Frozen for the final test evaluation (each evaluated exactly once):
- 1D model: `results/1d-c_aug/best.pt` (best epoch chosen on val).
- Baseline for the augmentation ablation: `results/c64/best.pt`.
- Image baseline: `results/yolo-y8s/weights/best.pt` (YOLOv8s, 30 epochs, last-epoch-best by val).

Differences between the top configurations are within the bootstrap confidence interval (about +-0.045 AP50);
c_aug was chosen because it has the highest val AP50 and mAP and the simplest recipe among the top ones.
No hyper-parameter was or will be tuned on the test split.
