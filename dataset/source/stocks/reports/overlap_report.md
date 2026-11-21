# Pattern overlap report

Time overlap between the **hand-selected dataset patterns** (`selected_dataset/`), found by the eight detectors. Patterns are compared within the same asset only.

Overlap share of a pair = overlapping time / duration of the **shorter** pattern (0 = disjoint, 1 = one lies inside the other).

## Settings

- Span of a pattern: `image` - neckline break before the pattern -> confirming break
- Overlap threshold: 0.30
- Patterns loaded: **56** double_bottom: 7, double_top: 7, head_shoulders: 7, inv_head_shoulders: 7, triple_bottom: 7, triple_top: 7, v_bottom: 7, v_top: 7

## Result

Overlapping pairs (any overlap): **9**

| type | pairs | mean | max | above_threshold |
|---|---|---|---|---|
| different class / different timeframe | 5 | 0.858 | 1 | 5 |
| different class / same timeframe | 4 | 0.743 | 1 | 3 |

- Patterns with any overlap: **13** of 56 (23.2%)
- Patterns with overlap above 30%: **11** of 56 (19.6%)

![Distribution of the overlap share](overlap_histogram.png)

## Pairs above the threshold (8), largest first

| asset | cls_a | image_a | cls_b | image_b | overlap |
|---|---|---|---|---|---|
| NFLXUSUSD | triple_bottom | 0009_NFLXUSUSD_15M.png | double_top | 0043_NFLXUSUSD_15M.png | 1 |
| NFLXUSUSD | triple_bottom | 0009_NFLXUSUSD_15M.png | double_bottom | 0068_NFLXUSUSD_15M.png | 1 |
| NFLXUSUSD | triple_bottom | 0018_NFLXUSUSD_1D.png | head_shoulders | 0021_NFLXUSUSD_15M.png | 1 |
| NFLXUSUSD | triple_bottom | 0018_NFLXUSUSD_1D.png | double_bottom | 0120_NFLXUSUSD_4H.png | 1 |
| NFLXUSUSD | head_shoulders | 0025_NFLXUSUSD_1D.png | triple_top | 0017_NFLXUSUSD_15M.png | 1 |
| NFLXUSUSD | double_bottom | 0104_NFLXUSUSD_1D.png | v_bottom | 0074_NFLXUSUSD_4H.png | 0.972 |
| NFLXUSUSD | double_bottom | 0068_NFLXUSUSD_15M.png | double_top | 0043_NFLXUSUSD_15M.png | 0.824 |
| NFLXUSUSD | triple_bottom | 0018_NFLXUSUSD_1D.png | v_bottom | 0058_NFLXUSUSD_15M.png | 0.316 |

All overlapping pairs: [`overlap_pairs.csv`](overlap_pairs.csv)
