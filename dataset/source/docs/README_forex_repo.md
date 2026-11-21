# Chart Pattern Detection

Volatility-normalised detection of classic chart patterns in OHLC time series (forex, crypto, metals, ...),
with export of each detected pattern as a clean, fixed-size candlestick image (e.g. for training an image classifier).

| # | Pattern | Direction | Key | Module |
|---|---|---|---|---|
| 1 | V-Top | bearish | `v_top` | `patterns/v_top.py` |
| 2 | V-Bottom | bullish | `v_bottom` | `patterns/v_bottom.py` |
| 3 | Double Top | bearish | `double_top` | `patterns/double_top.py` |
| 4 | Double Bottom | bullish | `double_bottom` | `patterns/double_bottom.py` |
| 5 | Triple Top | bearish | `triple_top` | `patterns/triple_top.py` |
| 6 | Triple Bottom | bullish | `triple_bottom` | `patterns/triple_bottom.py` |
| 7 | Head and Shoulders | bearish | `head_and_shoulders` | `patterns/head_and_shoulders.py` |
| 8 | Inverse Head and Shoulders | bullish | `inverse_head_and_shoulders` | `patterns/inverse_head_and_shoulders.py` |

The numbers are the class numbers of the [selected dataset](#selected-dataset) (`1_V_Top` ... `8_Inverse_Head_and_Shoulders`)
and the order in which `python -m pattern_detection all` runs the detectors. V-Top and V-Bottom share one implementation
(`patterns/_vshape.py`, the V-Bottom is the exact mirror image of the V-Top), see [V-Top / V-Bottom](#v-top--v-bottom).
Triple Top and Triple Bottom do the same (`patterns/_triple.py`), see [Triple Top / Triple Bottom](#triple-top--triple-bottom).

## How it works

For every CSV file the pipeline does:

1. **Load and clean** the OHLC data (flexible delimiter / datetime / column detection).
2. **Measure volatility** (rolling ATR as a fraction of price) on the file itself, so every price threshold is an
   *ATR multiple* and automatically fits the instrument and the timeframe.
3. **Find swing points** on the candle bodies with `scipy.signal.find_peaks`.
4. **Build candidates** (base/extreme pairs for V-tops/bottoms, pairs for double tops/bottoms, triples for triple
   tops/bottoms and for head and shoulders) from the swings.
5. **Validate and score** each candidate (geometry, neckline rules, prior trend, neckline-break confirmation,
   noise filters) and drop everything below `min_score`.
6. **De-duplicate** overlapping detections (greedy by score, fully deterministic).
7. **Export** per pattern one `224x224` PNG (no axes or markers, only candles) **and one CSV with the OHLCV bars
   shown in that image** (images and CSVs in two sibling folders, same file names), plus summary tables.

Only the bar-count parameters (swing distance, pattern widths, look-back / confirmation windows) depend on the
timeframe, via `BAR_EXPONENT` or explicit `TIMEFRAME_OVERRIDES`.

## Project layout

```
chart-pattern-detection/
├── src/pattern_detection/
│   ├── io.py                # CSV reading and OHLC cleaning
│   ├── timeframe.py         # timeframe parsing, per-timeframe config adaptation
│   ├── indicators.py        # ATR, efficiency ratio, swing points
│   ├── rendering.py         # candlestick image export, CSV export
│   ├── data.py              # automatic discovery of the input data in ./data
│   ├── batch.py             # ZIP -> CSVs -> detector -> images + OHLCV CSVs + tables
│   ├── selection.py         # selected images -> their CSVs (copy-csv) and detector rows (manifests)
│   ├── overlap.py           # time-overlap check of the selected patterns + report writer
│   ├── split.py             # leakage-free train / val / test split (overlapping patterns stay together)
│   ├── dataset_cli.py       # `copy-csv`, `manifest`, `overlap` and `split` sub-commands
│   ├── cli.py               # command line interface (the main entry point)
│   └── patterns/            # the eight detectors (+ base.py: what a detector must provide, _vshape.py / _triple.py: shared cores)
├── tests/                   # smoke / regression tests on synthetic data
├── data/                    # input time series (git-ignored, only data/README.md is tracked)
│
│   # ---- the three datasets (all tracked by git); every one has an image side and a CSV side ----
├── output/                  # DATASET 1: everything the detectors found
│   ├── <pattern>_patterns/        images   0001_AUDCAD_15M.png ...
│   ├── <pattern>_patterns_csv/    CSVs     0001_AUDCAD_15M.csv ... (same names)
│   └── <pattern>_all.csv, <pattern>_summary.csv, extraction_report*.md/.csv     statistics
├── selected_dataset/        # DATASET 2: the hand-selected images, NOT split
│   ├── images/<class>/            YOU copy the images here by hand (original names!)
│   ├── csv/<class>/               their CSVs, copied by `copy-csv`
│   └── *_selected_300.csv         manifests (one per class)
├── splits/                  # DATASET 3: dataset 2 split into train / val / test
│   ├── images/{train,val,test}/<class>/
│   ├── csv/{train,val,test}/<class>/
│   └── split_manifest.csv, split_report.md
├── reports/                 # overlap report and selection audit of the selected dataset
├── scripts/                 # plain-Python entry points (copy_selected_csv.py, split_selected_dataset.py, selection_audit.py, ...)
└── pyproject.toml
```

File names are **never changed** on the way from dataset 1 to 2 to 3: `0001_AUDCAD_15M.png` / `0001_AUDCAD_15M.csv`
keep exactly the name the detector gave them.

## Installation

```bash
git clone <your-repo-url>
cd chart-pattern-detection
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .                                       # numpy, pandas, scipy, matplotlib, pillow
```

## Input data

The input is a set of time-series CSV files (19 forex pairs x 4 timeframes = 76 files, files named `ASSET_TIMEFRAME.csv`, e.g.
`EURUSD_15M.csv`). They are large and therefore **not in git**: everything in `data/` except `data/README.md` is
ignored, and so are the folders the tool creates for the time series inside `output/` (`output/hf_csv/` = the
Hugging Face download, `output/extracted_csv/` = a ZIP extracted by the tool). Get the data from Hugging Face
(next section), or put `data/Financial_Time_Series_Forex_CSV.zip` / the unzipped folder `data/Financial_Time_Series_Forex_CSV/`
next to the README - the CLI finds it automatically. Your own data works too: see [`data/README.md`](data/README.md)
for the format, or pass `--zip` / `--csv-dir`.

### Input from Hugging Face

> **GitHub Actions:** the workflow `.github/workflows/tests.yml` downloads the data from Hugging Face for its smoke test. Set the repository variable `HF_DATASET_REPO` (`<user>/<dataset-name>`) and, for a private dataset, the secret `HF_TOKEN` under *Settings -> Secrets and variables -> Actions*. Without the variable the smoke test is skipped.

The CSV files can also be downloaded directly from a Hugging Face repository (standard library only, no extra package):

```bash
export HF_TOKEN=hf_xxxxxxxx            # Windows PowerShell:  $env:HF_TOKEN = "hf_xxxxxxxx"
python -m pattern_detection all --hf-repo <user>/<dataset-name>
```

- The token is read from `HF_TOKEN` (or `HUGGINGFACE_HUB_TOKEN`, or a token saved by `huggingface-cli login`);
  it is never written into the code. Do not commit it. `--hf-token` exists too, but the environment variable is safer.
- Optional: `--hf-repo-type model|space` (default `dataset`), `--hf-revision <branch/tag>`; `HF_DATASET_REPO` can
  replace `--hf-repo`.
- All `*.csv` files of the repository (any sub-folder, files named `ASSET_TIMEFRAME.csv`) are downloaded to
  `output/hf_csv/<user>__<name>/`; files that are already there are not downloaded again.

## Usage

Everything is done through the command line (`pattern-detection ...` is the same as `python -m pattern_detection ...`):

```bash
python -m pattern_detection v_top                       # one pattern, all files of the bundled dataset
python -m pattern_detection all                         # all eight patterns (V-Top, V-Bottom, Double Top, ...)
python -m pattern_detection --list                      # which data / files would be used (nothing is run)

# only some files
python -m pattern_detection v_bottom --assets EURUSD GBPJPY --timeframes 1H 4H

# tune the detector, choose another output folder
python -m pattern_detection head_and_shoulders --set min_score=65 --set prominence_atr=1.5 --output-dir results

# other input than the default
python -m pattern_detection double_top --zip my_data.zip
python -m pattern_detection double_top --csv-dir my_csvs
```

Pattern keys: `v_top`, `v_bottom`, `double_top`, `double_bottom`, `triple_top`, `triple_bottom`, `head_and_shoulders`,
`inverse_head_and_shoulders`, `all`.

| Option | Meaning |
|---|---|
| `--zip FILE` / `--csv-dir DIR` | input (default: auto-detected in `data/`) |
| `--assets A [A ...]` / `--timeframes T [T ...]` | restrict to these assets / timeframes |
| `--set NAME=VALUE` | override any field of the pattern's config (repeatable) |
| `--output-dir DIR` | base output folder (default `output`) |
| `--reference-tf`, `--bar-exponent` | per-timeframe scaling of the bar-count parameters |
| `--datetime-col NAME` | datetime column (default: auto-detect) |
| `--quiet` | no per-file progress |
| `--list` | show data source and selected files, then exit |

The ZIP is extracted to `output/extracted_csv/` on the first run only; later runs reuse the extracted files.

### Python API

```python
from pathlib import Path
from pattern_detection import find_default_data, get_spec, run_batch, save_tables, zip_images
from pattern_detection.data import list_csv_files

spec = get_spec("double_bottom")
config = spec.config_cls(min_score=65)

csv_files = list_csv_files("my_csvs")        # or: extract_csv_files("data.zip", "output/extracted_csv")
result = run_batch(spec, csv_files, config, out_dir=Path("output/double_bottom_patterns"))
print(result.summary)        # one row per CSV file
print(result.patterns)       # every detected pattern with its geometry and score
save_tables(result, "double_bottom_summary.csv", "double_bottoms_all.csv")
zip_images(result)                           # images + OHLCV CSVs -> output/double_bottom_patterns.zip (git-ignored)
print(result.all_images, result.all_csvs)    # images in result.out_dir, CSVs in result.csv_dir (same names)
```

## Outputs

For a pattern `X` the results are written to `output/` (dataset 1, tracked by git):

- `X_patterns/NNNN_<ASSET>_<TIMEFRAME>.png` - all images of all files in ONE folder, e.g. `0001_AUDCAD_15M.png`
- `X_patterns_csv/NNNN_<ASSET>_<TIMEFRAME>.csv` - the OHLCV bars of exactly that image, **in the sibling folder
  `X_patterns_csv/`, same file name**, e.g. `0001_AUDCAD_15M.csv` (columns `Datetime, Open, High, Low, Close` and
  `Volume` if the source data has it)
- `X_summary.csv` - patterns per file (rows, ATR, swing counts, candidates, rejections, mean score, first / last
  image number, status)
- `X_all.csv` - every detected pattern of every file with its geometry and score. `pattern_id` is the detector's
  own number inside one source file (restarts at 1 in every file); `image_number` and `file_name` are the number
  and name used for the exported files
- `extraction_report.md` (+ `extraction_report_*.csv`) - report of the run, see below

`X` is `v_top`, `v_bottom`, `double_top`, `double_bottom`, `triple_top`, `triple_bottom`, `head_shoulders` or
`inverse_head_shoulders` (folder names `v_top_patterns`, `v_top_patterns_csv`, `triple_top_patterns`, ...; the tables are
`v_top_summary.csv` / `v_tops_all.csv`, `triple_top_summary.csv` / `triple_tops_all.csv`, ...).

File names always follow the order **number, asset, timeframe**. `NNNN` is a **running number over the whole
pattern folder**: 0001, 0002, 0003, ... continues from one source CSV to the next, so every number appears exactly
once and **the last image carries the total number of images** (e.g. `0412_...png` = 412 images in that folder).
The image and the CSV of a pattern share the name (they only differ in the folder and the extension). Numbers above
9999 get more digits. Files are numbered in the order of the source CSVs (sorted by file name); for a given input and
settings the numbering is always the same. Each run first deletes the pattern files of the previous run in the two
folders (also the CSVs that older versions wrote into the image folder and the legacy `<ASSET>_<TF>_pattern_NNNN.png` names).

### Extraction report

Every run of `python -m pattern_detection <pattern|all>` prints a report and saves it in `output/`:

- `extraction_report.md` - the readable report: totals, images / CSVs per pattern, images per timeframe x pattern,
  images per symbol x timeframe, and a detail table per pattern (symbol, timeframe, images, CSVs, number range)
- `extraction_report_by_pattern.csv`, `extraction_report_by_timeframe.csv`,
  `extraction_report_by_asset_timeframe.csv`, `extraction_report_detail.csv` - the same tables as CSV

The counts are verified against the files on disk (images in `X_patterns/`, CSVs in `X_patterns_csv/`): the `check` column
is `OK` only if images = CSV files = last image number, every image has its CSV and the numbering has no gap. The report
covers the patterns processed in that run (use `all` for the complete overview); the next run overwrites it.
Everything in `output/` is tracked by git (images, CSVs, tables, reports) except the time-series copies `hf_csv/` and
`extracted_csv/` and ZIP archives. From Python: `save_report([(spec, result), ...], "output")`.

A broken CSV never stops the batch; it is reported in the `status` column of the summary.

`output/` contains **all** detections (dataset 1). The hand-picked subset used as the final dataset is in
[`selected_dataset/`](#selected-dataset) (dataset 2).

## Selected dataset

The detectors find far more patterns than are needed (14,869 in the bundled dataset: 1,426 V-Tops, 1,482 V-Bottoms,
3,761 double tops, 3,819 double bottoms, 1,054 triple tops, 1,072 triple bottoms, 1,048 head and shoulders and
1,207 inverse head and shoulders; see `output/extraction_report.md`). The **final dataset is selected by
hand**: from each of the eight `output/*_patterns/` folders you pick 300 images. This gives a balanced dataset of
**8 classes x 300 = 2,400 images** (224x224 px).

> **Class numbering.** V-Top is class 1, V-Bottom 2, Double Top 3, Double Bottom 4, Triple Top 5, Triple Bottom 6,
> Head and Shoulders 7 and Inverse Head and Shoulders 8. Earlier versions of the project had fewer classes (4 classes
> without V and Triple patterns, then 6 classes without the Triple patterns) and therefore different folder numbers.
> If you already have a selection, see [Migrating an existing selection](#migrating-an-existing-selection).

### Workflow: from detector output to the three datasets

```bash
# 1. detect (dataset 1: output/<pattern>_patterns/ + output/<pattern>_patterns_csv/)
python -m pattern_detection all

# 2. YOU copy the images you like BY HAND into selected_dataset/images/<class>/   (do NOT rename them!)
#      selected_dataset/images/1_V_Top/                           <- from output/v_top_patterns/
#      selected_dataset/images/2_V_Bottom/                        <- from output/v_bottom_patterns/
#      selected_dataset/images/3_Double_Top/                      <- from output/double_top_patterns/
#      selected_dataset/images/4_Double_Bottom/                   <- from output/double_bottom_patterns/
#      selected_dataset/images/5_Triple_Top/                      <- from output/triple_top_patterns/
#      selected_dataset/images/6_Triple_Bottom/                   <- from output/triple_bottom_patterns/
#      selected_dataset/images/7_Head_and_Shoulders/              <- from output/head_shoulders_patterns/
#      selected_dataset/images/8_Inverse_Head_and_Shoulders/      <- from output/inverse_head_shoulders_patterns/

# 3. copy the matching CSVs next to them (dataset 2: selected_dataset/csv/<class>/) + write the manifests
python -m pattern_detection copy-csv            # or: python scripts/copy_selected_csv.py

# 4. (optional) overlap report of the selection
python -m pattern_detection overlap

# 4b. (optional) selection audit: how the hand selection relates to all detections
python scripts/selection_audit.py

# 5. leakage-free split (dataset 3: splits/images/... and splits/csv/...)
python -m pattern_detection split               # or: python scripts/split_selected_dataset.py
```

```
selected_dataset/
├── images/
│   ├── 1_V_Top/                           e.g. 0007_EURCAD_15M.png        (copied by hand, original name)
│   ├── 2_V_Bottom/
│   ├── 3_Double_Top/
│   ├── 4_Double_Bottom/
│   ├── 5_Triple_Top/
│   ├── 6_Triple_Bottom/
│   ├── 7_Head_and_Shoulders/
│   └── 8_Inverse_Head_and_Shoulders/
├── csv/                                   same eight class folders, e.g. 0007_EURCAD_15M.csv   (copy-csv)
└── *_selected_300.csv                     one manifest per class (copy-csv / manifest)
```

The selected images keep the file names the detectors gave them (`0007_EURCAD_15M.png`), and so do the CSVs.
The selection is **not modified** by the split; the split writes its own copies to `splits/`, so you always keep the
unsplit selection (dataset 2) as well as the split (dataset 3).

### `copy-csv`: the CSV of every selected image

`python -m pattern_detection copy-csv` takes every image in `selected_dataset/images/<class>/`, looks for the CSV with
the same name in `output/<pattern>_patterns_csv/` and copies it to `selected_dataset/csv/<class>/`. Afterwards it
writes the eight manifests. Nothing is copied unless **every** selected image can be matched (the command lists the
problems instead).

| Option | Meaning |
|---|---|
| `--dataset-dir DIR` | the selected dataset (default `selected_dataset`) |
| `--output-dir DIR` | detector output with `<pattern>_patterns/` and `<pattern>_patterns_csv/` (default `output`) |
| `--restore-names` | images that were **renamed** after copying (the old `001_EURCAD_15M.png` style) are first renamed back to the name of the byte-identical image in `output/`. Use this once to migrate an old selection |
| `--no-verify` | skip the check that every selected image is byte-identical to the image of the same name in `output/` (the check catches images from another detector run, where the same number belongs to another pattern) |
| `--no-manifest` | only copy the CSVs |

Re-running it is safe: CSVs of images that you removed from the selection are removed from `csv/` too, so both sides
always match. Because the numbering is deterministic, re-running the detectors with the same data and settings gives
the same file names.

### Manifest: which detection is which image?

The manifests link every selected image to its row of `output/<pattern>_all.csv` by file name. `copy-csv` writes them;
`python -m pattern_detection manifest` writes only them. Each `*_selected_300.csv` has one row per selected image:
`image`, `csv` (file names), `asset`, `timeframe`, `pattern_id`, `image_number` and all detector columns (times, prices,
score, ...). The command stops with an error if an image has no row in `<pattern>_all.csv`. The same thing can be done
without the package CLI: `python src/pattern_detection/selection.py`.

The manifests are named after the class: `v_top_selected_300.csv`, `v_bottom_selected_300.csv`,
`double_top_selected_300.csv`, `double_bottom_selected_300.csv`, `triple_top_selected_300.csv`,
`triple_bottom_selected_300.csv`, `head_shoulders_selected_300.csv`, `inverse_head_shoulders_selected_300.csv`.

### Migrating an existing selection

Only the **class folder names** change (the file names of the images and CSVs never change). Rename the folders **in the
order shown** (highest number first, so no name is used twice), then copy your hand-picked images of the new classes into
the new folders.

**From the 6-class layout** (V-Top ... Inverse H&S = 1 ... 6, no Triple patterns):

```bash
cd selected_dataset/images
mv 6_Inverse_Head_and_Shoulders 8_Inverse_Head_and_Shoulders
mv 5_Head_and_Shoulders         7_Head_and_Shoulders
mkdir 5_Triple_Top 6_Triple_Bottom      # then copy your hand-picked Triple Top / Triple Bottom images into them
cd ../..
```

**From the original 4-class layout** (Double Top, Double Bottom, H&S, Inverse H&S = 1 ... 4):

```bash
cd selected_dataset/images
mv 4_Inverse_Head_and_Shoulders 8_Inverse_Head_and_Shoulders
mv 3_Head_and_Shoulders         7_Head_and_Shoulders
mv 2_Double_Bottom              4_Double_Bottom
mv 1_Double_Top                 3_Double_Top
mkdir 1_V_Top 2_V_Bottom 5_Triple_Top 6_Triple_Bottom   # then copy your hand-picked images of the new classes into them
cd ../..
```

Then rebuild everything that depends on the class folders:

```bash
rm -rf selected_dataset/csv     # old class folders in csv/ are rebuilt by the next command
python -m pattern_detection all                 # creates output/<pattern>_patterns/ of the new patterns (see below)
python -m pattern_detection copy-csv            # CSVs + the eight manifests
python -m pattern_detection overlap             # refresh reports/
python -m pattern_detection split               # replaces splits/images/ and splits/csv/ (new class folder names)
```

`python -m pattern_detection all` re-numbers the images of every pattern. The numbering is deterministic, so with the
same data and settings the patterns you already selected get exactly the same file names as before and your selection
still matches (`copy-csv` verifies this byte by byte). If you changed data or settings, run only the new detectors
instead, e.g. `python -m pattern_detection triple_top` and `python -m pattern_detection triple_bottom`.

## Overlap check of the selected dataset

Patterns of different timeframes (and different classes) are found in the same price history, so two selected
images can show (partly) the same market period. The `overlap` command measures this **within the same asset**:

> overlap share of a pair = overlapping time / duration of the **shorter** pattern
> (0 = disjoint, 1 = one pattern lies completely inside the other)

```bash
python -m pattern_detection overlap                       # report -> reports/
python -m pattern_detection overlap --threshold 0.5       # other threshold (default 0.30)
python -m pattern_detection overlap --span core           # shorter span, see below
python -m pattern_detection overlap --report-dir my_reports --top 50
```

| Option | Meaning |
|---|---|
| `--dataset-dir DIR` | folder with the `*_selected_300.csv` files (default `selected_dataset`) |
| `--report-dir DIR` | where the report is written (default `reports`) |
| `--span image\|core` | `image` (default): from the neckline break before the pattern to the confirming break, i.e. what the image shows. `core`: from the first extreme to the confirming break (the span the detector's own de-duplication uses) |
| `--threshold X` | a pair counts as "overlapping" above this share (default 0.30) |
| `--top N` | rows of the worst-pairs table in the report (default 20) |

Output (all in `reports/`, committed to the repository):

- [`overlap_report.md`](reports/overlap_report.md) - the report: settings, summary per pair type
  (same / different class x same / different timeframe), share of affected patterns, histogram, worst pairs
- [`overlap_pairs.csv`](reports/overlap_pairs.csv) - every overlapping pair with its overlap share
- [`overlap_histogram.png`](reports/overlap_histogram.png) - distribution of the overlap shares

Result of the committed report (selection of 2,400 patterns, 8 classes, default settings): **228** overlapping pairs;
**384** of the 2,400 patterns (16.0%) take part in at least one overlap and **353** (14.7%) in an overlap above 30%.
184 of the 228 pairs overlap by at least 95% (one pattern lies inside the other). 16 pairs join patterns of the same
class; all of them link different timeframes, and no two patterns of the same class overlap within the same
asset-timeframe file. A pattern is identified by (class, asset, timeframe, `pattern_id`), because `pattern_id`
restarts at 1 in every source file.

The check also runs as a plain Python script (no installation, no marimo; same options, creates the CSVs and manifests first if they are missing):

```bash
python scripts/overlap_checker_selected.py
python scripts/overlap_checker_selected.py --threshold 0.5 --span core
```

To refresh the report on GitHub, run the command and commit the `reports/` folder.
An interactive version of the same check is available as a [marimo](https://marimo.io) notebook:

```bash
pip install -e ".[notebook]"
marimo edit notebooks/overlap_checker_selected_marimo.py     # run from the repository root
```

## Selection audit of the selected dataset

The 2,400 selected patterns are 16.1% of the 14,869 detections. The audit shows how the hand selection relates to the
detector's own measurements, so that the dataset can be described honestly (are the kept patterns only the clearest
ones?). It reads only CSV tables (`output/<pattern>_all.csv`, `output/<pattern>_summary.csv` and the manifests
`selected_dataset/*_selected_300.csv`), so it also runs on a clone without the images and OHLCV CSVs. Nothing is
re-detected.

```bash
python scripts/selection_audit.py            # run from the repository root, writes to reports/
```

It needs only pandas and scipy (already required by the project). Output (all in `reports/`, committed to the repository):

- [`selection_audit.csv`](reports/selection_audit.csv) - one row per class (columns below)
- [`selection_audit_rules.csv`](reports/selection_audit_rules.csv) - the rejection reasons recorded by the detector, summed over all files
- [`selection_audit.md`](reports/selection_audit.md) - both tables in Markdown

| Column of `selection_audit.csv` | Meaning |
|---|---|
| `examined` | candidate structures (pairs or triples of swings) tested by the detector (sum of the `candidate_*` column of `<pattern>_summary.csv`) |
| `detected` | candidates that passed all rules and de-duplication (= rows of `<pattern>_all.csv` = exported images) |
| `kept`, `not_kept`, `kept_pct` | detections that are / are not in the final 300 of the class, and the kept share |
| `score_median_all`, `score_median_kept` | median detector score of all detections / of the kept patterns |
| `kept_rate_q1`, `kept_rate_q4` | % of the detections in the lowest / highest quartile of the detector score that were kept |
| `kept_share_in_q1`, `kept_share_in_q4` | % of the kept patterns that lie in the lowest / highest quartile of the detector score |
| `auc_score`, `auc_smoothness`, `auc_similarity` | probability that a kept pattern has a higher value than a not-kept one (0.5 = no relation; Mann-Whitney U) for the detector score, the smoothness of the legs (efficiency ratio: mean of `up_efficiency` and `down_efficiency` for V-shapes, `leg_efficiency` or `flank_efficiency` otherwise) and the similarity of the equal extremes (`top_similarity`, `bottom_similarity` or `shoulder_similarity`; empty for V-Top and V-Bottom) |

How to read it: *not kept* is every detection that is not in the final 300. The manual review outcome of each candidate
is not stored, so it combines candidates rejected by hand with suitable candidates left out by the cap of 300 per class;
it is **not a rejection rate**. The selection rule was: the class with the fewest suitable patterns fixed the size at
300 (every suitable candidate was kept there, and no further one was suitable); in each of the other classes more
suitable candidates existed and the 300 best were chosen so that the classes stay balanced. A low `kept_pct` (for
example double top and double bottom, about 8%) therefore reflects an abundance of detections and the cap, not many
unsuitable candidates. `selection_audit_rules.csv` lists the reasons of the detector's own rejections (for example
`v_too_small`, `valley_off_center`, `no_prior_neckline_break`, `choppy_legs`), but `<pattern>_summary.csv` stores only
the three most frequent reasons per file, so these counts are lower bounds.

Result of the committed report: 961,971 candidate structures are examined, 14,869 (1.5%) are detected and 2,400 are
kept. All four quartiles of the detector score are represented among the kept patterns (13-20% in the lowest and
28-36% in the highest quartile). The detector score separates kept from not-kept detections only weakly (AUC
0.56-0.62), while the kept patterns have smoother legs (AUC 0.58-0.73) and somewhat more level equal extremes
(0.50-0.60), so the final dataset is biased towards cleaner instances within the range the detector admits.

To refresh the report after changing the selection, run the script again and commit the `reports/` folder.

## Leakage-free train / val / test split

A random 70 / 15 / 15 split of the selected dataset **leaks**: patterns of the same asset can show the same market
period (a 1D pattern and a 15M pattern inside it, a double top inside a head and shoulders, neighbouring patterns whose
images share candles). If one of them is in `train` and the other in `test`, the model has seen the test period.
On the selected dataset a plain random split puts roughly half of all overlapping pairs across a split boundary.

The `split` command prevents this and produces dataset 3 from dataset 2:

```bash
python -m pattern_detection split                         # 70/15/15 -> splits/ (manifest, report, images/, csv/)
python scripts/split_selected_dataset.py                  # same, without installation
python -m pattern_detection split --train 80 --val 10 --test 10     # your own percentages (must add up to 100)
python -m pattern_detection split --train 60 --val 20                # test = the remainder (20 %)
python -m pattern_detection split --train 80 --val 0 --test 20       # no val split at all
python -m pattern_detection split --train 80 --val 10 --test 10 --seed 7 --embargo-hours 24
python -m pattern_detection split --no-copy               # only split_manifest.csv and split_report.md
```

The committed `splits/` was produced with `python -m pattern_detection split --train 65 --val 15 --test 20` (seed 42,
`--span window`): 1,560 / 360 / 480 patterns (195 / 45 / 60 per class) in 2,176 groups; 171 groups contain more than
one pattern (395 patterns, 16.5%), the largest has 6. All 236 overlapping pairs lie inside one split and no identical
image appears in two splits (see `splits/split_report.md`).

How it works:

1. Every selected pattern gets a **time window**. Default `--span window`: the exact bars drawn in the image, read from the
   OHLCV CSV of that image in `selected_dataset/csv/<class>/` (so the `export_pad_bars` context candles are included; the
   end includes the duration of the last bar - a 1D candle covers its whole day). `--span image|core` use the detector
   columns of the manifest instead (see the overlap check).
2. Patterns of the **same asset** whose windows overlap are linked (all classes and timeframes together); the connected
   components are the **groups**. `--min-overlap X` links only pairs above that share (default 0 = any overlap),
   `--embargo-hours H` also links patterns that are closer than `H` hours.
3. Whole groups are assigned to train / val / test by a seeded greedy algorithm that keeps the ratios you chose overall **and inside
   every class** (stratified). The same seed always gives the same split. Because whole groups move together, the real
   shares can differ slightly from the requested ones; the command prints both, and `split_report.md` lists them side by side.
4. The result is re-checked independently of the grouping; the command **fails** if any overlapping pair or any
   identical image content ends up in two splits.
5. Images **and** CSVs are copied (original names) to `splits/images/<split>/<class>/` and `splits/csv/<split>/<class>/`.
   `selected_dataset/` is not touched.

| Option | Meaning |
|---|---|
| `--dataset-dir DIR` | selected dataset with `images/`, `csv/` and the `*_selected_300.csv` manifests (default `selected_dataset`) |
| `--split-dir DIR` | where the result is written (default `splits`) |
| `--train PCT`, `--val PCT`, `--test PCT` | size of each split in **percent**; must add up to 100. Leave one out and it gets the remainder; `0` switches a split off (default `70 / 15 / 15`) |
| `--ratios TRAIN VAL TEST` | the same in one option: fractions that sum to 1 (`0.7 0.15 0.15`) or percentages that sum to 100 (`70 15 15`); not combinable with `--train/--val/--test` |
| `--seed N` | random seed (default 42) |
| `--span window\|image\|core` | time window of a pattern (default `window`) |
| `--min-overlap X`, `--embargo-hours H` | how aggressively patterns are linked (default: any overlap, no embargo) |
| `--no-copy` | do not copy the images / CSVs, only write the manifest and the report |

Output in `splits/`: `split_manifest.csv` (one row per image: `split`, `cls`, `image`, `csv`, `asset`, `timeframe`,
`group_id`, `group_size`, time window, ...), `split_report.md` (sizes per split and class, groups, leakage check, distribution
per timeframe and asset), and the folders `images/{train,val,test}/<class>/` (ready for `torchvision.datasets.ImageFolder`
with `root="splits/images/train"`) and `csv/{train,val,test}/<class>/`. A re-run replaces only `splits/images/` and
`splits/csv/`, and only after all source files were found, so a broken selection never destroys a good split.

Notes:

- Run the split **once**, commit `splits/` and use it for every experiment. Use `val` for model selection
  and look at `test` only for the final numbers.
- Do augmentation / synthetic extension **after** the split and only on `train`.
- Different assets (e.g. EURUSD and GBPUSD) are strongly correlated and are *not* grouped (almost every pattern would end up in
  one giant group). If you need an even stricter protocol, use a chronological split (e.g. train < 2022, val 2022-23,
  test 2024+) on the `start` column of the manifest.

## V-Top / V-Bottom

A V-shaped (spike) reversal is a sharp, nearly symmetric move into **one** extreme and an equally sharp move back:

- **V-Top** (bearish, an inverted V): left base (swing low) -> straight rise -> single peak -> straight fall back through the
  base level.
- **V-Bottom** (bullish, a V): left base (swing high) -> straight fall -> single trough -> straight rise back through
  the base level.

Unlike a Double Top / Bottom there is no second test of the extreme, and unlike head and shoulders there is no shoulder
structure. The **neckline** is a horizontal line at the level of the left base; the V is **confirmed** by a close beyond
it (below for the V-Top, above for the V-Bottom). The exported image runs from the left base to that neckline break,
so it shows exactly the V (plus `export_pad_bars` context bars, default 0).

Rules (all price thresholds are ATR multiples, candle bodies only, see `patterns/_vshape.py`):

1. **Candidates**: every swing of the base kind followed by a swing of the extreme kind `min_pattern_width` to
   `max_pattern_width` bars later (V-Top: swing low -> swing high; V-Bottom: swing high -> swing low).
2. **Clean first leg**: no deeper base and no higher extreme inside the first leg (buffer `invalidation_buffer_atr`).
3. **Height** of the V at least `min_height_atr` ATRs.
4. **Straight legs**: Kaufman efficiency of both legs at least `min_leg_efficiency` (rejects choppy moves).
5. **Confirmation**: a close beyond the neckline (`break_buffer_atr`) within `confirmation_window` bars after the extreme;
   a new extreme before the break kills the V. `neckline_retrace < 1` accepts a V that returns only part of its height.
6. **Symmetry**: the longer leg is at most `max_leg_ratio` times the shorter one.
7. **Sharp extreme**: at most `max_peak_plateau_share` of the bars may sit within `plateau_band` x height of the extreme
   (rejects rounded tops and bottoms).
8. **Score** (0-100): symmetry 30 %, straightness 20 %, height 20 %, sharpness 15 %, confirmation 15 %; patterns below
   `min_score` are dropped. De-duplication keeps one V per extreme / base / time span (greedy by score).

The V-Bottom is the exact mirror image of the V-Top: both run the same code on prices that are negated for the bottom.
Columns of `v_tops_all.csv`: `left_*`, `peak_*`, `right_*`, `neckline_price`, `confirmed`, `breakdown_*`, widths, `leg_ratio`,
`height_*`, efficiencies, `plateau_share`, `score`; for the V-Bottom `peak_*` becomes `bottom_*` and `breakdown_*` becomes
`breakout_*`. Useful tuning: `--set min_height_atr=7` (taller Vs only), `--set max_leg_ratio=1.8` (more symmetric),
`--set min_leg_efficiency=0.6` (straighter legs), `--set neckline_retrace=0.8`.

Note: the second top of a Double Top is also a small V when measured from the valley, so a V-Top image can appear inside a
Double Top period. This is the same kind of cross-class overlap as a double top inside a head and shoulders; the
[overlap check](#overlap-check-of-the-selected-dataset) and the [leakage-free split](#leakage-free-train--val--test-split)
treat it like any other overlap.

## Triple Top / Triple Bottom

- **Triple Top** (bearish): three swing highs of roughly equal height separated by two valleys. The **neckline** is a
  horizontal line at the **lower** valley; the pattern is **confirmed** by a close below it.
- **Triple Bottom** (bullish): three swing lows of roughly equal depth separated by two peaks. The neckline is at the
  **higher** peak; confirmed by a close above it.

It extends the Double Top / Double Bottom by a third extreme and a second valley / peak and uses the same prior-trend and
proportion rules. The exported image runs from the neckline break **before** the first extreme to the confirming break,
exactly like the Double Top / Double Bottom (plus `export_pad_bars` context bars, default 0).

Rules (all price thresholds are ATR multiples, candle bodies only, see `patterns/_triple.py`):

1. **Candidates**: three swings of the extreme kind whose first-to-last distance is between `min_pattern_width` and
   `max_pattern_width` bars, consecutive extremes at least `min_side_width` bars apart, and whose prices differ by at most
   `tolerance_atr` ATRs. The extremes do not have to be consecutive swings.
2. **Clean formation**: no body between the first and the last extreme goes beyond the extremes
   (`invalidation_buffer_atr`).
3. **Valleys**: both at least `min_valley_depth_atr` below the extremes, level with each other
   (`valley_tolerance_atr`), and optionally real swing points (`require_swing_valleys`). The lowest extreme must clear the
   neckline by `min_lower_top_height_atr`.
4. **Middle extreme** in the middle part of the pattern (`mid_position_range`).
5. **Straight legs**: Kaufman efficiency of all four legs at least `min_leg_efficiency` (rejects choppy noise).
6. **Prior neckline break**: before the first extreme the price must have been on the other side of the neckline and then
   closed across it (`require_prior_neckline_break`, `prior_trend_lookback`, `upbreak_buffer_atr`,
   `min_prior_rise_atr`).
7. **Confirmation**: a close beyond the neckline (`breakdown_buffer_atr`) within `confirmation_window` bars after the last
   extreme; a body beyond the extremes before the break kills the pattern (`confirmation_required`).
8. **Proportion rule**: the bars between the two neckline breaks may not exceed `max_bars_per_height_atr` x the height of
   the lowest extreme in ATRs (`None` switches it off).
9. **Score** (0-100): similarity of the extremes 25 %, valley depth 15 %, symmetry of the middle extreme 15 %, level valleys
   10 %, prior trend 10 %, confirmation 15 %, compactness 10 %; below `min_score` is dropped. De-duplication keeps one
   pattern per extreme / time span (greedy by score).

The Triple Bottom is the exact mirror image of the Triple Top: both run the same code on prices that are negated for the
bottom. Columns of `triple_tops_all.csv`: `upbreak_*`, `top1_*`, `valley1_*`, `top2_*`, `valley2_*`, `top3_*`,
`neckline_price`, `confirmed`, `breakdown_*`, similarity / depth / height measures, `leg_efficiency`, `mid_position`,
`score`; for the Triple Bottom they are `downbreak_*`, `bottom1..3_*`, `peak1..2_*` and `breakout_*`. The candidate
count in the summary table is in the column `candidate_triples`. Useful tuning: `--set tolerance_atr=1.0` (more equal
extremes), `--set valley_tolerance_atr=1.2` (flatter neckline), `--set min_leg_efficiency=0.5`, `--set min_score=70`.

Note: any two extremes of a Triple Top with the valley between them also look like a Double Top, and a Triple Top can lie
inside a longer head and shoulders structure. These are the usual cross-class overlaps; the
[overlap check](#overlap-check-of-the-selected-dataset) and the [leakage-free split](#leakage-free-train--val--test-split)
treat them like any other overlap.

## What is tracked by git

All three datasets are committed: `output/` (images, CSVs, `*_all.csv`, `*_summary.csv`, extraction reports),
`selected_dataset/` (images, CSVs, manifests), `splits/` (images, CSVs, manifest, report) and `reports/`. **Not**
committed (see `.gitignore`): the time-series input in `data/` (except `data/README.md`), the folders
`output/hf_csv/` (Hugging Face download) and `output/extracted_csv/` (extracted ZIP) and `output/*.zip`.

```bash
du -sh output selected_dataset splits      # check the size before the first push
git add -A && git commit -m "Add datasets" && git push
```

## Tuning

All parameters are in the frozen config dataclass of each pattern (for example `DoubleTopConfig`, `VTopConfig`, `TripleTopConfig`), documented
inline. The most useful ones:

- `prominence_atr` - how pronounced a swing must be (in ATRs)
- `min_score` - quality threshold (0-100); raise it for cleaner, rarer patterns
- `min_pattern_width` / `max_pattern_width` - pattern length in bars (V-Top / V-Bottom: length of the first leg; Triple Top / Bottom: first to last extreme)
- `confirmation_required` / `confirmation_window` - keep only patterns confirmed by a neckline break
- `max_overlap` - how much two patterns may overlap before the lower-scored one is dropped
- `image_size`, `export_pad_bars` - exported image size and extra context bars around the pattern

## Adding a new pattern

1. Create `src/pattern_detection/patterns/<name>.py` with a config dataclass, `find_candidates`, `validate_candidates`,
   `deduplicate_patterns`, `pattern_bar_range` and a `SPEC = PatternSpec(...)` (copy `double_top.py` as a template).
2. Add the key to `PATTERN_KEYS` in `patterns/__init__.py`.
3. If the pattern should be a class of the selected dataset, add a `ClassSpec` to `CLASSES` in `selection.py` (its position
   decides the class number order of `selected_dataset/`) and update the folder list in this README.
4. Otherwise that is all - the CLI picks the new key up automatically.

Two patterns that are mirror images of each other can share one implementation: `v_top.py` / `v_bottom.py` are thin
wrappers around `patterns/_vshape.py` and `triple_top.py` / `triple_bottom.py` around `patterns/_triple.py`; the shared
code runs the same rules on negated prices for the bottom.

## Tests

```bash
pip install -e ".[dev]"
pytest                     # synthetic data only, no dataset needed
```

## License

MIT - see [LICENSE](LICENSE).

## Citation

If you use the code or the dataset, please cite the release you used (see [`CITATION.cff`](CITATION.cff)). Every
GitHub release of this repository is archived on Zenodo, which assigns a DOI per version; cite the version DOI of the
release you used (the release page links to it) so that the exact data and code can be retrieved later.
