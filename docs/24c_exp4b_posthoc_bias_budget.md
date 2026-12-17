# Post-hoc: what Experiment 4b implies for the bias allowance B

**Status: post-hoc and exploratory, 17 Dec 2026. Not pre-registered.** It was asked for after
Experiment 4b's result was known. S2 is still a fail, the ±0.02 tolerance is unchanged, and
`docs/24b_exp4b_hybrid_potential_results.md` still stands.

**Departure from the plan.** `docs/24_exp4b_hybrid_potential_preregistration.md` says that if S2
fails, b̂_H and B̂ are not computed and no reading is compared with them. This note does both. It can
show how sensitive the conclusions are. It cannot be cited as the calibration of H that S2 was meant
to license.

Code: `src/experiments/exp4b_posthoc_budget.py`. Outputs: `artifacts/exp4b_posthoc_budget/`. The
tables are generated from those files.

## Result

H is the grid operators' projection of available wind power, and b̂_H is its estimated bias in
negative-price quarter-hours. The estimate is **+0.0488, 95% interval [+0.0194, +0.0785]** (log
scale; `bias_budget.csv`, model H1, three-area aggregate, trimmed): H is about 5% too high. The
current allowance, B = 0.035, lies inside this interval but below the estimate.

| conclusion (pre-registered model) | lower end, B = 0.02 | estimate, B = 0.05 | upper end, B = 0.08 |
|---|---|---|---|
| λ₃ ≤ 0.75 | survives | survives | survives |
| Hirth's 25% curtailment rate is outside our range, unweighted | survives | survives | survives, by 0.002 |
| the same, weighted | survives | survives | **fails**: 25% is inside |
| λ₂ ≥ 0.50 | survives | survives, by 0.001 | **fails** |
| λ₁ is informative (width < 0.25) | survives | **fails** | **fails** |
| λ₆ ≤ 0.50 | survives | **fails** | **fails** |

- Hirth's 37% response rate is inside our range at all three values. The earlier "outside" verdict
  holds only at a smaller B.
- In the model that `docs/26_bias_regime_results.md` selected (reading B, which adds a near-zero
  response), only λ₃ survives. λ₁ and λ₂ already fail there at B = 0, so this estimate is not the
  cause.
- Monthly bounds are not identifiable at any B, including zero.

![Ranges against B](../artifacts/exp4b_posthoc_budget/survival_by_B.png)

## Which number is H's bias

The +0.0239 [−0.0007, +0.0489] that S2 tested is not a bias of H. It is the mean of log(G/Â), where
G is actual output and Â is the output modelled by the hybrid model, which is called H1. It says how
far that *model* is off. "H1" and "H" are different things.

To get H's bias at negative prices, where G is curtailed and cannot serve as the truth, the
4b pre-registration defined b̂_H = mean log(H/Â) at negative prices minus the model's own bias, mean log(G/Â), on
look-alike hours (hours with similar conditions but no curtailment). That is the estimate used here.

<!-- generated:e4bp_sources -->
| source | signed value [95% interval] | B at the smaller end | B at the estimate | B at the larger end |
|---|---|---|---|---|
| H1's own bias (the S2 number; not a bias of H) | +0.0239 [-0.0007, +0.0489] | 0.01 | 0.03 | 0.05 |
| H's bias on the look-alike hours (clean hours) | -0.0365 [-0.0436, -0.0303] | 0.04 | 0.04 | 0.05 |
| b̂_H, H's estimated bias at negative prices | +0.0488 [+0.0194, +0.0785] | 0.02 | 0.05 | 0.08 |
<!-- /generated -->

B values are rounded up to the 0.01 grid. The signs use different conventions: the second row is
log(G/H), so negative means H is too high; the third is log(H/A), A being true available power, so
positive means H is too high. The two agree in direction and roughly in size.

<!-- generated:e4bp_budget -->
| model | unit | arm | negative-price quarter-hours / days (share kept) | mean log(H/Â) | look-alike mean log(G/Â) | b̂_H, corrected | interval with shared day draws |
|---|---|---|---|---|---|---|---|
| H1 | 50Hertz | trimmed (primary) | 2,016 / 97 (98.2%) | +0.1124 [+0.0869, +0.1373] | +0.0369 | +0.0756 [+0.0298, +0.1207] | [+0.0286, +0.1212] |
| H1 | 50Hertz | untrimmed (sensitivity) | 2,052 / 97 (100.0%) | +0.1128 [+0.0878, +0.1374] | +0.0369 | +0.0760 [+0.0305, +0.1206] | [+0.0295, +0.1215] |
| H1 | Amprion | trimmed (primary) | 2,052 / 97 (100.0%) | +0.0014 [-0.0307, +0.0350] | -0.0179 | +0.0193 [-0.0200, +0.0604] | [-0.0185, +0.0583] |
| H1 | Amprion | untrimmed (sensitivity) | 2,052 / 97 (100.0%) | +0.0014 [-0.0307, +0.0350] | -0.0179 | +0.0193 [-0.0200, +0.0604] | [-0.0185, +0.0583] |
| H1 | TransnetBW | trimmed (primary) | 2,052 / 97 (100.0%) | -0.0072 [-0.0512, +0.0362] | -0.0328 | +0.0256 [-0.0324, +0.0834] | [-0.0313, +0.0849] |
| H1 | TransnetBW | untrimmed (sensitivity) | 2,052 / 97 (100.0%) | -0.0072 [-0.0512, +0.0362] | -0.0328 | +0.0256 [-0.0324, +0.0834] | [-0.0313, +0.0849] |
| H1 | pooled area rows | trimmed (primary) | 6,120 / 97 (99.4%) | +0.0351 [+0.0153, +0.0548] | -0.0136 | +0.0487 [+0.0194, +0.0775] | [+0.0200, +0.0771] |
| H1 | pooled area rows | untrimmed (sensitivity) | 6,156 / 97 (100.0%) | +0.0357 [+0.0161, +0.0549] | -0.0136 | +0.0493 [+0.0203, +0.0780] | [+0.0211, +0.0775] |
| H1 | three-area aggregate | trimmed (primary) | 2,052 / 97 (100.0%) | +0.0728 [+0.0551, +0.0890] | +0.0239 | +0.0488 [+0.0194, +0.0785] | [+0.0192, +0.0786] |
| H1 | three-area aggregate | untrimmed (sensitivity) | 2,052 / 97 (100.0%) | +0.0728 [+0.0551, +0.0890] | +0.0239 | +0.0488 [+0.0194, +0.0785] | [+0.0192, +0.0786] |
| H2 | three-area aggregate | trimmed (primary) | 2,052 / 97 (100.0%) | +0.0800 [+0.0629, +0.0967] | +0.0241 | +0.0559 [+0.0238, +0.0885] | [+0.0233, +0.0878] |
| H2 | three-area aggregate | untrimmed (sensitivity) | 2,052 / 97 (100.0%) | +0.0800 [+0.0629, +0.0967] | +0.0241 | +0.0559 [+0.0238, +0.0885] | [+0.0233, +0.0878] |
<!-- /generated -->

Intervals use a bootstrap over whole days, 5,000 draws. "Trimmed" drops hours unlike any look-alike
hour. The last column draws the same days for both terms and gives nearly the same interval. 50Hertz
carries most of the bias; the intervals for Amprion and TransnetBW include zero.

## Full-window readings

S_B is the range of answers when H may be off by any constant factor exp(b) with |b| ≤ B.

<!-- generated:e4bp_readings -->
| model | reading | B = 0 | B = 0.02 (b̂_H lower) | B = 0.05 (b̂_H estimate) | B = 0.08 (b̂_H upper) |
|---|---|---|---|---|---|
| pre-registered (V2) | λ₁ informative (width < 0.25) | holds [0.300, 0.508] | holds [0.286, 0.518] | **fails** [0.264, 0.532] | **fails** [0.242, 0.545] |
| pre-registered (V2) | λ₂ ≥ 0.50 | holds [0.525, 0.860] | holds [0.516, 0.862] | holds [0.501, 0.866] | **fails** [0.486, 0.869] |
| pre-registered (V2) | λ₃ ≤ 0.75 | holds [0.000, 0.579] | holds [0.000, 0.589] | holds [0.000, 0.605] | holds [0.000, 0.620] |
| pre-registered (V2) | λ₆ ≤ 0.50 | holds [-0.967, 0.398] | holds [-0.994, 0.458] | **fails** [-1.000, 0.529] | **fails** [-1.000, 0.579] |
| selected by docs/26 (reading B) | λ₁ informative (width < 0.25) | **fails** [0.278, 0.538], 0/20 seeds | **fails** [0.264, 0.547], 0/20 seeds | **fails** [0.241, 0.560], 0/20 seeds | **fails** [0.218, 0.572], 0/20 seeds |
| selected by docs/26 (reading B) | λ₂ ≥ 0.50 | **fails** [0.480, 0.907], 0/20 seeds | **fails** [0.469, 0.909], 0/20 seeds | **fails** [0.453, 0.911], 0/20 seeds | **fails** [0.437, 0.913], 0/20 seeds |
| selected by docs/26 (reading B) | λ₃ ≤ 0.75 | holds [0.000, 0.622], 20/20 seeds | holds [0.000, 0.632], 20/20 seeds | holds [0.000, 0.648], 20/20 seeds | holds [0.000, 0.664], 20/20 seeds |
| selected by docs/26 (reading B) | λ₆ ≤ 0.50 | holds [-1.000, 0.485], 19/20 seeds | **fails** [-1.000, 0.533], 0/20 seeds | **fails** [-1.000, 0.587], 0/20 seeds | **fails** [-1.000, 0.627], 0/20 seeds |
<!-- /generated -->

With several seeds, the range shown is the median over seeds.

## Hirth comparison

Rule as in `docs/22_posthoc_hirth_audit_preregistration.md`: a range 0.25 or wider is not decidable;
otherwise Hirth's value is supported if inside and outside if not. H23 is the curtailment rate and
H24 the response rate at negative prices. H12 is not decidable at any B.

<!-- generated:e4bp_claims -->
| claim (Hirth) | variant | weighting | B = 0 | B = 0.02 | B = 0.05 | B = 0.08 |
|---|---|---|---|---|---|---|
| H23 (0.25) | headline | unweighted | outside [0.309, 0.403] | outside [0.295, 0.415] | outside [0.274, 0.432] | outside [0.252, 0.449] |
| H23 (0.25) | headline | weighted | outside [0.294, 0.392] | outside [0.280, 0.404] | outside [0.258, 0.422] | supported [0.236, 0.439] |
| H23 (0.25) | M0 | unweighted | outside [0.328, 0.433] | outside [0.315, 0.444] | outside [0.294, 0.460] | outside [0.272, 0.476] |
| H23 (0.25) | M0 | weighted | outside [0.319, 0.431] | outside [0.305, 0.442] | outside [0.284, 0.459] | outside [0.262, 0.474] |
| H23 (0.25) | M1 | unweighted | outside [0.332, 0.426] | outside [0.319, 0.437] | outside [0.298, 0.454] | outside [0.277, 0.470] |
| H23 (0.25) | M1 | weighted | outside [0.316, 0.418] | outside [0.302, 0.429] | outside [0.281, 0.446] | outside [0.259, 0.462] |
| H24 (0.37) | headline | unweighted | outside [0.384, 0.501] | supported [0.367, 0.515] | supported [0.340, 0.537] | supported [0.313, 0.558] |
| H24 (0.37) | headline | weighted | outside [0.381, 0.507] | supported [0.362, 0.523] | supported [0.334, 0.545] | not decidable [0.305, 0.567] |
| H24 (0.37) | M0 | unweighted | outside [0.384, 0.506] | supported [0.368, 0.519] | supported [0.344, 0.538] | supported [0.318, 0.557] |
| H24 (0.37) | M0 | weighted | outside [0.392, 0.531] | outside [0.375, 0.544] | supported [0.349, 0.564] | not decidable [0.322, 0.584] |
| H24 (0.37) | M1 | unweighted | outside [0.399, 0.511] | outside [0.383, 0.525] | supported [0.358, 0.545] | supported [0.332, 0.564] |
| H24 (0.37) | M1 | weighted | outside [0.405, 0.536] | outside [0.387, 0.550] | supported [0.360, 0.572] | not decidable [0.332, 0.592] |
| H12 (0.69) | headline | unweighted | not decidable [0.525, 0.977] | not decidable [0.515, 0.977] | not decidable [0.501, 0.977] | not decidable [0.486, 0.977] |
| H12 (0.69) | headline | weighted | not decidable [0.527, 0.979] | not decidable [0.518, 0.979] | not decidable [0.503, 0.979] | not decidable [0.488, 0.979] |
| H12 (0.69) | M0 | unweighted | not decidable [0.488, 1.000] | not decidable [0.478, 1.000] | not decidable [0.462, 1.000] | not decidable [0.445, 1.000] |
| H12 (0.69) | M0 | weighted | not decidable [0.483, 1.000] | not decidable [0.473, 1.000] | not decidable [0.457, 1.000] | not decidable [0.440, 1.000] |
| H12 (0.69) | M1 | unweighted | not decidable [0.546, 0.996] | not decidable [0.537, 0.997] | not decidable [0.523, 0.997] | not decidable [0.508, 0.998] |
| H12 (0.69) | M1 | weighted | not decidable [0.553, 0.998] | not decidable [0.544, 0.998] | not decidable [0.530, 0.998] | not decidable [0.516, 0.999] |
<!-- /generated -->

## Monthly bounds

<!-- generated:e4bp_monthly -->
| quantity | informative months, B = 0.00 | informative months, B = 0.02 | informative months, B = 0.05 | informative months, B = 0.08 | identifiable (C0 rule) |
|---|---|---|---|---|---|
| λ₁ | 2/8 | 2/8 | 2/8 | 0/8 | no at every B |
| λ₂ | 1/3 | 1/3 | 1/3 | 1/3 | no at every B |
| λ₃ | 0/9 | 0/9 | 0/9 | 0/9 | no at every B |
| λ₄ | 0/10 | 0/10 | 0/10 | 0/10 | no at every B |
| λ₆ | 0/9 | 0/9 | 0/9 | 0/9 | no at every B |
| λ₇ | 0/10 | 0/10 | 0/10 | 0/10 | no at every B |
<!-- /generated -->

## At every candidate B

This includes the model's own bias, the number first proposed for this exercise. Read that row as a
sensitivity value only, since it does not measure H. Verdicts are for the pre-registered model and,
for Hirth, the headline sample, unweighted.

<!-- generated:e4bp_all_sources -->
| source of B | end | B | λ₁ | λ₂ | λ₃ | λ₆ | H23 | H24 |
|---|---|---|---|---|---|---|---|---|
| H1's own bias (the S2 number; not a bias of H) | lower | 0.01 | holds | holds | holds | holds | outside | outside |
| H1's own bias (the S2 number; not a bias of H) | estimate | 0.03 | holds | holds | holds | holds | outside | supported |
| H1's own bias (the S2 number; not a bias of H) | upper | 0.05 | **fails** | holds | holds | **fails** | outside | supported |
| H's bias on the look-alike hours (clean hours) | lower | 0.04 | **fails** | holds | holds | **fails** | outside | supported |
| H's bias on the look-alike hours (clean hours) | estimate | 0.04 | **fails** | holds | holds | **fails** | outside | supported |
| H's bias on the look-alike hours (clean hours) | upper | 0.05 | **fails** | holds | holds | **fails** | outside | supported |
| b̂_H, H's estimated bias at negative prices | lower | 0.02 | holds | holds | holds | holds | outside | supported |
| b̂_H, H's estimated bias at negative prices | estimate | 0.05 | **fails** | holds | holds | **fails** | outside | supported |
| b̂_H, H's estimated bias at negative prices | upper | 0.08 | **fails** | **fails** | holds | **fails** | outside | supported |
<!-- /generated -->

## If the direction is kept

The tables above let H be too high or too low. The estimate says too high, so this version only
allows corrections downwards, across the whole interval.

<!-- generated:e4bp_signed -->
| item, b from -0.08 to -0.01 | model | range | result |
|---|---|---|---|
| λ₁ informative (width < 0.25) | pre-registered (V2) | [0.242, 0.503] | fails |
| λ₂ ≥ 0.50 | pre-registered (V2) | [0.486, 0.859] | fails |
| λ₃ ≤ 0.75 | pre-registered (V2) | [0.000, 0.620] | holds |
| λ₆ ≤ 0.50 | pre-registered (V2) | [-0.952, 0.579] | fails |
| λ₁ informative (width < 0.25) | selected by docs/26 (reading B) | [0.218, 0.534] | fails |
| λ₂ ≥ 0.50 | selected by docs/26 (reading B) | [0.437, 0.907] | fails |
| λ₃ ≤ 0.75 | selected by docs/26 (reading B) | [0.000, 0.664] | holds |
| λ₆ ≤ 0.50 | selected by docs/26 (reading B) | [-1.000, 0.627] | fails |
| H23 (Hirth 0.25), unweighted | pre-registered (V2) | [0.252, 0.397] | outside |
| H23 (Hirth 0.25), weighted | pre-registered (V2) | [0.236, 0.386] | supported |
| H24 (Hirth 0.37), unweighted | pre-registered (V2) | [0.313, 0.493] | supported |
| H24 (Hirth 0.37), weighted | pre-registered (V2) | [0.305, 0.499] | supported |
<!-- /generated -->

The same three readings fail and λ₃ still holds. Hirth's 25% is outside unweighted and inside
weighted.

## Checks

- The refits reproduce the committed full-window cells, the monthly cells at b = 0, and the headline
  and M0 Hirth cells exactly.
- **M1 differs from `docs/23_posthoc_hirth_audit_results.md`**, by up to 0.0103. M1 drops
  quarter-hours with heavy redispatch. The committed M1 cells used the older spreading of redispatch
  volumes (`stated_mean`, 947 negative-price quarter-hours); the current default (`energy`) keeps 980.
  Refitting with `stated_mean` gives back the committed ranges for H24 and for unweighted
  H23 (the ones refitted). The H23 and H24 verdicts at B = 0.035 do not change. The committed files were left as they are.
- Rounding B up does not decide any result in the table at the top: the unrounded ends give the same
  verdicts (Hirth refitted there; λ₁, λ₂ and λ₆ from the fine grid in
  `docs/10_posthoc_breakdown_grid.md`).

## Limits

- **The model failed S2.** Its own bias interval is wider than the tolerance, and that uncertainty is
  carried into b̂_H. The correction assumes the model is off by the same amount at negative prices as
  on look-alike hours. This is assumption A1 and cannot be tested with these data.
- **The choice to estimate came after seeing the failure**, so the interval does not have the
  standing of a pre-registered one.
- **One constant bias.** S_B allows a single factor for all areas and hours, but the areas differ.
- **The Hirth comparison uses the pre-registered model only.** It was never run with reading B.
- **Margins at the edge are tiny.** λ₂ at 0.05 and Hirth's 25% at 0.08 should be read as on the
  boundary, not as safe.
