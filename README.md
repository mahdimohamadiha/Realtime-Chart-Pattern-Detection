# Realtime Chart Pattern Detection

Object detection of classic chart patterns (V-Top/Bottom, Double Top/Bottom, Triple Top/Bottom, Head & Shoulders,
Inverse H&S) on **raw OHLC time series**: a sliding window runs over the raw data and every window is classified and
located, aiming at high class accuracy, precise location and low latency for trading systems.

The labels come from two classification datasets (hand-selected patterns, rendered as 224x224 candle images):
`Financial-Chart-Pattern-Dataset-Generation-Extended` (Forex, 300/class) and
`Chart-Pattern-Dataset-Generation-Multi-Marke` (crypto, stocks, commodities, indices; 90/class). Here they are merged and
located back on the raw series of their (asset, timeframe).

## Status
- [x] Step 1: data aggregation, label boxes on raw series, chronological split
- [x] Step 2: windowed dataset (W=128, 1D fully-convolutional targets) + EDA
- [~] Step 3: 1D fully-convolutional baseline (model, loss, decode, AP eval, training script) - first full run in progress
- [ ] Step 4: real detector (1D detection head)
- [ ] Step 5: evaluation (mAP over time-IoU, latency)
- [ ] Step 6: streaming inference

## Step 1 usage
```bash
pip install -e ".[dev]"
python scripts/download_raw.py                      # HF token via HF_TOKEN (private datasets)
python scripts/aggregate_labels.py --forex-repo <clone of Forex repo> --multi-repo <clone of Multi-Market repo>
python scripts/make_split.py                        # -> labels/*.csv, reports/split_report.md
pytest
```

Raw data: Hugging Face `mahdimohammadiha/Financial_Time_Series_{Forex_CSV_v2,Crypto_CSV,Stocks_CSV,Commodities_CSV,Indices_CSV}`
(`main` as of 2026-11-15; 15M, 1H, 4H, 1D per asset).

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
(2 of 3,120). No random shuffling, no time overlap between splits. Details: [`reports/split_report.md`](reports/split_report.md).

Caveats: the labelled set is *clean, clearly recognisable* patterns only; crypto has few test patterns (15) and
stocks few overall (56), so per-market numbers on val/test are noisy.

## License
MIT for the code. Check the licence of the price data separately.
