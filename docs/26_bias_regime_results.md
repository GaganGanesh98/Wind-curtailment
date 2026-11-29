# Bias by price regime: results (audit-triggered)

**Status.** Results of `docs/25_bias_regime_preregistration.md` (committed as `e669700` before
anything here was run), with the code of the audit-fixes branch: corrected redispatch spread,
day-varying cohort shares, bounds as the median over 20 bootstrap seeds (`docs/24_audit_fixes.md`).
**Audit-triggered, not blind:** the pattern tested was seen before the pre-registration. The
decision rule was applied mechanically; no threshold, band, budget or grid was changed after any
result was seen. Every number below is a generated block read from `artifacts/bias_regime/`.

**Reproduce.** `python -m src.experiments.bias_regime <part>` for `bands`, `intraday`, `decide`,
`extended-daily`, `extended-static`, `reading-b-daily`, `reading-b-static` and `summarise`;
`python -m src.method.learned_potential.naive` for the Experiment 4 baseline; `python -m
src.figures` for the figure.

## 1. H's gap by price band (pre-registration section 4.1)

Gap = −mean log(G/H); day-block 95% intervals, each bound the median over 20 seeds. Three-area
aggregate (the unit that decides):

<!-- generated:br_bands_agg -->
| band, €/MWh | all rows: QH / days | all rows: gap −mean log(G/H) | all rows: 1 − ΣG/ΣH | no-redispatch: QH / days | no-redispatch: gap −mean log(G/H) | no-redispatch: 1 − ΣG/ΣH |
|---|---|---|---|---|---|---|
| > 40 | 30,000 / 362 | 0.022 [0.020, 0.024] | 0.025 [0.022, 0.028] | 24,477 / 346 | 0.016 [0.014, 0.018] | 0.015 [0.013, 0.018] |
| (20, 40] | 811 / 172 | 0.090 [0.075, 0.107] | 0.078 [0.067, 0.091] | 323 / 91 | 0.076 [0.049, 0.111] | 0.066 [0.045, 0.091] |
| (10, 20] | 502 / 138 | 0.111 [0.091, 0.133] | 0.087 [0.072, 0.104] | 178 / 68 | 0.086 [0.056, 0.131] | 0.062 [0.041, 0.105] |
| (5, 10] | 382 / 121 | 0.125 [0.103, 0.150] | 0.097 [0.082, 0.117] | 110 / 56 | 0.112 [0.081, 0.146] | 0.093 [0.065, 0.132] |
| [0, 5] | 1,190 / 135 | 0.195 [0.170, 0.224] | 0.144 [0.127, 0.166] | 340 / 61 | 0.237 [0.186, 0.291] | 0.182 [0.140, 0.231] |
| < 0 | 2,052 / 97 | 0.481 [0.426, 0.538] | 0.345 [0.303, 0.389] | 746 / 51 | 0.516 [0.443, 0.587] | 0.386 [0.336, 0.430] |
| p > 20 (anchor) | 30,811 / 363 | 0.024 [0.022, 0.026] | 0.027 [0.024, 0.030] | 24,800 / 347 | 0.017 [0.015, 0.018] | 0.016 [0.014, 0.019] |
<!-- /generated -->

Per control area:

<!-- generated:br_bands_areas -->
| area | sample | gap, > 40 | gap, (20, 40] | gap, (10, 20] | gap, (5, 10] | gap, [0, 5] | gap, < 0 |
|---|---|---|---|---|---|---|---|
| 50Hertz | all rows | 0.030 [0.028, 0.032] | 0.112 [0.095, 0.132] | 0.131 [0.110, 0.156] | 0.146 [0.123, 0.174] | 0.218 [0.192, 0.247] | 0.487 [0.432, 0.544] |
| 50Hertz | no-redispatch rows | 0.022 [0.021, 0.023] | 0.090 [0.060, 0.131] | 0.096 [0.066, 0.141] | 0.132 [0.097, 0.172] | 0.240 [0.188, 0.296] | 0.506 [0.438, 0.571] |
| Amprion | all rows | 0.004 [0.001, 0.008] | 0.042 [0.030, 0.055] | 0.060 [0.043, 0.080] | 0.076 [0.057, 0.098] | 0.140 [0.116, 0.169] | 0.424 [0.376, 0.471] |
| Amprion | no-redispatch rows | 0.004 [0.001, 0.007] | 0.042 [0.030, 0.055] | 0.061 [0.044, 0.081] | 0.076 [0.057, 0.099] | 0.142 [0.116, 0.171] | 0.424 [0.375, 0.472] |
| TransnetBW | all rows | 0.072 [0.066, 0.078] | 0.151 [0.121, 0.186] | 0.152 [0.118, 0.194] | 0.155 [0.127, 0.190] | 0.219 [0.187, 0.256] | 0.586 [0.505, 0.672] |
| TransnetBW | no-redispatch rows | 0.072 [0.066, 0.078] | 0.151 [0.120, 0.187] | 0.149 [0.116, 0.192] | 0.154 [0.125, 0.190] | 0.217 [0.185, 0.254] | 0.581 [0.497, 0.670] |

Deviation (docs/25 section 9): TransnetBW has quarter-hours with G = 0, where log(G/H) is undefined; its log statistics use the G > 0 rows (864 quarter-hours left out over the six bands, all rows). No other unit has one, and the deciding rows (aggregate) have none.
<!-- /generated -->

**Figure.** `figures/19_bias_regime_gap_by_band.png`: gap by price band per area, all rows and
no-redispatch rows.

From the highest to the lowest price band the gap rises in every area and in both samples, though
not strictly at every step (TransnetBW is flat between its middle bands). Removing the
quarter-hours with redispatch does not remove the rise.

## 2. Intraday check (section 4.2)

A free, public, quarter-hourly German intraday price series covering the window exists, so the
check was run, not dropped.

<!-- generated:br_intraday -->
- Source: Netztransparenz, Index Ausgleichsenergiepreis (ID AEP), the volume-weighted continuous-intraday price per quarter-hour product, public CSV download, UTC (`data/raw/netztransparenz/id_aep/id_aep_2025-10-01_2026-10-01_utc_dl2026-11-29.csv` is not committed; `data/` never is).
- Rows: the aggregate's no-redispatch quarter-hours with day-ahead price in [0, 5]: 340 on 61 days; ID AEP present for 340.
- ID AEP below zero in 228 of them: share 0.671 [0.577, 0.755] (day-block 95% CI, median over 20 seeds); median ID AEP -2.31 €/MWh.
- Pre-registered threshold for "most": a share above 0.50. Met: yes.
<!-- /generated -->

## 3. Decision (section 5)

<!-- generated:br_decision -->
- g₀₋₅ (aggregate, no-redispatch rows): 0.2367 [0.1856, 0.2909], on 340 quarter-hours and 61 days.
- p > 20 anchor, same rows: 0.0165 [0.0146, 0.0185]; its upper bound ranges over [0.0184, 0.0185] across seeds.
- g₀₋₅ larger than the anchor's upper bound: yes, in every seed.
- Intraday prices negative in most of those rows: yes.
- **Branch taken: 3: larger, intraday mostly negative -- reading B.**
<!-- /generated -->

## 4. Re-run under reading B (section 6)

Reading B adds a fleet-level near-zero response for the kept quarter-hours with day-ahead price
in [0, 20] (`src/method/near_zero.py`), with ε formed by the pre-registered rule over the enlarged
row set; B stays the current anchor's. The selected configuration is docs/24's; the pre-registered
configuration is reported beside it, and so is the model before this analysis.

<!-- generated:br_readings -->
| configuration | reading | B = 0 (median over seeds) | B = 0.04, the current B | breakdown B on the pre-registered grid |
|---|---|---|---|---|
| reading B, daily shares, 20 seeds | λ₁ informative (width < 0.25) | [0.278, 0.538] fails, 0/20 seeds | [0.249, 0.556] fails, 0/20 seeds | 0.00 (0.00 to 0.00, stable) |
| reading B, daily shares, 20 seeds | λ₂ ≥ 0.50 | [0.480, 0.907] fails, 0/20 seeds | [0.459, 0.910] fails, 0/20 seeds | 0.00 (0.00 to 0.00, stable) |
| reading B, daily shares, 20 seeds | λ₃ ≤ 0.75 | [0.000, 0.622] holds, 20/20 seeds | [0.000, 0.643] holds, 20/20 seeds | > 0.15 (> 0.15 to > 0.15, stable) |
| reading B, daily shares, 20 seeds | λ₆ ≤ 0.50 | [-1.000, 0.484] holds, 20/20 seeds | [-1.000, 0.570] fails, 0/20 seeds | 0.01 (0.01 to 0.02, seed-unstable) |
| reading B, static shares, seed 42 | λ₁ informative (width < 0.25) | [0.276, 0.539] fails | [0.247, 0.556] fails | 0.00 |
| reading B, static shares, seed 42 | λ₂ ≥ 0.50 | [0.479, 0.912] fails | [0.458, 0.914] fails | 0.00 |
| reading B, static shares, seed 42 | λ₃ ≤ 0.75 | [0.000, 0.674] holds | [0.000, 0.697] holds | 0.14 |
| reading B, static shares, seed 42 | λ₆ ≤ 0.50 | [-1.000, 0.564] fails | [-1.000, 0.642] fails | 0.00 |
| current model, daily shares, 20 seeds | λ₁ informative (width < 0.25) | [0.304, 0.506] holds, 20/20 seeds | [0.275, 0.525] holds, 13/20 seeds | 0.05 (0.04 to 0.05, seed-unstable) |
| current model, daily shares, 20 seeds | λ₂ ≥ 0.50 | [0.530, 0.853] holds, 20/20 seeds | [0.511, 0.858] holds, 20/20 seeds | 0.07 (0.06 to 0.08, seed-unstable) |
| current model, daily shares, 20 seeds | λ₃ ≤ 0.75 | [0.000, 0.525] holds, 20/20 seeds | [0.000, 0.543] holds, 20/20 seeds | > 0.15 (> 0.15 to > 0.15, stable) |
| current model, daily shares, 20 seeds | λ₆ ≤ 0.50 | [-1.000, 0.267] holds, 20/20 seeds | [-1.000, 0.379] holds, 20/20 seeds | 0.10 (0.10 to 0.12, seed-unstable) |
| current model, static shares, seed 42 | λ₁ informative (width < 0.25) | [0.300, 0.508] holds | [0.272, 0.527] fails | 0.04 |
| current model, static shares, seed 42 | λ₂ ≥ 0.50 | [0.525, 0.860] holds | [0.506, 0.865] holds | 0.06 |
| current model, static shares, seed 42 | λ₃ ≤ 0.75 | [0.000, 0.579] holds | [0.000, 0.600] holds | > 0.15 |
| current model, static shares, seed 42 | λ₆ ≤ 0.50 | [-0.967, 0.398] holds | [-1.000, 0.509] fails | 0.04 |
<!-- /generated -->

The near-zero responses themselves:

<!-- generated:br_near_zero -->
| configuration | response (switched-off share at day-ahead price ≥ 0) | identified set, B = 0 | identified set, current B |
|---|---|---|---|
| reading B, daily shares, 20 seeds | near-zero [0, 5] | [0.090, 0.248] | [0.053, 0.278] |
| reading B, daily shares, 20 seeds | near-zero (5, 10] | [0.013, 0.220] | [0.000, 0.250] |
| reading B, daily shares, 20 seeds | near-zero (10, 20] | [0.000, 0.193] | [0.000, 0.225] |
| reading B, static shares, seed 42 | near-zero [0, 5] | [0.089, 0.249] | [0.052, 0.279] |
| reading B, static shares, seed 42 | near-zero (5, 10] | [0.012, 0.221] | [0.000, 0.251] |
| reading B, static shares, seed 42 | near-zero (10, 20] | [0.000, 0.194] | [0.000, 0.225] |
<!-- /generated -->

## 5. Secondary, data-driven budget from Experiment 4 (section 7)

Experiment 4's b̂_H, three-area aggregate (`artifacts/exp4_learned_potential/bias_budget.csv`),
each value rounded up to the 0.01 grid. Pre-registered for the current model:

<!-- generated:br_section7 -->
| configuration | budget | reading | interval (median over seeds) | verdict |
|---|---|---|---|---|
| current model, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₁ informative (width < 0.25) | [0.099, 0.611] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₂ ≥ 0.50 | [0.387, 0.881] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₃ ≤ 0.75 | [0.000, 0.683] | holds (20/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₆ ≤ 0.50 | [-1.000, 0.683] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₁ informative (width < 0.25) | [0.066, 0.625] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₂ ≥ 0.50 | [0.362, 0.887] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₃ ≤ 0.75 | [0.000, 0.694] | holds (20/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₆ ≤ 0.50 | [-1.000, 0.694] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₁ informative (width < 0.25) | [0.099, 0.611] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₂ ≥ 0.50 | [0.387, 0.881] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₃ ≤ 0.75 | [0.000, 0.683] | holds (20/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₆ ≤ 0.50 | [-1.000, 0.683] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₁ informative (width < 0.25) | [0.058, 0.628] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₂ ≥ 0.50 | [0.356, 0.888] | fails (0/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₃ ≤ 0.75 | [0.000, 0.694] | holds (20/20 seeds) |
| current model, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₆ ≤ 0.50 | [-1.000, 0.694] | fails (0/20 seeds) |
<!-- /generated -->

## 6. Deviations

- TransnetBW's log statistics drop its G = 0 quarter-hours (section 1). The deciding rows have
  none.
- The ID AEP download's end date is exclusive; it was requested to the day after the window so
  that the window's last day is covered. Nothing else about the series was chosen.
- Not a deviation in method, recorded for reproducibility: the 20-seed reading-B grid was computed
  in three chunks of b values (same code, seeds and settings) to save time, and merged into
  `artifacts/bias_regime/reading_b_cells_daily_shares.csv`; the merge checks that every
  (b, seed, functional) appears exactly once.
- Section 7 does not say which model to run at b̂_H; it was run with the current model (no
  near-zero response), as the section describes it.

## 7. Not pre-registered

Reported as extras; none of them changes a verdict.

**Reading B at the b̂_H budgets** (the selected model at section 7's budgets):

<!-- generated:br_section7_reading_b -->
| configuration | budget | reading | interval (median over seeds) | verdict |
|---|---|---|---|---|
| reading B, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₁ informative (width < 0.25) | [0.074, 0.633] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₂ ≥ 0.50 | [0.336, 0.921] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₃ ≤ 0.75 | [0.000, 0.776] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed point = 0.2518 → B = 0.26 | λ₆ ≤ 0.50 | [-1.000, 0.776] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₁ informative (width < 0.25) | [0.035, 0.644] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₂ ≥ 0.50 | [0.291, 0.923] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₃ ≤ 0.75 | [0.000, 0.793] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H trimmed upper CI = 0.2960 → B = 0.30 | λ₆ ≤ 0.50 | [-1.000, 0.793] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₁ informative (width < 0.25) | [0.074, 0.633] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₂ ≥ 0.50 | [0.336, 0.921] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₃ ≤ 0.75 | [0.000, 0.776] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed point = 0.2580 → B = 0.26 | λ₆ ≤ 0.50 | [-1.000, 0.776] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₁ informative (width < 0.25) | [0.026, 0.646] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₂ ≥ 0.50 | [0.278, 0.924] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₃ ≤ 0.75 | [0.000, 0.794] | fails (0/20 seeds) |
| reading B, daily shares, 20 seeds | b_hat_H untrimmed upper CI = 0.3026 → B = 0.31 | λ₆ ≤ 0.50 | [-1.000, 0.794] | fails (0/20 seeds) |
<!-- /generated -->

**Reading A at B_A** (the branch not selected; current model, B_A rounded up to the grid):

<!-- generated:br_reading_a -->
| reading | B = B_A on the 0.01 grid | interval (median over seeds) | verdict |
|---|---|---|---|
| λ₁ informative (width < 0.25) | 0.30 | [0.066, 0.625] | fails (0/20 seeds) |
| λ₂ ≥ 0.50 | 0.30 | [0.362, 0.887] | fails (0/20 seeds) |
| λ₃ ≤ 0.75 | 0.30 | [0.000, 0.694] | holds (20/20 seeds) |
| λ₆ ≤ 0.50 | 0.30 | [-1.000, 0.694] | fails (0/20 seeds) |
<!-- /generated -->

**Experiment 4 against a constant rescaling of F** (`docs/12b_learned_potential_results.md`):

<!-- generated:exp4_naive -->
| unit (all look-alike rows) | σ: F × constant (naive) | σ: L1 | σ: L2 | σ: N1 (appendix) | σ: F |
|---|---|---|---|---|---|
| three-area aggregate | 0.2358 [0.1945, 0.2773] | 0.2354 [0.1944, 0.2773] | 0.2421 [0.2004, 0.2854] | 0.2358 [0.1962, 0.2762] | 0.2370 [0.1953, 0.2790] |
| pooled area rows | 0.4322 [0.3847, 0.4809] | 0.3945 [0.3553, 0.4348] | 0.4005 [0.3625, 0.4384] | 0.4139 [0.3721, 0.4554] | 0.4333 [0.3855, 0.4821] |
<!-- /generated -->

## 8. What this means for the verdicts

**The direct estimator of λ₁ and λ₂** (the band mean of ĉ in `docs/06_exp3_german_application.md`,
`docs/10_posthoc_breakdown_grid.md` and `docs/11b_redispatch_sensitivity_results.md`) is valid only
under the day-ahead-only exposure model; not valid under reading B. Why: λ₁ and λ₂ are the
switched-off share explained by day-ahead exposure, and under reading B part of the gap at negative
day-ahead prices is switch-off in response to intraday prices (the near-zero response shows it exists
at day-ahead prices of zero and above), so the band mean of ĉ mixes both and no longer estimates
λ₁ or λ₂ as defined.

The verdict table in `docs/06b_policy_use_and_data_requirement.md` now follows the branch taken.
The rule attributes the low-price gap to switch-off at day-ahead prices ≥ 0 (reading B), which
the exposure model could not represent, rather than to a larger bias of H; this analysis cannot
exclude that both are present. With the near-zero response
in the fit, the fleet band means λ₁ and λ₂ and the cohort contrast λ₆ lose their pre-registered
readings at the current B; the cohort reading λ₃ keeps its one-sided bound, in every seed. None of
the four readings except λ₃ survives the data-driven budget from Experiment 4 either. The near-zero responses describe behaviour the statutory thresholds cannot
explain, and their cause (intraday trading, direct-marketer rules) is not identified here.

## 9. Not pre-registered: gap split by intraday price

Added after the results above (ported from the audit's `a13` script,
`src/experiments/bias_regime_idaep_split.py`). The deciding rows of section 3 and the p > 20 anchor
rows, split by the sign of the Netztransparenz ID AEP, and by a wind-level proxy (H as a share of its
own maximum). Gap = −mean log(G/H), intervals as in section 1.

<!-- generated:br_idaep_split -->
| rows | cell | QH / days | gap −mean log(G/H) [day-block 95% CI] | 1 − ΣG/ΣH |
|---|---|---|---|---|
| [0, 5], no redispatch | all | 340 / 61 | 0.237 [0.186, 0.291] | 0.182 |
| [0, 5], no redispatch | ID AEP < 0 | 228 / 53 | 0.307 [0.246, 0.370] | 0.226 |
| [0, 5], no redispatch | ID AEP >= 0 | 112 / 39 | 0.094 [0.064, 0.131] | 0.093 |
| [0, 5], no redispatch | ID AEP >= 10 | 49 / 21 | 0.049 [0.024, 0.082] | 0.033 |
| p > 20 anchor, no redispatch | all | 24,800 / 347 | 0.017 [0.015, 0.018] | 0.016 |
| p > 20 anchor, no redispatch | ID AEP < 0 | 251 / 77 | 0.127 [0.101, 0.161] | 0.097 |
| p > 20 anchor, no redispatch | ID AEP >= 0 | 24,549 / 347 | 0.015 [0.014, 0.017] | 0.015 |
| p > 20 anchor, no redispatch, by H / max H | [0.0, 0.3) | 18,989 / 323 | 0.016 [0.014, 0.017] | 0.013 |
| p > 20 anchor, no redispatch, by H / max H | [0.3, 0.5) | 4,824 / 181 | 0.018 [0.014, 0.022] | 0.018 |
| p > 20 anchor, no redispatch, by H / max H | [0.5, 0.7) | 880 / 59 | 0.028 [0.021, 0.036] | 0.028 |
| p > 20 anchor, no redispatch, by H / max H | [0.7, 1.01) | 107 / 9 | 0.047 [0.029, 0.065] | 0.046 |
| [0, 5], no redispatch, by H / max H | ID AEP >= 0, [0.0, 0.5) | 93 / 35 | 0.091 [0.061, 0.127] | 0.094 |
| [0, 5], no redispatch, by H / max H | ID AEP < 0, [0.0, 0.5) | 196 / 50 | 0.330 [0.265, 0.395] | 0.270 |
| [0, 5], no redispatch, by H / max H | ID AEP >= 0, [0.5, 0.7) | 10 / 6 | 0.161 [0.078, 0.248] | 0.138 |
| [0, 5], no redispatch, by H / max H | ID AEP < 0, [0.5, 0.7) | 22 / 5 | 0.183 [0.151, 0.272] | 0.164 |
| [0, 5], no redispatch, by H / max H | ID AEP >= 0, [0.7, 1.01) | 9 / 2 | 0.051 [0.032, 0.074] | 0.050 |
| [0, 5], no redispatch, by H / max H | ID AEP < 0, [0.7, 1.01) | 10 / 3 | 0.117 [0.042, 0.196] | 0.110 |

- In the deciding rows, the gap is 0.307 where ID AEP < 0 and 0.094 [0.064, 0.131] where ID AEP ≥ 0, so a residual gap of 0.094 remains where the intraday price was not negative, 5.7 times the anchor's: the intraday price does not explain the whole low-price gap.
- 251 anchor rows (price > 20, no redispatch; 77 days) have a negative ID AEP, with a gap of 0.127; without them the anchor is 0.015. So intraday-negative rows also sit inside the anchor, and the anchor is not free of the behaviour reading B describes.
- ID AEP is not a market-wide intraday price: it is the volume-weighted price of the last trades of the quarter-hour product up to 500 MW (topped up from the hour product), published the day after delivery. It marks a negative intraday market; it does not show that the plants concerned traded or responded there.
- The split by H / max H is a crude wind-level proxy; the high-wind cells have few days, and the gap in the anchor rises with wind level on its own.
- Written after the decision of section 3; it changes no branch and no verdict.
<!-- /generated -->
