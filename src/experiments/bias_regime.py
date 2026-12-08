"""H's bias by price regime: the analysis pre-registered in docs/25_bias_regime_preregistration.md.

    python -m src.experiments.bias_regime bands      # section 4.1: gap by band, unit, sample
    python -m src.experiments.bias_regime decide     # section 5: the branch, from the bands table

Every setting is the pre-registration's: Experiment 3's window and kept quarter-hours, the
quality-assured H, R with the energy spread, the six bands, day-block bootstrap with 5,000 draws
over the 20 seeds of `bounds.MC_SEEDS` (each CI bound the median over seeds), and the decision on
the three-area aggregate's no-redispatch rows. Outputs go to artifacts/bias_regime/.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import polars as pl

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "artifacts" / "bias_regime"
BANDS_CSV = OUT / "gap_by_band.csv"
DECISION = OUT / "decision.json"
AREAS = ("50Hertz", "Amprion", "TransnetBW")
AGG = "50Hertz+Amprion+TransnetBW"
#: docs/25 section 3, intervals fixed: (name, lower, lower inclusive, upper, upper inclusive)
BANDS = (("> 40", 40.0, False, np.inf, False), ("(20, 40]", 20.0, False, 40.0, True),
         ("(10, 20]", 10.0, False, 20.0, True), ("(5, 10]", 5.0, False, 10.0, True),
         ("[0, 5]", 0.0, True, 5.0, True), ("< 0", -np.inf, False, 0.0, False))
ANCHOR = "p > 20"                 # the union of the first two bands, (20, inf)
N_BOOT = 5000
MAJORITY = 0.50                   # docs/25 4.2: "most" intraday rows


def _in_band(p: np.ndarray, lo, lo_inc, hi, hi_inc) -> np.ndarray:
    a = (p >= lo) if lo_inc else (p > lo)
    b = (p <= hi) if hi_inc else (p < hi)
    return a & b


def load_units() -> dict[str, dict]:
    """Per unit: G, H, price, Berlin day, and the no-redispatch flag, on Exp3's kept QHs."""
    from src.method.available_power import load_frames
    from src.method.bias_robust import redispatch_keep
    from src.method.real_panel import THREE_AREA, load_panel
    p = load_panel(THREE_AREA, "H")
    keep = p["keep"]
    ts = p["ts_utc"]
    frames = load_frames("quality-assured")            # energy spread (docs/24 section 1)
    base = pl.DataFrame({"ts_utc": ts})
    out = {AGG: {"g": p["g"][keep], "h": p["f"][keep], "price": p["price"][keep],
                 "day": p["bdate"][keep], "no_rd": redispatch_keep(p, "M0")[keep]}}
    for a in AREAS:
        j = base.join(frames[a].select(["ts_utc", "act_onshore_mw", "hr_mw", "rd_mw"]),
                      on="ts_utc", how="left")
        if (j["ts_utc"].to_numpy() != ts).any():
            raise ValueError(f"{a} does not align with the panel")
        g = j["act_onshore_mw"].to_numpy().astype(float)[keep]
        h = j["hr_mw"].to_numpy().astype(float)[keep]
        if not (np.isfinite(g).all() and np.isfinite(h).all() and (h > 0).all()):
            raise ValueError(f"{a}: a kept quarter-hour lacks G or H")
        r = j["rd_mw"].fill_null(0.0).to_numpy().astype(float)[keep]
        out[a] = {"g": g, "h": h, "price": p["price"][keep], "day": p["bdate"][keep],
                  "no_rd": r <= 0.0}
    return out


def _boot(num: np.ndarray, den: np.ndarray, x: np.ndarray, day: np.ndarray, seed: int):
    """Day-block bootstrap of mean(x) and 1 - sum(num)/sum(den)."""
    u, i = np.unique(day.astype(str), return_inverse=True)
    i = np.asarray(i).ravel()
    sx, n = np.bincount(i, x, u.size), np.bincount(i, minlength=u.size).astype(float)
    sg, sh = np.bincount(i, num, u.size), np.bincount(i, den, u.size)
    D = np.random.default_rng(seed).integers(0, u.size, (N_BOOT, u.size))
    m = sx[D].sum(1) / n[D].sum(1)
    e = 1.0 - sg[D].sum(1) / sh[D].sum(1)
    return np.percentile(m, [2.5, 97.5]), np.percentile(e, [2.5, 97.5])


def band_rows(units: dict) -> list[dict]:
    from src.method.bounds import MC_SEEDS
    rows = []
    for unit, d in units.items():
        for sample in ("all rows", "no-redispatch rows"):
            s = np.ones(d["g"].size, bool) if sample == "all rows" else d["no_rd"]
            bands = [(b[0], _in_band(d["price"], *b[1:])) for b in BANDS]
            bands.append((ANCHOR, d["price"] > 20.0))
            for name, m in bands:
                m = m & s
                n = int(m.sum())
                row = {"unit": unit, "sample": sample, "band": name, "n_qh": n,
                       "n_days": int(np.unique(d["day"][m]).size)}
                if n == 0:
                    rows.append(row)
                    continue
                # Deviation forced by the data (docs/25 section 9): where G <= 0, log(G/H) is
                # undefined. The log statistics then use the G > 0 rows, and their count is
                # recorded; 1 - sum G / sum H uses every row (in the G > 0 rows' bootstrap).
                pos = d["g"][m] > 0
                row["n_g_nonpositive"] = int((~pos).sum())
                g0, h0 = d["g"][m], d["h"][m]
                row["energy_gap_all_rows"] = float(1.0 - g0.sum() / h0.sum())
                g, h, day = g0[pos], h0[pos], d["day"][m][pos]
                x = np.log(g / h)
                ci = [_boot(g, h, x, day, sd) for sd in MC_SEEDS]
                mlo, mhi = np.array([c[0][0] for c in ci]), np.array([c[0][1] for c in ci])
                elo, ehi = np.array([c[1][0] for c in ci]), np.array([c[1][1] for c in ci])
                row.update({
                    "mean_log_g_over_h": float(x.mean()),
                    "mean_log_lo": float(np.median(mlo)), "mean_log_hi": float(np.median(mhi)),
                    "mean_log_lo_min": float(mlo.min()), "mean_log_lo_max": float(mlo.max()),
                    "mean_log_hi_min": float(mhi.min()), "mean_log_hi_max": float(mhi.max()),
                    "gap": float(-x.mean()), "gap_lo": float(-np.median(mhi)),
                    "gap_hi": float(-np.median(mlo)),
                    "gap_hi_min": float(-mlo.max()), "gap_hi_max": float(-mlo.min()),
                    "gap_lo_min": float(-mhi.max()), "gap_lo_max": float(-mhi.min()),
                    "energy_gap": float(1.0 - g.sum() / h.sum()),
                    "energy_gap_lo": float(np.median(elo)), "energy_gap_hi": float(np.median(ehi)),
                    "n_seeds": len(MC_SEEDS)})
                rows.append(row)
    return rows


def run_bands() -> Path:
    rows = band_rows(load_units())
    OUT.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(BANDS_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return BANDS_CSV


def _row(t: pl.DataFrame, band: str) -> dict:
    return t.filter((pl.col("unit") == AGG) & (pl.col("sample") == "no-redispatch rows")
                    & (pl.col("band") == band)).row(0, named=True)


def comparison() -> dict:
    """docs/25 section 5's inputs: g(0-5) against the anchor's CI, medians and every seed."""
    t = pl.read_csv(BANDS_CSV, infer_schema_length=None)
    z, a = _row(t, "[0, 5]"), _row(t, ANCHOR)
    if z["n_g_nonpositive"] or a["n_g_nonpositive"]:
        raise ValueError("the deciding rows contain G <= 0; the rule's statistic is undefined")
    larger = z["gap"] > a["gap_hi"]
    # per-seed robustness: the anchor's upper bound ranges over [gap_hi_min, gap_hi_max]
    seed_unstable = (z["gap"] > a["gap_hi_min"]) != (z["gap"] > a["gap_hi_max"])
    return {"g_0_5": z["gap"], "g_0_5_ci": [z["gap_lo"], z["gap_hi"]],
            "anchor_gap": a["gap"], "anchor_ci": [a["gap_lo"], a["gap_hi"]],
            "anchor_ci_hi_range_over_seeds": [a["gap_hi_min"], a["gap_hi_max"]],
            "larger": bool(larger), "seed_unstable": bool(seed_unstable),
            "n_qh_0_5": z["n_qh"], "n_days_0_5": z["n_days"],
            "B_A": z["gap_hi"]}


# --------------------------------------------------------------- section 4.2 intraday

ID_AEP = REPO_ROOT / "data" / "raw" / "netztransparenz" / "id_aep" / \
    "id_aep_2025-10-01_2026-10-01_utc_dl2026-11-29.csv"
INTRADAY = OUT / "intraday_check.json"


def load_id_aep(path: Path = ID_AEP) -> pl.DataFrame:
    """Netztransparenz ID AEP (continuous-intraday index per quarter-hour product), UTC."""
    from datetime import datetime, timezone
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            if r["Zeitzone"].strip() != "UTC":
                raise ValueError(f"expected UTC rows, got {r['Zeitzone']!r}")
            t = datetime.strptime(f"{r['Datum von']} {r['(Uhrzeit) von']}", "%d.%m.%Y %H:%M"
                                  ).replace(tzinfo=timezone.utc)
            v = r["ID AEP in EUR/MWh"].strip()
            rows.append({"ts_utc": int(t.timestamp() * 1000),
                         "id_aep": None if v in ("", "N.A.", "-") else
                         float(v.replace(".", "").replace(",", "."))})
    d = pl.DataFrame(rows, schema={"ts_utc": pl.Int64, "id_aep": pl.Float64})
    if d["ts_utc"].is_duplicated().any():
        raise ValueError("duplicate ID AEP quarter-hours")
    return d


def run_intraday() -> dict:
    """Share of the aggregate's no-redispatch [0, 5] quarter-hours with ID AEP < 0."""
    from src.method.bias_robust import redispatch_keep
    from src.method.bounds import MC_SEEDS
    from src.method.real_panel import THREE_AREA, load_panel
    p = load_panel(THREE_AREA, "H")
    m = p["keep"] & redispatch_keep(p, "M0") & (p["price"] >= 0.0) & (p["price"] <= 5.0)
    ts = p["ts_utc"][m]
    j = pl.DataFrame({"ts_utc": ts}).join(load_id_aep(), on="ts_utc", how="left")
    v = j["id_aep"].to_numpy().astype(float)
    have = np.isfinite(v)
    day = p["bdate"][m][have]
    neg = (v[have] < 0).astype(float)
    u, i = np.unique(day, return_inverse=True)
    sn, n = np.bincount(i, neg, u.size), np.bincount(i, minlength=u.size).astype(float)
    los, his = [], []
    for sd in MC_SEEDS:
        D = np.random.default_rng(sd).integers(0, u.size, (N_BOOT, u.size))
        sh = sn[D].sum(1) / n[D].sum(1)
        lo, hi = np.percentile(sh, [2.5, 97.5])
        los.append(lo)
        his.append(hi)
    out = {"n_qh": int(m.sum()), "n_with_id_aep": int(have.sum()), "n_days": int(u.size),
           "n_id_aep_negative": int(neg.sum()), "share_negative": float(neg.mean()),
           "ci": [float(np.median(los)), float(np.median(his))],
           "ci_lo_range": [min(los), max(los)], "ci_hi_range": [min(his), max(his)],
           "median_id_aep": float(np.median(v[have])),
           "majority_threshold": MAJORITY, "most_negative": bool(neg.mean() > MAJORITY),
           "source": str(ID_AEP.relative_to(REPO_ROOT))}
    INTRADAY.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def decide() -> dict:
    """docs/25 section 5, mechanically."""
    c = comparison()
    intr = json.loads(INTRADAY.read_text()) if INTRADAY.exists() else None
    if not c["larger"]:
        branch = "1: within -- current B and verdicts stand"
    elif intr is None:
        branch = "4: larger, no intraday data -- report A and B, verdicts conditional on reading"
    elif intr["most_negative"]:
        branch = "3: larger, intraday mostly negative -- reading B"
    else:
        branch = "2: larger, intraday not mostly negative -- reading A"
    out = {**c, "intraday": intr, "branch": branch}
    DECISION.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


# ------------------------------------------------------------------- section 6/7 refits

EXT_BMAX = 0.31          # smallest 0.01 multiple covering B_A and every b-hat_H value (section 6, 7)
EXT_CELLS = {"daily": OUT / "extended_grid_cells_daily_shares.csv",
             "static": OUT / "extended_grid_cells_static_seed42.csv"}


def run_extended(config: str) -> Path:
    """V2 on the 0.01 grid extended to +-EXT_BMAX. "daily": docs/24's configuration (day-varying
    shares, 20 seeds); "static": the pre-registered configuration (static shares, seed 42)."""
    from src.experiments.audit_fixes import eps_rows
    from src.method.bias_robust import grid
    from src.method.bounds import MC_SEEDS, SEED
    from src.method.real_panel import THREE_AREA, load_panel
    panel = load_panel(THREE_AREA, "H", "daily" if config == "daily" else "static")
    seeds = MC_SEEDS if config == "daily" else (SEED,)
    return eps_rows(panel, grid(EXT_BMAX), seeds, EXT_CELLS[config], tag={"config": config})


NZ_CELLS = {"daily": OUT / "reading_b_cells_daily_shares.csv",
            "static": OUT / "reading_b_cells_static_seed42.csv"}
NZ_LAMS = ("L1", "L2", "L3", "L4", "L6", "NZ_0_5", "NZ_5_10", "NZ_10_20")


def run_reading_b(config: str) -> Path:
    """Section 6, reading B: the near-zero design on the 0.01 grid to +-EXT_BMAX (the
    pre-registered +-0.15 is a subset; the rest serves section 7's not-pre-registered arm)."""
    from src.experiments.audit_fixes import eps_rows
    from src.method.bias_robust import grid
    from src.method.bounds import MC_SEEDS, SEED
    from src.method.near_zero import near_zero_problem
    from src.method.real_panel import THREE_AREA, load_panel
    panel = load_panel(THREE_AREA, "H", "daily" if config == "daily" else "static")
    seeds = MC_SEEDS if config == "daily" else (SEED,)
    return eps_rows(panel, grid(EXT_BMAX), seeds, NZ_CELLS[config], tag={"config": config},
                    problem=near_zero_problem, lams=NZ_LAMS)


# ------------------------------------------------------------------------- summaries

SUMMARY = OUT / "refit_summary.csv"
BREAKS = OUT / "refit_breakdowns.csv"
VERDICTS = OUT / "verdicts.csv"
PRE_BMAX = 0.15                    # the pre-registered V2 grid (section 6: B stays the anchor's)
CONFIGS = {   # name -> (cells file, model, shares/seeds, pre-registered role)
    "reading B, daily shares, 20 seeds": (NZ_CELLS["daily"], "reading B", "primary (section 6)"),
    "reading B, static shares, seed 42": (NZ_CELLS["static"], "reading B",
                                          "pre-registered configuration, beside"),
    "current model, daily shares, 20 seeds": (EXT_CELLS["daily"], "current model",
                                              "before: docs/24 configuration; section 7"),
    "current model, static shares, seed 42": (EXT_CELLS["static"], "current model",
                                              "before: the pre-registered V2 run"),
}
V0_LAMS = ("L1", "L2", "L3", "L6")


def b_hat_budgets() -> dict[str, float]:
    """Section 7: Experiment 4's b-hat_H for the three-area aggregate, read from its artifact."""
    b = pl.read_csv(REPO_ROOT / "artifacts" / "exp4_learned_potential" / "bias_budget.csv",
                    infer_schema_length=None)
    b = b.filter(pl.col("unit") == "three-area aggregate")
    out = {}
    for r in b.iter_rows(named=True):
        arm = "trimmed" if "trimmed (primary)" in r["arm"] else "untrimmed"
        out[f"b_hat_H {arm} point"] = float(r["b_hat_H"])
        out[f"b_hat_H {arm} upper CI"] = float(r["b_hat_H_hi"])
    return out


def test_budget() -> tuple[float, float]:
    """The current B: the first 0.01 allowance at or above |bias| of the H anchor (docs/06b)."""
    import math
    from src.experiments.available_power_anchors import primary_h
    a = abs(float(primary_h()["bias"]))
    return a, round(math.ceil(round(a / 0.01, 6)) * 0.01, 2)


def _ceil2(x: float) -> float:
    import math
    return round(math.ceil(round(x / 0.01, 6)) * 0.01, 2)


def summarise() -> None:
    from src.experiments.audit_fixes import _cells, breakdowns, hulls
    from src.method.bias_robust_summary import V2_RULES
    anchor, B_test = test_budget()
    extra = {"current B (H anchor)": B_test, **{k: _ceil2(v) for k, v in b_hat_budgets().items()},
             "B_A (reading A, not selected)": _ceil2(json.loads(DECISION.read_text())["B_A"])}
    budgets = [round(i * 0.01, 2) for i in range(int(round(EXT_BMAX / 0.01)) + 1)]
    srows, brows = [], []
    for name, (path, model, role) in CONFIGS.items():
        if not path.exists():
            continue
        c = _cells(path)
        from src.method.bias_robust import grid
        per = c.group_by("seed").agg(pl.col("b").n_unique().alias("k"))
        if not (per["k"] == len(grid(EXT_BMAX))).all():
            print(f"SKIP {name}: incomplete run, never summarised")
            continue
        h = hulls(c, budgets)
        # bounds at B = 0, the current B, and the section-7 budgets; plus the NZ responses
        for label, B in {"B = 0": 0.0, **extra}.items():
            q = h.filter(pl.col("B") == B)
            for lam in sorted(set(q["lam"].to_list())):
                g = q.filter(pl.col("lam") == lam)
                rule = V2_RULES.get(lam)
                per_seed = [bool(rule[1](lo, hi)) for lo, hi in zip(g["lo"], g["hi"])] if rule else []
                lo, hi = float(np.median(g["lo"])), float(np.median(g["hi"]))
                srows.append({"config": name, "model": model, "role": role, "budget": label, "B": B,
                              "lam": lam, "lo_median": lo, "hi_median": hi,
                              "lo_min": float(g["lo"].min()), "lo_max": float(g["lo"].max()),
                              "hi_min": float(g["hi"].min()), "hi_max": float(g["hi"].max()),
                              "n_seeds": g.height,
                              "holds_median": (bool(rule[1](lo, hi)) if rule else None),
                              "n_seeds_holding": (int(sum(per_seed)) if rule else None)})
        pre = [b for b in budgets if b <= PRE_BMAX + 1e-9]
        bd = breakdowns(h.filter(pl.col("B") <= PRE_BMAX + 1e-9), pre)
        for lam in V0_LAMS:
            g = bd.filter(pl.col("lam") == lam)
            v = np.array([np.inf if x is None else x for x in g["breakdown"].to_list()])
            fmt = lambda x: "> 0.15" if not np.isfinite(x) else f"{x:.2f}"
            uniq = sorted(set(v.tolist()))
            brows.append({"config": name, "lam": lam, "reading": V2_RULES[lam][0],
                          "n_seeds": g.height, "breakdown_median": fmt(float(np.median(v))),
                          "breakdown_min": fmt(float(v.min())), "breakdown_max": fmt(float(v.max())),
                          "distinct": "|".join(fmt(x) for x in uniq),
                          "stability": "stable" if len(uniq) == 1 else "seed-unstable"})
    pl.DataFrame(srows, infer_schema_length=None).write_csv(SUMMARY)
    pl.DataFrame(brows).write_csv(BREAKS)
    verdicts(anchor, B_test)


def verdicts(anchor: float, B_test: float) -> pl.DataFrame:
    """docs/06b's claims under the branch the rule selected (decision.json)."""
    d = json.loads(DECISION.read_text())
    branch = d["branch"][0]
    s = pl.read_csv(SUMMARY, infer_schema_length=None)
    k = pl.read_csv(BREAKS, infer_schema_length=0)
    primary = {"2": None, "3": "reading B, daily shares, 20 seeds"}.get(branch)
    if branch == "1":
        primary = "current model, daily shares, 20 seeds"
    if primary is None:
        raise NotImplementedError("branches 2 and 4 are not the branch the rule selected")
    rows = []
    for lam in V0_LAMS:
        at = s.filter((pl.col("config") == primary) & (pl.col("lam") == lam)
                      & (pl.col("budget") == "current B (H anchor)")).row(0, named=True)
        old = s.filter((pl.col("config") == "current model, static shares, seed 42")
                       & (pl.col("lam") == lam) & (pl.col("budget") == "current B (H anchor)")
                       ).row(0, named=True)
        bk = k.filter((pl.col("config") == primary) & (pl.col("lam") == lam)).row(0, named=True)
        bo = k.filter((pl.col("config") == "current model, static shares, seed 42")
                      & (pl.col("lam") == lam)).row(0, named=True)
        sec7 = {}
        for lbl in ("b_hat_H trimmed point", "b_hat_H trimmed upper CI"):
            r = s.filter((pl.col("config") == "current model, daily shares, 20 seeds")
                         & (pl.col("lam") == lam) & (pl.col("budget") == lbl)).row(0, named=True)
            sec7[lbl] = (r["B"], r["holds_median"], r["n_seeds_holding"], r["n_seeds"])
        rows.append({
            "lam": lam, "reading": bk["reading"], "branch": d["branch"], "model": primary,
            "B_tested": B_test, "anchor_abs_bias": anchor,
            "lo_at_B": at["lo_median"], "hi_at_B": at["hi_median"],
            "verdict": "stands" if at["holds_median"] else "fails",
            "n_seeds_holding_at_B": at["n_seeds_holding"], "n_seeds": at["n_seeds"],
            "breakdown_median": bk["breakdown_median"], "breakdown_range":
                f"{bk['breakdown_min']} to {bk['breakdown_max']}",
            "breakdown_stability": bk["stability"],
            "before_verdict": "stands" if old["holds_median"] else "fails",
            "before_breakdown": bo["breakdown_median"],
            "b_hat_point_B": sec7["b_hat_H trimmed point"][0],
            "holds_at_b_hat_point": sec7["b_hat_H trimmed point"][1],
            "b_hat_upper_B": sec7["b_hat_H trimmed upper CI"][0],
            "holds_at_b_hat_upper": sec7["b_hat_H trimmed upper CI"][1]})
    out = pl.DataFrame(rows)
    out.write_csv(VERDICTS)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("bands", "compare", "intraday", "decide", "extended-daily",
                                     "extended-static", "reading-b-daily", "reading-b-static",
                                     "summarise"))
    a = ap.parse_args()
    if a.part == "summarise":
        summarise()
        print(pl.read_csv(VERDICTS))
        return
    if a.part.startswith("reading-b"):
        print(f"wrote {run_reading_b(a.part.split('-')[2])}")
        return
    if a.part.startswith("extended"):
        print(f"wrote {run_extended(a.part.split('-')[1])}")
        return
    if a.part == "bands":
        print(f"wrote {run_bands()}")
    if a.part == "intraday":
        print(json.dumps(run_intraday(), indent=1))
        return
    if a.part == "decide":
        print(json.dumps(decide(), indent=1))
        return
    print(json.dumps(comparison(), indent=1))


if __name__ == "__main__":
    main()
