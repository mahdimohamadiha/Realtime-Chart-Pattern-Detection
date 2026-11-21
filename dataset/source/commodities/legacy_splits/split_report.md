# Train / val / test split (leakage-free)

Patterns that share market data (same asset, overlapping time window) are kept **together** in one split.

## Settings

- seed: 42
- ratios (train/val/test): 0%/0%/100%
- window of a pattern: `window` - exact bars drawn in the image (from the per-image OHLCV CSV in selected_dataset/csv/) - safest, default
- linked if overlap share of the shorter window is above: 0.0
- embargo (hours; windows closer than this are linked): 0.0
- patterns: 160

## Size of the splits

| split | target | patterns | share |
|---|---|---|---|
| train | 0% | 0 | 0.0% |
| val | 0% | 0 | 0.0% |
| test | 100% | 160 | 100.0% |

### Per class

| split | total | double_bottom | double_top | head_shoulders | inv_head_shoulders | triple_bottom | triple_top | v_bottom | v_top |
|---|---|---|---|---|---|---|---|---|---|
| test | 160 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |

## Groups

- groups: **154** (6 with more than one pattern, 148 single patterns)
- patterns that had to be kept together with others: **12** of 160 (7.5%)
- largest group: **2** patterns

## Leakage check (independent of the grouping)

- overlapping pairs in the dataset: 6 - **all inside the same split**
- pairs across a split boundary: **0**
- identical images in more than one split: **0**

## Distribution

### Timeframe

| split | total | 15M | 1D | 1H | 4H |
|---|---|---|---|---|---|
| test | 160 | 110 | 2 | 40 | 8 |

### Asset

| split | total | BRENTCMDUSD | XAGUSD | XAUUSD |
|---|---|---|---|---|
| test | 160 | 66 | 48 | 46 |
