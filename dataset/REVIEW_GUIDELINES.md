# Review guidelines for the new test set

Version 1.1 (1.0 had measurements that cannot be judged by eye - replaced by visual cues before any review started). **Commit this file before anyone opens the test pool, and do not change the rules afterwards** (add dated notes instead).
Applies to reviewer_1, reviewer_2 and the adjudicator. Work alone, do not discuss individual items before the adjudication.

## 1. Task
For every candidate of the pool (`manifests/test_pool.csv`) look at its candlestick image (`source/<market>/output/<class>_patterns/<file>.png`)
and decide **ACCEPT** or **REJECT**. Accept = copy image **and** CSV into your folder (see `dataset/README.md`). Rejecting = do nothing.
You judge only the *shape*. Do not consider what the price did afterwards, the market, the asset or the timeframe, and never the detector
score or any model output (do not open `labels/`, `reports/`, `results/`, or the `score` columns).

## 2. The one principle
**Accept a candidate only if a technical analyst who sees the image for the first time, without any lines drawn on it, would name it
as the class it was filed under, with little doubt. If you have to look twice, argue, or imagine the missing parts: REJECT.**
A wrong accept puts a doubtful pattern into the benchmark; a wrong reject only removes one example. So the rule for doubt is: reject.

## 3. What is in the image
The image shows only candles (green = close above open, red = close below open), no axes. It spans the pattern **plus** the move that leads
into it (first bar = the start of the prior move) and **ends at the confirming break** of the neckline. The two ends are therefore
part of the window; judge the formation in the middle, and check that the lead-in and the break exist (section 4).

## 4. Criteria that apply to every class (bearish shown; bullish classes are the mirror image)
1. **Clear structure.** The key points (peak(s), valleys, shoulders) are visible at first glance, each a distinct swing, not one of many
   similar small wiggles.
2. **Prior move.** The formation is preceded by a visible rise into it (for bottoms: a decline). A pattern that starts in a sideways chop is rejected.
3. **Confirmation.** After the last peak the price falls through the neckline level (for bottoms: rises through) with at least one clearly
   decisive candle, and the image ends there. No break, a barely touched neckline, or a break only by a wick: reject.
4. **No dominant clutter.** Between and around the key points there are no further swings of comparable size that would make a trader read a
   different pattern (e.g. five peaks instead of three, a flag in the middle). Small noise candles inside a leg are fine.
5. **Proportion (judge by eye).** The formation is clearly taller than a handful of candles: it fills a good part of the picture height and looks like
   a real structure, not a flat strip with a few bumps. No single leg looks like a long, slow drift compared with the rest, and the key points are
   spread across the picture, not squeezed into one corner.
6. **Readable at normal size.** If you need to zoom in to find the key points, reject.

## 5. Class descriptions
Sketches show the bearish form; read the bullish class upside down.

**1 V-Top / 2 V-Bottom** (a single sharp peak / trough)
```
      /\            one clear peak, rise and fall of similar length and steepness,
     /  \           pointed or briefly rounded apex (a few candles), decline continues below the starting level
____/    \____
```
Accept: steady rise, sharp peak, steady fall of comparable size. Reject: rounded dome with a long flat top (rounding top), a rise or fall made of
two distinct stages, a peak after which price falls only slightly, a one-candle spike with no build-up.

**3 Double Top / 4 Double Bottom** (two peaks / troughs)
```
    /\  /\          two peaks of about the same height (difference small compared with the height of the pattern),
   /  \/  \         one valley between them that is clearly separated and roughly centred, break below the valley (neckline)
__/        \__
```
Reject: peaks clearly different in height, valley very shallow or off-centre, a third peak, or the second peak lower than the neckline region.

**5 Triple Top / 6 Triple Bottom** (three peaks / troughs)
```
    /\  /\  /\      three peaks at about the same level, two valleys of similar depth between them, roughly even spacing,
   /  \/  \/  \     break below the valleys (neckline)
__/            \__
```
Reject: a visible middle peak that is clearly higher (that is a head and shoulders), unequal spacing, only two real peaks, a fourth peak.

**7 Head and Shoulders / 8 Inverse Head and Shoulders**
```
        /\          left shoulder, higher head, right shoulder lower than the head and of similar height as the left one,
   /\  /  \  /\     two troughs between them forming an (almost) horizontal or gently sloping neckline,
  /  \/    \/  \    decisive break below the neckline
_/              \__
```
Reject: shoulders very unequal, head hardly higher than the shoulders, neckline steeply sloped, extra peaks, or a break that does not happen.

## 6. Reject immediately when
- the key points of the class cannot be identified without lines drawn on the chart;
- two classes fit equally well (e.g. a double top that could be a triple top; a head and shoulders with an almost equal head);
- there are so few candles that the key points cannot be told apart (you can count them: about 12 or fewer), or one very long candle dominates the picture;
- price action is dominated by an obviously flat, illiquid series (many identical candles);
- the image is cut so that a key point or the break is missing.

## 7. Overlapping and repeated candidates
Judge **every image on its own**, as if you had not seen the others. Do not skip an image because a similar one (same asset, same period,
other timeframe, or a nested one such as a double top inside a triple top) was accepted or rejected before. Accept an image only for the class
it is filed under; if you think it is a different class, reject it. (Repeated events are handled in the analysis, not in the review.)

## 8. Practicalities
- Use the same screen, zoom and image size for everybody. Show candidates in a random order (`scripts/make_review_batches.py`), never sorted by score.
- Sessions of at most ~45 minutes; the pilot comes first: 100 random candidates, both reviewers, then compute kappa
  (`scripts/review_check.py`) and discuss *only* the pilot items. Fix unclear wording here by adding a dated note below; then start the real review.
  Pilot items are not reused in the real batches.
- Everything here is meant to be judged by eye; if a rule needs a measurement, ignore the measurement and ask: does it look like it? Aim for kappa >= 0.6 on the pilot. If lower, the written criteria are the problem: clarify them before continuing.
- Do not edit images or CSVs. Do not rename files or change the class folder.
- Report at the end: your name, date, time spent, and how many candidates you were unsure about.

## 9. Notes added after the pilot (dated, append only)
(none yet)
