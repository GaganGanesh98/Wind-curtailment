# Note: ERA5 download scripts, two different windows (audit L4, 29 Nov 2026)

Status: a note only. Nothing was deleted, nothing was committed, nothing was re-downloaded.

**Committed.** `scripts/download_era5_germany.py` (commit `67d4b05`, "ERA5 download: only
2024-01 to 2026-09 (Experiment 4b window)") requests the months `(2024, 1) <= (y, m) <= (2026, 9)`.

**Untracked, in the main checkout only, left uncommitted on purpose.**
`scripts/download_era5_exp4b.py`, `scripts/download_era5_exp4b_rev.py`,
`scripts/download_era5_exp4b_chunked.py`, `scripts/download_era5_exp4b_chunked_rev.py`,
`scripts/download_era5_exp4b_yearly.py`, `scripts/era5_step.py` and `scripts/era5_loop.sh`
(a driver for `era5_step.py`) request `(2021, 10) <= (y, m) <= (2026, 9)`: a window that starts
27 months earlier than the committed one. Their logs (`era5*.log`) are untracked too.

**On disk.** `data/raw/era5/` holds `era5_de_202110.nc` to `era5_de_202202.nc` and
`era5_de_202608.nc`, `era5_de_202609.nc`. The 2021-10 to 2022-02 files are outside the
committed window: they come from the untracked scripts.

**Correction (12 Dec 2026).** The paragraph that stood here said Experiment 4b had no
pre-registration and that its window was still open. That was wrong. The pre-registration is
`docs/24_exp4b_hybrid_potential_preregistration.md` on the `exp4b` branch (commit `edc1b8c`,
23 Nov 2026, before any fit). It was not yet on `main` when this note was written, which is why
the audit did not find it. Its "Data decisions" section fixes the window:

- Period 2024-01-01 to 2026-09-30. ERA5 months before 2024 are downloaded but unused.
- No model is fitted on real data until every ERA5 month from 2024-01 to 2026-09 is on disk and
  checked.

The committed script's window is therefore the pre-registered one. The untracked scripts' longer
window (from 2021-10) is not used by 4b, and the files 2021-10 to 2022-12 on disk are outside it.

**ERA5 inputs for 4b: complete (checked 12 Dec 2026).** All 33 files `era5_de_202401.nc` to
`era5_de_202609.nc` are in `data/raw/era5/`. Each has every hour of its month (Feb 2024: 696),
no duplicate timestamps, no missing values, the same 32 x 37 grid (55.0 to 47.25 N, 6.0 to 15.0 E),
and all seven variables the pre-registration reads (`u100`, `v100`, `u10`, `v10`, `t2m`, `sp`,
`i10fg`). The earlier `era5_de_202609.nc` lacked `i10fg` (the input of `era5_gust` and
`era5_gust_ratio`); it was moved to `_old_era5_de_202609_nogust.nc.bak` and the month was
downloaded again. The check above is the one the pre-registration requires before any fit.
