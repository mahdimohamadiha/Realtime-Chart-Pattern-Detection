# Train / val / test split (leakage-free)

Patterns that share market data (same asset, overlapping time window) are kept **together** in one split.

## Settings

- seed: 42
- ratios (train/val/test): 65%/15%/20%
- window of a pattern: `window` - exact bars drawn in the image (from the per-image OHLCV CSV in selected_dataset/csv/) - safest, default
- linked if overlap share of the shorter window is above: 0.0
- embargo (hours; windows closer than this are linked): 0.0
- patterns: 2400

## Size of the splits

| split | target | patterns | share |
|---|---|---|---|
| train | 65% | 1560 | 65.0% |
| val | 15% | 360 | 15.0% |
| test | 20% | 480 | 20.0% |

### Per class

| split | total | double_bottom | double_top | head_shoulders | inv_head_shoulders | triple_bottom | triple_top | v_bottom | v_top |
|---|---|---|---|---|---|---|---|---|---|
| train | 1560 | 195 | 195 | 195 | 195 | 195 | 195 | 195 | 195 |
| val | 360 | 45 | 45 | 45 | 45 | 45 | 45 | 45 | 45 |
| test | 480 | 60 | 60 | 60 | 60 | 60 | 60 | 60 | 60 |

## Groups

- groups: **2176** (171 with more than one pattern, 2005 single patterns)
- patterns that had to be kept together with others: **395** of 2400 (16.5%)
- largest group: **6** patterns

## Leakage check (independent of the grouping)

- overlapping pairs in the dataset: 236 - **all inside the same split**
- pairs across a split boundary: **0**
- identical images in more than one split: **0**

## Distribution

### Timeframe

| split | total | 15M | 1D | 1H | 4H |
|---|---|---|---|---|---|
| train | 1560 | 938 | 43 | 389 | 190 |
| val | 360 | 224 | 9 | 95 | 32 |
| test | 480 | 302 | 14 | 119 | 45 |

### Asset

| split | total | AUDCAD | AUDCHF | AUDUSD | EURAUD | EURCAD | EURCHF | EURGBP | EURJPY | EURNZD | EURUSD | GBPAUD | GBPCAD | GBPCHF | GBPJPY | GBPUSD | NZDUSD | USDCAD | USDCHF | USDJPY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| train | 1560 | 59 | 73 | 113 | 86 | 61 | 62 | 63 | 105 | 88 | 93 | 76 | 65 | 76 | 87 | 73 | 112 | 87 | 89 | 92 |
| val | 360 | 14 | 13 | 29 | 19 | 17 | 16 | 14 | 24 | 30 | 18 | 22 | 22 | 17 | 16 | 14 | 17 | 20 | 16 | 22 |
| test | 480 | 21 | 22 | 20 | 38 | 19 | 15 | 21 | 36 | 33 | 23 | 34 | 13 | 18 | 20 | 23 | 33 | 36 | 18 | 37 |
