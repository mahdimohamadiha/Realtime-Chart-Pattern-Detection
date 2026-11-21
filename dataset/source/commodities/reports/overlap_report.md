# Pattern overlap report

Time overlap between the **hand-selected dataset patterns** (`selected_dataset/`), found by the eight detectors. Patterns are compared within the same asset only.

Overlap share of a pair = overlapping time / duration of the **shorter** pattern (0 = disjoint, 1 = one lies inside the other).

## Settings

- Span of a pattern: `image` - neckline break before the pattern -> confirming break
- Overlap threshold: 0.30
- Patterns loaded: **160** double_bottom: 20, double_top: 20, head_shoulders: 20, inv_head_shoulders: 20, triple_bottom: 20, triple_top: 20, v_bottom: 20, v_top: 20

## Result

Overlapping pairs (any overlap): **6**

| type | pairs | mean | max | above_threshold |
|---|---|---|---|---|
| different class / same timeframe | 5 | 0.658 | 1 | 5 |
| same class / different timeframe | 1 | 1 | 1 | 1 |

- Patterns with any overlap: **12** of 160 (7.5%)
- Patterns with overlap above 30%: **12** of 160 (7.5%)

![Distribution of the overlap share](overlap_histogram.png)

## Pairs above the threshold (6), largest first

| asset | cls_a | image_a | cls_b | image_b | overlap |
|---|---|---|---|---|---|
| BRENTCMDUSD | triple_bottom | 0032_BRENTCMDUSD_1D.png | triple_bottom | 0045_BRENTCMDUSD_1H.png | 1 |
| XAGUSD | triple_bottom | 0082_XAGUSD_15M.png | double_bottom | 0279_XAGUSD_15M.png | 1 |
| XAGUSD | triple_top | 0083_XAGUSD_4H.png | double_top | 0294_XAGUSD_4H.png | 1 |
| BRENTCMDUSD | v_top | 0050_BRENTCMDUSD_15M.png | v_bottom | 0065_BRENTCMDUSD_15M.png | 0.55 |
| XAUUSD | head_shoulders | 0107_XAUUSD_15M.png | inv_head_shoulders | 0113_XAUUSD_15M.png | 0.37 |
| XAGUSD | inv_head_shoulders | 0089_XAGUSD_1H.png | head_shoulders | 0083_XAGUSD_1H.png | 0.368 |

All overlapping pairs: [`overlap_pairs.csv`](overlap_pairs.csv)
