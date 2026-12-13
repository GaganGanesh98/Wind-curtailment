# Experiment 4b, a hybrid available-power model: results

Run on 13 Dec 2026 with `python -m src.method.learned_potential_v2.run`, exactly as pre-registered
in `docs/24_exp4b_hybrid_potential_preregistration.md` (23 Nov 2026). Every number below is read
from `artifacts/exp4b_hybrid_potential/`; the file and row are given with it. Intervals are
day-block bootstrap 95% intervals, 5,000 draws, seed 42.

## Verdict

**S2 fails, so Experiment 4b stops here, as pre-registered.** The selected model, H1, has a
look-alike bias of +0.0239 [−0.0007, +0.0489] at the three-area aggregate
(`criteria.csv`, row `S2`). Its upper end is above the +0.02 tolerance. B̂ is therefore reported as
not estimable with public inputs, and no reading is compared against it. b̂_H, B̂ and the
Experiment 3 re-run are not computed.

The pre-registered conclusion applies: public data cannot calibrate H's bias, even with a
grid-operator-style hybrid model on observed weather. Experiment 4's verdict is unchanged.

| criterion | result | numbers (`criteria.csv`) |
|---|---|---|
| selection | H1 | lowest aggregate look-alike \|bias\| among P0, H1 and H2 |
| S1 | pass | H1 σ 0.1727 against F σ 0.2259 |
| S2 | **fail** | H1 bias +0.0239 [−0.0007, +0.0489], tolerance ±0.02 |
| S3 | fail | H2 σ 0.1888 against H1 σ 0.1727 (H2 worse); the weighting is not dropped |
| S4 (descriptive) | | on 5,921 all-clean hours: H1 σ 0.1729, H σ 0.0272 |

S4's σ values are in `criteria.csv`, row S4. Its hour count, 5,921, is from `evaluate.s4` re-run on the saved predictions (`oof_H1.parquet`). The re-run gives the same σ values, and later runs write it to `run_meta.json`.

## Look-alike scores, three-area aggregate

587 hours on 164 days, the same hours for every model (`lookalike_scores.csv`, unit
`three-area aggregate`).

| model | bias (mean log G/Â) | σ (sd log G/Â) |
|---|---|---|
| P0 (physics only) | +0.0646 [−0.0172, +0.1585] | 0.5258 [0.4038, 0.6680] |
| H1 | +0.0239 [−0.0007, +0.0489] | 0.1727 [0.1429, 0.2027] |
| H2 | +0.0241 [−0.0041, +0.0523] | 0.1888 [0.1579, 0.2185] |
| F (baseline) | −0.0048 [−0.0427, +0.0317] | 0.2259 [0.1841, 0.2697] |
| H (baseline) | −0.0365 [−0.0436, −0.0303] | 0.0526 [0.0362, 0.0708] |

**What improved.** H1 cuts the look-alike σ from F's 0.226 to 0.173. Experiment 4's best model was
no better than F times a constant (`docs/12b`). Observed weather plus physics therefore helps.
The σ target in `docs/07` (about 0.140) is not reached.

**What did not.** H1's bias interval is 0.0496 wide, more than the 0.04 width of the tolerance
band. At this σ and on 164 look-alike days, no centring of the point estimate would have passed
S2. The width of the interval decides the failure, not the point estimate.

**Per area** (`lookalike_scores.csv`, bias rows): H1's bias is +0.037 [−0.002, +0.074] in
50Hertz, −0.018 [−0.041, +0.006] in Amprion and −0.033 [−0.073, +0.005] in TransnetBW. P0 alone
overestimates heavily (positive log G/Â means G above Â; P0's +0.43 in Amprion and +0.86 in
TransnetBW mean P_phys is far *below* G there). Layer 2 corrects most of this.

**Calibration.** The 0.05 to 0.95 band of H1 covers 81.2% of pooled look-alike rows (H2: 77.6%),
against 90% nominal (`lookalike_scores.csv`, coverage rows). The quantile bands are too narrow.

## Hyperparameters and folds

Both H1 and H2 selected 31 leaves, 800 trees on the pre-registered selection fold (train to
2025-08-24, validate on the clean hours of 2025-09; `selection.csv`). Twelve monthly folds,
2025-10 to 2026-09. Training grew from 37,908 to 57,590 clean hours, and each fold left a 7-day gap before its
month (first fold: last training day 2025-09-23; `fold_training.csv`).

DWD stamp lag: 1 h, by correlation with ERA5 10 m speed over 2024: 0.7445 against 0.7346 for
lag 0 (`dwd_lag_check.csv`).

## Changes made before the run, and why

Each change was made before any score was seen. Each is covered by a test in
`tests/test_exp4b_build.py`.

1. **NaN G excluded (bug fix, `hybrid.assemble`).** Eight quarter-hours of G in the panel are NaN
   (seven in 50Hertz, one in TransnetBW). Polars ranks NaN above every number, so `g_pos_all`
   let five such hours count as clean, with a NaN training label. An hour with a NaN G is now not
   valid. This matches the pre-registered rule that an hour enters only if all four quarter-hours
   are present. Test: `test_nan_g_is_never_valid_or_clean`.
2. **Same hours for every model (`evaluate.score`).** Docs/24 scores F and H "on the same hours".
   The built code dropped each model's own zero or missing estimates, so the models could be
   scored on different hours. F is NaN in 24 clean hours each in Amprion and TransnetBW. Every
   model is now scored on the rows where all of them have a finite, positive estimate. Test:
   `test_scores_use_the_same_rows_for_every_model`.

**Sensitivity to change 2.** With each model on its own hours (593 aggregate hours), H1's bias is
+0.0243 [+0.0002, +0.0495] and H2's is +0.0239 [−0.0030, +0.0525]. The selection would then pick
H2 by 0.0004. S2 fails either way. This check was run after the scores were seen and is reported
as post-hoc.

## Input checks

`input_checks.csv`: 8,760 valid hours per area in the evaluation window. In the history, one hour
per area is not valid: the first Berlin hour of 2024-01-01 (23:00 UTC on 31 Dec 2023) has no
ERA5 field. No hour is both clean and target. The built table has no missing allowed input,
except `dwd_ws`, which is NaN in one hour per area where no qualifying station reported; LightGBM
treats it as missing. On Amprion's clean hours, P_phys has a correlation of 0.977 with G, and
ΣG / ΣP_phys is 0.779 (checked on 13 Dec, not stored as an artifact).

## Not done

b̂_H, B̂ and the Experiment 3 re-run are not computed: they are pre-registered only for a passing S2.
No other model, grid or input was tried. Doing so after seeing these scores would no longer be
the pre-registered experiment.
