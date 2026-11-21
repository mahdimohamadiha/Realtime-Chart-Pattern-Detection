# Train / val / test split (leakage-free)

Patterns that share market data (same asset, overlapping time window) are kept **together** in one split.

## Settings

- seed: 42
- ratios (train/val/test): 0%/0%/100%
- window of a pattern: `window` - exact bars drawn in the image (from the per-image OHLCV CSV in selected_dataset/csv/) - safest, default
- linked if overlap share of the shorter window is above: 0.0
- embargo (hours; windows closer than this are linked): 0.0
- patterns: 56

## Size of the splits

| split | target | patterns | share |
|---|---|---|---|
| train | 0% | 0 | 0.0% |
| val | 0% | 0 | 0.0% |
| test | 100% | 56 | 100.0% |

### Per class

| split | total | double_bottom | double_top | head_shoulders | inv_head_shoulders | triple_bottom | triple_top | v_bottom | v_top |
|---|---|---|---|---|---|---|---|---|---|
| test | 56 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 7 |

## Groups

- groups: **48** (5 with more than one pattern, 43 single patterns)
- patterns that had to be kept together with others: **13** of 56 (23.2%)
- largest group: **4** patterns

## Leakage check (independent of the grouping)

- overlapping pairs in the dataset: 9 - **all inside the same split**
- pairs across a split boundary: **0**
- identical images in more than one split: **0**

## Distribution

### Timeframe

| split | total | 15M | 1D | 1H | 4H |
|---|---|---|---|---|---|
| test | 56 | 37 | 5 | 8 | 6 |

### Asset

| split | total | AAPLUSUSD | NFLXUSUSD | TSLAUSUSD |
|---|---|---|---|---|
| test | 56 | 17 | 30 | 9 |
