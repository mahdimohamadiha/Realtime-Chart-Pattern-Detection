# Selection audit

Not kept = detected but not in the final 300 (manual rejections and suitable candidates left out by the cap of 300 per class are not separable; not a rejection rate).

| cls | examined | detected | kept | not_kept | kept_pct | score_median_all | score_median_kept | kept_rate_q1 | kept_rate_q4 | kept_share_in_q1 | kept_share_in_q4 | auc_score | auc_smoothness | auc_similarity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ST | 252941 | 1426 | 300 | 1126 | 21.04 | 61.52 | 62.98 | 16.48 | 30.06 | 19.67 | 35.67 | 0.59 | 0.65 |  |
| IST | 254741 | 1482 | 300 | 1182 | 20.24 | 61.86 | 62.96 | 15.36 | 27.49 | 19.0 | 34.0 | 0.57 | 0.73 |  |
| DT | 122570 | 3761 | 300 | 3461 | 7.98 | 68.33 | 70.62 | 4.68 | 10.99 | 14.67 | 34.33 | 0.59 | 0.65 | 0.57 |
| IDT | 126556 | 3819 | 300 | 3519 | 7.86 | 67.94 | 69.94 | 4.08 | 8.69 | 13.0 | 27.67 | 0.58 | 0.64 | 0.56 |
| TT | 90637 | 1054 | 300 | 754 | 28.46 | 64.06 | 64.63 | 21.59 | 32.95 | 19.0 | 29.0 | 0.56 | 0.63 | 0.5 |
| ITT | 95204 | 1072 | 300 | 772 | 27.99 | 64.23 | 66.26 | 16.42 | 38.81 | 14.67 | 34.67 | 0.61 | 0.62 | 0.53 |
| HAS | 9311 | 1048 | 300 | 748 | 28.63 | 71.14 | 73.36 | 15.27 | 36.4 | 13.33 | 31.67 | 0.62 | 0.58 | 0.6 |
| IHAS | 10011 | 1207 | 300 | 907 | 24.86 | 71.93 | 74.42 | 13.58 | 32.56 | 13.67 | 32.67 | 0.62 | 0.6 | 0.58 |

## Rejection reasons of the detector (three most frequent per file, summed)

| cls | reason | count | share_of_examined_pct |
|---|---|---|---|
| ST | v_too_small | 164594 | 65.07 |
| ST | lower_base_in_first_leg | 28148 | 11.13 |
| ST | higher_extreme_in_first_leg | 7823 | 3.09 |
| ST | higher_extreme_after_peak | 7778 | 3.08 |
| ST | choppy_second_leg | 42 | 0.02 |
| ST | choppy_first_leg | 16 | 0.01 |
| IST | v_too_small | 164131 | 64.43 |
| IST | lower_base_in_first_leg | 27247 | 10.7 |
| IST | higher_extreme_after_peak | 10825 | 4.25 |
| IST | higher_extreme_in_first_leg | 5887 | 2.31 |
| IST | choppy_first_leg | 12 | 0.0 |
| IST | choppy_second_leg | 11 | 0.0 |
| DT | valley_off_center | 33448 | 27.29 |
| DT | no_prior_neckline_break | 21841 | 17.82 |
| DT | choppy_legs | 16586 | 13.53 |
| DT | breakouts_too_far_apart | 1776 | 1.45 |
| DT | no_neckline_breakdown | 16 | 0.01 |
| IDT | peak_off_center | 34793 | 27.49 |
| IDT | no_prior_neckline_break | 21401 | 16.91 |
| IDT | choppy_legs | 17950 | 14.18 |
| IDT | breakouts_too_far_apart | 527 | 0.42 |
| IDT | no_neckline_breakout | 152 | 0.12 |
| IDT | lower_low_between_bottoms | 144 | 0.11 |
| TT | middle_top_off_center | 16202 | 17.88 |
| TT | valley_too_shallow | 15667 | 17.29 |
| TT | choppy_legs | 11402 | 12.58 |
| TT | higher_top_between_tops | 2214 | 2.44 |
| TT | valleys_not_level | 1929 | 2.13 |
| TT | no_prior_neckline_break | 84 | 0.09 |
| ITT | middle_bottom_off_center | 17081 | 17.94 |
| ITT | peak_too_shallow | 16678 | 17.52 |
| ITT | choppy_legs | 10168 | 10.68 |
| ITT | lower_bottom_between_bottoms | 4664 | 4.9 |
| ITT | peaks_not_level | 1675 | 1.76 |
| ITT | no_prior_neckline_break | 27 | 0.03 |
| ITT | no_neckline_breakout | 8 | 0.01 |
| HAS | trough_not_a_swing_low | 2505 | 26.9 |
| HAS | no_prior_neckline_break | 1366 | 14.67 |
| HAS | no_neckline_breakdown | 752 | 8.08 |
| HAS | shoulder_too_close_to_neckline | 469 | 5.04 |
| HAS | breakouts_too_far_apart | 89 | 0.96 |
| HAS | choppy_flanks | 20 | 0.21 |
| HAS | troughs_not_level | 12 | 0.13 |
| HAS | higher_high_before_left_shoulder | 2 | 0.02 |
| IHAS | peak_not_a_swing_high | 2824 | 28.21 |
| IHAS | no_prior_neckline_break | 1388 | 13.86 |
| IHAS | no_neckline_breakout | 993 | 9.92 |
| IHAS | shoulder_too_close_to_neckline | 330 | 3.3 |
| IHAS | breaks_too_far_apart | 51 | 0.51 |
| IHAS | choppy_flanks | 26 | 0.26 |
| IHAS | peaks_not_level | 16 | 0.16 |
| IHAS | neckline_broken_inside_pattern | 1 | 0.01 |
| IHAS | low_score | 1 | 0.01 |
| IHAS | no_prior_downtrend | 1 | 0.01 |
