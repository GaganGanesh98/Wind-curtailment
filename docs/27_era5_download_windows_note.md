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

**What is open.** Experiment 4b has no pre-registration in `docs/` (audit L4, M5). Which window
4b uses must be fixed there, before any further download; until then the committed script's
window is the only one the repository states. The untracked scripts are kept so that decision
can still be made either way.
