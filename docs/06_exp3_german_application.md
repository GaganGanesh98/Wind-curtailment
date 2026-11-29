# Experiment 3 — German application

**Question.** On real data, which readings hold, and how much bias in H does each survive?

**What was done.**
- 50Hertz + Amprion + TransnetBW, 2025-10-01 to 2026-09-30, award setting `main`, H as the
  potential: identified sets for λ₁–λ₇ on the full window and on each month with a published
  market value and a negative-price quarter-hour.
  The window ends on 2026-09-30 because October 2026 has no published market value. The
  October end date in the caption of figure `02` belongs to the forecast-bias check, not here.
<!-- generated:exp3_window -->
- Window: 2025-10-01 to 2026-09-30 (Berlin dates; the last quarter-hour starts 23:45), 50Hertz + Amprion + TransnetBW: 34,937 quarter-hours, 2,052 with a negative price on 97 event days. Monthly rows: 2025-10, 2026-01, 2026-02, 2026-03, 2026-04, 2026-05, 2026-06, 2026-07, 2026-08, 2026-09. 2025-11 and 2025-12 have a market value but no negative-price quarter-hour, so they have no monthly arm. 2026-10 has 7 negative-price quarter-hours in the panel but no published market value, so it is outside the window.
<!-- /generated -->
- The bias-robust full-window sets for B from 0 to 0.15, and the breakdown point of each reading.
- The monthly verdict per quantity by the rule pre-registered in C0.

**Pre-registrations.** `archive/docs/Q5_preregistration.md` (commit `60efa6e`);
`archive/docs/V0_preregistration.md` (commit `3277ea6`); `archive/docs/C0_preregistration.md`
(commit `a67f69a`).

**Results** (`artifacts/exp3_german_application/results_table.csv`, `breakdown_points.csv`;
λ₅ in GWh):

<!-- generated:exp3_results -->
| quantity | what it is | full-window interval, H, B = 0 | direct estimate: band mean of ĉ [day-block 95% CI], B = 0 (valid only under the day-ahead-only exposure model; not valid under reading B) | quarter-hours / event days | pre-registered reading tested | largest B at which it holds | interval at that B | direct estimate: CI hull over b in [−B, B] at that B (valid only under the day-ahead-only exposure model; not valid under reading B) | breakdown B | informative months, H | monthly verdict (C0 rule) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| λ₁ | fleet switched-off share, price in (−20, −5] €/MWh | [0.300, 0.508] | 0.408 [0.370, 0.444] | 301 / 38 | λ₁ informative (width < 0.25) | 0.03 | [0.279, 0.522] | [0.351, 0.461] | 0.04 | 2/8 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE |
| λ₂ | fleet switched-off share, price ≤ −50 €/MWh | [0.525, 0.860] | 0.687 [0.635, 0.731] | 149 / 12 | λ₂ ≥ 0.50 | 0.05 | [0.501, 0.866] | [0.617, 0.744] | 0.06 | 1/3 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE |
| λ₃ | pre-2016 cohort response | [0.000, 0.579] | — | 1,050 / 60 | λ₃ ≤ 0.75 | 0.15 | [0.000, 0.658] | — | > 0.15 | 0/9 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE |
| λ₄ | merged θ ≡ 0 group (collinear pair) | [0.002, 0.996] | — | 2,052 / 97 | none pre-registered | — | — | — | — | 0/10 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE; WOULD NEED A MORE ACCURATE ESTIMATE: σ ≤ 0.033, within the tested synthetic conditions |
| λ₅ | counterfactual energy, GWh (threshold moved to 0) | [0.0, 533.2] | — | 2,052 / 97 | none pre-registered | — | — | — | — | 0/10 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE; WOULD NEED A MORE ACCURATE ESTIMATE: σ ≤ 0.033, within the tested synthetic conditions |
| λ₆ | cohort contrast λ₃ − λ₄ | [-0.967, 0.398] | — | 1,050 / 60 | λ₆ ≤ 0.50 | 0.03 | [-1.000, 0.485] | — | 0.04 | 0/9 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE |
| λ₇ | one member of the collinear pair | [0.000, 1.000] | — | 2,052 / 97 | none pre-registered | — | — | — | — | 0/10 | NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE |
<!-- /generated -->

Direct estimate (added 29 Nov 2026, `docs/24_audit_fixes.md` section 5; **valid only under the
day-ahead-only exposure model; not valid under reading B**, see
`docs/26_bias_regime_results.md` section 8): for the band means λ₁ and λ₂, the plain mean of ĉ = 1 − G/H over the band's quarter-hours, with a day-block bootstrap
95% CI, and its CI hull over the same bias grid as the identified set. It needs no exposure
model but takes H as unbiased inside the band; it is not an identified set, and it is reported
even where it is tighter.

Readings: λ₁ and λ₂ are the switched-off share of the whole three-area onshore fleet over the
quarter-hours in their price band (`functionals.band_mean`). The reading tested is the V0
threshold, not the B = 0 bound; the largest B at which it holds and the breakdown B refer to
that threshold. Quarter-hours and event days are those behind each quantity in the full window
(`artifacts/exp3_german_application/sample_sizes.csv`). Breakdown points are reported for the
four readings pre-registered in V0.
λ₃'s result is an upper bound of 0.579. The 0.75 in its V0 reading is the pre-registered
threshold at which that reading breaks, not a result.

**Verdicts (quoted).**
- Monthly: "**NOT IDENTIFIABLE WITH TODAY'S BEST PUBLIC ESTIMATE** (7 of 7)."
- Robust readings: "λ₁'s informative full-window reading and λ₆'s one-sided bound survive a
  constant bias of up to 0.03 in the projection, and break at 0.04. λ₂'s lower bound survives up
  to 0.05 and breaks at 0.06. λ₃'s one-sided bound survives the whole tested range."
<!-- generated:posthoc_docs06_line -->
- Post-hoc (22 Nov 2026, `docs/10_posthoc_breakdown_grid.md`): on a 0.0025 bias grid the breakdowns are λ₁ 0.0375, λ₂ 0.0525 and λ₆ 0.0375, so λ₁ and λ₆ hold at the quality-assured bias of 0.0326, with almost no margin. The pre-registered 0.01-grid breakdowns stay the result.
<!-- /generated -->
<!-- generated:h_scale_line -->
- For scale only: H's measured bias on price ≥ 0 quarter-hours is −0.0326 (quality-assured series, Experiment 3 window; operational series −0.0472; against G + R −0.0003); its bias during negative prices is not measured.
<!-- /generated -->

**Figure.** `figures/09_exp3_bias_breakdown.png`.

**Full detail.** `archive/docs/Q5_results.md`, `archive/docs/V_results.md` (V2),
`archive/docs/C1_conclusions_table.md`.
