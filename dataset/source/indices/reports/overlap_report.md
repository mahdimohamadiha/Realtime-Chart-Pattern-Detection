# Pattern overlap report

Time overlap between the **hand-selected dataset patterns** (`selected_dataset/`), found by the eight detectors. Patterns are compared within the same asset only.

Overlap share of a pair = overlapping time / duration of the **shorter** pattern (0 = disjoint, 1 = one lies inside the other).

## Settings

- Span of a pattern: `image` - neckline break before the pattern -> confirming break
- Overlap threshold: 0.30
- Patterns loaded: **184** double_bottom: 23, double_top: 23, head_shoulders: 23, inv_head_shoulders: 23, triple_bottom: 23, triple_top: 23, v_bottom: 23, v_top: 23

## Result

Overlapping pairs (any overlap): **3**

| type | pairs | mean | max | above_threshold |
|---|---|---|---|---|
| different class / same timeframe | 3 | 0.423 | 1 | 1 |

- Patterns with any overlap: **6** of 184 (3.3%)
- Patterns with overlap above 30%: **2** of 184 (1.1%)

![Distribution of the overlap share](overlap_histogram.png)

## Pairs above the threshold (1), largest first

| asset | cls_a | image_a | cls_b | image_b | overlap |
|---|---|---|---|---|---|
| USA30IDXUSD | triple_bottom | 0171_USA30IDXUSD_1H.png | double_bottom | 0581_USA30IDXUSD_1H.png | 1 |

All overlapping pairs: [`overlap_pairs.csv`](overlap_pairs.csv)
