"""Reading B of docs/25 (section 6): a fleet-level near-zero response for day-ahead prices >= 0.

The exposure model has no response at price >= 0, so those quarter-hours are not in the fit.
Reading B says plants do switch off there (docs/26: the intraday index is negative in most of the
[0, 5] quarter-hours). This adds, exactly as pre-registered:

- the kept quarter-hours with day-ahead price in [0, 20], as extra rows of the fit;
- three columns, one per band [0, 5], (5, 10], (10, 20], each with weight 1 on that band's rows
  and 0 elsewhere (so c_t = r_band on those rows), bounded to [0, 1] and non-increasing in price;
- no cohort, no statutory threshold; rows with price < 0 or > 20 get no near-zero term, and
  rows above 20 stay out of the fit.

eps is formed by the pre-registered rule (day-block bootstrap, 95th percentile) over the enlarged
row set. Every other part of the programme is `real_panel.arm_problem`'s.
"""

from __future__ import annotations

import numpy as np

from src.method.bounds import BoundsDesign, compress_rows, point_fit

#: (name, lower, lower inclusive, upper) -- upper always inclusive; docs/25 section 6
NZ_BANDS = (("NZ_0_5", 0.0, True, 5.0), ("NZ_5_10", 5.0, False, 10.0),
            ("NZ_10_20", 10.0, False, 20.0))


def _band(p: np.ndarray, lo: float, inc: bool, hi: float) -> np.ndarray:
    return ((p >= lo) if inc else (p > lo)) & (p <= hi)


def augment(design: BoundsDesign, extra_rows: np.ndarray, extra_price: np.ndarray) -> BoundsDesign:
    """`design` with the near-zero rows and columns appended (block diagonal)."""
    n0, k = design.n_cols, len(NZ_BANDS)
    E = np.zeros((extra_rows.size, k))
    for j, (_, lo, inc, hi) in enumerate(NZ_BANDS):
        E[_band(extra_price, lo, inc, hi), j] = 1.0
    if not (E.sum(axis=1) == 1.0).all():
        raise ValueError("a near-zero row is in no band, or in two")
    X = np.block([[design.X, np.zeros((design.n_rows, k))],
                  [np.zeros((extra_rows.size, n0)), E]])
    pad = lambda A: np.hstack([A, np.zeros((A.shape[0], k))])
    mono = np.zeros((k - 1, n0 + k))               # r[0,5] >= r(5,10] >= r(10,20]
    for j in range(k - 1):
        mono[j, n0 + j], mono[j, n0 + j + 1] = 1.0, -1.0
    occupied = E.sum(axis=0) > 0
    if not occupied.all():
        raise ValueError("a near-zero band has no quarter-hour")
    return BoundsDesign(
        X=X, rows=np.concatenate([design.rows, extra_rows]), cohort_ids=design.cohort_ids,
        depth_edges=design.depth_edges, n_run_levels=design.n_run_levels,
        run_split=design.run_split, col_of=design.col_of,
        A_depth=np.vstack([pad(design.A_depth), mono]), A_run=pad(design.A_run),
        col_cohort=np.concatenate([design.col_cohort, np.full(k, -1)]),
        col_depth_bin=np.concatenate([design.col_depth_bin, np.full(k, -1)]),
        col_run_level=np.concatenate([design.col_run_level, np.full(k, -1)]),
        diagnostics={**design.diagnostics, "n_near_zero_rows": int(extra_rows.size),
                     "n_near_zero_cols": k})


def near_zero_problem(panel, setting: str, sel: np.ndarray, label: str, recalibrate: bool) -> dict:
    """`real_panel.arm_problem` with reading B's rows and columns; same keys, so `arm_rows`
    solves it unchanged. Extra functionals NZ_0_5, NZ_5_10, NZ_10_20: each band's response."""
    from src.method.real_panel import arm_problem
    if recalibrate:
        raise ValueError("reading B is pre-registered without recalibration")
    prob = arm_problem(panel, setting, sel, label, recalibrate)
    if prob["failed"] is not None:
        return prob
    base = prob["design"]
    price = panel["price"][sel]
    local = np.flatnonzero((price >= 0.0) & (price <= 20.0))
    if np.intersect1d(local, base.rows).size:
        raise ValueError("a price >= 0 quarter-hour is exposed; the blocks would overlap")
    design = augment(base, local, price[local])
    f, g = panel["f"][sel], panel["g"][sel]
    c_full = 1.0 - g / np.maximum(f, 1e-9)
    c_hat = c_full[design.rows]
    comp = compress_rows(design.X, c_hat)
    pf = point_fit(design, c_hat, comp)
    if pf["r"] is None:
        return {"base": prob["base"], "failed": [{**prob["base"], "lam": "ALL", "defined": False,
                                                  "note": f"point fit failed: {pf['status']}"}]}
    k, n0 = len(NZ_BANDS), base.n_cols
    specs = {}
    for name, sp in prob["specs"].items():
        sp = dict(sp)
        sp["lam"] = np.concatenate([np.asarray(sp["lam"], dtype=float), np.zeros(k)])
        specs[name] = sp
    for j, (name, lo, inc, hi) in enumerate(NZ_BANDS):
        lam = np.zeros(n0 + k)
        lam[n0 + j] = 1.0
        specs[name] = {"lam": lam, "defined": True,
                       "n_qh": int(_band(price[local], lo, inc, hi).sum()), "note": "near-zero"}
    days = panel["bdate"][sel][design.rows]
    return {**prob, "design": design, "c_hat": c_hat, "comp": comp, "pf": pf, "specs": specs,
            "days": days, "price_rows": price[design.rows]}
