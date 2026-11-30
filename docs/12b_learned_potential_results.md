# Experiment 4, learning available power: results

Pre-registration and Amendment 1: `docs/12_learned_potential_preregistration.md`. Code
`src/method/learned_potential/`; artifacts `artifacts/exp4_learned_potential/`. Every table and
figure below is generated from those artifacts. Steps 3 to 5 are done: N1 (step 3), a reduced,
descriptive step 4 after S2 failed (see the interpretation section before step 4), and the docs and
figures (step 5).

## Restatement (29 Nov 2026, after the external audit and `docs/26_bias_regime_results.md`)

**What Experiment 4 shows.** The learned forecasting models do not beat a constant rescaling of F.
A baseline that multiplies F by one constant per area and fold (the median of log(G/F) on the same
clean training rows, `src/method/learned_potential/naive.py`; not pre-registered, added after the
audit) has the same aggregate look-alike σ as the best learned model, L1. At the pooled area rows
L1's σ is lower, but the intervals overlap:

<!-- generated:exp4_naive -->
| unit (all look-alike rows) | σ: F × constant (naive) | σ: L1 | σ: L2 | σ: N1 (appendix) | σ: F |
|---|---|---|---|---|---|
| three-area aggregate | 0.2350 [0.1933, 0.2780] | 0.2350 [0.1931, 0.2792] | 0.2407 [0.1989, 0.2830] | 0.2426 [0.2007, 0.2870] | 0.2362 [0.1943, 0.2795] |
| pooled area rows | 0.4298 [0.3822, 0.4785] | 0.3918 [0.3521, 0.4321] | 0.3974 [0.3588, 0.4355] | 0.4199 [0.3744, 0.4644] | 0.4308 [0.3830, 0.4794] |
<!-- /generated -->

**Its useful output is the learned bias of H.** b̂_H, the mean log(H/Â) at negative prices
(step 4 below), is now used as the secondary, data-driven bias budget of the bias-regime analysis
(`docs/25_bias_regime_preregistration.md` section 7, results in `docs/26_bias_regime_results.md`).
It is still descriptive in the sense of this experiment: L2 failed S2, so it is a second budget
beside the pre-registered one, not a replacement for it.

**The temporal CNN (N1)** is moved to the appendix at the end of this document. It is reported as
fitted and its scores stay in every table, but it is no longer part of the main narrative: it adds
nothing over L1 or the naive baseline, and its validation curves are unstable in all but one fit.

## Correction (30 Nov 2026): the corrected redispatch spread

Until this correction, Experiment 4's data loader was pinned to the legacy redispatch spread
(commit `13ab804`; `docs/24_audit_fixes.md` section 9). The pin is removed, so the clean set now uses
the corrected spread of `docs/24_audit_fixes.md` section 1, and every table in this document is
regenerated from the refitted artifacts. S1 still passes, S2 and S3 still fail, and the S2 rule
still selects L2. The CNN's selection changed (appendix).

<!-- generated:spread_correction_exp4_note -->
- **Clean set.** Removing the pin made 34 more area quarter-hours clean (50Hertz, evaluation window +33, Amprion, history +1): renewable reduction measures that fail the unit check and state zero energy no longer count as redispatch. Everything downstream of the clean set was refitted (domain classifier, L1, L2, N1, scoring, b̂_H, the Experiment 3 arm).
<!-- /generated -->

<!-- generated:spread_correction_exp4 -->
| quantity | legacy spread (pinned) | corrected spread | file, row |
|---|---|---|---|
| clean quarter-hours, 50Hertz, evaluation window | 25,217 | 25,250 | `clean_target_counts.csv`, area = 50Hertz, period = evaluation window |
| clean quarter-hours, Amprion, history | 54,370 | 54,371 | `clean_target_counts.csv`, area = Amprion, period = history |
| target quarter-hours without overlap (Amendment 1), 50Hertz | 527 | 522 | `domain_overlap.csv`, unit = 50Hertz |
| target quarter-hours without overlap (Amendment 1), Amprion | 136 | 170 | `domain_overlap.csv`, unit = Amprion |
| target quarter-hours without overlap (Amendment 1), TransnetBW | 44 | 71 | `domain_overlap.csv`, unit = TransnetBW |
| target quarter-hours without overlap (Amendment 1), pooled area rows | 707 | 763 | `domain_overlap.csv`, unit = pooled area rows |
| target quarter-hours without overlap (Amendment 1), aggregate (mean p over the areas) | 55 | 61 | `domain_overlap.csv`, unit = aggregate (mean p over the areas) |
| 50Hertz negative-price quarter-hours with a clean look-alike | 74.3% | 74.6% | `overlap_diagnosis.csv`, area = 50Hertz |
| aggregate look-alike σ, naive F × constant | 0.2358 | 0.2350 | `naive_baseline.csv`, subset = all look-alike, unit = three-area aggregate, metric = sigma (sd log G/Â) |
| aggregate look-alike σ, L1 | 0.2354 | 0.2350 | `lookalike_scores.csv`, subset = all look-alike, model = L1, unit = three-area aggregate, metric = sigma (sd log G/Â) |
| aggregate look-alike σ, L2 | 0.2421 | 0.2407 | `lookalike_scores.csv`, subset = all look-alike, model = L2, unit = three-area aggregate, metric = sigma (sd log G/Â) |
| aggregate look-alike σ, N1 | 0.2358 | 0.2426 | `lookalike_scores.csv`, subset = all look-alike, model = N1, unit = three-area aggregate, metric = sigma (sd log G/Â) |
| aggregate look-alike σ, F | 0.2370 | 0.2362 | `lookalike_scores.csv`, subset = all look-alike, model = F, unit = three-area aggregate, metric = sigma (sd log G/Â) |
| pooled look-alike σ, naive F × constant | 0.4322 | 0.4298 | `naive_baseline.csv`, subset = all look-alike, unit = pooled area rows, metric = sigma (sd log G/Â) |
| pooled look-alike σ, L1 | 0.3945 | 0.3918 | `lookalike_scores.csv`, subset = all look-alike, model = L1, unit = pooled area rows, metric = sigma (sd log G/Â) |
| aggregate look-alike bias, L2 (S2) | -0.0147 | -0.0121 | `lookalike_scores.csv`, subset = all look-alike, model = L2, unit = three-area aggregate, metric = bias (mean log G/Â) |
| σ needed for a ±0.02 bias interval (L1) | 0.139 | 0.140 | `expectation_before_n1.csv`, kind = sigma_needed, model = L1 |
| N1 selection loss, 2 × 16 | 0.1587 | 0.1444 | `cnn_selection.csv`, layers = 2, channels = 16 |
| N1 selection loss, 2 × 32 | 0.1656 | 0.1547 | `cnn_selection.csv`, layers = 2, channels = 32 |
| N1 selection loss, 3 × 16 | 0.1625 | 0.1477 | `cnn_selection.csv`, layers = 3, channels = 16 |
| N1 selection loss, 3 × 32 | 0.1735 | 0.1411 | `cnn_selection.csv`, layers = 3, channels = 32 |
| N1 chosen layers | 2 | 3 | `cnn_selection.csv`, chosen = True |
| N1 chosen channels | 16 | 32 | `cnn_selection.csv`, chosen = True |
| b̂_H, aggregate, trimmed, corrected | 0.2665 | 0.2690 | `bias_budget.csv`, unit = three-area aggregate, arm = trimmed (primary) |
| b̂_H, aggregate, trimmed, corrected, CI upper | 0.3236 | 0.3261 | `bias_budget.csv`, unit = three-area aggregate, arm = trimmed (primary) |
| Â arm, λ₁ upper bound at B = 0 | 0.479 | 0.469 | `exp3_arm_readings.csv`, lam = L1 |
| Â arm, λ₂ lower bound at B = 0 | 0.172 | 0.168 | `exp3_arm_readings.csv`, lam = L2 |
| b̂_H budget, point (rounded up) | 0.26 | 0.26 | `verdicts.csv`, lam = L1 |
| b̂_H budget, CI upper (rounded up) | 0.30 | 0.31 | `verdicts.csv`, lam = L1 |
<!-- /generated -->

## Step 2: L1 and L2 (LightGBM)

**Hyperparameter selection** (pre-window fold, `gbm_selection.csv`):

<!-- generated:exp4_selection -->
| model | leaves | trees | median pinball loss, validation month | chosen |
|---|---|---|---|---|
| L1 | 15 | 300 | 0.1354 | yes |
| L1 | 31 | 300 | 0.1358 |  |
| L1 | 15 | 800 | 0.1363 |  |
| L1 | 31 | 800 | 0.1374 |  |
| L2 | 15 | 300 | 0.1608 | yes |
| L2 | 31 | 300 | 0.1644 |  |
| L2 | 15 | 800 | 0.1650 |  |
| L2 | 31 | 800 | 0.1734 |  |
<!-- /generated -->

**Folds** (rolling origin by month; `gbm_fold_training.csv`). L1 and L2 train on the same rows;
look-alike quarter-hours of earlier months are ordinary clean rows in later folds' training, as
the rolling origin implies, and none of the scored month is ever trained on.

<!-- generated:exp4_folds -->
| scored month | last training day | training rows (L1 = L2) | sum of weights, L2 | target rows in training | look-alike rows of the scored month in training |
|---|---|---|---|---|---|
| 2025-10 | 2025-09-23 | 151,991 | 59,652 | 0 | 0 |
| 2025-11 | 2025-10-24 | 159,359 | 63,362 | 0 | 0 |
| 2025-12 | 2025-11-23 | 166,700 | 64,524 | 0 | 0 |
| 2026-01 | 2025-12-24 | 174,324 | 65,002 | 0 | 0 |
| 2026-02 | 2026-01-24 | 182,244 | 67,219 | 0 | 0 |
| 2026-03 | 2026-02-21 | 190,095 | 69,510 | 0 | 0 |
| 2026-04 | 2026-03-24 | 197,848 | 76,608 | 0 | 0 |
| 2026-05 | 2026-04-23 | 204,097 | 80,291 | 0 | 0 |
| 2026-06 | 2026-05-24 | 211,109 | 85,910 | 0 | 0 |
| 2026-07 | 2026-06-23 | 217,820 | 94,225 | 0 | 0 |
| 2026-08 | 2026-07-24 | 224,817 | 104,984 | 0 | 0 |
| 2026-09 | 2026-08-24 | 232,310 | 117,000 | 0 | 0 |
<!-- /generated -->

**Look-alike scores, all look-alike quarter-hours** (`lookalike_scores.csv`; day-block 95%
intervals; F and H on the same quarter-hours; N1's rows were added in step 3):

<!-- generated:exp4_lookalike_all -->
| unit | model | quarter-hours / days | σ of log(G / Â) | mean of log(G / Â) | pinball loss | 0.05–0.95 coverage |
|---|---|---|---|---|---|---|
| 50Hertz | F | 1,493 / 158 | 0.3184 [0.2504, 0.3905] | −0.0870 [−0.1472, −0.0339] | — | — |
| 50Hertz | H | 1,493 / 158 | 0.0912 [0.0692, 0.1150] | −0.0674 [−0.0801, −0.0563] | — | — |
| 50Hertz | L1 | 1,493 / 158 | 0.3236 [0.2524, 0.3969] | −0.0967 [−0.1598, −0.0428] | 0.0708 [0.0553, 0.0910] | 0.843 [0.779, 0.899] |
| 50Hertz | L2 | 1,493 / 158 | 0.3260 [0.2572, 0.3962] | −0.0967 [−0.1580, −0.0425] | 0.0741 [0.0574, 0.0957] | 0.756 [0.680, 0.826] |
| 50Hertz | N1 | 1,493 / 158 | 0.3341 [0.2605, 0.4096] | −0.1119 [−0.1777, −0.0565] | 0.0747 [0.0577, 0.0978] | 0.808 [0.744, 0.866] |
| Amprion | F | 3,445 / 222 | 0.3561 [0.2996, 0.4108] | +0.0846 [+0.0424, +0.1298] | — | — |
| Amprion | H | 3,445 / 222 | 0.0873 [0.0760, 0.0982] | −0.0331 [−0.0417, −0.0247] | — | — |
| Amprion | L1 | 3,445 / 222 | 0.3354 [0.2827, 0.3900] | +0.0352 [−0.0052, +0.0767] | 0.0714 [0.0610, 0.0835] | 0.854 [0.815, 0.891] |
| Amprion | L2 | 3,445 / 222 | 0.3420 [0.2903, 0.3948] | +0.0432 [+0.0015, +0.0859] | 0.0743 [0.0633, 0.0870] | 0.819 [0.777, 0.859] |
| Amprion | N1 | 3,445 / 222 | 0.3338 [0.2851, 0.3848] | +0.0361 [−0.0044, +0.0776] | 0.0737 [0.0638, 0.0853] | 0.857 [0.813, 0.897] |
| TransnetBW | F | 3,814 / 253 | 0.5121 [0.4398, 0.5828] | +0.0828 [+0.0188, +0.1485] | — | — |
| TransnetBW | H | 3,814 / 253 | 0.1992 [0.1506, 0.2434] | −0.1452 [−0.1698, −0.1229] | — | — |
| TransnetBW | L1 | 3,814 / 253 | 0.4519 [0.3962, 0.5082] | +0.0288 [−0.0277, +0.0833] | 0.1025 [0.0918, 0.1148] | 0.913 [0.889, 0.935] |
| TransnetBW | L2 | 3,814 / 253 | 0.4573 [0.4029, 0.5104] | +0.0337 [−0.0221, +0.0871] | 0.1054 [0.0936, 0.1185] | 0.875 [0.844, 0.904] |
| TransnetBW | N1 | 3,814 / 253 | 0.5043 [0.4364, 0.5696] | +0.0006 [−0.0634, +0.0632] | 0.1124 [0.0984, 0.1278] | 0.849 [0.813, 0.882] |
| pooled area rows | F | 8,752 / 279 | 0.4308 [0.3830, 0.4794] | +0.0546 [+0.0142, +0.0961] | — | — |
| pooled area rows | H | 8,752 / 279 | 0.1562 [0.1269, 0.1859] | −0.0878 [−0.0999, −0.0765] | — | — |
| pooled area rows | L1 | 8,752 / 279 | 0.3918 [0.3521, 0.4321] | +0.0099 [−0.0263, +0.0450] | 0.0849 [0.0762, 0.0944] | 0.878 [0.855, 0.899] |
| pooled area rows | L2 | 8,752 / 279 | 0.3974 [0.3588, 0.4355] | +0.0152 [−0.0210, +0.0502] | 0.0878 [0.0788, 0.0977] | 0.833 [0.807, 0.858] |
| pooled area rows | N1 | 8,752 / 279 | 0.4199 [0.3744, 0.4644] | −0.0046 [−0.0432, +0.0340] | 0.0907 [0.0813, 0.1012] | 0.845 [0.815, 0.873] |
| three-area aggregate | F | 2,433 / 206 | 0.2362 [0.1943, 0.2795] | −0.0120 [−0.0478, +0.0207] | — | — |
| three-area aggregate | H | 2,433 / 206 | 0.0711 [0.0556, 0.0865] | −0.0434 [−0.0519, −0.0360] | — | — |
| three-area aggregate | L1 | 2,433 / 206 | 0.2350 [0.1931, 0.2792] | −0.0189 [−0.0539, +0.0135] | — | — |
| three-area aggregate | L2 | 2,433 / 206 | 0.2407 [0.1989, 0.2830] | −0.0121 [−0.0466, +0.0206] | — | — |
| three-area aggregate | N1 | 2,433 / 206 | 0.2426 [0.2007, 0.2870] | −0.0318 [−0.0689, +0.0026] | — | — |
<!-- /generated -->

**Look-alike scores, sunny look-alike days** (descriptive only, not a criterion):

<!-- generated:exp4_lookalike_sunny -->
| unit | model | quarter-hours / days | σ of log(G / Â) | mean of log(G / Â) | pinball loss | 0.05–0.95 coverage |
|---|---|---|---|---|---|---|
| 50Hertz | F | 138 / 8 | 0.2963 [0.1574, 0.3922] | −0.0940 [−0.2952, +0.0654] | — | — |
| 50Hertz | H | 138 / 8 | 0.0523 [0.0275, 0.0638] | −0.0449 [−0.0726, −0.0197] | — | — |
| 50Hertz | L1 | 138 / 8 | 0.2873 [0.1387, 0.3680] | −0.1168 [−0.3180, +0.0285] | 0.0707 [0.0363, 0.1277] | 0.826 [0.562, 0.973] |
| 50Hertz | L2 | 138 / 8 | 0.2755 [0.1530, 0.3560] | −0.1435 [−0.3256, +0.0029] | 0.0745 [0.0376, 0.1322] | 0.754 [0.470, 0.946] |
| 50Hertz | N1 | 138 / 8 | 0.2815 [0.1483, 0.3727] | −0.1167 [−0.3038, +0.0322] | 0.0685 [0.0372, 0.1158] | 0.841 [0.634, 0.963] |
| Amprion | F | 187 / 7 | 0.5108 [0.3299, 0.6282] | +0.1673 [−0.0605, +0.3877] | — | — |
| Amprion | H | 187 / 7 | 0.0706 [0.0362, 0.1056] | −0.0531 [−0.0683, −0.0326] | — | — |
| Amprion | L1 | 187 / 7 | 0.4893 [0.3007, 0.6160] | −0.0234 [−0.2807, +0.2316] | 0.1211 [0.0800, 0.1671] | 0.840 [0.681, 0.968] |
| Amprion | L2 | 187 / 7 | 0.4956 [0.3033, 0.6295] | −0.0237 [−0.2883, +0.2369] | 0.1249 [0.0826, 0.1761] | 0.791 [0.617, 0.938] |
| Amprion | N1 | 187 / 7 | 0.4596 [0.3006, 0.5682] | −0.0702 [−0.2852, +0.1464] | 0.1127 [0.0818, 0.1430] | 0.973 [0.930, 1.000] |
| pooled area rows | F | 325 / 15 | 0.4517 [0.3032, 0.5627] | +0.0563 [−0.1064, +0.2103] | — | — |
| pooled area rows | H | 325 / 15 | 0.0636 [0.0399, 0.0879] | −0.0496 [−0.0648, −0.0326] | — | — |
| pooled area rows | L1 | 325 / 15 | 0.4182 [0.2849, 0.5300] | −0.0631 [−0.2270, +0.0955] | 0.0997 [0.0676, 0.1376] | 0.834 [0.703, 0.937] |
| pooled area rows | L2 | 325 / 15 | 0.4208 [0.2815, 0.5398] | −0.0745 [−0.2429, +0.0877] | 0.1035 [0.0704, 0.1438] | 0.775 [0.628, 0.892] |
| pooled area rows | N1 | 325 / 15 | 0.3946 [0.2766, 0.4868] | −0.0900 [−0.2296, +0.0491] | 0.0939 [0.0673, 0.1227] | 0.917 [0.821, 0.981] |
| three-area aggregate | F | 164 / 7 | 0.1727 [0.0864, 0.2221] | −0.0070 [−0.1069, +0.0775] | — | — |
| three-area aggregate | H | 164 / 7 | 0.0603 [0.0316, 0.0732] | −0.0423 [−0.0710, −0.0148] | — | — |
| three-area aggregate | L1 | 164 / 7 | 0.1446 [0.0606, 0.2013] | −0.0075 [−0.0691, +0.0439] | — | — |
| three-area aggregate | L2 | 164 / 7 | 0.1513 [0.0821, 0.1981] | −0.0196 [−0.0812, +0.0421] | — | — |
| three-area aggregate | N1 | 164 / 7 | 0.1683 [0.0807, 0.2238] | −0.0008 [−0.0862, +0.0796] | — | — |
<!-- /generated -->

## Criteria after step 2

<!-- generated:exp4_criteria_step2 -->
- **S1 (PASS).** Best learned model by aggregate look-alike σ: L1, 0.2350 [0.1931, 0.2792], against F's 0.2362 [0.1943, 0.2795]. The two intervals overlap almost entirely.
- **S3 (FAIL).** L2 σ 0.2407 [0.1989, 0.2830], against L1's 0.2350 [0.1931, 0.2792]. Reported as pre-registered; the weighting is not dropped.
- **S2 (preliminary, FAIL).** Selected so far by the rule (lowest aggregate look-alike |bias|, ties by σ): L2, bias -0.0121 [-0.0466, 0.0206]; the interval must lie within ±0.02. N1 is not fitted yet, so this can still change.
<!-- /generated -->

## Notes

<!-- generated:exp4_notes_step2 -->
- **Grid edge.** Both selections sit at the edge of the pre-registered grid (L1: 15 leaves is the lower edge and 300 trees is the lower edge; L2: 15 leaves is the lower edge and 300 trees is the lower edge). In a two-by-two grid every point is an edge; the grid is not changed, and a model outside it might have scored better.
- **Sunny look-alike days** (descriptive only, not a criterion): look-alike days whose clean quarter-hours have a median solar forecast above the clean set's 75th percentile. Days: 50Hertz 8, Amprion 7, pooled area rows 15, three-area aggregate 7; none in TransnetBW. So the look-alike check reaches sunny conditions only on a handful of days.
<!-- /generated -->
- L2's folds took several times longer to train than L1's with the same hyperparameters and rows.
  A likely cause is LightGBM's quantile objective recomputing leaf values as weighted quantiles
  when sample weights are given; this was not measured further.

## Expectation before N1 (22 November 2026)

Written before any N1 fit, from the L1, L2 and F scores of step 2.

<!-- generated:exp4_expectation -->
- **σ an unbiased model would need** for its aggregate look-alike bias interval to lie within ±0.02: F: σ 0.2362, half-width 0.0342, σ needed 0.138; L1: σ 0.2350, half-width 0.0337, σ needed 0.140; L2: σ 0.2407, half-width 0.0336, σ needed 0.143. Assumption: on the same look-alike days the interval's half-width scales in proportion to σ, so the needed σ is σ × 0.02 / half-width. It ignores any change in how errors cluster within days.
- **Kish effective sample size of L2's weights**, (Σw)² / Σw², per fold: from 5,661 of 151,991 training rows (3.7%) in the 2025-10 fold to 9,724 of 232,310 (4.2%) in the 2026-09 fold (`artifacts/exp4_learned_potential/expectation_before_n1.csv`).
- Descriptive only; no criterion changes.
<!-- /generated -->

N1's scores (temporal CNN, appendix) are in the tables of step 2.

## Criteria after step 3 (final for S1 to S3)

<!-- generated:exp4_criteria_step3 -->
- **S1 (PASS).** Best learned model by aggregate look-alike σ: L1, 0.2350 [0.1931, 0.2792], against F's 0.2362 [0.1943, 0.2795]. The two intervals overlap almost entirely.
- **S3 (FAIL).** L2 σ 0.2407 [0.1989, 0.2830]; N1 σ 0.2426 [0.2007, 0.2870], against L1's 0.2350 [0.1931, 0.2792]. Reported as pre-registered; the weighting is not dropped.
- **S2 (FAIL).** All three learned models are fitted. The rule (lowest aggregate look-alike |bias|, ties by σ) selects L2, bias -0.0121 [-0.0466, 0.0206]; the interval must lie within ±0.02. As pre-registered, B̂ is reported as not estimable with public inputs, and the readings are not compared against it.
<!-- /generated -->

## Interpretation fixed before step 4 (23 November 2026)

Written after S2 failed and before any step 4 computation.

- **The Experiment 3 arm** re-runs the full-window identified sets with L2's Â as the potential.
  L2 failed S2, so Â is not a validated potential. If a reading agrees with the headline under
  Â, that shows only that the reading is robust to this choice of potential, and is weak support.
  If it disagrees, the question is not resolved by public data; disagreement is not evidence that
  H is wrong.
- **b̂_H** is computed as pre-registered and amended (trimmed primary, untrimmed sensitivity, per
  area and pooled, corrected by L2's look-alike bias, day-block bootstrap with 5,000 draws). It is
  descriptive only. No reading is classified against it, and no B̂ is defined.

## Step 4 (reduced): descriptive bias estimate and Experiment 3 arm

**b̂_H** (`bias_budget.csv`; L2's Â; day-block bootstrap; trimmed = target quarter-hours with
overlap, as Amendment 1 C2):

<!-- generated:exp4_bias_table -->
| unit | arm | target quarter-hours (share kept) | b̂_H, mean log(H / Â) | L2 look-alike bias, mean log(G / Â) | corrected, mean log(H / A) | status |
|---|---|---|---|---|---|---|
| 50Hertz | trimmed (primary) | 1,530 (74.6%) | +0.2521 [+0.1887, +0.3183] | −0.0967 [−0.1591, −0.0447] | +0.3487 [+0.2670, +0.4383] | descriptive, S2 failed |
| 50Hertz | untrimmed (sensitivity, extrapolation) | 2,052 (100.0%) | +0.2824 [+0.2228, +0.3401] | −0.0967 [−0.1591, −0.0447] | +0.3791 [+0.3010, +0.4635] | descriptive, S2 failed |
| Amprion | trimmed (primary) | 1,882 (91.7%) | +0.2081 [+0.1582, +0.2626] | +0.0432 [−0.0002, +0.0864] | +0.1649 [+0.0990, +0.2342] | descriptive, S2 failed |
| Amprion | untrimmed (sensitivity, extrapolation) | 2,052 (100.0%) | +0.2231 [+0.1735, +0.2768] | +0.0432 [−0.0002, +0.0864] | +0.1799 [+0.1137, +0.2480] | descriptive, S2 failed |
| TransnetBW | trimmed (primary) | 1,981 (96.5%) | +0.4059 [+0.3067, +0.5276] | +0.0337 [−0.0219, +0.0851] | +0.3722 [+0.2569, +0.5016] | descriptive, S2 failed |
| TransnetBW | untrimmed (sensitivity, extrapolation) | 2,052 (100.0%) | +0.4075 [+0.3093, +0.5263] | +0.0337 [−0.0219, +0.0851] | +0.3738 [+0.2603, +0.4997] | descriptive, S2 failed |
| pooled area rows | trimmed (primary) | 5,393 (87.6%) | +0.2932 [+0.2376, +0.3522] | +0.0152 [−0.0209, +0.0495] | +0.2780 [+0.2125, +0.3487] | descriptive, S2 failed |
| pooled area rows | untrimmed (sensitivity, extrapolation) | 6,156 (100.0%) | +0.3043 [+0.2529, +0.3568] | +0.0152 [−0.0209, +0.0495] | +0.2891 [+0.2266, +0.3535] | descriptive, S2 failed |
| three-area aggregate | trimmed (primary) | 1,991 (97.0%) | +0.2569 [+0.2123, +0.3016] | −0.0121 [−0.0472, +0.0217] | +0.2690 [+0.2130, +0.3261] | descriptive, S2 failed |
| three-area aggregate | untrimmed (sensitivity, extrapolation) | 2,052 (100.0%) | +0.2638 [+0.2186, +0.3086] | −0.0121 [−0.0472, +0.0217] | +0.2759 [+0.2196, +0.3339] | descriptive, S2 failed |
<!-- /generated -->

**Experiment 3 with L2's Â as the potential** (`exp3_with_learned_potential.csv`, full window,
pre-registered 0.01 B grid; `exp3_arm_readings.csv`):

<!-- generated:exp4_arm_table -->
| reading | under H: interval at B = 0, holds, breakdown | under Â (L2): interval at B = 0, holds, breakdown | agrees |
|---|---|---|---|
| λ₁ informative | [0.300, 0.508], yes, 0.04 | [0.000, 0.469], no, 0.00 | no |
| λ₂ lower bound at least 0.5 | [0.525, 0.860], yes, 0.06 | [0.168, 0.986], no, 0.00 | no |
| λ₃ upper bound at most 0.75 | [0.000, 0.579], yes, > 0.15 | [0.000, 0.814], no, 0.00 | no |
| λ₆ upper bound at most 0.5 | [−0.967, 0.398], yes, 0.04 | [−0.782, 0.814], no, 0.00 | no |
<!-- /generated -->

<!-- generated:exp4_arm_note -->
- **Agreement:** 0 of 4 readings agree with the headline. Under Â the data-fit tolerance ε at B = 0 is 0.239, against 0.113 under H, on the same 34,937 quarter-hours: Â follows output much less closely than H, so every identified set widens. As fixed before step 4, this disagreement is not resolved by public data and is not evidence that H is wrong.
- **b̂_H** at the aggregate, trimmed (primary): corrected mean log(H / A) +0.2690 [+0.2130, +0.3261]. Descriptive only: L2 failed S2, no B̂ is defined and no reading is classified against it. It cannot tell H adding back more than was curtailed apart from Â, which never saw negative-price hours, falling short there.
<!-- /generated -->

## Summary of Experiment 4

<!-- generated:exp4_summary -->
- **S2 failed.** The selected model, L2, has an aggregate look-alike bias of -0.0121 [-0.0466, 0.0206], not within ±0.02. B̂ is therefore not estimable with public inputs, and no reading is classified against a budget.
- **The σ gap.** For an unbiased model's interval to fit within ±0.02, its aggregate look-alike σ would need to be about 0.140 (expectation section above); the best learned model, L1, reached 0.235. Neither the shift correction nor the temporal model closed that gap.
<!-- /generated -->

**Figures.** `figures/15_exp4_lookalike_error.png` (look-alike error per model),
`figures/16_exp4_bias_descriptive.png` (b̂_H per area, trimmed and untrimmed, descriptive),
`figures/17_exp4_overlap.png` (domain score distributions), and `figures/14_exp4_n1_loss_curves.png`.

## Appendix: step 3, N1 (temporal CNN)

**Hyperparameter selection** (pre-window fold, `cnn_selection.csv`):

<!-- generated:exp4_cnn_selection -->
| layers | channels | weighted median pinball loss, validation month | best epoch | chosen |
|---|---|---|---|---|
| 2 | 16 | 0.1444 | 2 |  |
| 2 | 32 | 0.1547 | 2 |  |
| 3 | 16 | 0.1477 | 2 |  |
| 3 | 32 | 0.1411 | 1 | yes |
<!-- /generated -->

<!-- generated:exp4_cnn_grid_edge -->
- **Grid edge.** The selection chose 3 layers and 32 channels: the upper edge of the layers axis and the upper edge of the channels axis, the largest configuration in the pre-registered grid. The grid is not changed and nothing was retuned; a larger network outside it might have scored better.
<!-- /generated -->

<!-- generated:spread_correction_cnn_note -->
- **Architecture choice is not stable.** Correcting 34 redispatch quarter-hours changed every selection loss by 6–19% (6.6% to 18.7%, all lower) and flipped the chosen architecture from 2 × 16 to 3 × 32, so the CNN's architecture choice is not stable. 3 × 32 is the upper corner of the selection grid, so the selection is still at a grid edge, now the opposite one. The grid is not widened and the CNN is not refitted: it is an appendix model.
<!-- /generated -->

**Loss curves** (`cnn_loss_trace.csv`, from a logged re-run that reproduced every stored fit bit for
bit; summary `cnn_trace_summary.csv`; figure `figures/14_exp4_n1_loss_curves.png`). The validation
loss is computed on the last 28 days of each training span only, importance-weighted as
pre-registered.

<!-- generated:exp4_cnn_trace -->
| fit | config | epochs | best epoch | train loss: epoch 1 / best / last | validation loss: epoch 1 / best / last | max above best | pattern |
|---|---|---|---|---|---|---|---|
| selection | 2 × 16 | 8 | 2 | 0.0904 / 0.0807 / 0.0702 | 0.0936 / 0.0904 / 0.1101 | 21.9% | unstable |
| selection | 2 × 32 | 8 | 2 | 0.0880 / 0.0794 / 0.0686 | 0.0941 / 0.0892 / 0.1101 | 23.4% | unstable |
| selection | 3 × 16 | 8 | 2 | 0.0916 / 0.0802 / 0.0678 | 0.1010 / 0.0903 / 0.1021 | 21.1% | unstable |
| selection | 3 × 32 | 7 | 1 | 0.0897 / 0.0897 / 0.0686 | 0.0912 / 0.0912 / 0.0978 | 11.8% | unstable |
| 2025-10 | 3 × 32 | 8 | 2 | 0.0914 / 0.0811 / 0.0687 | 0.0727 / 0.0680 / 0.0798 | 30.4% | unstable |
| 2025-11 | 3 × 32 | 8 | 2 | 0.0904 / 0.0807 / 0.0694 | 0.0800 / 0.0775 / 0.0869 | 34.5% | unstable |
| 2025-12 | 3 × 32 | 10 | 4 | 0.0887 / 0.0750 / 0.0667 | 0.0431 / 0.0409 / 0.0433 | 5.7% | unstable |
| 2026-01 | 3 × 32 | 13 | 7 | 0.0875 / 0.0690 / 0.0615 | 0.0345 / 0.0329 / 0.0391 | 18.9% | unstable |
| 2026-02 | 3 × 32 | 16 | 10 | 0.0861 / 0.0645 / 0.0580 | 0.0418 / 0.0382 / 0.0439 | 17.1% | unstable |
| 2026-03 | 3 × 32 | 12 | 6 | 0.0860 / 0.0686 / 0.0608 | 0.0474 / 0.0393 / 0.0454 | 20.7% | unstable |
| 2026-04 | 3 × 32 | 7 | 1 | 0.0825 / 0.0825 / 0.0648 | 0.1020 / 0.1020 / 0.1128 | 14.3% | unstable |
| 2026-05 | 3 × 32 | 10 | 4 | 0.0838 / 0.0711 / 0.0628 | 0.0792 / 0.0739 / 0.0773 | 7.1% | unstable |
| 2026-06 | 3 × 32 | 8 | 2 | 0.0843 / 0.0759 / 0.0663 | 0.0702 / 0.0697 / 0.0793 | 26.0% | unstable |
| 2026-07 | 3 × 32 | 9 | 3 | 0.0837 / 0.0723 / 0.0636 | 0.1248 / 0.1206 / 0.1302 | 26.1% | unstable |
| 2026-08 | 3 × 32 | 11 | 5 | 0.0878 / 0.0735 / 0.0650 | 0.0890 / 0.0867 / 0.0996 | 14.9% | rising after the best epoch |
| 2026-09 | 3 × 32 | 9 | 3 | 0.0875 / 0.0773 / 0.0702 | 0.1179 / 0.1173 / 0.1223 | 7.5% | unstable |
<!-- /generated -->

<!-- generated:exp4_cnn_trace_note -->
- **Rule.** With rel = (validation loss − best) / best: flat if every epoch is within 2% of the best; rising after the best epoch if, from the best epoch on, no epoch-to-epoch fall exceeds 0.5% of the best and the last epoch is at least 2% above it; unstable otherwise. Descriptive only.
- **Counts over the 16 fits:** rising after the best epoch 1, unstable 15. Training loss falls in every fit (epoch 1 to last: 0.0825–0.0916 to 0.0580–0.0702); the folds' best epochs run from 1 to 10.
- The validation windows are the last 28 days of each training span, so their level moves with the season of that window; compare curves within a fit, not across fits.
<!-- /generated -->

N1's look-alike scores are in the tables of step 2.
