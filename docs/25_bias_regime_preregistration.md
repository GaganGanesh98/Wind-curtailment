# Pre-registration: H's bias by price regime (audit-triggered, 29 Nov 2026)

**Status.** Pre-registration only. No number in this document was computed for it; every number
quoted below comes from the external audit (`audit_tmp/AUDIT_REPORT.md` in the main checkout,
finding C1) or from committed artifacts, and is cited as such. Written at commit `7ab48a3`,
after `docs/24_audit_fixes.md`. Nothing is run until this document is committed.

**Label: AUDIT-TRIGGERED, NOT BLIND.** The pattern this analysis tests was seen before it was
pre-registered. Its results are to be read as a confirmatory check of a known pattern with
fixed rules, not as an independent discovery.

## 1. Why

Experiment 3's bias budget B is anchored on H's bias at day-ahead price ≥ 0: mean log(G/H)
= −0.0326 on the quality-assured series, Experiment 3 window, three-area aggregate
(`artifacts/available_power_estimate/h_anchor_by_series.csv`). Under the exposure model nobody
has a statutory reason to switch off at price ≥ 0, so that is where H is compared with G.

The audit (C1) found that the energy-weighted gap 1 − ΣG/ΣH rises steadily as price falls
(three areas, Experiment 3 window, all rows):

| day-ahead price, €/MWh | 1 − ΣG/ΣH (audit) |
|---|---|
| > 40 | 0.025 [0.022, 0.028] |
| 20–40 | 0.079 |
| 10–20 | 0.087 |
| 5–10 | 0.097 |
| 0–5 | 0.145 [0.126, 0.167] (1,190 QH, 135 days; mean log(G/H) −0.195) |
| < 0 | 0.345 |

In rows with no renewable redispatch the audit reports 0.182 at 0–5 and 0.016 above 20. The
audit also states that the −0.0326 anchor comes almost entirely from quarter-hours above
20 €/MWh. If the 0–5 band carries a gap three to five times the anchor, the breakdown points of
Experiment 3 (`docs/06_exp3_german_application.md`, `docs/24_audit_fixes.md` section 2) are
measured against the wrong bias.

## 2. Two readings

- **(A) H is more biased at low prices.** H overstates available power by more at low prices
  than the p > 20 anchor says, for reasons unrelated to switch-off (for example the projection's
  calibration or its weather inputs at low-wind, low-price hours). Then the correct budget is
  larger than the current one.
- **(B) Plants switch off at day-ahead prices ≥ 0.** Plants respond to something the exposure
  model does not contain: negative intraday prices, direct-marketer contracts or optimisation
  rules, or switch-off decided on expected rather than realised day-ahead prices. Then G is
  genuinely below available power at 0–5 €/MWh, H may be accurate, and the model is
  misspecified rather than the budget too small.

The two readings imply different repairs. This analysis decides between them where the data
allow it, and says so where they do not.

## 3. Data and samples (fixed)

- Window: Experiment 3's, Berlin dates 2025-10-01 to 2026-09-30, UTC quarter-hours.
- Series: G = SMARD onshore actual, H = quality-assured Online-Hochrechnung, F = SMARD day-ahead
  onshore forecast, price = day-ahead 15-minute price. The quarter-hours are Experiment 3's kept
  set (`real_panel.load_panel(THREE_AREA, "H")["keep"]`: all of G, F, H finite, F and H > 0).
- Units: 50Hertz, Amprion, TransnetBW separately, and their aggregate (sums). The aggregate
  decides; the areas are reported. TenneT stays excluded, as in every projection aggregate.
- Redispatch: R as `projection_and_redispatch.redispatch_qh` with its default energy spread
  (docs/24 section 1).
  - **all rows**: every kept quarter-hour;
  - **no-redispatch rows**: for an area, R = 0 in that area; for the aggregate, R = 0 in all
    three areas (the M0 mask, `bias_robust.redispatch_keep(panel, "M0")`).
- Price bands, €/MWh, intervals fixed now: > 40; (20, 40]; (10, 20]; (5, 10]; [0, 5]; < 0.
  The **p > 20 anchor** is the union of the first two bands, (20, ∞).

## 4. Planned analysis

**4.1 Bias by band.** Per unit, per sample (all rows, no-redispatch rows) and per band:
n quarter-hours, n days, mean log(G/H) and 1 − ΣG/ΣH, each with a day-block bootstrap 95% CI
(days resampled with replacement, 5,000 draws, percentiles 2.5 and 97.5). Because of audit H1,
the bootstrap is run over the 20 seeds of `bounds.MC_SEEDS`; each CI bound is the median over
seeds, and the min–max over seeds is reported beside it. The decision quantity is the **gap**
g = −mean log(G/H) (the log scale on which B is defined); 1 − ΣG/ΣH is reported, not used.

**4.2 Intraday check.** Whether the [0, 5] day-ahead quarter-hours in the aggregate's
no-redispatch rows coincide with negative intraday prices.
- First step, before any data is read: check whether a public, free, quarter-hourly German
  intraday price series covers the window (candidates: an index published by Netztransparenz
  for the balancing-energy price; EPEX data is not free). The outcome of that search is written
  into the results document whatever it is.
- If one exists: the share of those quarter-hours whose intraday price is < 0, with the same
  day-block bootstrap. **"Most"** means a share > 0.50 (the point estimate; the CI is
  reported).
- If none exists: say so, and the check is dropped. The decision rule's last branch then applies.

## 5. Decision rule (fixed now)

Evaluated on the **three-area aggregate, no-redispatch rows**. Let g₀₋₅ be the point estimate
of the [0, 5] band's gap and [a_lo, a_hi] the 95% CI of the p > 20 anchor's gap in the same
rows. "Within" means g₀₋₅ ≤ a_hi; "larger" means g₀₋₅ > a_hi. (A gap below the anchor's CI
calls for no larger budget and is treated as within.)

1. **g₀₋₅ within the anchor's CI** → the current B and the current verdicts stand. Reported as
   "the low-price band does not show a larger bias of H".
2. **Larger, and intraday prices not negative in most of those quarter-hours** → **reading A.**
   Set B_A = the upper bound of the [0, 5] band's gap CI (no-redispatch rows, aggregate). Re-run
   V2 (section 6) and report each reading at B_A.
3. **Larger, and intraday prices negative in most of those quarter-hours** → **reading B.** Add
   a near-zero response to the fit (section 6) and re-run.
4. **Larger, and no public intraday data** → report **both** A and B as in 2 and 3. Every
   Experiment 3 verdict is then stated as "conditional on reading": the verdict under A, the
   verdict under B, and whether they agree.

If the seed medians and individual seeds put g₀₋₅ on different sides of a_hi, the branch is
taken from the medians and labelled seed-unstable.

## 6. Re-runs

Configuration for every re-run: docs/24's, i.e. day-varying cohort shares
(`load_panel(..., shares="daily")`), the 20 seeds with each bound and breakdown reported as the
median over seeds and its range, breakdowns labelled stable or seed-unstable. The pre-registered
configuration (static shares, seed 42) is reported beside it. Readings and thresholds are V0's
(λ₁ width < 0.25, λ₂ ≥ 0.50, λ₃ ≤ 0.75, λ₆ ≤ 0.50), unchanged.

- **Reading A.** The V2 b grid keeps its 0.01 step and is extended symmetrically, if needed, to
  the smallest multiple of 0.01 at or above B_A. The hull S_B and the readings are formed exactly
  as in V2. Reported: each reading's interval and whether it holds at B = B_A, and its breakdown
  on the extended grid.
- **Reading B.** The fit additionally takes the kept quarter-hours with price in [0, 20] (the
  bands [0, 5], (5, 10], (10, 20]). For them a fleet-level near-zero response adds three columns
  to X, one per band, each with weight 1 on that band's rows and 0 elsewhere, bounded to [0, 1],
  and constrained non-increasing in price ([0, 5] ≥ (5, 10] ≥ (10, 20]). It is not tied to any
  cohort's statutory threshold, and it does not enter rows with price < 0 or > 20. Rows above
  20 stay out of the fit; they are the anchor. ε is formed by the pre-registered rule over the
  enlarged row set. B stays the current anchor's. Reported: the near-zero responses' identified
  sets, λ₁–λ₇ at B = 0, and the V2 readings and breakdowns.

## 7. Secondary, data-driven budget

Experiment 4's descriptive bias of H at negative prices, b̂_H = mean log(H/Â), three-area
aggregate (`artifacts/exp4_learned_potential/bias_budget.csv`, `docs/12b_learned_potential_results.md`):
trimmed (primary) +0.2518 [+0.2073, +0.2960]; untrimmed +0.2580 [+0.2124, +0.3026]. It failed
Experiment 4's S2 gate, so it is a secondary bound, not a replacement for B. Reported: which
V0 readings hold at B = 0.2518 and at B = 0.2960 (trimmed point and upper CI bound; the untrimmed
values beside them), with the grid extended as in section 6. This is reported in every branch of
section 5.

## 8. Reported regardless of outcome

- The full section 4.1 table: every unit, both samples, every band, both statistics, with CIs
  and seed ranges, including the bands and areas that do not enter the decision.
- The outcome of the intraday-data search and, if run, the intraday share with its CI.
- Which branch of section 5 was taken, with the numbers that decided it.
- The re-run results of section 6 for the branch taken, and section 7's results.
- Every Experiment 3 verdict before and after, side by side, including those that do not change.

## 9. What does not change after results are seen

The bands, samples, statistic, bootstrap, the 0.50 intraday threshold, the "within" definition,
the branch rule, the B_A definition, the near-zero design, the grid step and the V0 readings
are fixed by this document. None is changed after any result of this analysis is seen. A
deviation forced by the data (for example a band with no quarter-hours) is recorded as a
deviation with its reason, not folded into the rule.
