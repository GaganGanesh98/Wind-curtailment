# Experiment 3 in use: policy questions and data requirement

Derived from stored artifacts only, nothing re-fitted (`src/experiments/exp3_policy_use.py`).
Sources: `artifacts/exp3_data_requirement.parquet` and `artifacts/exp3_policy_use.parquet`,
built from `artifacts/exp1_known_truth_validation/noise_dial_summary.csv`,
`artifacts/exp3_german_application/bias_robust_full_window_cells.csv`, `breakdown_points.csv`,
`results_table.csv`, `artifacts/available_power_estimate/error_anchors.csv` and
`data/reference/eeg_negative_price_rules.csv`. Figure `figures/13_data_requirement.png`.

## Data requirement

<!-- generated:exp3_data_requirement -->
| quantity | highest informative σ (synthetic, best case) | H's measured σ | largest informative B on real data | breakdown B (V0 reading) | accuracy needed |
|---|---|---|---|---|---|
| λ₁ | ≥ 0.35 (top of grid) | 0.061 | 0.03 | 0.04 (informative) | its reading (informative) needs a bias below 0.04; its range stays narrow for a bias up to 0.03 |
| λ₂ | ≥ 0.35 (top of grid) | 0.061 | range not narrow on real data at B = 0 | 0.06 (lower bound at least 0.5) | its reading (lower bound at least 0.5) needs a bias below 0.06 |
| λ₃ | ≤ 0.12 | 0.061 | range not narrow on real data at B = 0 | > 0.15 (upper bound at most 0.75) | its reading (upper bound at most 0.75) survives every tested bias (> 0.15); a narrow range needs σ ≤ 0.12 (synthetic, best case) |
| λ₄ | ≤ 0.033 | 0.061 | range not narrow on real data at B = 0 | no reading | a narrow range needs σ ≤ 0.033 (synthetic, best case) |
| λ₅ | ≤ 0.033 | 0.061 | range not narrow on real data at B = 0 | no reading | a narrow range needs σ ≤ 0.033 (synthetic, best case) |
| λ₆ | ≤ 0.066 | 0.061 | range not narrow on real data at B = 0 | 0.04 (upper bound at most 0.5) | its reading (upper bound at most 0.5) needs a bias below 0.04; a narrow range needs σ ≤ 0.066 (synthetic, best case) |
| λ₇ | not identifiable with perfect data | 0.061 | not identifiable with perfect data | no reading | not identifiable with perfect data |
<!-- /generated -->

- σ is the highest noise level on the Experiment 1 grid at which the quantity is informative in
  at least half the synthetic cells, the rule behind the σ ≤ 0.033 of `docs/06_exp3_german_application.md`. It is a best
  case, not a guarantee: real data are far less informative than the synthetic cells at the
  same noise level, and the gap is unexplained (`docs/07_limitations_and_future_work.md`).
- B is the largest bias allowance at which the real-data range is still informative (width
  below a quarter of its widest possible range). The breakdown B is the smallest allowance at
  which the pre-registered reading fails. The reading names the V0 threshold, not the result.
- H's measured σ and bias are the quality-assured series on the Experiment 3 window, from
  positive-price quarter-hours. Its bias during negative prices is not measured.

## Verdicts (29 Nov 2026, after the bias-regime analysis)

This table replaces the verdict column of the policy-use table below. It applies the decision rule
pre-registered in `docs/25_bias_regime_preregistration.md` mechanically
(`docs/26_bias_regime_results.md`): H's gap at day-ahead prices of 0 to 5 €/MWh is larger than the
anchor allows, and the intraday price is negative in most of those quarter-hours, so the rule
selects reading B. The fit then carries a near-zero response at prices ≥ 0, and every claim is
tested at the current B (the first 0.01 allowance at or above H's measured bias), with day-varying
cohort shares and bounds taken as the median over 20 bootstrap seeds (`docs/24_audit_fixes.md`).

- **stands**: the reading holds at that B under the selected reading.
- **fails**: it does not.
- **conditional on reading**: reserved for the rule's fourth branch (no intraday data), which was
  not reached; no claim carries it.

A breakdown point is seed-stable only if all 20 seeds give the same grid step. The last column is
the secondary, data-driven budget from Experiment 4's b̂_H (pre-registered section 7, current
model, not the selected reading); it does not change the verdict.

<!-- generated:br_verdicts_06b -->
| claim | pre-registered reading | verdict | B tested at | interval at that B (median over seeds) | breakdown B (range over seeds) | breakdown seed-stable | before docs/26 (pre-registered V2, seed 42) | data-driven B from Experiment 4's b̂_H (secondary, current model) |
|---|---|---|---|---|---|---|---|---|
| λ₁ | λ₁ informative (width < 0.25) | **fails** | 0.04 (H anchor absolute bias 0.0326; reading B model) | [0.249, 0.556], 0/20 seeds | 0.00 (0.00 to 0.00) | yes | fails (breakdown 0.04) | fails at 0.26; fails at 0.30 |
| λ₂ | λ₂ ≥ 0.50 | **fails** | 0.04 (H anchor absolute bias 0.0326; reading B model) | [0.459, 0.910], 0/20 seeds | 0.00 (0.00 to 0.00) | yes | stands (breakdown 0.06) | fails at 0.26; fails at 0.30 |
| λ₃ | λ₃ ≤ 0.75 | **stands** | 0.04 (H anchor absolute bias 0.0326; reading B model) | [0.000, 0.643], 20/20 seeds | > 0.15 (> 0.15 to > 0.15) | yes | stands (breakdown > 0.15) | holds at 0.26; holds at 0.30 |
| λ₆ | λ₆ ≤ 0.50 | **fails** | 0.04 (H anchor absolute bias 0.0326; reading B model) | [-1.000, 0.570], 0/20 seeds | 0.01 (0.01 to 0.02) | no (seed-unstable) | fails (breakdown 0.04) | fails at 0.26; fails at 0.30 |
| λ₄ | no reading | not identifiable | — | — | — | — | not identifiable | — |
| λ₅ | no reading | not identifiable | — | — | — | — | not identifiable | — |
| λ₇ | no reading | not identifiable | — | — | — | — | not identifiable | — |
| post-Feb-2025 cohort | no reading | not identifiable | — | — | — | — | not identifiable | — |
<!-- /generated -->

## Policy use (ranges and data requirement; verdict column superseded by the table above)


<!-- generated:exp3_policy_use -->
| quantity | policy question | EEG cohort(s) (rule rows) | current range, full window, B = 0 | verdict | data requirement |
|---|---|---|---|---|---|
| λ₁ | At moderately negative prices (−20 to −5 €/MWh), what share of the whole onshore fleet's potential is switched off? | all cohorts (R01, R02, R04, R07, R09, R10, R12) | [0.300, 0.508] | fragile (breakdown 0.04) | its reading (informative) needs a bias below 0.04; its range stays narrow for a bias up to 0.03 |
| λ₂ | At deeply negative prices (−50 €/MWh or lower), what share of the whole onshore fleet's potential is switched off? | all cohorts (R01, R02, R04, R07, R09, R10, R12) | [0.525, 0.860] | robust (breakdown 0.06) | its reading (lower bound at least 0.5) needs a bias below 0.06 |
| λ₃ | Do plants commissioned before 2016, which no negative-price rule reaches, switch off? | pre2016_in_support_no_s51 (R01) | [0.000, 0.579] | robust (breakdown > 0.15) | its reading (upper bound at most 0.75) survives every tested bias (> 0.15); a narrow range needs σ ≤ 0.12 (synthetic, best case) |
| λ₄ | Do plants that earn nothing at any negative price (out of support, or under the post-February-2025 rule) switch off, taken together? | out_of_support+post_feb2025_qh (R01, R09) | [0.002, 0.996] | not identifiable | a narrow range needs σ ≤ 0.033 (synthetic, best case) |
| λ₅ | How much more energy would the 2023 to February 2025 cohort hold back if it lost support at every negative price? | wind2023_feb2025_staircase (R07) | [0.0, 533.2] GWh | not identifiable | a narrow range needs σ ≤ 0.033 (synthetic, best case) |
| λ₆ | Do the pre-2016 plants respond differently from the plants that earn nothing at any negative price? | pre2016_in_support_no_s51+out_of_support+post_feb2025_qh (R01, R09) | [-0.967, 0.398] | fragile (breakdown 0.04) | its reading (upper bound at most 0.5) needs a bias below 0.04; a narrow range needs σ ≤ 0.066 (synthetic, best case) |
| λ₇ | Do out-of-support plants switch off, on their own? | out_of_support (R01) | [0.000, 1.000] | not identifiable | not identifiable with perfect data |
| post-Feb-2025 cohort | Do plants under the post-February-2025 rule, which lose support in every negative quarter-hour, switch off? | post_feb2025_qh (R09) | none | not identifiable | No quantity identifies this cohort. It is exactly collinear with out_of_support on the real window (same exposure in every quarter-hour) and enters only λ₄, merged with it, which has no reading. |
<!-- /generated -->

The verdict column of this table is the pre-registered V2 result before docs/26. Verdicts came from each reading's breakdown point against H's measured bias, not from the
informativeness rule, so a one-sided bound can be robust while the full range is wide (λ₂).

<!-- generated:posthoc_06b_line -->
Post-hoc (`docs/10_posthoc_breakdown_grid.md`): on a finer bias grid λ₁ and λ₆ hold at H's measured bias of 0.0326, with almost no margin. The verdicts above are those of the pre-registered 0.01 grid and stay as they are.
<!-- /generated -->

<!-- generated:policy_verdict_rule -->
A verdict is robust when the reading still holds at B = 0.04, the first tested allowance at or above H's measured bias of 0.0326 (quality-assured series), fragile when it breaks at or below that, and not identifiable when the quantity has no reading.
<!-- /generated -->

EEG rule rows referred to above, with the rule table's legal source column:

<!-- generated:exp3_policy_rules -->
| rule | commissioned | trigger | legal source (legal_basis column) |
|---|---|---|---|
| R01 | … to 2015-12-31 | none - section 51 not applicable | Section 24(3) no. 1 EEG 2014 (in force 1 Aug 2014 - 31 Dec 2016, BGBl. I 2014 S. 1066) excludes installations commissioned before 1 Jan 2016. Continued by section 100(1) EEG 2017 as enacted by Art. 1 EEAusG, G. v. 13.10.2016, BGBl. I S. 2258. |
| R02 | 2016-01-01 to 2020-12-31 | >=6 consecutive hours | Section 24(1) EEG 2014, 'Verringerung der Foerderung bei negativen Preisen' (in force 1 Aug 2014 - 31 Dec 2016, BGBl. I 2014 S. 1066): six consecutive negative hours on the EPEX Spot SE hourly contracts for the DE/AT price zone. Exemptions in section 24(3) no. 2 (wind below 3 MW), with section 32(1) sentence 1 EEG 2014 for aggregation. Renumbered to section 51 EEG from 1 Jan 2017 with the same six-hour trigger, and retained for these installations by the EEG 2021 transitional provision. |
| R04 | 2021-01-01 to 2022-12-31 | >=4 consecutive hours | Section 51(1) EEG 2021 in the version in force 1 Jan 2021 - 31 Dec 2022 (Art. 1 EEG2021-EG, G. v. 21.12.2020, BGBl. I S. 3138); exemption in section 51(2) no. 1. |
| R07 | 2023-01-01 to 2025-02-24 | >=2 consecutive hours (applies in calendar year 2026) | Section 51(1) no. 3 EEG 2023 in the version in force 1 Jan 2023 - 24 Feb 2025. Keyed to the CALENDAR YEAR in which the spot price is negative, not to the installation's commissioning year: section 51(1) reads 'Wenn der Spotmarktpreis [im Jahr X] ... negativ ist', so the year qualifies the price condition. The commissioning date decides only WHICH VERSION of section 51 applies (section 100(46) EEG 2023). THIS IS THE STEP IN FORCE FOR THIS COHORT FROM 1 JAN 2026, I.E. INSIDE THE KILL-TEST SAMPLE. |
| R09 | 2025-02-25 to … | any quarter-hour with a negative spot price | Section 51(1) EEG 2023 as amended by Art. 4 EnWGEUVAendG, G. v. 21.02.2025, BGBl. 2025 I Nr. 51, in force 25 Feb 2025. Also applies where the anzulegender Wert was set in a tender with a bid date from 25 Feb 2025. |
| R10 | 2025-02-25 to … | exempt until the end of the calendar year in which a smart metering system is installed | Section 51(2) sentence 1 no. 1 EEG 2023. Installation size is determined by applying section 24 (aggregation of installations). |
| R12 | … to … | exempt (versions in force before 25 Feb 2025) | Section 24(3) no. 3 EEG 2014 exempts 'Demonstrationsprojekte'. From 1 Jan 2017 the exemption is recast as pilot wind: section 51(3) nos. 3-4 EEG 2017, section 51(2) nos. 2-3 EEG 2021 and EEG 2023 pre-2025 (pilot wind onshore per section 3 no. 37(b) EEG, pilot wind offshore per section 3 no. 6 WindSeeG). No such exemption appears in the version in force from 25 Feb 2025. |
<!-- /generated -->
