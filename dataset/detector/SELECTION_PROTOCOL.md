# Selection protocol (fill in BEFORE selecting images)

Commit this file before you look at the candidate images, then do not edit the rules afterwards (add dated notes instead).

## Data
- Source of the price data and licence:
- Hugging Face repository and revision (`--hf-revision`):
- Download date:
- Assets and timeframes used:

## Detection
- Command (default: `python -m pattern_detection all`):
- Any `--set` overrides or other deviations from the Forex run (none = write "none"):
- Output of `python scripts/verify_detector.py`:
- Detections per class (from `output/extraction_report.md`):

## Selection rules (hand selection, the same number per class)
Write the criteria you apply to every class, for example: the pattern is clearly recognisable without the neckline marked; no
other larger pattern dominates the image; not a near-duplicate of an image already selected (same asset and period); the
images are spread over assets and timeframes (state the target mix, or say that none was enforced).

- Criteria:
- Who selected:
- Was the detector `score` used? (yes / no; if yes, how):
- Were model predictions used at any point? (must be: no)
- Classes with fewer detections than the target number and what was done:

## Independence (optional)
- `python -m pattern_detection overlap` result after the final selection (number of overlapping pairs, and whether you replaced images):
- Assets treated as one market (correlated coins):

## Label agreement (optional)
- Second reviewer, images per class, Cohen's kappa:
