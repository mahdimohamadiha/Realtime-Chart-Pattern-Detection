# Response to Reviewers — ICSPIS 2026 (Paper ID: 164)

**Title (Revised):** *Detecting Classic Chart Patterns on Raw Financial Time Series: A Benchmark Study*  
**Authors:** Mahdi Mohammadiha, Mahdi Bahaghighat\*, Alireza Asl Nemati

We sincerely thank the Technical Chair and both reviewers for their constructive, thorough feedback and for accepting our paper to ICSPIS 2026. We have carefully addressed all comments—both textual and experimental—in the 5-page camera-ready manuscript. Below is a point-by-point summary of the revisions.

---

## Response to Reviewer #1

1. **Explicit emphasis on where novelty lies (benchmark, protocol, and empirical comparison vs. CenterNet-1D adaptation):**
   - **Revision:** We now explicitly state in the Abstract, Section I (Introduction), and Section IV-A that our 1D CNN is a direct one-dimensional adaptation of CenterNet [13] rather than a novel backbone architecture, and that the primary novelty of the paper lies in the benchmark, incomplete-label evaluation protocol, and empirical multi-baseline comparison.

2. **Statistical power of per-class and per-market rankings (Table III & Table IV):**
   - **Revision:** In Section V-B we added an explicit note on statistical power: with 35–63 test instances per class, binomial standard errors on per-class recall are approximately 6–8 percentage points, so per-class rankings in Table III have low statistical power and should be interpreted cautiously. We also added per-market 95% cluster-bootstrap CIs in **Table IV** (Section V-C).

3. **Justification and sensitivity analysis for confidence thresholds (0.05 vs. 0.1–0.5):**
   - **Revision:** In Section IV-A we clarified that the 0.05 inference peak threshold is strictly a recall-preserving pre-filter used to populate the full precision–recall curve for AP computation, whereas operating thresholds (0.1–0.5) govern deployed precision–recall trade-offs. In **Section VI** we added a confidence-threshold sensitivity analysis reporting detections, recall (any-class and right-class), conditional class accuracy, and precision (against labeled patterns and against labeled + rule-based candidates) across thresholds `0.1`, `0.2`, `0.3`, and `0.5`.

4. **Justification for the eight pattern classes and five markets:**
   - **Revision:** In Section III-A we added explicit justification: the eight classes represent the four canonical reversal families in technical analysis [1]–[3] arranged as four bearish/bullish mirror pairs (enabling exact price-axis mirroring augmentation and symmetric directional evaluation), and the five markets span distinct liquidity/session regimes (24/5 forex, 24/7 crypto, session-bound equities/indices, and commodities), inherited from our prior cropped-image datasets while noting forex dominance (76.9%).

5. **Expanded discussion of generalizability (other pattern types, rendering styles, and streaming/online evaluation):**
   - **Revision:** We implemented and reported a strictly causal zero-lookahead streaming evaluation (Section III-C, Section V-C, Table II, Table V) and expanded the generalizability discussion in Section VI to cover continuation pattern families (triangles, flags, wedges) and alternative candlestick rendering styles/resolutions.

---

## Response to Reviewer #2

1. **Overlapping CIs and Abstract tone — paired cluster bootstrap on model difference:**
   - **Revision:** We conducted a **paired cluster bootstrap** on `(1D CNN − YOLOv8s)` over all 137 test series (1,000 shared resamples). The paired difference in AP50 is **`+0.063 [+0.019, +0.111]`** (two-sided **`p = 0.008`**, statistically significant), whereas the paired difference in mAP is **`+0.017 [-0.026, +0.058]`** (**`p = 0.432`**, not significant). We updated the Abstract, Section V-A, and Conclusion to report both paired p-values explicitly, noting comparable mAP alongside a significant AP50 gain and a decisive efficiency advantage.

2. **Tuning budget asymmetry with YOLOv8s and CPU vs. GPU latency fairness:**
   - **Revision:** We explicitly noted the single-recipe tuning budget and fixed rendering resolution of YOLOv8s in Sections IV-B and VI. To address CPU-only timing bias, we benchmarked both frozen checkpoints on the **exact same Tesla T4 GPU** (Section V-D):
     - Batch 1: 1D CNN takes **`2.27 ms`** (p95 `2.58 ms`) vs. YOLOv8s **`19.74 ms`** pure GPU forward (`20.57 ms` including candlestick rendering) — **~9× faster even on GPU**.
     - Batch 64 throughput: 1D CNN reaches **`21,067 windows/s`** (`0.047 ms/win`) vs. YOLOv8s **`72.4 windows/s`** (`13.82 ms/win`) — **~291× higher throughput**.
     - We also clarified that the 22 min T4 validation sweep for YOLOv8s was dominated by on-the-fly CPU chart rendering and host-to-device transfer across ~83,000 windows.

3. **Essential baselines (rule-based generator, 1D Transformer, and Lo et al. 2000):**
   - **Revision:** We added all three requested baselines under the exact same chronological split and sliding-window protocol (Section IV-C, Section V-A, Table II, Table III):
     - **(a) Underlying rule-based generator:** 4,330 test hits (374 labeled, 3,956 unselected) → recall `1.000` by construction, strict precision without ignore rule **`0.086`** overall (**`0.100`** macro per class; `0.120` on val).
     - **(b) Matched-capacity 1D Transformer encoder (169k params, 100 epochs):** Val AP50 `0.259`, Test AP50 **`0.255 [0.219, 0.323]`**, AP75 `0.220`, mAP **`0.185`** (outperformed by 1D CNN by `+0.069` AP50 / `+0.084` mAP).
     - **(c) Classical Lo, Mamaysky & Wang (2000) [6] Nadaraya–Watson kernel regression:** Test AP50 **`0.010 [0.007, 0.015]`**, AP75 `0.005`, mAP **`0.005`**.

4. **Ignore-rule bias sensitivity and audit sample:**
   - **Revision:** In Section V-C (**Table V**), we evaluated both models under three ignore settings: `ignore ≥ 0.5` (default), `ignore ≥ 0.3`, and **`no ignore` (strict)**. Changing the threshold to `0.3` leaves scores virtually unchanged (`0.325` vs. `0.262`), and **removing the ignore rule completely** lowers absolute values (`0.235` vs. `0.197` AP50; `0.194` vs. `0.190` mAP) while **fully preserving the relative ranking**, confirming that the 1D advantage is not an artifact of the ignore rule. We also exported a stratified 200-detection audit sheet (`results/phase2/audit_sample/audit_sheet.csv`) in our repository for follow-up expert annotation.

5. **Non-causal windowing / real-time claim:**
   - **Revision:** We tempered the *"how a trading system sees the market"* phrasing in the Abstract and Section I, and added a **strictly causal (zero-lookahead) evaluation** (Section III-C, Section V-C, Table II, Table V) where each 128-bar window closes at the current bar (stride 4) and only detections ending within 6 bars of the right edge are emitted. Under this zero-lookahead setting, the 1D CNN achieves **AP50 `0.324 [0.296, 0.386]`** (mAP `0.265`; `0.224` without ignore), matching offline accuracy and showing that the detector does not rely on post-pattern future bars. We explicitly note in Section VI that labels remain neckline-confirmed and pre-breakout forecasting is future work.

6. **Forex dominance (76.9%) and "Multi-Market" title/claims:**
   - **Revision:** We revised the title from *"A Multi-Market Benchmark"* to ***"A Benchmark Study"***, explicitly stated forex dominance (76.9%) in the Abstract, Introduction, Dataset, and Limitations, and added **Table IV** reporting per-market test AP50 with 95% cluster-bootstrap CIs (`Forex: 0.390 vs. 0.292`; `Non-Forex combined: 0.278 vs. 0.265`; plus `Indices`, `Commodities`, `Crypto`, and `Stocks`).

7. **Reference list (rated Average):**
   - **Revision:** We expanded and strengthened the reference list from 27 to **32** verified IEEE citations, adding key works on Temporal Convolutional Networks (Lea et al. CVPR 2017 [17]; Bai et al. 2018 [18]), object detection under missing/sparse annotations (Wu et al. 2018 [25]), bootstrap inference (Efron & Tibshirani 1993 [29]), and the FinChaPS 1D/2D dataset (Khorani et al. 2026 [22]).
