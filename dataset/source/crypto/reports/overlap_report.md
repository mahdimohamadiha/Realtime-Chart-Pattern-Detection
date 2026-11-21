# Pattern overlap report

Time overlap between the **hand-selected dataset patterns** (`selected_dataset/`), found by the eight detectors. Patterns are compared within the same asset only.

Overlap share of a pair = overlapping time / duration of the **shorter** pattern (0 = disjoint, 1 = one lies inside the other).

## Settings

- Span of a pattern: `image` - neckline break before the pattern -> confirming break
- Overlap threshold: 0.30
- Patterns loaded: **320** double_bottom: 40, double_top: 40, head_shoulders: 40, inv_head_shoulders: 40, triple_bottom: 40, triple_top: 40, v_bottom: 40, v_top: 40

## Result

Overlapping pairs (any overlap): **14**

| type | pairs | mean | max | above_threshold |
|---|---|---|---|---|
| different class / different timeframe | 9 | 0.877 | 1 | 8 |
| different class / same timeframe | 4 | 0.714 | 1 | 3 |
| same class / different timeframe | 1 | 1 | 1 | 1 |

- Patterns with any overlap: **26** of 320 (8.1%)
- Patterns with overlap above 30%: **22** of 320 (6.9%)

![Distribution of the overlap share](overlap_histogram.png)

## Pairs above the threshold (12), largest first

| asset | cls_a | image_a | cls_b | image_b | overlap |
|---|---|---|---|---|---|
| ADAUSDT | head_shoulders | 0047_ADAUSDT_4H.png | triple_top | 0018_ADAUSDT_15M.png | 1 |
| ADAUSDT | head_shoulders | 0047_ADAUSDT_4H.png | double_bottom | 0062_ADAUSDT_15M.png | 1 |
| ETCUSDT | triple_bottom | 0161_ETCUSDT_1H.png | double_top | 0498_ETCUSDT_1H.png | 1 |
| ETHUSD | triple_bottom | 0206_ETHUSD_1D.png | triple_top | 0162_ETHUSD_1H.png | 1 |
| ETHUSD | triple_bottom | 0206_ETHUSD_1D.png | double_top | 0580_ETHUSD_1D.png | 1 |
| LINKUSDT | triple_bottom | 0283_LINKUSDT_4H.png | v_top | 0336_LINKUSDT_15M.png | 1 |
| LINKUSDT | inv_head_shoulders | 0392_LINKUSDT_4H.png | triple_top | 0232_LINKUSDT_1H.png | 1 |
| LINKUSDT | v_bottom | 0470_LINKUSDT_4H.png | double_top | 0670_LINKUSDT_15M.png | 1 |
| LTCUSDT | inv_head_shoulders | 0468_LTCUSDT_1D.png | head_shoulders | 0299_LTCUSDT_15M.png | 1 |
| SOLUSDT | triple_bottom | 0384_SOLUSDT_4H.png | triple_bottom | 0361_SOLUSDT_15M.png | 1 |
| DOGEUSDT | inv_head_shoulders | 0135_DOGEUSDT_15M.png | double_top | 0273_DOGEUSDT_15M.png | 0.75 |
| ADAUSDT | v_bottom | 0037_ADAUSDT_15M.png | v_top | 0072_ADAUSDT_1H.png | 0.633 |

All overlapping pairs: [`overlap_pairs.csv`](overlap_pairs.csv)
