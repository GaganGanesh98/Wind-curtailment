# Audit fixes (external audit of 29 Nov 2026)

**Status.** Fixes for the audit's findings M3 (redispatch units), H1 (bootstrap seed noise), H2
(ε percentile), H3 (cohort shares), H4 (direct estimator), M6 (RQ1 label) and L4 (ERA5 windows).
Finding C1 (H's bias gradient by price band) is not addressed here.

**What is not changed.** No pre-registered threshold, grid, percentile, seed or artifact. The
pre-registered runs in `artifacts/exp3_german_application/` stay as they are and are the old
column of every table below; every new number is in `artifacts/audit_fixes/`. The verdicts in
`docs/06b_policy_use_and_data_requirement.md` are not restated. No tuning: every setting below is
either the pre-registered one or was fixed by the audit request before any result was seen.
UTC throughout; no shuffling (day and week blocks keep time order within a block).

**Reproduce.** `python -m src.experiments.audit_fixes <part>` for the parts `redispatch`,
`seeds --grid coarse`, `seeds --grid fine`, `summarise-seeds`, `eps-sensitivity`,
`daily-shares`, `direct` and `rq1`; `python -m src.method.cohort_shares_daily` for the daily
shares. Every block below is generated from those artifacts (`src/experiments/audit_fixes_report.py`)
and checked by `tests/test_reported_numbers.py`.

## 1. Redispatch units (audit M3)

`projection_and_redispatch.measure_mw`: a measure that fails the unit check is spread at its
stated energy divided by its actual duration; the old spread (stated mean MW over the whole span)
stays available as `spread="stated_mean"`. Test with a hand-computed measure:
`tests/test_audit_redispatch_units.py`.

<!-- generated:audit_redispatch -->
- Measures failing the unit check: 1,322 of 7,067 renewable reduction measures (`artifacts/available_power_estimate/redispatch_checks.csv`). They are now spread at stated MWh / actual duration; passing measures keep their stated mean MW.

| three-area R energy, GWh | old: stated mean MW | new: energy / duration | change |
|---|---|---|---|
| every measure the reader parses (the audit's total) | 3,208.9 | 2,882.9 | -10.2% |
| Experiment 3 window (Berlin dates) | 1,253.8 | 1,156.3 | -7.8% |

| mask | quarter-hours, old → new | negative-price quarter-hours, old → new | event days, old → new |
|---|---|---|---|
| M0 | 26,141 → 26,174 | 746 → 746 | 51 → 51 |
| M1 | 26,979 → 27,210 | 947 → 980 | 57 → 57 |

| reading | mask | interval at B = 0, old → new | holds at B = 0 | breakdown B | sensitive (docs/11 rule) |
|---|---|---|---|---|---|
| λ₁ informative (width < 0.25) | M0 | [0.3204, 0.5494] → [0.3204, 0.5494] | yes → yes | 0.02 → 0.02 | yes → yes |
| λ₂ ≥ 0.50 | M0 | [0.4920, 0.9090] → [0.4920, 0.9090] | no → no | 0.00 → 0.00 | yes → yes |
| λ₃ ≤ 0.75 | M0 | [0.0000, 0.5839] → [0.0000, 0.5839] | yes → yes | > 0.15 → > 0.15 | no → no |
| λ₆ ≤ 0.50 | M0 | [-1.0000, 0.5508] → [-1.0000, 0.5508] | no → no | 0.00 → 0.00 | yes → yes |
| λ₁ informative (width < 0.25) | M1 | [0.3453, 0.5489] → [0.3444, 0.5494] | yes → yes | 0.05 → 0.05 | yes → yes |
| λ₂ ≥ 0.50 | M1 | [0.5490, 0.9074] → [0.5503, 0.9094] | yes → yes | 0.11 → 0.11 | yes → yes |
| λ₃ ≤ 0.75 | M1 | [0.0000, 0.5976] → [0.0000, 0.5999] | yes → yes | > 0.15 → > 0.15 | no → no |
| λ₆ ≤ 0.50 | M1 | [-0.9979, 0.5620] → [-0.9837, 0.5608] | no → no | 0.00 → 0.00 | yes → yes |

- Verdicts, breakdowns and sensitivity labels under M0 and M1: unchanged.
<!-- /generated -->

Artifacts built from R before this fix used the old spread. For a while two callers were pinned to
`spread="stated_mean"` so their committed artifacts still reproduce: Experiment 4's data loader
(`src/method/learned_potential/data.py`) and figure 01 (`src/figures.py`). The pin is now removed
and the artifacts regenerated (section 9). docs/11b's masked cells still use the old spread.

## 2. Bootstrap seed noise (audit H1)

The pre-registered bootstrap is kept: day blocks, 5,000 draws, the 95th percentile. It is run
over several seeds (`bounds.MC_SEEDS`), each bound and breakdown is reported as the median over
seeds with its range, and the Monte Carlo standard error of that median is reported
(`bounds.mc_summary`; tested in `tests/test_audit_seed_noise.py`). Seed 42's cells equal the
pre-registered cells bit for bit (tested). A breakdown is **stable** only if every seed gives the
same grid step; otherwise it is labelled **seed-unstable**.

<!-- generated:audit_seeds_mc -->
- Seeds: 20 (the pre-registered 42 and 1 to 19), each with the pre-registered 5,000 day-block draws and the 95th percentile. Rows summarised: 412 (functional × side × B on both grids, and ε).
- Largest MC SE of a reported median: 0.0019 (λ₆ upper bound, B = 0.0025, fine grid); below the 0.002 target for 412 of 412 rows.
- Largest single-seed MC sd: 0.0069 (λ₆ upper bound): the Monte Carlo error of a one-seed result such as the pre-registered run.
<!-- /generated -->

<!-- generated:audit_seeds_b0 -->
| quantity, B = 0 | seed 42 (pre-registered) | median over seeds | min–max over seeds (lower / upper) | MC SE of the median (lower / upper) | single-seed MC sd (lower / upper) |
|---|---|---|---|---|---|
| λ₁ | [0.300, 0.508] | [0.300, 0.508] | [0.299, 0.303] / [0.504, 0.509] | 0.0003 / 0.0003 | 0.0009 / 0.0011 |
| λ₂ | [0.525, 0.860] | [0.526, 0.859] | [0.524, 0.531] / [0.854, 0.862] | 0.0005 / 0.0005 | 0.0018 / 0.0019 |
| λ₃ | [0.000, 0.579] | [0.000, 0.578] | [0.000, 0.000] / [0.567, 0.582] | 0.0000 / 0.0010 | 0.0000 / 0.0037 |
| λ₄ | [0.002, 0.996] | [0.002, 0.996] | [0.000, 0.010] / [0.989, 0.998] | 0.0007 / 0.0006 | 0.0024 / 0.0022 |
| λ₆ | [-0.967, 0.398] | [-0.966, 0.396] | [-0.969, -0.956] / [0.375, 0.404] | 0.0009 / 0.0019 | 0.0031 / 0.0069 |
| ε | 0.1126 | 0.1125 | [0.1119, 0.1128] | 0.00006 | 0.00022 |
<!-- /generated -->

<!-- generated:audit_seeds_breakdowns -->
| reading | grid | breakdown, seed 42 | breakdown, median over seeds | range over seeds | distinct values | label | seeds in which it holds at the B the H anchor's bias needs |
|---|---|---|---|---|---|---|---|
| λ₁ informative (width < 0.25) | pre-registered 0.01 | 0.04 | 0.04 | 0.04 to 0.05 | 0.04, 0.05 | seed-unstable | 1 of 20 at B = 0.0400 |
| λ₂ ≥ 0.50 | pre-registered 0.01 | 0.06 | 0.06 | 0.05 to 0.07 | 0.05, 0.06, 0.07 | seed-unstable | 20 of 20 at B = 0.0400 |
| λ₃ ≤ 0.75 | pre-registered 0.01 | > 0.15 | > 0.15 | > 0.15 to > 0.15 | > 0.15 | stable | 20 of 20 at B = 0.0400 |
| λ₆ ≤ 0.50 | pre-registered 0.01 | 0.04 | 0.04 | 0.04 to 0.05 | 0.04, 0.05 | seed-unstable | 3 of 20 at B = 0.0400 |
| λ₁ informative (width < 0.25) | post-hoc 0.0025 (docs/10) | 0.0375 | 0.0375 | 0.0350 to 0.0425 | 0.0350, 0.0375, 0.0400, 0.0425 | seed-unstable | 17 of 20 at B = 0.0350 |
| λ₂ ≥ 0.50 | post-hoc 0.0025 (docs/10) | 0.0525 | 0.0550 | 0.0500 to > 0.06 | 0.0500, 0.0525, 0.0550, 0.0575, 0.0600, > 0.06 | seed-unstable | 20 of 20 at B = 0.0350 |
| λ₃ ≤ 0.75 | post-hoc 0.0025 (docs/10) | > 0.06 | > 0.06 | > 0.06 to > 0.06 | > 0.06 | stable | 20 of 20 at B = 0.0350 |
| λ₆ ≤ 0.50 | post-hoc 0.0025 (docs/10) | 0.0375 | 0.0375 | 0.0350 to 0.0450 | 0.0350, 0.0375, 0.0400, 0.0425, 0.0450 | seed-unstable | 19 of 20 at B = 0.0350 |
<!-- /generated -->

Reading: the pre-registered breakdowns of λ₁, λ₂ and λ₆ are the median over seeds, but none of
the three is stable; each moves by at least one grid step between seeds. docs/10's statement that
λ₁ and λ₆ hold at the H anchor's bias depends on the seed (last column). λ₃'s reading is stable
on both grids.

## 3. ε percentile and block (audit H2): sensitivity only

The pre-registered percentile is unchanged. This table reruns V2 with ε at two higher
percentiles and with ISO-week blocks instead of days. To keep the table free of seed noise, ε at
each b is the median over the same seeds of that percentile (`eps_sensitivity_eps_values.csv`
has the range). It is a sensitivity result and changes no verdict.

<!-- generated:audit_eps_table -->
| reading | bootstrap block | percentile | ε at b = 0 (median over seeds) | interval at B = 0 | holds at B = 0 | breakdown B (0.01 grid) |
|---|---|---|---|---|---|---|
| λ₁ informative (width < 0.25) | day (97 blocks) | 95 (pre-registered) | 0.1125 | [0.300, 0.508] | yes | 0.04 |
| λ₁ informative (width < 0.25) | day (97 blocks) | 97.5 | 0.1145 | [0.292, 0.517] | yes | 0.03 |
| λ₁ informative (width < 0.25) | day (97 blocks) | 99 | 0.1169 | [0.284, 0.528] | yes | 0.01 |
| λ₁ informative (width < 0.25) | week (35 blocks) | 95 | 0.1146 | [0.292, 0.518] | yes | 0.03 |
| λ₁ informative (width < 0.25) | week (35 blocks) | 97.5 | 0.1170 | [0.284, 0.529] | yes | 0.01 |
| λ₁ informative (width < 0.25) | week (35 blocks) | 99 | 0.1199 | [0.275, 0.541] | no | 0.00 |
| λ₂ ≥ 0.50 | day (97 blocks) | 95 (pre-registered) | 0.1125 | [0.526, 0.859] | yes | 0.06 |
| λ₂ ≥ 0.50 | day (97 blocks) | 97.5 | 0.1145 | [0.511, 0.876] | yes | 0.03 |
| λ₂ ≥ 0.50 | day (97 blocks) | 99 | 0.1169 | [0.494, 0.894] | no | 0.00 |
| λ₂ ≥ 0.50 | week (35 blocks) | 95 | 0.1146 | [0.510, 0.876] | yes | 0.03 |
| λ₂ ≥ 0.50 | week (35 blocks) | 97.5 | 0.1170 | [0.493, 0.895] | no | 0.00 |
| λ₂ ≥ 0.50 | week (35 blocks) | 99 | 0.1199 | [0.476, 0.916] | no | 0.00 |
| λ₃ ≤ 0.75 | day (97 blocks) | 95 (pre-registered) | 0.1125 | [0.000, 0.578] | yes | > 0.15 |
| λ₃ ≤ 0.75 | day (97 blocks) | 97.5 | 0.1145 | [0.000, 0.609] | yes | > 0.15 |
| λ₃ ≤ 0.75 | day (97 blocks) | 99 | 0.1169 | [0.000, 0.643] | yes | > 0.15 |
| λ₃ ≤ 0.75 | week (35 blocks) | 95 | 0.1146 | [0.000, 0.610] | yes | > 0.15 |
| λ₃ ≤ 0.75 | week (35 blocks) | 97.5 | 0.1170 | [0.000, 0.645] | yes | > 0.15 |
| λ₃ ≤ 0.75 | week (35 blocks) | 99 | 0.1199 | [0.000, 0.681] | yes | 0.12 |
| λ₆ ≤ 0.50 | day (97 blocks) | 95 (pre-registered) | 0.1125 | [-0.966, 0.396] | yes | 0.04 |
| λ₆ ≤ 0.50 | day (97 blocks) | 97.5 | 0.1145 | [-0.991, 0.454] | yes | 0.02 |
| λ₆ ≤ 0.50 | day (97 blocks) | 99 | 0.1169 | [-1.000, 0.512] | no | 0.00 |
| λ₆ ≤ 0.50 | week (35 blocks) | 95 | 0.1146 | [-0.992, 0.456] | yes | 0.02 |
| λ₆ ≤ 0.50 | week (35 blocks) | 97.5 | 0.1170 | [-1.000, 0.515] | no | 0.00 |
| λ₆ ≤ 0.50 | week (35 blocks) | 99 | 0.1199 | [-1.000, 0.574] | no | 0.00 |
<!-- /generated -->

## 4. Day-varying cohort shares (audit H3)

`src/method/cohort_shares_daily.py`: a unit is present on a Berlin day if it was commissioned on
or before it and not decommissioned by it, including units decommissioned since; its cohort is
`cohort_of(..., as_of=day)`, so support expiry moves units between cohorts on the right date.
Experiment 3's design then weights each quarter-hour by that day's shares, and λ₄ normalises by
that day's group share (`real_panel.load_panel(..., shares="daily")`; the default stays the
pre-registered snapshot). Tests: `tests/test_audit_daily_shares.py`, including the post-Feb-2025
share on two dates against a direct unit-by-unit count, and the snapshot day reproducing the
static shares.

<!-- generated:audit_shares_values -->
| day | post-Feb-2025 cohort, share of three-area capacity | out-of-support cohort, share |
|---|---|---|
| 2025-10-01 | 3.9% | 18.6% |
| 2025-12-31 | 6.4% | 18.0% |
| 2026-01-01 | 6.4% | 20.9% |
| 2026-04-01 | 7.9% | 20.2% |
| 2026-09-30 | 11.8% | 19.0% |
| static snapshot (2026-10-31), the pre-registered run | 12.5% | 18.9% |

- Decommissioned units (status 38) now counted while they operated: 3,168 units, 3,753.1 MW nationally, of which 707 were decommissioned on or after 2025-10-01. Their control area is the federal-state proxy for 2,894 units (3,385.0 MW).
- Temporarily shut down units (status 37, no date), left out as in the snapshot: 87 units, 44.7 MW.
- The 2005 vintage leaves support on 2026-01-01: three-area out-of-support capacity rises by 1,121.9 MW overnight. In the static run it was out of support for the whole window.
<!-- /generated -->

Decommissioned units whose control area came from their federal state, by state (added
29 Nov 2026; `artifacts/audit_fixes/decommissioned_state_proxy_by_state.csv`). A state is flagged as
served by more than one TSO when the register's own grid-connection data put its operating units in
more than one control area. This replaces the ingest's hand-written list of split states, which
missed Nordrhein-Westfalen, Sachsen-Anhalt and Thüringen (`ingest_mastr.split_states`). The table
shows the units before the re-assignment below:

<!-- generated:audit_shares_proxy_by_state -->
| federal state | proxy control area | units | MW | of which decommissioned on or after 2025-10-01: units / MW | control areas of the state's operating units in the register | operating capacity in the proxy's control area | served by more than one TSO |
|---|---|---|---|---|---|---|---|
| Niedersachsen | TenneT | 698 | 983.9 | 154 / 243.8 | 3 (50Hertz, Amprion, TenneT) | 89.0% | **yes** |
| Schleswig-Holstein | TenneT | 525 | 662.4 | 46 / 47.7 | 1 (TenneT) | 100.0% | no |
| Nordrhein-Westfalen | Amprion | 465 | 478.7 | 60 / 60.0 | 2 (Amprion, TenneT) | 79.9% | **yes** |
| Sachsen-Anhalt | 50Hertz | 378 | 441.9 | 101 / 128.2 | 2 (50Hertz, TenneT) | 99.2% | **yes** |
| Brandenburg | 50Hertz | 248 | 267.2 | 38 / 45.5 | 1 (50Hertz) | 100.0% | no |
| Rheinland-Pfalz | Amprion | 110 | 159.8 | 21 / 31.1 | 1 (Amprion) | 100.0% | no |
| Mecklenburg-Vorpommern | 50Hertz | 133 | 117.1 | 34 / 30.1 | 1 (50Hertz) | 100.0% | no |
| Thueringen | 50Hertz | 70 | 92.6 | 16 / 18.6 | 2 (50Hertz, TenneT) | 97.6% | **yes** |
| Sachsen | 50Hertz | 73 | 47.0 | 9 / 5.6 | 1 (50Hertz) | 100.0% | no |
| Baden-Wuerttemberg | TransnetBW | 53 | 46.8 | 7 / 6.0 | 3 (Amprion, TenneT, TransnetBW) | 98.7% | **yes** |
| Hessen | TenneT | 58 | 38.4 | 15 / 11.3 | 2 (Amprion, TenneT) | 85.2% | **yes** |
| Bremen | TenneT | 9 | 17.6 | 6 / 12.0 | 1 (TenneT) | 100.0% | no |
| Saarland | Amprion | 9 | 14.2 | 1 / 2.0 | 1 (Amprion) | 100.0% | no |
| Bayern | TenneT | 56 | 13.5 | 10 / 1.5 | 4 (50Hertz, Amprion, TenneT, TransnetBW) | 89.3% | **yes** |
| Hamburg | 50Hertz | 7 | 3.8 | 3 / 1.8 | 1 (50Hertz) | 100.0% | no |
| Berlin | 50Hertz | 2 | 0.0 | 0 / 0.0 | 1 (50Hertz) | 100.0% | no |
| total |  | 2,894 | 3,385.0 | 521 / 645.4 |  |  |  |

States served by more than one TSO hold 1,778 of these units (2,095.8 MW). Each of them is now split across its state's control areas by the register's capacity shares (table below); the units in the other states keep the proxy, which the register confirms there.
<!-- /generated -->

**Re-assignment of the split-state units (30 Nov 2026).** Each decommissioned unit known only
by a state that the register shows to be served by more than one TSO is now split across that
state's control areas in proportion to the state's register-mapped operating capacity
(`cohort_shares_daily.allocate_by_register`; `artifacts/audit_fixes/decommissioned_state_allocation.csv`).
Units in single-TSO states keep the proxy, which the register confirms there.

<!-- generated:audit_shares_operating_proxy -->
**Operating units on the proxy (30 Nov 2026, second step).** The snapshot itself puts 669 operating units (2,423.2 MW, `artifacts/audit_fixes/cohort_shares_daily_units.csv`, row `35, snapshot state proxy`) on the federal-state proxy, because the register gives them no grid connection.
<!-- /generated -->
They are now
split the same way in the day-varying shares (`control_area_source` = `snapshot state proxy`). The
static snapshot shares (`mastr_cohort_shares.csv`, the pre-registered run) still put them on the proxy,
so on 2026-10-31 the daily shares now differ from the static ones by exactly this re-assignment; each
cohort's four-area total is unchanged (tested). Both groups, split states only:

<!-- generated:audit_shares_state_allocation -->
| units | federal state | control area | register capacity share | MW on the proxy | MW after allocation | change |
|---|---|---|---|---|---|---|
| decommissioned | Baden-Wuerttemberg | Amprion | 0.09% | 0.0 | 0.0 | +0.0 |
| decommissioned | Baden-Wuerttemberg | TenneT | 1.24% | 0.0 | 0.6 | +0.6 |
| decommissioned | Baden-Wuerttemberg | TransnetBW | 98.67% | 46.8 | 46.1 | -0.6 |
| decommissioned | Bayern | 50Hertz | 0.16% | 0.0 | 0.0 | +0.0 |
| decommissioned | Bayern | Amprion | 7.74% | 0.0 | 1.0 | +1.0 |
| decommissioned | Bayern | TenneT | 89.31% | 13.5 | 12.1 | -1.4 |
| decommissioned | Bayern | TransnetBW | 2.79% | 0.0 | 0.4 | +0.4 |
| decommissioned | Hessen | Amprion | 14.83% | 0.0 | 5.7 | +5.7 |
| decommissioned | Hessen | TenneT | 85.17% | 38.4 | 32.7 | -5.7 |
| decommissioned | Niedersachsen | 50Hertz | 0.21% | 0.0 | 2.0 | +2.0 |
| decommissioned | Niedersachsen | Amprion | 10.79% | 0.0 | 106.2 | +106.2 |
| decommissioned | Niedersachsen | TenneT | 89.00% | 983.9 | 875.6 | -108.2 |
| decommissioned | Nordrhein-Westfalen | Amprion | 79.92% | 478.7 | 382.6 | -96.1 |
| decommissioned | Nordrhein-Westfalen | TenneT | 20.08% | 0.0 | 96.1 | +96.1 |
| decommissioned | Sachsen-Anhalt | 50Hertz | 99.23% | 441.9 | 438.5 | -3.4 |
| decommissioned | Sachsen-Anhalt | TenneT | 0.77% | 0.0 | 3.4 | +3.4 |
| decommissioned | Thueringen | 50Hertz | 97.65% | 92.6 | 90.4 | -2.2 |
| decommissioned | Thueringen | TenneT | 2.35% | 0.0 | 2.2 | +2.2 |
| operating | Baden-Wuerttemberg | Amprion | 0.09% | 0.0 | 0.1 | +0.1 |
| operating | Baden-Wuerttemberg | TenneT | 1.24% | 0.0 | 1.8 | +1.8 |
| operating | Baden-Wuerttemberg | TransnetBW | 98.67% | 146.9 | 144.9 | -2.0 |
| operating | Bayern | 50Hertz | 0.16% | 0.0 | 0.1 | +0.1 |
| operating | Bayern | Amprion | 7.74% | 0.0 | 4.3 | +4.3 |
| operating | Bayern | TenneT | 89.31% | 55.8 | 49.8 | -6.0 |
| operating | Bayern | TransnetBW | 2.79% | 0.0 | 1.6 | +1.6 |
| operating | Hessen | Amprion | 14.83% | 0.0 | 16.9 | +16.9 |
| operating | Hessen | TenneT | 85.17% | 114.1 | 97.2 | -16.9 |
| operating | Niedersachsen | 50Hertz | 0.21% | 0.0 | 0.6 | +0.6 |
| operating | Niedersachsen | Amprion | 10.79% | 0.0 | 32.1 | +32.1 |
| operating | Niedersachsen | TenneT | 89.00% | 297.4 | 264.7 | -32.7 |
| operating | Nordrhein-Westfalen | Amprion | 79.92% | 520.9 | 416.3 | -104.6 |
| operating | Nordrhein-Westfalen | TenneT | 20.08% | 0.0 | 104.6 | +104.6 |
| operating | Sachsen-Anhalt | 50Hertz | 99.23% | 176.3 | 175.0 | -1.4 |
| operating | Sachsen-Anhalt | TenneT | 0.77% | 0.0 | 1.4 | +1.4 |
| operating | Thueringen | 50Hertz | 97.65% | 89.0 | 86.9 | -2.1 |
| operating | Thueringen | TenneT | 2.35% | 0.0 | 2.1 | +2.1 |

- Decommissioned units: 1,778 units, 217.7 MW of decommissioned capacity (over the units' whole operating lives; only the days a unit was still operating inside the window enter the shares) changes control area (50Hertz -3.5, Amprion +16.8, TenneT -13.1, TransnetBW -0.2 MW).
- Operating units: 380 units, 165.6 MW of operating capacity (present on every day after commissioning) changes control area (50Hertz -2.7, Amprion -51.1, TenneT +54.3, TransnetBW -0.4 MW).
<!-- /generated -->

How far the day-varying-share results move under both re-assignments together (decommissioned
split-state units and operating units on the proxy; before:
`artifacts/audit_fixes/split_state_old.csv`, read from commit `fd93b0d`; after: the current
artifacts; `src/experiments/split_state_fix.py`):

<!-- generated:split_state_movement -->
| set | functional | before the fix | after | largest bound change |
|---|---|---|---|---|
| B = 0, daily shares, median over 20 seeds (docs/24) | λ₁ | [0.304, 0.506] | [0.304, 0.506] | 0.0000 |
| B = 0, daily shares, median over 20 seeds (docs/24) | λ₂ | [0.530, 0.853] | [0.530, 0.853] | 0.0001 |
| B = 0, daily shares, median over 20 seeds (docs/24) | λ₃ | [0.000, 0.525] | [0.000, 0.525] | 0.0000 |
| B = 0, daily shares, median over 20 seeds (docs/24) | λ₄ | [0.078, 1.000] | [0.077, 1.000] | 0.0009 |
| B = 0, daily shares, median over 20 seeds (docs/24) | λ₆ | [-1.000, 0.267] | [-1.000, 0.267] | 0.0008 |
| reading B, B = 0, median over 20 seeds (docs/26) | λ₁ | [0.278, 0.538] | [0.278, 0.538] | 0.0000 |
| reading B, B = 0, median over 20 seeds (docs/26) | λ₂ | [0.480, 0.907] | [0.480, 0.907] | 0.0000 |
| reading B, B = 0, median over 20 seeds (docs/26) | λ₃ | [0.000, 0.622] | [0.000, 0.622] | 0.0000 |
| reading B, B = 0, median over 20 seeds (docs/26) | λ₄ | [0.000, 1.000] | [0.000, 1.000] | 0.0000 |
| reading B, B = 0, median over 20 seeds (docs/26) | λ₆ | [-1.000, 0.484] | [-1.000, 0.485] | 0.0008 |
| reading B, current B, median over 20 seeds (docs/26) | λ₁ | [0.249, 0.556] | [0.249, 0.556] | 0.0000 |
| reading B, current B, median over 20 seeds (docs/26) | λ₂ | [0.459, 0.910] | [0.459, 0.910] | 0.0000 |
| reading B, current B, median over 20 seeds (docs/26) | λ₃ | [0.000, 0.643] | [0.000, 0.643] | 0.0000 |
| reading B, current B, median over 20 seeds (docs/26) | λ₄ | [0.000, 1.000] | [0.000, 1.000] | 0.0000 |
| reading B, current B, median over 20 seeds (docs/26) | λ₆ | [-1.000, 0.570] | [-1.000, 0.571] | 0.0004 |
| current model, B = 0, median over 20 seeds (docs/26) | λ₁ | [0.304, 0.506] | [0.304, 0.506] | 0.0000 |
| current model, B = 0, median over 20 seeds (docs/26) | λ₂ | [0.530, 0.853] | [0.530, 0.853] | 0.0001 |
| current model, B = 0, median over 20 seeds (docs/26) | λ₃ | [0.000, 0.525] | [0.000, 0.525] | 0.0000 |
| current model, B = 0, median over 20 seeds (docs/26) | λ₄ | [0.078, 1.000] | [0.077, 1.000] | 0.0009 |
| current model, B = 0, median over 20 seeds (docs/26) | λ₆ | [-1.000, 0.267] | [-1.000, 0.267] | 0.0008 |
| current model, current B, median over 20 seeds (docs/26) | λ₁ | [0.275, 0.525] | [0.275, 0.525] | 0.0001 |
| current model, current B, median over 20 seeds (docs/26) | λ₂ | [0.511, 0.858] | [0.511, 0.858] | 0.0001 |
| current model, current B, median over 20 seeds (docs/26) | λ₃ | [0.000, 0.543] | [0.000, 0.543] | 0.0001 |
| current model, current B, median over 20 seeds (docs/26) | λ₄ | [0.000, 1.000] | [0.000, 1.000] | 0.0000 |
| current model, current B, median over 20 seeds (docs/26) | λ₆ | [-1.000, 0.379] | [-1.000, 0.380] | 0.0009 |
<!-- /generated -->

<!-- generated:split_state_note -->
- **Largest change of any interval bound, per functional, over every set above:** λ₁ 0.0001, λ₂ 0.0001, λ₃ 0.0001, λ₄ 0.0009, λ₆ 0.0009.
- **Verdicts at the current B (reading B, 20 seeds): unchanged** (λ₁ fails, λ₂ fails, λ₃ stands, λ₆ fails).
- **Breakdown medians: unchanged.**
- **Breakdown range over seeds changed:** λ₆ range: 0.01 to 0.02 -> 0.00 to 0.02 (lowest seed's breakdown; the median and the verdict are unchanged).
<!-- /generated -->

Experiment 3 at B = 0, old (static) against new (daily, after the re-assignment):

<!-- generated:audit_shares_b0 -->
| functional, B = 0 | old: static shares, seed 42 | new: daily shares, seed 42 | old, median over seeds | new, median over seeds | new, min–max over seeds (lower / upper) |
|---|---|---|---|---|---|
| λ₁ | [0.300, 0.508] | [0.303, 0.507] | [0.300, 0.508] | [0.304, 0.506] | [0.302, 0.306] / [0.504, 0.508] |
| λ₂ | [0.525, 0.860] | [0.529, 0.855] | [0.526, 0.859] | [0.530, 0.853] | [0.527, 0.534] / [0.849, 0.857] |
| λ₃ | [0.000, 0.579] | [0.000, 0.527] | [0.000, 0.578] | [0.000, 0.525] | [0.000, 0.000] / [0.518, 0.531] |
| λ₄ | [0.002, 0.996] | [0.073, 1.000] | [0.002, 0.996] | [0.077, 1.000] | [0.067, 0.088] / [1.000, 1.000] |
| λ₆ | [-0.967, 0.398] | [-1.000, 0.273] | [-0.966, 0.396] | [-1.000, 0.267] | [-1.000, -1.000] / [0.251, 0.282] |
<!-- /generated -->

The bias-robust grid and breakdowns were not rerun with daily shares; the B = 0 sets are what this
section reports.

## 5. Direct estimator (audit H4)

For the band means λ₁ and λ₂: the plain mean of ĉ = 1 − G/H over the band's quarter-hours (the
same quarter-hours the functional averages over), with a day-block bootstrap 95% CI (5,000 draws,
seed 42), and its CI hull over the same bias grid the identified set uses. It needs no exposure
model but takes H as unbiased inside the band, and it is not an identified set. It is now a column
in the generated results tables of `docs/06_exp3_german_application.md`,
`docs/10_posthoc_breakdown_grid.md` and `docs/11b_redispatch_sensitivity_results.md`. It is
reported although it is much tighter.

<!-- generated:audit_direct -->
| functional | quarter-hours / event days | identified set, B = 0 | direct: band mean of ĉ [day-block 95% CI] | width: set / direct CI | pre-registered breakdown B | identified set at that B | direct CI hull over b in [−B, B] |
|---|---|---|---|---|---|---|---|
| λ₁ | 301 / 38 | [0.300, 0.508] | 0.408 [0.370, 0.444] | 0.208 / 0.074 | 0.04 | [0.272, 0.527] | [0.345, 0.466] |
| λ₂ | 149 / 12 | [0.525, 0.860] | 0.687 [0.635, 0.731] | 0.335 / 0.095 | 0.06 | [0.496, 0.867] | [0.613, 0.746] |
<!-- /generated -->

## 6. RQ1 label (audit M6)

The archived RQ1 kill-test bias is onshore + offshore. Every place that quotes it now says so and
gives the onshore-only figure beside it (`tests/test_audit_rq1_label.py`).

<!-- generated:audit_rq1 -->
| scope (DE, 2025-10-01 to 2026-10-28, price < 0) | quarter-hours / event days | mean G − F, MW | mean F, MW | relative bias [day-block 95% CI] |
|---|---|---|---|---|
| onshore + offshore | 2,059 / 99 | -1,684.4 | 18,579.6 | -9.1% [-13.2, -4.8] |
| onshore only | 2,059 / 99 | -1,619.5 | 15,901.2 | -10.2% [-13.9, -6.4] |
<!-- /generated -->

## 7. ERA5 download windows (audit L4)

See `docs/27_era5_download_windows_note.md`. The untracked scripts are kept and not committed.

## 8. Tests

The two bit-for-bit tests the audit saw fail on Linux by one ulp pass unchanged on this machine and
were not loosened. New tests: `tests/test_audit_redispatch_units.py`,
`tests/test_audit_seed_noise.py`, `tests/test_audit_daily_shares.py`,
`tests/test_audit_direct_estimator.py`, `tests/test_audit_rq1_label.py`,
`tests/test_spread_correction.py`, `tests/test_split_state_fix.py`.

## 9. Legacy-spread pin removed (claude/52 item 1)

The pin of section 1 (commit `13ab804`) is reverted. Experiment 4, figure 01, Q0b's gap shares and
verdicts, the `G + R` row of `h_anchor_by_series.csv` and the redispatch share of H quoted in
`docs/07_limitations_and_future_work.md` are regenerated with the corrected spread. The legacy
values below are read from the artifacts as committed at `4663507`, the last commit before the
regeneration (`artifacts/audit_fixes/spread_correction_old.csv`,
`src/experiments/spread_correction.py`). The corrected values are read from the current artifacts.

The Q0b verdicts are unchanged. Every Experiment 4 criterion is unchanged too (S1 passes, S2 and S3
fail, S2 still selects L2). So are the bias-regime verdicts at the current B: the b̂_H budget's CI
upper rounds up one step higher, but every reading tested at it still fails or holds as before. The
CNN's selected architecture changed (`docs/12b_learned_potential_results.md`, appendix). Figure 01's
PNG is byte-identical, because the redispatch column in its data file is not plotted.

<!-- generated:spread_correction_exp4_note -->
- **Clean set.** Removing the pin made 34 more area quarter-hours clean (50Hertz, evaluation window +33, Amprion, history +1): renewable reduction measures that fail the unit check and state zero energy no longer count as redispatch. Everything downstream of the clean set was refitted (domain classifier, L1, L2, N1, scoring, b̂_H, the Experiment 3 arm).
<!-- /generated -->

<!-- generated:spread_correction_cnn_note -->
- **Architecture choice is not stable.** Correcting 34 redispatch quarter-hours changed every selection loss by 6–19% (6.6% to 18.7%, all lower) and flipped the chosen architecture from 2 × 16 to 3 × 32, so the CNN's architecture choice is not stable. 3 × 32 is the upper corner of the selection grid, so the selection is still at a grid edge, now the opposite one. The grid is not widened and the CNN is not refitted: it is an appendix model.
<!-- /generated -->

**Q0b and the H anchors**

<!-- generated:spread_correction_q0b -->
| quantity | legacy spread (pinned) | corrected spread | file, row |
|---|---|---|---|
| Q0b D, 50Hertz+Amprion+TransnetBW | 0.2893 | 0.2919 | `adds_back_verdicts.csv`, series = quality-assured, area = 50Hertz+Amprion+TransnetBW |
| Q0b D, 50Hertz | 0.2866 | 0.2906 | `adds_back_verdicts.csv`, series = quality-assured, area = 50Hertz |
| Q0b D, Amprion | 0.2944 | 0.2946 | `adds_back_verdicts.csv`, series = quality-assured, area = Amprion |
| Q0b D, TransnetBW | 0.2861 | 0.2869 | `adds_back_verdicts.csv`, series = quality-assured, area = TransnetBW |
| Q0b D, TenneT | 0.3106 | 0.3136 | `adds_back_verdicts.csv`, series = quality-assured, area = TenneT |
| Q0b verdict, 50Hertz+Amprion+TransnetBW | ADDS BACK | ADDS BACK | `adds_back_verdicts.csv`, series = quality-assured, area = 50Hertz+Amprion+TransnetBW |
| Q0b verdict, TenneT | ADDS BACK | ADDS BACK | `adds_back_verdicts.csv`, series = quality-assured, area = TenneT |
| gap share of H at price < 0, aggregate | 0.3107 | 0.3145 | `gap_shares.csv`, series = quality-assured, area = 50Hertz+Amprion+TransnetBW, estimator = H, set = price < 0 |
| redispatch share of H at price < 0, aggregate (docs/07) | 3.38% | 3.00% | `gap_shares.csv`, series = quality-assured, area = 50Hertz+Amprion+TransnetBW, estimator = H, set = price < 0 |
| bias of H against G + R, price ≥ 0 | -0.0003 | -0.0013 | `h_anchor_by_series.csv`, anchor = H, G+R, series = quality-assured, sample = price >= 0 |
<!-- /generated -->

**Experiment 4 and the b̂_H budgets**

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
