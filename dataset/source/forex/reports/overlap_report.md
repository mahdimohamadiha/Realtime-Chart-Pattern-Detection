# Pattern overlap report

Time overlap between the **hand-selected dataset patterns** (`selected_dataset/`), found by the eight detectors. Patterns are compared within the same asset only.

Overlap share of a pair = overlapping time / duration of the **shorter** pattern (0 = disjoint, 1 = one lies inside the other).

## Settings

- Span of a pattern: `image` - neckline break before the pattern -> confirming break
- Overlap threshold: 0.30
- Patterns loaded: **2400** double_bottom: 300, double_top: 300, head_shoulders: 300, inv_head_shoulders: 300, triple_bottom: 300, triple_top: 300, v_bottom: 300, v_top: 300

## Result

Overlapping pairs (any overlap): **228**

| type | pairs | mean | max | above_threshold |
|---|---|---|---|---|
| different class / different timeframe | 130 | 0.928 | 1 | 121 |
| different class / same timeframe | 82 | 0.792 | 1 | 72 |
| same class / different timeframe | 16 | 1 | 1 | 16 |

- Patterns with any overlap: **384** of 2400 (16.0%)
- Patterns with overlap above 30%: **353** of 2400 (14.7%)

![Distribution of the overlap share](overlap_histogram.png)

## Pairs above the threshold (209), largest first

| asset | cls_a | image_a | cls_b | image_b | overlap |
|---|---|---|---|---|---|
| AUDCAD | triple_bottom | 0007_AUDCAD_15M.png | double_bottom | 0020_AUDCAD_15M.png | 1 |
| AUDCAD | triple_bottom | 0009_AUDCAD_15M.png | double_bottom | 0026_AUDCAD_15M.png | 1 |
| AUDCAD | triple_top | 0037_AUDCAD_4H.png | double_top | 0122_AUDCAD_1H.png | 1 |
| AUDCHF | triple_bottom | 0052_AUDCHF_15M.png | double_bottom | 0161_AUDCHF_15M.png | 1 |
| AUDCHF | triple_top | 0056_AUDCHF_15M.png | double_top | 0209_AUDCHF_15M.png | 1 |
| AUDCHF | v_bottom | 0089_AUDCHF_1D.png | v_top | 0045_AUDCHF_15M.png | 1 |
| AUDCHF | v_bottom | 0089_AUDCHF_1D.png | head_shoulders | 0051_AUDCHF_15M.png | 1 |
| AUDCHF | v_bottom | 0089_AUDCHF_1D.png | inv_head_shoulders | 0065_AUDCHF_15M.png | 1 |
| AUDCHF | v_bottom | 0104_AUDCHF_1H.png | inv_head_shoulders | 0069_AUDCHF_15M.png | 1 |
| AUDCHF | inv_head_shoulders | 0113_AUDCHF_4H.png | double_top | 0236_AUDCHF_15M.png | 1 |
| AUDCHF | v_bottom | 0117_AUDCHF_4H.png | head_shoulders | 0054_AUDCHF_15M.png | 1 |
| AUDCHF | double_bottom | 0221_AUDCHF_1D.png | inv_head_shoulders | 0111_AUDCHF_4H.png | 1 |
| AUDCHF | double_bottom | 0248_AUDCHF_1H.png | triple_bottom | 0084_AUDCHF_1H.png | 1 |
| AUDUSD | triple_bottom | 0120_AUDUSD_15M.png | double_bottom | 0343_AUDUSD_15M.png | 1 |
| AUDUSD | triple_top | 0140_AUDUSD_1H.png | double_top | 0552_AUDUSD_1H.png | 1 |
| AUDUSD | v_top | 0141_AUDUSD_1D.png | inv_head_shoulders | 0129_AUDUSD_15M.png | 1 |
| AUDUSD | v_top | 0142_AUDUSD_1D.png | triple_top | 0109_AUDUSD_15M.png | 1 |
| AUDUSD | v_top | 0142_AUDUSD_1D.png | inv_head_shoulders | 0152_AUDUSD_15M.png | 1 |
| AUDUSD | v_top | 0142_AUDUSD_1D.png | double_top | 0434_AUDUSD_15M.png | 1 |
| AUDUSD | triple_top | 0143_AUDUSD_4H.png | v_top | 0116_AUDUSD_15M.png | 1 |

Only the first 20 are shown, all 228 overlapping pairs are in [`overlap_pairs.csv`](overlap_pairs.csv).

All overlapping pairs: [`overlap_pairs.csv`](overlap_pairs.csv)
