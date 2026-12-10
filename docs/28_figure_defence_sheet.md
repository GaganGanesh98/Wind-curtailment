# Figure defence sheet

Status: a study and viva aid, written 10 Dec 2026. It adds no result. Every number is copied
from the figure's own `figures/NN_*_data.csv` (named per figure, with the row) or from the
artifact its caption names. This file is not in the number checker's `ACTIVE_DOCS`, so re-check
a number against its CSV before quoting it in the thesis.

For each figure: **what it shows**, **the maths**, **the uncertainty drawn**, **why this chart**,
**numbers to know**, and **questions to expect**, with short answers.

---

## Part A. Five building blocks used by almost every figure

**A1. The symbols.**
- G: metered onshore wind output (MW, quarter-hourly).
- H: the TSOs' quality-assured Online-Hochrechnung. This is the projection of what the fleet
  could have produced, used as the *potential* (available power).
- F: the TSOs' day-ahead wind forecast.
- R: renewable redispatch, meaning output the grid operator ordered down for grid reasons.
  It is not price-driven, so it is removed.
- ĉ_t = 1 − G_t / H_t: the share of the potential not produced in quarter-hour t.
- θ_k,t: the §51 EEG threshold for cohort k. Plain language: the price below which that plant
  group loses its market premium, so switching off becomes rational. Exposure
  s_k,t = 1[price_t < θ_k,t].

**A2. The day-block (event-day) bootstrap. This is the "deviation" behind every error bar.**
- Every 95% interval in figures 02, 03, 15, 16 and 19 is a **percentile bootstrap interval**:
  resample whole Berlin-local days with replacement, 5,000 draws, seed 42, and take the 2.5th
  and 97.5th percentiles of the statistic over the draws (`src/method/day_bootstrap.py`,
  `N_BOOT = 5000`, `SEED = 42`, `ci95`). For figure 02, see
  `archive/docs/04_rq1_killtest_note_v3.md`, line 59.
- **Why whole days and not quarter-hours.** Quarter-hours in one day share the weather and the
  price path, so they are strongly autocorrelated. Resampling single quarter-hours would treat
  96 correlated values as 96 independent ones, and the intervals would be far too narrow. The
  day is the smallest block that is roughly independent of the next. The effective sample size
  is therefore the **number of event days**, not the number of quarter-hours. This is why each
  figure states n_days.
- **Why percentile and not ±1.96·SE.** The statistics are ratios and log-ratios on few days
  (12 days in the ≤ −50 band). Their sampling distributions are skewed, and the percentile
  interval can be asymmetric (see figure 02's ≤ −50 row). A ±SE bar would force symmetry.
- **Ratios are bootstrapped as a ratio of resampled sums**, not as a mean of per-day ratios.
  For example, gap share = Σ(P − G − R) / ΣP is recomputed on each draw
  (`src/method/available_power.py`, `gap_share`). This weights each quarter-hour by its
  potential, so near-zero-output hours cannot blow the ratio up.
- **Figure 19 only**: each interval bound is the **median over 20 bootstrap seeds**. The seed
  noise found in the audit (docs/24) is removed this way.

**A3. Why log ratios for bias and error (figures 15, 16, 19).**
- Bias b is multiplicative: the potential is wrong by a factor exp(b). Then log(G/H) is additive
  and symmetric. A 5% over- and under-estimate have the same size, and the mean is (to first
  order) the relative bias. σ is the standard deviation of log(G/Â) over quarter-hours: a
  relative error, comparable across areas of different size.

**A4. The identified set is not a confidence interval.** This is the most important distinction
in the thesis.
- An identified set [min λ′r, max λ′r] is the range of values consistent with the data and the
  rules: ‖X r − ĉ‖ ≤ ε, 0 ≤ r ≤ 1, monotone in depth and run length (`docs/02_method.md`,
  step 3). Even with infinite data it would not shrink to a point if the data cannot separate
  the cohorts. That is *partial identification* (Manski).
- Sampling noise enters through ε. ε is the 95th percentile of the residual norm over 5,000
  event-day bootstrap draws. So the set is widened to cover sampling noise at about the 95%
  level.
- **Informative** = width below a quarter of the logically possible width (1 for a share, 2 for
  a difference): the 0.25 / 0.5 lines in figures 07 and 09.
- **Bias-robust set** (step 5) = the hull of the identified sets computed with H scaled by
  exp(b) for every b on a 0.01 grid with |b| ≤ B. **Breakdown point** = the smallest B at which
  a pre-registered reading stops holding.

**A5. The colour and marker scheme.** Okabe–Ito colour-blind-safe palette throughout
(`src/figures.py`, `_style`). Redundant markers are used where lines overlap (figure 06,
λ₄/λ₅), so nothing depends on colour alone.

---

## Part B. Figure by figure

### Figure 01. Motivation: one event day (2026-04-05, Easter Sunday)

- **Shows.** F, G and H for onshore wind (three areas) across one day, with the day-ahead price
  on a second axis and negative-price quarter-hours shaded.
- **Maths.** None. Raw series, GW = MW / 1000. The day is rank 1 by total negative-quarter-hour
  forecast error in `archive/results/02_worst_days_de.csv` (column `rank_by_total_error`).
- **Uncertainty.** None drawn. One day, illustrative.
- **Why this chart.** A time series is the only way to show the *mechanism*: price drops below
  zero, G falls away from H while F does not anticipate it. The twin axis is used because price
  (€/MWh) and power (GW) have different units. The zero-price line is drawn so the reader can
  see where the price crosses zero.
- **Numbers.** 96 quarter-hours, 69 with a negative price, minimum price −114.53 €/MWh
  (`figures/01_motivation_event_day_data.csv`, all rows; column `price_eur_mwh`). The day
  carries 24.8% of all negative-quarter-hour forecast error (caption, from `02_worst_days_de.csv`,
  column `share_of_total_negative_qh_error`).
- **Expect.**
  - *"Isn't this cherry-picked?"* Yes, deliberately, and the caption says so: it is the worst
    day, chosen by a stated rule, to show the mechanism. Figures 02 and 03 give the averages.
  - *"Twin axes can mislead."* The two scales are not aligned to suggest a correlation. The
    price is a grey dashed line, and only its sign matters (zero line).
  - *"Why does H follow G more closely than F?"* H is computed after the fact from measured
    plants, so it partly sees the switch-off. That is the bias problem studied from figure 08 on.

### Figure 02. Motivation: forecast error by negative price band (Germany)

- **Shows.** Mean of e = G − F (MW) per negative price band, with 95% intervals.
- **Maths.** ē_band = (1/n) Σ_t∈band (G_t − F_t). Bands: (−5, 0), (−20, −5], (−50, −20], ≤ −50.
- **Uncertainty.** Event-day bootstrap, percentile 95%, 5,000 draws (A2).
- **Why this chart.** Dot with whisker (point estimate with an interval), not a bar. A bar's
  length implies an amount accumulated from zero, and a bar hides the asymmetric interval.
  Bands are ordered by depth, so the trend reads left to right.
- **Numbers** (`figures/02_motivation_forecast_bias_by_band_data.csv`): ≤ −50: −7,641.2 MW
  [−13,686.3, −2,415.5], 149 quarter-hours on 12 days; (−5, 0): −976.9 MW [−1,623.2, −344.6],
  1,461 quarter-hours on 99 days.
- **Expect.**
  - *"Why is the deepest band's interval so wide?"* Only 12 event days. The effective n is the
    days, and one day can move the mean a lot.
  - *"Is this curtailment?"* No. It is a forecast-versus-output gap. The caption says it is not
    a causal measure of voluntary curtailment. This motivated the switch from forecast error to
    partial identification.
  - *"Different window?"* Yes. This is the forecast-bias check (to 2026-10-28, all four areas),
    not Experiment 3's window.

### Figure 03. The available-power gap by band, H and F

- **Shows.** The share of the potential not produced once redispatch is removed,
  (P − G − R) / P, per negative band and for price ≥ 0, with P = H or P = F.
- **Maths.** gap share = Σ(P − G − R) / ΣP over the band's quarter-hours (a ratio of sums;
  `src/method/available_power.py`, `gap_share`).
- **Uncertainty.** Event-day bootstrap of the ratio of sums, 95% percentile.
- **Why this chart.** Dot-and-whisker, H and F side by side per band, so the estimator effect
  and the price effect can be read in one view. The price ≥ 0 reference sits behind a dotted
  separator: it is the *no-curtailment* baseline, and should be near zero if the estimator is
  unbiased.
- **Numbers** (`figures/03_available_power_gap_by_band_data.csv`): H, ≤ −50: 0.690
  [0.597, 0.738]; H, price ≥ 0: 0.023 [0.019, 0.027]; F, price ≥ 0: −0.009 [−0.020, 0.002].
- **Expect.**
  - *"Why is H's gap bigger than F's?"* They are two different estimates of the potential,
    and F is much noisier (σ 0.18 against H's 0.061; figure 06 anchors, `docs/03_available_power_estimate.md`). The thesis
    uses H because it is the more accurate one at price ≥ 0, not because its gap is larger. Do
    not offer a mechanism for the difference beyond that: none was tested.
  - *"H is not zero at price ≥ 0, so is it biased?"* Yes, by about 2 to 3%. That measured bias,
    0.0326 in log terms, is the dotted scale line in figures 09 and 13.

### Figure 04. Experiment 1: coverage of the known truth

- **Shows.** For synthetic data where the true λ is known: the share of (cell, functional)
  pairs whose identified set contains the truth, per setting.
- **Maths.** coverage = n_covered / n_scored, with covered = 1[lo ≤ λ_true ≤ hi]. Cells: 2
  cohort configurations × 3 censoring rates × 3 γ × 3 response shapes = 54 per seed
  (`docs/04_exp1_known_truth_validation.md`).
- **Uncertainty.** None drawn. Coverage is a count over a fixed design, not an estimate from a
  sample of days.
- **Why this chart.** Dot plot on a horizontal coverage axis with the pre-registered 95% target
  as a dashed line. Each setting is one row, so ten settings can be compared without a legend.
- **Numbers** (`figures/04_exp1_coverage_data.csv`): exact potential 1,127/1,127 = 1.000;
  estimated potential 378/378 = 1.000; AR(1) noise at σ = 0.18: 0.984.
- **Expect.**
  - *"100% coverage means the sets are too wide."* Coverage alone cannot show that, which is why
    width is reported separately (figures 05 and 07). Sets built to cover at 95% are expected to
    over-cover when the sampling noise is small.
  - *"Why 1,127 and not 162 × 7 = 1,134?"* One cell (seed 47, split cohorts, censoring rate
    0.4, γ = 1.0) had an infeasible programme: no response vector met the constraints within ε,
    so its 7 functionals have no set to score (`exact_potential_cells.csv`, `feasible` = false,
    `status_lo` = infeasible_below_within_row_floor). It is excluded, not counted as covered.
  - *"Why does AR(1) noise drop coverage?"* Autocorrelated error does not average out over a
    band, so it behaves partly like a bias. That leads into Experiment 2.

### Figure 05. Experiment 1: set width, exact against estimated potential

- **Shows.** The median identified-set width per functional, with the exact potential and with
  an estimated (cross-fitted stage A) potential. Log y-axis.
- **Maths.** width = hi − lo, median over cells (exact: seed 45).
- **Uncertainty.** None drawn (a median over a design).
- **Why this chart.** Grouped bars, because the quantity is a width (an amount from zero), so a
  bar is honest here. A **log scale is required**: exact-potential widths are about 10⁻⁶ and
  estimated widths 0.1 to 1. On a linear axis the exact bars would be invisible. λ₅ is left out
  because it is in GWh, not a share.
- **Numbers** (`figures/05_exp1_exact_vs_estimated_potential_data.csv`): λ₁ 7.0 × 10⁻⁷ against
  0.096; λ₇ 0.467 against 1.000.
- **Expect.**
  - *"10⁻⁶ is not a real width."* Correct. It is solver tolerance: with an exact potential, λ₁–λ₆
    are point-identified. λ₇ is not, even then (0.467), because it is one member of an exactly
    collinear pair. That is identification failure, not noise.

### Figure 06. Experiment 1: share of cells informative against noise σ

- **Shows.** For each functional, the share of the 54 cells whose set is informative, against
  i.i.d. log-noise σ in the potential. Vertical lines: H's σ and F's σ.
- **Maths.** Potential × exp(e), e ~ N(0, σ²) i.i.d. σ ∈ {0, 0.033, 0.066, 0.12, 0.18, 0.25,
  0.35}. share = n_informative / 54.
- **Uncertainty.** None drawn (fixed design of 54 cells).
- **Why this chart.** Lines with markers over an ordered numeric x (σ). λ₄ and λ₅ coincide, so
  they get distinct markers and a small horizontal offset. The anchors turn "noise" into "H"
  and "F", the series the thesis actually uses.
- **Numbers** (`figures/06_exp1_noise_dial_data.csv`): at σ = 0.066, λ₁ 54/54 informative and
  λ₄ 24/54; at σ = 0.35, λ₂ 41/54; λ₇ is 18/54 even at σ = 0. Anchors: H 0.066 (operational
  series; quality-assured 0.061), F 0.181 (columns `anchor_h_sigma`, `anchor_t_sigma`).
- **Expect.**
  - *"Why i.i.d. noise?"* It is the best case. Real errors are autocorrelated, which is why the
    AR(1) arm and Experiment 2's bias dial exist.
  - *"Is σ of H measured at negative prices?"* No. It is measured at price ≥ 0. It is a lower
    bound for negative prices, and the caption says so.

### Figure 07. Experiment 1: width against noise, median and interquartile range

- **Shows.** The median set width (line) and IQR across the 54 cells (band) against σ. Left:
  fleet functionals; right: cohort functionals. Log y-axis. Dashed: the 0.25 informative limit.
- **Maths.** Median and 25th/75th percentiles of width across cells at each σ.
- **Uncertainty.** **The band is an IQR, a spread across synthetic designs. It is not a
  confidence interval.** Say this clearly, because it is the one band in the thesis that is not
  a 95% interval.
- **Why this chart.** Line plus ribbon shows the centre and the spread together over an ordered
  x. IQR instead of min–max because a few degenerate cells would dominate a min–max band. Two
  panels because the fleet widths are about ten times smaller than the cohort widths.
- **Numbers** (`figures/07_exp1_width_vs_noise_data.csv`, σ = 0.066): λ₁ median 0.017
  [IQR 0.013, 0.029]; λ₄ 0.280 [0.110, 0.343]; λ₇ 0.777.
- **Expect.**
  - *"Why the IQR and not ±SD?"* Widths are bounded at 0 and right-skewed across cells. The IQR
    is robust and does not go negative.

### Figure 08. Experiment 2: coverage under bias

- **Shows.** Left: coverage of the plain set when the potential carries a constant
  multiplicative bias b, at σ = 0, 0.066 and 0.18. Right: coverage of the bias-robust set for
  budgets B = 0, 0.05, 0.1 against the true b.
- **Maths.** Potential × exp(b) (× noise). Bias-robust set = hull over |b′| ≤ B (A4).
  coverage = n_covered / n_scored.
- **Uncertainty.** None drawn (design counts).
- **Why this chart.** Coverage against the true bias, one line per noise level or budget, with
  the 95% target. The shape answers the question directly: plain sets cover only at b = 0, and
  the robust set covers whenever |b| ≤ B.
- **Numbers** (`figures/08_exp2_coverage_under_bias_data.csv`): plain set, σ = 0, b = −0.047:
  126/378 = 0.333; robust set, B = 0.05, b = −0.047: 324/324 = 1.000; B = 0.05, b = 0.1:
  140/324 = 0.432.
- **Expect.**
  - *"Why does more noise (σ = 0.18) give better coverage under bias?"* Noise inflates ε, which
    widens the sets, so they happen to cover. That is not robustness. It is the reason a
    separate bias budget is needed.
  - *"Why 324 on the right and 378 on the left?"* λ₅ is left out of the robust arm, as
    pre-registered: 54 × 6 = 324.

### Figure 09. Experiment 3: bias-robust interval and breakdown, German data

- **Shows.** For λ₁, λ₂, λ₃ and λ₆: the bias-robust full-window interval (shaded) against the
  budget B, the bound each reading needs (dashed), the breakdown B (vertical line), and H's
  measured |bias| at price ≥ 0 for scale (dotted).
- **Maths.** A4, steps 3 to 6, on 2,052 negative-price quarter-hours on 97 event days
  (50Hertz + Amprion + TransnetBW, 2025-10-01 to 2026-09-30).
- **Uncertainty.** The shaded region is an identified set widened for sampling noise through ε
  and for bias through the hull. It is not a bootstrap CI of a point estimate.
- **Why this chart.** A ribbon over B shows how fast each conclusion erodes as you allow more
  bias. The breakdown is where the ribbon crosses the dashed requirement. One panel per
  functional, because each has its own reading.
- **Numbers** (`figures/09_exp3_bias_breakdown_data.csv`): λ₁ at B = 0: [0.300, 0.508], width
  0.208; breakdown 0.04. λ₂ at B = 0: [0.525, 0.860]; at B = 0.05: lower bound 0.501, still
  ≥ 0.5; breakdown 0.06. H's |bias| at price ≥ 0: 0.0326 (column `abs_bias_h_positive_prices`).
- **Expect.**
  - *"The breakdown (0.04) is barely above the measured bias (0.0326). Is that robust?"* Only
    just. On the finer 0.0025 grid the λ₁ breakdown is 0.0375 (`docs/10_posthoc_breakdown_grid.md`). And H's bias
    *at negative prices* is not measured. See figure 19 and reading B, under which λ₁ and λ₂ do
    not hold even at B = 0 (`docs/26_bias_regime_results.md`, section 4).
  - *"Why a constant bias?"* It is the simplest structured alternative and it is pre-registered
    (V0). A bias that varies with price is exactly what docs/25–26 tested afterwards.

### Figure 13. The accuracy each quantity needs

- **Shows.** Left: the highest σ at which a quantity is informative in at least half the
  synthetic cells, against H's σ. Right: the breakdown B on real data, against H's |bias|.
  Arrows mark values at or beyond the grid edge.
- **Maths.** Left: max σ with share_informative ≥ 0.5 (from figure 06). Right: breakdown_B
  (from figure 09).
- **Uncertainty.** None drawn. Grid values: the true threshold lies between grid points.
- **Why this chart.** Horizontal bars, one row per quantity, so long labels fit and the "need"
  can be compared with "what H delivers" (the dashed lines). Bars are acceptable because
  σ and B are tolerances measured from zero. Arrows and labels are used instead of fake bar
  lengths where the value is off the grid.
- **Numbers** (`figures/13_data_requirement_data.csv`): λ₁ σ ≥ 0.35 (top of grid), breakdown
  0.04; λ₄ needs σ ≤ 0.033 against H's 0.061; λ₇ is not identifiable with perfect data.
- **Expect.**
  - *"Synthetic σ does not transfer to real data."* Agreed, and the caption says so: it is a best
    case, not a guarantee.

### Figure 14. Experiment 4: CNN (N1) loss curves

- **Shows.** Importance-weighted pinball loss per epoch, training (dashed) against validation
  (solid), for the 4 selection fits and the 12 monthly folds. The vertical line marks the epoch
  kept by early stopping.
- **Maths.** Pinball (quantile) loss L_τ(y, ŷ) = max(τ(y − ŷ), (τ − 1)(y − ŷ)), weighted by
  importance weights w = p / (1 − p) from the domain classifier, clipped at the 99th percentile
  (`learned_potential/domain.py`, line 58, which also multiplies by n_clean / n_target). Validation = the last 28 days of each training span.
- **Uncertainty.** None. A diagnostic.
- **Why this chart.** Small multiples (one panel per fit) on a shared style are the standard way
  to show training behaviour across many fits.
- **Numbers.** The selection chose **3 layers × 32 channels** after the redispatch correction
  (`docs/12b_learned_potential_results.md`, line 291; every monthly fold in `figures/14_exp4_n1_loss_curves_data.csv` has
  layers = 3, channels = 32). All 16 fits are "unstable" under the docs/12b rule.
- **Expect.**
  - *"Why keep a model that is unstable?"* It is reported as a negative result and moved to the
    appendix. Nothing was retuned.
  - **Correction made on 10 Dec 2026:** the caption said "the chosen 2 × 16 configuration". That
    was the choice before the redispatch correction. The caption now says 3 × 32.

### Figure 15. Experiment 4: error of each potential on look-alike quarter-hours

- **Shows.** For F, H, L1, L2 (LightGBM, L2 importance-weighted) and N1 (CNN): σ of
  log(G/Â) (left) and mean of log(G/Â) (right), on clean quarter-hours that look like
  negative-price ones. Dashed: the S2 tolerance ±0.02.
- **Maths.** σ = sd_t log(G_t/Â_t), bias = mean_t log(G_t/Â_t), over the look-alike set.
- **Uncertainty.** Event-day bootstrap 95% intervals for both σ and bias.
- **Why this chart.** Dot-and-whisker per model, because these are estimates with intervals,
  and the S2 criterion is a tolerance band around zero, drawn as two dashed lines.
- **Numbers** (`figures/15_exp4_lookalike_error_data.csv`, three-area aggregate): H σ 0.071
  [0.056, 0.087] against L2 σ 0.241 [0.199, 0.283]; H bias −0.043 [−0.052, −0.036];
  L2 bias −0.012 [−0.047, 0.021], 2,433 quarter-hours on 206 days.
- **Expect.**
  - *"So the learned models lose to H?"* Yes, on σ, by about a factor of three. They are less
    biased, but their intervals are too wide to pass S2 (it needs the whole interval inside
    ±0.02). The conclusion is that they are no better than F times a constant (commit e276247).

### Figure 16. Experiment 4: H's corrected bias at negative prices (descriptive)

- **Shows.** b̂_H = mean log(H/Â) − L2's look-alike bias, per area, pooled and aggregate.
  Filled: trimmed to target quarter-hours with overlap; open: untrimmed.
- **Maths.** b̂_H = mean_target log(H/Â) − mean_lookalike log(G/Â_L2). Trimming keeps target
  quarter-hours with domain score p ≤ 0.99.
- **Uncertainty.** Event-day bootstrap, 5,000 draws each for the target and look-alike sets.
- **Why this chart.** Dot-and-whisker with filled and open markers, so the primary estimate and
  the sensitivity are side by side without a second panel.
- **Numbers** (`figures/16_exp4_bias_descriptive_data.csv`): aggregate, trimmed 0.269
  [0.213, 0.326]; 50Hertz trimmed 0.349 [0.267, 0.438], keeping 74.6% of target quarter-hours.
- **Expect.**
  - *"0.27 is far above every breakdown. Doesn't that kill the results?"* It is descriptive,
    because S2 failed. And it cannot separate "H adds back more than was curtailed" from "Â
    falls short at negative prices", which is stated in the caption.

### Figure 17. Experiment 4: overlap of the domain classifier

- **Shows.** The histogram of the classifier score p (probability a quarter-hour is in the
  negative-price target set, from price-free inputs), for clean against target quarter-hours,
  per area. Bins of 0.02. Dotted line at p = 0.99.
- **Maths.** Cross-fitted classifier; shares within each set (count / set size).
- **Uncertainty.** None. A distribution.
- **Why this chart.** Histograms of **shares, not counts**, because clean outnumbers target by
  about 12 to 1 (50Hertz: 25,250 against 2,052). With counts, the target set would be invisible.
  Overlap is a question about the support of two distributions, so a histogram is the direct
  view.
- **Numbers** (computed from `figures/17_exp4_overlap_data.csv`, last bin p ∈ [0.98, 1.0]):
  target share 0.378 in 50Hertz, 0.200 in Amprion, 0.111 in TransnetBW. Clean share is about
  0.001 or less in every area.
- **Expect.**
  - *"What does poor overlap mean?"* For target quarter-hours beyond p = 0.99, no clean
    quarter-hour looks like them, so any learned potential is extrapolating there. That is why
    figure 16's primary arm trims them.

### Figure 18. Post-hoc audit of Hirth (2026)

- **Shows.** For each claim of Hirth (2026) that maps onto an identified set: our range at B = 0
  (thick bar), at the comparison bias B = 0.035 (thin bar), and Hirth's value (diamond). Grey
  means not decidable (width ≥ 0.25).
- **Maths.** The same identified sets (A4) evaluated on Hirth's price bands, headline
  ĉ = 1 − G/H, unweighted.
- **Uncertainty.** As in figure 09: identified ranges, not CIs.
- **Why this chart.** A forest-style plot (one row per claim, horizontal interval, external
  value as a marker) is the standard layout for checking many published numbers against
  intervals.
- **Numbers** (`figures/18_hirth_audit_data.csv`): H23, curtailment rate: Hirth 0.25, ours
  [0.309, 0.403] at B = 0, verdict outside; H24, response rate: Hirth 0.37, ours [0.384, 0.501]
  at B = 0, outside; at B = 0.035 [0.354, 0.526], supported. Both on 97 event days.
- **Expect.**
  - *"Is this like for like?"* No. Hirth covers onshore and offshore wind in all of Germany,
    hourly, January to October 2026. Ours covers onshore in three areas, 15-minute. This is the
    reason for the open question to him (8 Dec draft).

### Figure 19. H's gap to G by day-ahead price band (bias regime)

- **Shows.** gap = −mean log(G/H) per price band, from > 40 €/MWh down to < 0, per area and
  aggregate; all rows and rows with no redispatch. The dotted line is the aggregate's p > 20
  anchor.
- **Maths.** gap_band = −(1/n) Σ log(G_t/H_t). TransnetBW drops its 864 quarter-hours with
  G = 0, where the log is undefined.
- **Uncertainty.** Event-day bootstrap 95%, each bound the median over 20 seeds.
- **Why this chart.** Dot-and-whisker against ordered price bands, so a monotone trend is
  visible. Both samples (all rows / no redispatch) are drawn so the reader can see that
  redispatch does not explain the rise.
- **Numbers** (`figures/19_bias_regime_gap_by_band_data.csv`, aggregate, all rows): > 40:
  0.022 [0.020, 0.024]; [0, 5]: 0.195 [0.170, 0.224]; < 0: 0.481 [0.426, 0.538].
- **Expect.**
  - *"The gap is already 0.195 at prices of 0 to 5 €/MWh, where §51 does not bite. Why?"* Either
    plants respond to a price other than the day-ahead one, or H is biased in this regime. In
    most of those quarter-hours the intraday price (ID AEP) was negative, so the pre-registered
    rule chose reading B: a fleet response is also allowed at day-ahead prices in [0, 20]
    (`docs/26_bias_regime_results.md`, sections 2 to 4). Under reading B, λ₁ and λ₂ fail even at B = 0.
  - **Be ready to say this plainly:** figures 09 and 13 are the result under the day-ahead-only
    exposure model. Figure 19 is the evidence that this model is too simple.

---

## Part C. Three general questions

1. *"Why no p-values?"* The thesis reports intervals and pre-registered decision rules
   (readings and breakdowns), not null-hypothesis tests. Where a comparison is made, it is
   "interval inside / outside a threshold".
2. *"Why day blocks and not longer blocks?"* Day blocks are pre-registered. Docs/24 reports
   how ε and the breakdowns move with other block choices and percentiles (audit fix H2,
   commit 7a164c2). Read that table before the meeting.
3. *"How do you know nothing leaks?"* Experiment 4 uses rolling monthly folds with a 7-day
   embargo (`EMBARGO_DAYS = 7`, `src/method/learned_potential/config.py`, line 16) and price-free inputs for the classifier. Experiments 1 to 3
   fit no predictive model on the test data.

---

## Part D. New this week: leave-one-event-day-out check (post-hoc, not pre-registered)

**Question.** Figure 01 shows one day (2026-04-05) carrying 24.8% of all negative-quarter-hour
forecast error. Does any single event day drive the band results of figure 03?

**Method.** The statistic is figure 03's own: gap share = Σ(H − G − R) / ΣH, three-area aggregate,
quality-assured H, same window as figure 03 (99 event days). Recompute it with each event day of
the band left out in turn. Jackknife standard error: SE_J = √((n − 1)/n · Σ(θ₍ᵢ₎ − θ̄)²). The
full-sample values reproduce `artifacts/available_power_estimate/gap_shares.csv` exactly (the
script asserts it). Code: `src/experiments/posthoc_day_influence.py`. Output:
`artifacts/posthoc_day_influence/gap_share_leave_one_day_out.csv` and `.png`.

**Results** (`artifacts/posthoc_day_influence/gap_share_leave_one_day_out.csv`, one row per set):

| set | days | full | range, one day left out | largest single-day shift (day) | without 2026-04-05 | jackknife SE | committed 95% bootstrap CI |
|---|---|---|---|---|---|---|---|
| price < 0 | 99 | 0.315 | [0.306, 0.326] | +0.011 (2025-10-04) | 0.306 | 0.023 | [0.273, 0.358] |
| (−5, 0) | 99 | 0.250 | [0.246, 0.258] | +0.007 (2025-10-04) | 0.252 | 0.015 | [0.223, 0.282] |
| (−20, −5] | 38 | 0.406 | [0.379, 0.418] | −0.027 (2026-09-05) | 0.407 | 0.034 | [0.340, 0.459] |
| (−50, −20] | 20 | 0.547 | [0.527, 0.558] | −0.020 (2026-06-13) | 0.539 | 0.027 | [0.479, 0.582] |
| ≤ −50 | 12 | 0.690 | [0.662, 0.702] | −0.028 (2026-04-06) | 0.674 | 0.035 | [0.597, 0.738] |

**Reading.**
- No single event day moves any band's gap share by more than 0.028, and every leave-one-out
  value stays inside the committed bootstrap interval. The band ordering (deeper price, larger
  gap) holds with any one day removed.
- Easter Sunday is the largest *forecast-error* day, but it is not the most influential day for
  the gap share. Removing it lowers the all-negative value from 0.315 to 0.306.
- Two resampling methods agree. 1.96 × SE_J gives ±0.045 for price < 0 and ±0.068 for ≤ −50.
  The bootstrap half-widths are 0.043 and 0.070. This supports the day-block bootstrap as the
  uncertainty used throughout.

**Limits.** Post-hoc, run after the results were known, so it is a robustness check, not a test.
It covers figure 03's descriptive gap share, not the identified sets λ₁ and λ₂. A leave-one-day-out
check of the sets needs ε re-estimated 97 times per set and was not run. The window is figure 03's
(to 2026-10-28), not Experiment 3's.
