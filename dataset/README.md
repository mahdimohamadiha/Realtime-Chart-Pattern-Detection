# Dataset folder

All dataset files of the project live here (they used to be in the two classification repositories
`Financial-Chart-Pattern-Dataset-Generation-Extended` (forex) and `Chart-Pattern-Dataset-Generation-Multi-Market`
(crypto, stocks, commodities, indices)). Files were copied unchanged by `scripts/import_source_datasets.py`.

```
dataset/
  train/{images,csv}/<class_dir>/   2,318 hand-selected patterns, TRAIN segment   (kept as in the ICSPIS benchmark)
  val/{images,csv}/<class_dir>/       426 hand-selected patterns, VAL segment     (kept as in the ICSPIS benchmark)
  test/                             NEW test set, filled by the reviewers (empty in git, see below)
    reviewer_1/{images,csv}/<class_dir>/
    reviewer_2/{images,csv}/<class_dir>/
    adjudicator/{images,csv}/<class_dir>/
    gold/{images,csv}/<class_dir>/  written by scripts/build_gold.py
  manifests/
    trainval.csv        one row per train/val pattern (market, asset, tf, class, start/end, price range, score, paths)
    test_pool.csv       4,330 detector candidates lying in the test segment (374 old hand-selected + 3,956 unselected) with the
                        paths of their ORIGINAL image / CSV; column in_embargo marks 42 that start < 128 bars after the val/test cut
    legacy_test.csv     the 374 patterns of the old test split (+2 dropped). They are NOT the test set any more
  source/<market>/      the original files: selected_dataset/ (hand-selected, images + csv), output/ (ALL detector hits as images +
                        csv + <class>_all.csv), reports/, legacy_splits/ (group-disjoint 65/15/20 split of the classification papers,
                        NOT used here). market = forex | crypto | stocks | commodities | indices
  source/docs/          READMEs / citation files of the two source repositories
  detector/             the rule-based detector (version 2.1.0), its scripts, tests, SHA-256 record and selection protocol
```
`<class_dir>`: 1_V_Top, 2_V_Bottom, 3_Double_Top, 4_Double_Bottom, 5_Triple_Top, 6_Triple_Bottom, 7_Head_and_Shoulders,
8_Inverse_Head_and_Shoulders. Image `<file_name>.png` and CSV `<file_name>.csv` (the bars of the pattern window) always come as a pair;
the file name is `<number>_<ASSET>_<TF>`. (class, file name) identifies a pattern; asset names are unique across markets.

## Split (unchanged, chronological)
Per asset, cut times shared by all timeframes (`labels/split_cutoffs.csv`): first 70 % of the common time range = train,
next 15 % = val, last 15 % = test. A pattern lies entirely inside one segment; patterns crossing a cut are dropped.
Train/val are exactly those of `labels/patterns_split.csv`. `labels/patterns_split.csv` still contains the old `test` rows so that
the numbers of the paper stay reproducible; for the new test set they only serve as one part of the pool.

## How the new test set is built (two reviewers + an adjudicator)
Everyone works on the **test pool** (`manifests/test_pool.csv`; open the original images under `source/<market>/output/...`, the
`image` column gives the path). Reviewers must not see detector scores or any model output.

0. **Blinded packages** (anonymous ids, random order, no score, no hint of the old selection - do not give the reviewers this repository):
   `python scripts/make_review_batches.py --out review_package --seed 42` writes `review_package/reviewer_{1,2}/` with `review.html`
   (click viewer: Accept / Reject, keyboard A/R/B, progress saved in the browser, "Export decisions (CSV)"), a pilot of 100 shared random
   candidates and the main set (4,188 candidates, a different random order for each reviewer). The id -> pattern key is
   `manifests/reviews/key_seed42.csv`. `--limit N` uses a random subset of N instead of the whole pool.
1. **reviewer_1 and reviewer_2, independently:** do the pilot first, send the exported CSV; compute kappa (step 2); fix the guideline if needed;
   then the main set. Then `python scripts/apply_decisions.py --reviewer reviewer_k decisions_*.csv` copies the accepted items (image + csv,
   original names) into `test/reviewer_k/{images,csv}/<class_dir>/` and writes **every** decision (accept and reject) to
   `manifests/reviews/reviewer_k_decisions.csv`. (Copying files by hand into `test/reviewer_k/` also works; then agreement counts everything not copied as rejected.)
2. `python scripts/review_check.py --write-disagreements` validates the folders (see below), prints Cohen's kappa overall and per class
   (on the items both reviewers judged, if the decision logs exist) and writes `manifests/disagreements.csv` = items accepted by exactly one reviewer.
3. **adjudicator:** `python scripts/make_review_batches.py --adjudicate --out review_package` builds a package from `disagreements.csv`
   (the adjudicator does not see who accepted what); his exported CSV goes through `apply_decisions.py --reviewer adjudicator`.
4. `python scripts/build_gold.py` builds `test/gold/` (copies), `labels/gold_test.csv` and `reports/gold_report.md`:
   gold = accepted by both reviewers + accepted by the adjudicator among the disagreements.

`review_check.py` / `build_gold.py` reject (error, gold is not built) an item that: is not in the pool (wrong segment, wrong file),
starts inside the 128-bar embargo after the val/test cut (the 128-bar context window would reach into validation data), has an image
without CSV or the reverse, has a CSV whose first/last timestamp differs from the pool entry, or overlaps in time (same asset, any
timeframe) a train/val pattern. Change the embargo with `scripts/make_dataset_folders.py --embargo-bars N`.
Overlap *inside* the test set (the same market event in several timeframes) is allowed - everything stays in the test split.

Limits to keep in mind (state them in the paper): candidates come from the rule-based detector, so valid patterns it did not find
are neither accepted nor rejected - the benchmark keeps its ignore regions (`labels/ignore_regions.csv`) for that reason; the
reviewers should be independent of the people who tuned the models and should have written criteria before looking at the pool.

## Rebuilding
```bash
python scripts/import_source_datasets.py --forex-repo <clone> --multi-repo <clone>   # copies the sources (already done, kept for provenance)
python scripts/make_dataset_folders.py                                                # train/val folders, manifests, empty test folders
pytest tests/test_review.py tests/test_dataset_folders.py
```
The detector has its own tests: `cd dataset/detector && PYTHONPATH=src pytest` (needs scipy, matplotlib, pillow;
`python scripts/verify_detector.py` checks the SHA-256 record).
Raw price series are not in git (see the main README).

## Review guidelines
The written criteria for accepting a candidate are in [`REVIEW_GUIDELINES.md`](REVIEW_GUIDELINES.md); commit them before the pool is opened.
