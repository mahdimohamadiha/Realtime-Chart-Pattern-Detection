# Additional markets (stocks, commodities, indices)

## Selected sets (hand-selected, test only)

| market | per class | patterns | overlapping pairs (all inside the one split) | timeframes | assets |
|---|---|---|---|---|---|
| stocks | 7 | 56 | 9 | 15M 37, 1H 8, 4H 6, 1D 5 | AAPL 17, NFLX 30, TSLA 9 |
| commodities | 20 | 160 | 6 | 15M 110, 1H 40, 4H 8, 1D 2 | BRENT 66, XAG 48, XAU 46 |
| indices | 23 | 184 | 3 | 15M 141, 1H 27, 4H 13, 1D 3 | DEU 42, GBR 63, USA30 33, USA500 28, USATECH 18 |

Created with `copy-csv --per-class N`, `overlap` and `split` (test only, 100%) into `markets/<market>/selected_dataset/`, `reports/`, `splits/`. With the
320 crypto patterns the external test sets total 720 patterns. The selection of stocks is small (7 per class) and the per-asset mix is uneven.

Candidates found by the unchanged detector (`python scripts/verify_detector.py`: identical to the recorded version) with the default
settings (`python -m pattern_detection all --hf-repo <dataset> --output-dir markets/<market>/output`, no `--set`). Nothing here is selected yet:
the selection is made by hand, after the criteria are written down in `SELECTION_PROTOCOL.md`. The crypto files (`output/`, `selected_dataset/`,
`splits/`, `reports/`) are untouched.

Time-series input (not in git) comes from the private Hugging Face datasets named in the main README (`main` branch at download time, 2026-11-15).

## Detections per class (all timeframes)

| class | stocks | commodities | indices |
|---|---|---|---|
| V-Top | 65 | 213 | 369 |
| V-Bottom | 99 | 255 | 536 |
| Double Top | 132 | 450 | 755 |
| Double Bottom | 178 | 494 | 1037 |
| Triple Top | 39 | 132 | 228 |
| Triple Bottom | 46 | 133 | 292 |
| Head and Shoulders | 37 | 148 | 212 |
| Inverse Head and Shoulders | 61 | 150 | 387 |

## Independent candidates per class

Largest set of detections of one class with no time overlap inside the same asset (greedy by end time, any timeframe; overlap between different
classes is not counted):

| class | stocks | commodities | indices |
|---|---|---|---|
| V-Top | 60 | 205 | 355 |
| V-Bottom | 88 | 243 | 496 |
| Double Top | 121 | 433 | 717 |
| Double Bottom | 160 | 468 | 956 |
| Triple Top | 38 | 128 | 224 |
| Triple Bottom | 41 | 129 | 279 |
| Head and Shoulders | 35 | 142 | 205 |
| Inverse Head and Shoulders | 52 | 147 | 372 |

Indices have 5 assets (DEUIDXEUR, GBRIDXGBP, USA30IDXUSD, USA500IDXUSD, USATECHIDXUSD); the three US indices are strongly correlated. Consequence: for **stocks** no more than about 35 independent examples per class exist (Head and Shoulders), so a balanced set of 40 per class is not
possible without overlapping patterns; commodities can supply 100 per class and indices at least 205 (Head and Shoulders).

## How to select (per market, e.g. `commodities`)

Look at the images in `markets/<market>/output/<pattern>_patterns/` and **copy** (do not rename) the chosen ones into
`markets/<market>/selected_dataset/images/<class>/`:

| Class folder (copy INTO) | Look at (copy FROM) |
|---|---|
| `selected_dataset/images/1_V_Top/` | `output/v_top_patterns/` |
| `selected_dataset/images/2_V_Bottom/` | `output/v_bottom_patterns/` |
| `selected_dataset/images/3_Double_Top/` | `output/double_top_patterns/` |
| `selected_dataset/images/4_Double_Bottom/` | `output/double_bottom_patterns/` |
| `selected_dataset/images/5_Triple_Top/` | `output/triple_top_patterns/` |
| `selected_dataset/images/6_Triple_Bottom/` | `output/triple_bottom_patterns/` |
| `selected_dataset/images/7_Head_and_Shoulders/` | `output/head_shoulders_patterns/` |
| `selected_dataset/images/8_Inverse_Head_and_Shoulders/` | `output/inverse_head_shoulders_patterns/` |

(all paths are relative to `markets/<market>/`; the empty class folders already exist.) Then, from the repository root (the same equal number per class is required):

```bash
python -m pattern_detection copy-csv --dataset-dir markets/commodities/selected_dataset --output-dir markets/commodities/output --per-class 100
python -m pattern_detection overlap  --dataset-dir markets/commodities/selected_dataset --report-dir markets/commodities/reports
python -m pattern_detection split    --dataset-dir markets/commodities/selected_dataset --split-dir markets/commodities/splits
```
