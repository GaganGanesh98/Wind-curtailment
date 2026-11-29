"""Fixes from the external audit of 29 Nov 2026 (docs/24_audit_fixes.md).

    python -m src.experiments.audit_fixes redispatch     # 1: redispatch units, M0/M1 rerun
    python -m src.experiments.audit_fixes summarise-redispatch
    python -m src.experiments.audit_fixes seeds --grid coarse   # 2: V2 over 20 bootstrap seeds
    python -m src.experiments.audit_fixes seeds --grid fine     #    and docs/10's fine grid
    python -m src.experiments.audit_fixes eps-sensitivity       # 3: percentile x block table
    python -m src.experiments.audit_fixes summarise-seeds
    python -m src.experiments.audit_fixes daily-shares          # 4: static vs day-varying, b = 0
    python -m src.experiments.audit_fixes direct                # 5: band mean of c-hat, day CI
    python -m src.experiments.audit_fixes rq1                   # 6: RQ1 bias, on+off vs onshore

Every output goes to `artifacts/audit_fixes/`. No pre-registered artifact, threshold, grid or
percentile is changed: the pre-registered runs stay as they are and are the "old" column of
every old-vs-new table in docs/24.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
import polars as pl

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "artifacts" / "audit_fixes"
THREE = ("50Hertz", "Amprion", "TransnetBW")
EXP3_WINDOW = ("2025-10-01", "2026-09-30")


def _write(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


# ------------------------------------------------------------- 1. redispatch units

RD_CELLS = OUT / "redispatch_sensitivity_cells_energy_spread.csv"
RD_TOTALS = OUT / "redispatch_energy_totals.csv"
RD_SAMPLES = OUT / "redispatch_mask_samples.csv"
RD_SUMMARY = OUT / "redispatch_sensitivity_summary_energy_spread.csv"


def redispatch_totals() -> list[dict]:
    """Three-area R energy (GWh) under both spreads: over every measure the reader parses
    (both export files, the audit's definition), and inside the Exp3 window."""
    from src.method.projection_and_redispatch import redispatch_qh
    rows = []
    for spread in ("stated_mean", "energy"):
        rd = redispatch_qh(None, spread=spread).filter(pl.col("area").is_in(list(THREE)))
        bd = (pl.from_epoch(rd["ts_utc"], time_unit="ms").dt.replace_time_zone("UTC")
              .dt.convert_time_zone("Europe/Berlin").dt.date().cast(pl.String))
        win = (bd >= EXP3_WINDOW[0]) & (bd <= EXP3_WINDOW[1])
        rows.append({"spread": spread,
                     "gwh_all_measures": float(rd["rd_mw"].sum()) * 0.25 / 1000.0,
                     "gwh_exp3_window": float(rd.filter(win)["rd_mw"].sum()) * 0.25 / 1000.0,
                     "n_qh_with_r": int(rd.height)})
    return rows


def redispatch_samples() -> list[dict]:
    """M0 / M1 sample sizes on the Exp3 panel under both spreads."""
    from src.method.bias_robust import redispatch_keep
    from src.method.real_panel import THREE_AREA, load_panel
    p = load_panel(THREE_AREA, "H")
    neg = p["price"] < 0
    out = []
    for spread in ("stated_mean", "energy"):
        for mask in ("M0", "M1"):
            k = p["keep"] & redispatch_keep(p, mask, spread)
            out.append({"spread": spread, "mask": mask, "n_qh": int(k.sum()),
                        "n_neg_qh": int((k & neg).sum()),
                        "n_event_days": int(np.unique(p["bdate"][k & neg]).size)})
    return out


def summarise_redispatch(cells_path: Path = RD_CELLS) -> pl.DataFrame:
    """docs/11's decision rule on the energy-spread cells, against the same headline arm."""
    from src.experiments import exp3_redispatch_sensitivity as rs
    new = pl.read_csv(cells_path, infer_schema_length=0)

    def cells(arm):
        if arm == "headline":
            return rs.cells("headline")
        c = new.filter(pl.col("mask") == arm)
        return (c.with_columns(*(pl.col(x).cast(pl.Float64) for x in ("b", "lo", "hi")),
                               (pl.col("feasible") == "True").alias("feasible"))
                 .with_columns(pl.col("b").round(2)))

    old = rs.summarise()
    rows = []
    for arm in ("M0", "M1"):
        c = cells(arm)
        r0 = c.row(0, named=True)
        for lam, (reading, holds) in rs.READINGS.items():
            lo0, hi0 = rs.hull(c, lam, 0.0)
            brk = next((B for B in rs.BUDGETS if not holds(*rs.hull(c, lam, B))), None)
            o = old.filter((pl.col("arm") == arm) & (pl.col("lam") == lam)).row(0, named=True)
            h = old.filter((pl.col("arm") == "headline") & (pl.col("lam") == lam)).row(0, named=True)
            b_this = 0.16 if brk is None else brk
            b_head = 0.16 if h["breakdown_B"].startswith(">") else float(h["breakdown_B"])
            change = bool(holds(lo0, hi0)) != h["holds_B0"]
            move = round(b_this - b_head, 2)
            rows.append({
                "arm": arm, "lam": lam, "reading": reading,
                "lo_B0_old": o["lo_B0"], "hi_B0_old": o["hi_B0"], "holds_B0_old": o["holds_B0"],
                "breakdown_old": o["breakdown_B"], "sensitive_old": o["sensitive"],
                "lo_B0_new": lo0, "hi_B0_new": hi0, "holds_B0_new": bool(holds(lo0, hi0)),
                "breakdown_new": "> 0.15" if brk is None else f"{brk:.2f}",
                "sensitive_new": bool(change or abs(move) >= rs.MOVE - 1e-9),
                "n_qh_old": o["n_qh"], "n_neg_qh_old": o["n_neg_qh"],
                "n_event_days_old": o["n_event_days"],
                "n_qh_new": int(r0["n_qh_period"]), "n_neg_qh_new": int(r0["n_neg_qh"]),
                "n_event_days_new": int(r0["n_event_days"])})
    return pl.DataFrame(rows, infer_schema_length=None)


def run_redispatch() -> None:
    from src.method.bias_robust import run_v2
    t = redispatch_totals()
    _write(RD_TOTALS, t)
    print(t)
    s = redispatch_samples()
    _write(RD_SAMPLES, s)
    print(s)
    run_v2(masks=("M0", "M1"), out=RD_CELLS, redispatch_spread="energy")
    summarise_redispatch().write_csv(RD_SUMMARY)
    print(pl.read_csv(RD_SUMMARY))


# --------------------------------------------------------- 2. bootstrap seed noise (H1)

SEED_CELLS = {"coarse": OUT / "seed_cells_coarse_grid.csv",     # pre-registered 0.01 to 0.15
              "fine": OUT / "seed_cells_fine_grid.csv"}         # docs/10: 0.0025 to 0.06
SEED_BOUNDS = OUT / "seed_bounds_summary.csv"
SEED_BREAKDOWNS = OUT / "seed_breakdowns.csv"
SEED_LAMS = ("L1", "L2", "L3", "L4", "L6")
MC_SE_TARGET = 0.002


def _grid(which: str) -> list[float]:
    from src.method.bias_robust import STEP, V2_BMAX, grid
    from src.experiments.exp3_posthoc_breakdown import BMAX, STEP as FINE
    return grid(V2_BMAX, STEP) if which == "coarse" else grid(BMAX, FINE)


def _budgets(which: str) -> list[float]:
    from src.experiments.exp3_posthoc_breakdown import BMAX, STEP as FINE
    if which == "coarse":
        return [round(i * 0.01, 2) for i in range(16)]
    return [round(i * FINE, 4) for i in range(int(round(BMAX / FINE)) + 1)]


def eps_rows(panel: dict, bs, seeds, out: Path, percentiles=(95.0,), blocks=("day",),
             eps_from=None, tag: dict | None = None, problem=None,
             lams: tuple = SEED_LAMS) -> Path:
    """V2's full-window arm at each b, solved at eps from each (seed, percentile, block).

    `eps_from`, if given, maps (b, percentile, block) to a fixed eps and seeds are ignored
    (the eps-sensitivity arm uses the across-seed median eps). The design, point fit and
    functionals are built once per b (`real_panel.arm_problem`); only eps varies.
    """
    from src.method.bounds import epsilon_block_bootstrap, epsilon_from_bootstrap
    from src.method.real_panel import arm_problem, arm_rows
    out.parent.mkdir(parents=True, exist_ok=True)
    fh = writer = None
    try:
        for b in bs:
            scaled = {**panel, "f": np.asarray(panel["f"], dtype=float) * np.exp(b)}
            prob = (problem or arm_problem)(scaled, "main", panel["keep"], "window", False)
            jobs = []
            if eps_from is not None:
                for q in percentiles:
                    for blk in blocks:
                        jobs.append(({"eps": eps_from[(b, q, blk)], "n_days": -1},
                                     {"seed": "median", "percentile": q, "block": blk}))
            else:
                for seed in seeds:
                    for blk in blocks:
                        if blk == "day" and tuple(percentiles) == (95.0,):
                            e = epsilon_from_bootstrap(prob["design"], prob["c_hat"],
                                                       prob["days"], prob["pf"]["r"], seed=seed)
                            jobs.append((e, {"seed": seed, "percentile": 95.0, "block": blk}))
                            continue
                        e = epsilon_block_bootstrap(prob["design"], prob["c_hat"], prob["days"],
                                                    prob["pf"]["r"], seed=seed,
                                                    percentiles=percentiles, block=blk)
                        for q in percentiles:
                            jobs.append(({"eps": e["eps"][float(q)], "n_days": e["n_blocks"]},
                                         {"seed": seed, "percentile": q, "block": blk}))
            for eps_info, key in jobs:
                rows = arm_rows(prob, eps_info)
                for r in rows:
                    r.update({"b": b, **key, **(tag or {})})
                rows = [r for r in rows if r["lam"] in lams]
                if writer is None:
                    fh = open(out, "w", newline="", encoding="utf-8")
                    writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
                    writer.writeheader()
                for r in rows:
                    writer.writerow({k: r.get(k) for k in writer.fieldnames})
            fh.flush()
            print(f"b {b:+.4f}: {len(jobs)} eps values", flush=True)
    finally:
        if fh is not None:
            fh.close()
    return out


def run_seeds(which: str) -> Path:
    from src.method.bounds import MC_SEEDS
    from src.method.real_panel import THREE_AREA, load_panel
    panel = load_panel(THREE_AREA, "H")
    return eps_rows(panel, _grid(which), MC_SEEDS, SEED_CELLS[which])


def _cells(path: Path) -> pl.DataFrame:
    c = pl.read_csv(path, infer_schema_length=0)
    return c.with_columns(*(pl.col(x).cast(pl.Float64) for x in ("b", "lo", "hi", "eps")),
                          (pl.col("feasible") == "True").alias("feasible"))


def hulls(c: pl.DataFrame, budgets, keys=("seed",)) -> pl.DataFrame:
    """S_B = [min lo, max hi] over feasible |b| <= B, per key and functional."""
    out = []
    for B in budgets:
        h = (c.filter((pl.col("b").abs() <= B + 1e-9) & pl.col("feasible"))
              .group_by([*keys, "lam"]).agg(pl.col("lo").min(), pl.col("hi").max(),
                                            pl.col("eps").filter(pl.col("b").abs() < 1e-12)
                                            .first().alias("eps_b0")))
        out.append(h.with_columns(pl.lit(B).alias("B")))
    return pl.concat(out).sort([*keys, "lam", "B"])


def breakdowns(h: pl.DataFrame, budgets, keys=("seed",)) -> pl.DataFrame:
    """Per key: the first B at which the V0 reading fails (None if it holds to the end)."""
    from src.method.bias_robust_summary import V2_RULES
    rows = []
    for key, g in h.group_by(list(keys)):
        for lam, (reading, holds) in V2_RULES.items():
            q = g.filter(pl.col("lam") == lam).sort("B")
            if q.height == 0:
                continue
            brk = next((r["B"] for r in q.iter_rows(named=True) if not holds(r["lo"], r["hi"])),
                       None)
            rows.append({**dict(zip(keys, key)), "lam": lam, "reading": reading,
                         "holds_B0": bool(holds(q["lo"][0], q["hi"][0])), "breakdown": brk})
    return pl.DataFrame(rows, infer_schema_length=None)


def summarise_seeds() -> None:
    """Median and min-max over seeds of every bound and breakdown, with the MC SE."""
    from src.method.bounds import mc_summary
    bound_rows, brk_rows = [], []
    for which in ("coarse", "fine"):
        if not SEED_CELLS[which].exists():
            continue
        c = _cells(SEED_CELLS[which])
        budgets = _budgets(which)
        h = hulls(c, budgets)
        for (lam, B), g in h.group_by(["lam", "B"]):
            for side in ("lo", "hi"):
                m = mc_summary(g[side].to_numpy())
                pre = g.filter(pl.col("seed") == "42")[side]
                bound_rows.append({"grid": which, "lam": lam, "B": B, "side": side,
                                   "seed42": float(pre[0]) if pre.len() else float("nan"),
                                   **m, "mc_se_below_target": bool(m["mc_se_median"] < MC_SE_TARGET)})
            if lam == "L1" and B == 0:
                m = mc_summary(g["eps_b0"].to_numpy())
                pre = g.filter(pl.col("seed") == "42")["eps_b0"]
                bound_rows.append({"grid": which, "lam": "eps", "B": 0.0, "side": "eps_b0",
                                   "seed42": float(pre[0]), **m,
                                   "mc_se_below_target": bool(m["mc_se_median"] < MC_SE_TARGET)})
        bd = breakdowns(h, budgets)
        top = budgets[-1]
        import math
        from src.experiments.exp3_posthoc_breakdown import comparison_values
        step = budgets[1] - budgets[0]
        anchor = list(comparison_values().values())[1]          # |bias| of H, Exp3 window
        need = round(math.ceil(round(anchor / step, 6)) * step, 4)
        for lam, g in bd.group_by("lam"):
            lam = lam[0]
            v = np.array([np.inf if x is None else x for x in g["breakdown"].to_list()])
            fin = v[np.isfinite(v)]
            pre = g.filter(pl.col("seed") == "42")["breakdown"]
            uniq = sorted(set(v.tolist()))
            fmt = (lambda x: f"> {top:g}" if not np.isfinite(x) else
                   (f"{x:.2f}" if which == "coarse" else f"{x:.4f}"))
            brk_rows.append({
                "grid": which, "lam": lam, "reading": g["reading"][0], "n_seeds": g.height,
                "holds_B0_all_seeds": bool(g["holds_B0"].all()),
                "holds_B0_n_seeds": int(g["holds_B0"].sum()),
                "breakdown_seed42": fmt(np.inf if pre[0] is None else pre[0]),
                "breakdown_median": fmt(float(np.median(v))),
                "breakdown_min": fmt(float(v.min())), "breakdown_max": fmt(float(v.max())),
                "distinct_breakdowns": "|".join(fmt(x) for x in uniq),
                "stability": "stable" if len(uniq) == 1 else "seed-unstable",
                "n_seeds_finite": int(fin.size), "anchor_abs_bias": anchor,
                "anchor_needs_B": need,
                "n_seeds_holding_at_anchor": int((v > need + 1e-9).sum())})
    pl.DataFrame(bound_rows).sort(["grid", "lam", "side", "B"]).write_csv(SEED_BOUNDS)
    pl.DataFrame(brk_rows).sort(["grid", "lam"]).write_csv(SEED_BREAKDOWNS)
    print(pl.read_csv(SEED_BREAKDOWNS))


# ------------------------------------------------- 3. eps percentile sensitivity (H2)

EPS_PERCENTILES = (95.0, 97.5, 99.0)
EPS_BLOCKS = ("day", "week")
EPS_VALUES = OUT / "eps_sensitivity_eps_values.csv"
EPS_CELLS = OUT / "eps_sensitivity_cells.csv"
EPS_TABLE = OUT / "eps_sensitivity_table.csv"


def run_eps_sensitivity() -> None:
    """SENSITIVITY ONLY. For each (percentile, block): eps at each b of the pre-registered grid is
    the median over the 20 MC seeds of that percentile; then V2's sets and breakdowns at that eps.
    The pre-registered eps (95th percentile, day blocks, seed 42) is not changed."""
    from src.method.bounds import MC_SEEDS, epsilon_block_bootstrap
    from src.method.real_panel import THREE_AREA, arm_problem, load_panel
    panel = load_panel(THREE_AREA, "H")
    vals, eps_from = [], {}
    for b in _grid("coarse"):
        scaled = {**panel, "f": np.asarray(panel["f"], dtype=float) * np.exp(b)}
        prob = arm_problem(scaled, "main", panel["keep"], "window", False)
        for blk in EPS_BLOCKS:
            per = {q: [] for q in EPS_PERCENTILES}
            nb = 0
            for seed in MC_SEEDS:
                e = epsilon_block_bootstrap(prob["design"], prob["c_hat"], prob["days"],
                                            prob["pf"]["r"], seed=seed,
                                            percentiles=EPS_PERCENTILES, block=blk)
                nb = e["n_blocks"]
                for q in EPS_PERCENTILES:
                    per[q].append(e["eps"][q])
            for q in EPS_PERCENTILES:
                eps_from[(b, q, blk)] = float(np.median(per[q]))
                vals.append({"b": b, "percentile": q, "block": blk, "n_blocks": nb,
                             "eps_median": float(np.median(per[q])), "eps_min": min(per[q]),
                             "eps_max": max(per[q]), "rms_floor": prob["comp"].rms_floor})
    _write(EPS_VALUES, vals)
    eps_rows(panel, _grid("coarse"), (), EPS_CELLS, EPS_PERCENTILES, EPS_BLOCKS,
             eps_from=eps_from)
    summarise_eps_sensitivity()


def summarise_eps_sensitivity() -> pl.DataFrame:
    c = _cells(EPS_CELLS)
    budgets = _budgets("coarse")
    h = hulls(c, budgets, keys=("percentile", "block"))
    bd = breakdowns(h, budgets, keys=("percentile", "block"))
    v = pl.read_csv(EPS_VALUES).filter(pl.col("b") == 0.0)
    rows = []
    for r in bd.iter_rows(named=True):
        q = h.filter((pl.col("percentile") == r["percentile"]) & (pl.col("block") == r["block"])
                     & (pl.col("lam") == r["lam"]) & (pl.col("B") == 0.0)).row(0, named=True)
        e = v.filter((pl.col("percentile") == float(r["percentile"]))
                     & (pl.col("block") == r["block"])).row(0, named=True)
        rows.append({"percentile": float(r["percentile"]), "block": r["block"], "lam": r["lam"],
                     "reading": r["reading"], "eps_b0": e["eps_median"],
                     "n_blocks": e["n_blocks"], "lo_B0": q["lo"], "hi_B0": q["hi"],
                     "holds_B0": r["holds_B0"],
                     "breakdown": "> 0.15" if r["breakdown"] is None else f"{r['breakdown']:.2f}",
                     "preregistered": float(r["percentile"]) == 95.0 and r["block"] == "day"})
    out = pl.DataFrame(rows).sort(["lam", "block", "percentile"])
    out.write_csv(EPS_TABLE)
    return out


# ------------------------------------------------- 4. day-varying cohort shares (H3)

SHARES_CELLS = OUT / "daily_shares_b0_cells.csv"
SHARES_TABLE = OUT / "daily_shares_b0_table.csv"


def run_daily_shares() -> None:
    """V2 at b = 0 with static and day-varying shares, over the 20 MC seeds."""
    from src.method.bounds import MC_SEEDS
    from src.method.real_panel import THREE_AREA, load_panel
    tmp = []
    for shares in ("static", "daily"):
        panel = load_panel(THREE_AREA, "H", shares)
        tmp.append(eps_rows(panel, [0.0], MC_SEEDS, OUT / f"_shares_{shares}.csv",
                            tag={"shares": shares}))
    pl.concat([pl.read_csv(t, infer_schema_length=0) for t in tmp]).write_csv(SHARES_CELLS)
    for t in tmp:
        t.unlink()
    summarise_daily_shares()


def summarise_daily_shares() -> pl.DataFrame:
    from src.method.bounds import mc_summary
    c = _cells(SHARES_CELLS)
    rows = []
    for lam in SEED_LAMS:
        row = {"lam": lam}
        for shares in ("static", "daily"):
            q = c.filter((pl.col("lam") == lam) & (pl.col("shares") == shares))
            s42 = q.filter(pl.col("seed") == "42").row(0, named=True)
            row.update({f"{shares}_lo_seed42": s42["lo"], f"{shares}_hi_seed42": s42["hi"]})
            for side in ("lo", "hi"):
                m = mc_summary(q[side].to_numpy())
                row.update({f"{shares}_{side}_median": m["median"],
                            f"{shares}_{side}_min": m["min"], f"{shares}_{side}_max": m["max"],
                            f"{shares}_{side}_mc_se": m["mc_se_median"]})
        rows.append(row)
    out = pl.DataFrame(rows)
    out.write_csv(SHARES_TABLE)
    return out


# ------------------------------------------------------ 5. direct estimator (H4)

DIRECT = OUT / "direct_estimator.csv"
DIRECT_BANDS = {"L1": (-20.0, -5.0), "L2": (-np.inf, -50.0)}
DIRECT_N_BOOT, DIRECT_SEED = 5000, 42


def band_mean_ci(c: np.ndarray, days: np.ndarray, n_boot: int = DIRECT_N_BOOT,
                 seed: int = DIRECT_SEED) -> dict:
    """Plain mean of c over the band's quarter-hours, with a day-block bootstrap 95% CI
    (days resampled with replacement; the statistic is sum c / count on the resample)."""
    c = np.asarray(c, dtype=float)
    u, i = np.unique(np.asarray(days).astype(str), return_inverse=True)
    i = np.asarray(i).ravel()
    s = np.bincount(i, c, minlength=u.size)
    k = np.bincount(i, minlength=u.size).astype(float)
    D = np.random.default_rng(seed).integers(0, u.size, (n_boot, u.size))
    est = s[D].sum(axis=1) / k[D].sum(axis=1)
    lo, hi = np.percentile(est, [2.5, 97.5])
    return {"estimate": float(c.mean()), "ci_lo": float(lo), "ci_hi": float(hi),
            "n_qh": int(c.size), "n_days": int(u.size)}


def direct_rows(panel: dict, keep: np.ndarray, arm: str, bs) -> list[dict]:
    """The direct estimator on exactly the quarter-hours the band functional averages over."""
    from src.method.real_panel import arm_problem
    out = []
    for b in bs:
        scaled = {**panel, "f": np.asarray(panel["f"], dtype=float) * np.exp(b)}
        prob = arm_problem(scaled, "main", keep, "window", False)
        p, c, d = prob["price_rows"], prob["c_hat"], prob["days"]
        for lam, (lo, hi) in DIRECT_BANDS.items():
            m = (p > lo) & (p <= hi)
            assert int(m.sum()) == prob["specs"][lam]["n_qh"]
            out.append({"arm": arm, "lam": lam, "b": b, **band_mean_ci(c[m], d[m])})
    return out


def run_direct() -> None:
    from src.method.bias_robust import redispatch_keep
    from src.method.real_panel import THREE_AREA, load_panel
    panel = load_panel(THREE_AREA, "H")
    rows = direct_rows(panel, panel["keep"], "headline", _grid("coarse"))
    fine = [b for b in _grid("fine") if b not in set(_grid("coarse"))]
    rows += direct_rows(panel, panel["keep"], "headline", fine)
    for mask in ("M0", "M1"):
        rows += direct_rows(panel, panel["keep"] & redispatch_keep(panel, mask, "stated_mean"),
                            mask, [0.0])
    _write(DIRECT, sorted(rows, key=lambda r: (r["arm"], r["lam"], r["b"])))


def direct_at(lam: str, B: float, arm: str = "headline") -> dict:
    """Direct estimate at b = 0 and its bias-robust CI hull over |b| <= B (as S_B is formed)."""
    d = pl.read_csv(DIRECT).filter((pl.col("arm") == arm) & (pl.col("lam") == lam))
    z = d.filter(pl.col("b").abs() < 1e-12).row(0, named=True)
    q = d.filter(pl.col("b").abs() <= B + 1e-9)
    return {**z, "B": B, "hull_lo": float(q["ci_lo"].min()), "hull_hi": float(q["ci_hi"].max())}


def direct_cell(lam: str, B: float = 0.0, arm: str = "headline", places: int = 3) -> str:
    """Table cell: "estimate [CI]" at B = 0, or the CI hull "[lo, hi]" over |b| <= B; "—"
    for a functional without a direct estimator (only the band means λ₁, λ₂ have one)."""
    if lam not in DIRECT_BANDS:
        return "—"
    d = direct_at(lam, B, arm)
    f = lambda x: f"{round(x, places) + 0.0:.{places}f}"
    if B == 0:
        return f"{f(d['estimate'])} [{f(d['ci_lo'])}, {f(d['ci_hi'])}]"
    return f"[{f(d['hull_lo'])}, {f(d['hull_hi'])}]"


# ---------------------------------------------------------------- 6. RQ1 label (M6)

RQ1 = OUT / "rq1_bias_label.csv"
RQ1_WINDOW = ("2025-10-01", "2026-10-28")


def run_rq1() -> None:
    """RQ1's DE bias at negative prices, onshore + offshore (as archived) and onshore only:
    sum(G - F) / sum(F) over DE negative-price QHs, day-block bootstrap 95% CI."""
    p = (pl.read_parquet(REPO_ROOT / "data" / "processed" / "panel_qh.parquet")
         .filter((pl.col("area") == "DE") & (pl.col("berlin_date") >= RQ1_WINDOW[0])
                 & (pl.col("berlin_date") <= RQ1_WINDOW[1]) & (pl.col("price_eur_mwh") < 0)))
    rows = []
    for scope, g, f in (("onshore + offshore", "act_wind_mw", "da_wind_mw"),
                        ("onshore only", "act_onshore_mw", "da_onshore_mw")):
        q = p.filter(pl.col(g).is_not_null() & pl.col(f).is_not_null()
                     & pl.col(g).is_not_nan() & pl.col(f).is_not_nan() & (pl.col(f) > 0))
        G, F = q[g].to_numpy(), q[f].to_numpy()
        u, i = np.unique(q["berlin_date"].to_numpy().astype(str), return_inverse=True)
        sg, sf = np.bincount(i, G - F), np.bincount(i, F)
        D = np.random.default_rng(42).integers(0, u.size, (5000, u.size))
        rel = sg[D].sum(axis=1) / sf[D].sum(axis=1)
        lo, hi = np.percentile(rel, [2.5, 97.5])
        rows.append({"scope": scope, "n_qh": int(q.height), "n_days": int(u.size),
                     "mean_e_mw": float((G - F).mean()), "mean_f_mw": float(F.mean()),
                     "rel_bias": float((G - F).sum() / F.sum()), "ci_lo": float(lo),
                     "ci_hi": float(hi)})
    _write(RQ1, rows)
    print(rows)


# ------------------------------------------------------------------------------ main

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("redispatch", "summarise-redispatch", "seeds",
                                     "summarise-seeds", "eps-sensitivity", "daily-shares",
                                     "direct", "rq1"))
    ap.add_argument("--grid", choices=("coarse", "fine"), default="coarse")
    a = ap.parse_args()
    if a.part == "redispatch":
        run_redispatch()
    elif a.part == "summarise-redispatch":
        summarise_redispatch().write_csv(RD_SUMMARY)
    elif a.part == "seeds":
        print(f"wrote {run_seeds(a.grid)}")
    elif a.part == "summarise-seeds":
        summarise_seeds()
    elif a.part == "eps-sensitivity":
        run_eps_sensitivity()
    elif a.part == "daily-shares":
        run_daily_shares()
    elif a.part == "direct":
        run_direct()
    elif a.part == "rq1":
        run_rq1()


if __name__ == "__main__":
    main()
