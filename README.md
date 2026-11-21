# Realtime Chart Pattern Detection

Object detection of classic chart patterns (V-Top/Bottom, Double Top/Bottom, Triple Top/Bottom, Head & Shoulders,
Inverse H&S) on **raw OHLC time series**: a window slides over the raw data and every window yields the class, the start
and the end of each pattern, aiming at accurate localization and low latency for trading systems.

The labels come from two classification datasets (hand-selected patterns rendered as candle images):
`Financial-Chart-Pattern-Dataset-Generation-Extended` (Forex, 300/class) and
`Chart-Pattern-Dataset-Generation-Multi-Market` (crypto, stocks, commodities, indices; 90/class). Here they are merged and
located back on the raw series of their (asset, timeframe). **All dataset files of both repositories now live in
[`dataset/`](dataset/README.md)** (this is the single repository for the whole project). The accompanying paper is in [`paper/`](paper/)
(ICSPIS 2026 template). Submitted version (edited in Word): `paper/final/ICSPIS_paper.docx` / `.pdf`;
`paper/ICSPIS_paper.*` is the script-generated draft.

## Status
- [x] Data aggregation, label boxes on raw series, chronological split (`labels/`, `reports/split_report.md`)
- [x] Windowed dataset, 1D CenterNet-style detector, loss, decoding, AP evaluation with bootstrap CIs
- [x] Image baseline: candlestick rendering + pretrained YOLOv8s evaluated with the same protocol
- [x] Training on Kaggle GPUs (REST client, resumable runs), 9-configuration sweep (val only)
- [x] Test split evaluated once with frozen models; error analysis; paper
- [x] Dataset repositories merged into `dataset/` (images, CSVs, all detector hits, detector code); train/val kept, new test folders prepared
- [ ] New test set: two independent reviewers + adjudicator fill `dataset/test/` (`scripts/review_check.py`, `scripts/build_gold.py`), then re-evaluate
- [ ] Streaming inference module, expert audit of detections, class-balanced split (future work, see `docs/ROADMAP.md`)

## Results (time-IoU AP, sliding windows of 128 bars, stride 16)
Test split, frozen models, evaluated once (374 patterns; 95% cluster-bootstrap CI over series for AP50):

| Model | AP50 | AP75 | mAP |
|---|---|---|---|
| 1D detector (baseline) | 0.324 [0.290, 0.391] | 0.317 | 0.269 |
| 1D detector + noise/time-warp | 0.314 [0.282, 0.377] | 0.307 | 0.262 |
| YOLOv8s on rendered candles | 0.261 [0.234, 0.319] | 0.259 | 0.252 |

Latency on a 4-core CPU: 1D detector 2.5 ms per 128-bar window; YOLOv8s 99 ms per chart (about 40x slower).
Full tables, per-class results and the validation sweep: [`reports/results.md`](reports/results.md); model selection record:
[`results/SELECTION.md`](results/SELECTION.md).

Findings worth knowing:
- Augmentation chosen on validation (+0.025 AP50) did **not** transfer to test (within the confidence interval).
- The YOLO toolbox's own validation mAP50 (~0.70) is on pattern-centered windows and is not comparable; on 20,000 random
  validation windows YOLOv8s gets AP50 0.259.
- Error analysis (1D, val, confidence 0.3): recall 0.88, class accuracy of found patterns 0.94, but precision is low because
  only 11.6 percent of the rule-based detector's candidates are labeled (`results/c64/error_analysis.json`).

## Reproduce
```bash
pip install -e ".[dev]"                              # numpy, pandas; plus torch, ultralytics, matplotlib for training/figures
python scripts/download_raw.py                       # HF token via HF_TOKEN (private datasets)
python scripts/aggregate_labels.py --forex-repo <clone of Forex repo> --multi-repo <clone of Multi-Market repo>
python scripts/make_split.py                         # -> labels/*.csv, reports/split_report.md
python scripts/train.py --name c64 --epochs 100      # 1D detector (GPU optional); resumable: --resume / --stop-after
python scripts/eval_1d.py --ckpt results/c64/best.pt --split val          # test needs --allow-test (use once)
python scripts/train_yolo.py --name y8s --model yolov8s.pt --epochs 30    # image baseline (+ sliding-window evaluation)
python scripts/make_report.py                        # results/*.json -> reports/results.md
python paper/build_paper.py                          # fills the ICSPIS template (see paper/check_numbers.py, check_citations.py)
pytest
```
GPU runs on Kaggle: `scripts/kaggle_launch.py` (code + labels as a private dataset, raw data as `rtcpd-raw-data`),
`scripts/kaggle_api.py` (minimal REST client), `scripts/kaggle_sweep.py`.

Raw data: Hugging Face `mahdimohammadiha/Financial_Time_Series_{Forex_CSV_v2,Crypto_CSV,Stocks_CSV,Commodities_CSV,Indices_CSV}`
(`main` as of 2026-11-15; 15M, 1H, 4H, 1D per asset; private).

## Labels (`labels/`)
| file | content |
|---|---|
| `patterns.csv` | 3,120 hand-selected patterns: `market, asset, tf, class_id, start_ts, end_ts, n_bars, price_lo, price_hi, score, source, file_name`. All boxes verified bar-by-bar against the raw series (100% match). |
| `patterns_split.csv` | same + `split` (`train`/`val`/`test`/`dropped`) |
| `split_cutoffs.csv` | cut times per asset |
| `detections_all.csv`, `ignore_regions.csv` | every detector hit / the unselected ones. **Not labels**: used as ignore regions so unlabeled real patterns are not trained as background. |

Class ids: 1 V-Top, 2 V-Bottom, 3 Double Top, 4 Double Bottom, 5 Triple Top, 6 Triple Bottom, 7 H&S, 8 Inverse H&S.

## Split protocol
Per asset, one chronological cut for all its timeframes: first 70% of the common time range = train (older data
before that range also train), next 15% = val, last 15% = test. A pattern lying across a cut is dropped
(2 of 3,120): train 2,318 / val 426 / test 374 (74 / 14 / 12 percent). No random shuffling, no time overlap between splits.
Details: [`reports/split_report.md`](reports/split_report.md).

## Limitations
- Labels are clean hand-selected patterns only; many valid patterns in the raw series are unlabeled, so AP understates precision.
- The split follows time and is not class-balanced (35 to 63 test patterns per class; crypto 15 and stocks 14 test patterns).
- The labels follow one rule-based convention; patterns are confirmed ones (available after their neckline break).

## New test set (in preparation)
The test split of the paper (374 patterns) is replaced by a reviewer-built gold set: `dataset/test/{reviewer_1,reviewer_2,adjudicator}`
are empty and are filled by two independent reviewers and an adjudicator from the pool `dataset/manifests/test_pool.csv`
(candidates in the chronological test segment, 128-bar embargo after the cut, no time overlap with train/val).
`python scripts/review_check.py` validates the folders and reports Cohen's kappa; `python scripts/build_gold.py` writes
`dataset/test/gold/` and `labels/gold_test.csv`. Procedure and checks: [`dataset/README.md`](dataset/README.md).
Train/val are unchanged, so the validation results stay valid; test numbers of the paper refer to the old test split
(`dataset/manifests/legacy_test.csv`).

## License
MIT for the code. Check the licence of the price data separately.
