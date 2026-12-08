# Limitations and future work

**Limitations**
<!-- generated:h_limitations -->
- **H is not ground truth.** It behaves as if market curtailment is added back (available-power
  estimate), but not every projected-minus-observed difference is voluntary curtailment, and its
  σ = 0.061 (quality-assured series; operational 0.066) is a lower bound on its error.
- **The bias of H at negative prices cannot be measured.** It was measured at positive prices
  only (−0.0326, quality-assured; operational −0.0472); experiment 3 therefore reports how much bias
  each reading survives, not whether it holds.
<!-- /generated -->
<!-- generated:redispatch_caveats -->
- **The redispatch series mixes in solar and offshore.** R is every renewable reduction measure in the
  Netztransparenz export; in the three areas 62% of its energy is distribution-cluster aggregates (which
  carry solar), 27% offshore wind parks and 11% substations (`artifacts/available_power_estimate/redispatch_checks.csv`).
  Q0b's and the kill test's redispatch controls therefore over-subtract, which makes their conclusions
  conservative, and the 3.00% redispatch share of H at negative prices is an upper bound that
  includes non-wind. Open: 1,322 of 7,067 renewable reduction measures fail the check that mean MW times
  duration equals the stated MWh (more than 2% apart).
<!-- /generated -->
<!-- generated:rd_docs07_line -->
- **Sensitive to redispatch** (`docs/11b_redispatch_sensitivity_results.md`, pre-registered rule): λ₁ (M0, M1), λ₂ (M0, M1), λ₆ (M0, M1). Masking removes 54% to 64% of the negative-price quarter-hours, so this is a sensitivity result and the headline verdicts stand.
<!-- /generated -->
- **TenneT is excluded** from every projection aggregate (supervisor minute T-D(vii)); the real
  data cover three of the four control areas.
- **Synthetic results hold on the tested grid only** (σ and b as listed in experiments 1 and 2).
  "σ\* ≥ 0.35" is a lower bound, not a value.
- **The ε-set is not a confidence set.** The identified set is ε-relaxed: ε is the 95th
  percentile of the residual norm over event-day bootstrap draws, and its coverage is
  established empirically on the synthetic grid only. It carries no formal confidence level.
- **V1's pass where B ≥ |b\*| at σ = 0 holds largely by construction.** With no noise and a
  constant bias inside the budget, the true potential is one of the scaled potentials the hull
  takes, so that pass checks the implementation rather than the method's power.
- **The bias model is a constant multiplicative factor.** The bias-robust set covers H scaled by
  exp(b) for one b at a time; a bias that varies with price depth, time or wind level is not
  covered.
- **The synthetic-to-real gap is unexplained.** Real data are far less informative than the
  synthetic cells at the same noise level; an exploratory diagnostic did not explain it
  (`archive/docs/Q6_results.md`).

<!-- generated:exp4_limitations -->
- **Experiment 4 rests on assumption A1:** conditional on the price-free inputs, available power does not depend on the price. It cannot be proven from data; the look-alike check and the overlap report are the only evidence offered.
- **Overlap is incomplete in 50Hertz:** only 74.6% of its negative-price quarter-hours have a clean look-alike, because the clean-set rule (no renewable redispatch) removes sunny middays there.
- **The sunny-day look-alike set is thin:** 7 days at the three-area aggregate, so the learned potential is barely checked under the conditions where negative prices occur.
- **N1's validation curves are unstable** in 15 of 16 fits, so its early-stopping epoch is driven largely by noise in the validation loss.
<!-- /generated -->

**Future work**
- Estimate the bias of H per day from the law's no-exposure quarter-hours (the cancelled Phase K
  idea; its first gate failed, `archive/docs/K_results.md`).
- Validate against ground truth where unit-level availability is published (AEMO, ERCOT).
<!-- generated:exp4_future_work -->
- Finer price-free weather inputs (for example station wind or numerical weather fields) for the learned potential, judged against the σ target: its aggregate look-alike σ would need to fall from about 0.235 to about 0.140 before H's bias at negative prices can be bounded.
<!-- /generated -->
