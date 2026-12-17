"""POST-HOC, EXPLORATORY (17 Dec 2026, docs/24c): what Experiment 4b's numbers imply as a bias
allowance B for Experiment 3 and for the Hirth comparison.

Not pre-registered. docs/24 fixes that, if S2 fails, b-hat_H and B-hat are not computed and no
reading is compared with them. S2 failed and stays failed; the student asked for this estimate
afterwards, knowing the result. Nothing here changes a verdict, a tolerance or an artifact.

    python -m src.experiments.exp4b_posthoc_budget --run        # refits, about a minute
    python -m src.experiments.exp4b_posthoc_budget --summarise  # tables and figure from the refits

Three sources of B, each read at its estimate and at both ends of its day-block 95% interval:
  h1_own     H1's own look-alike bias, mean log(G / A-hat). The number S2 tested. It is the bias of
             the MODEL H1, not of the projection H, so it is not an allowance for H.
  h_clean    H's bias on the same look-alike hours, mean log(G / H). G is the truth there, but
             these are clean hours (price above 5), not negative-price hours.
  b_hat_H    docs/24's downstream estimand: mean log(H / A-hat) over Experiment 3's negative-price
             quarter-hours minus H1's look-alike bias, i.e. an estimate of mean log(H / A).
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import numpy as np
import polars as pl

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "artifacts" / "exp4b_posthoc_budget"
BUDGET, SOURCES = OUT / "bias_budget.csv", OUT / "b_sources.csv"
MONTHLY, MONTHLY_SUMMARY = OUT / "monthly_cells.csv", OUT / "monthly_informative.csv"
WINDOW, HIRTH = OUT / "full_window_cells.csv", OUT / "hirth_cells.csv"
READINGS, CLAIMS = OUT / "readings_at_B.csv", OUT / "claims_at_B.csv"
SIGNED = OUT / "signed_shift.csv"
FIG = OUT / "survival_by_B.png"
STEP, BMAX = 0.01, 0.10
STATUS = "post-hoc, exploratory; S2 failed"
AGG = "three-area aggregate"
SYM = {"L1": "λ₁", "L2": "λ₂", "L3": "λ₃", "L6": "λ₆"}
READING = {"L1": "λ₁ informative (width < 0.25)", "L2": "λ₂ ≥ 0.50", "L3": "λ₃ ≤ 0.75", "L6": "λ₆ ≤ 0.50"}
SOURCE_TEXT = {"h1_own": "H1's own bias (the S2 number; not a bias of H)",
               "h_clean": "H's bias on the look-alike hours (clean hours)",
               "b_hat_H": "b̂_H, H's estimated bias at negative prices"}
ENDS = ("lower", "estimate", "upper")


def _write(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def ceil_b(x: float) -> float:
    """The first 0.01 allowance at or above |x| (docs/06b's rule)."""
    return round(math.ceil(round(abs(x) / STEP, 6)) * STEP, 2)


# ------------------------------------------------------------------ H's bias, from H1 (and H2)
def _joint_ci(x, dx, y, dy) -> tuple[float, float]:
    """mean(x) - mean(y) with the same resampled days used for both (sensitivity)."""
    from src.method.day_bootstrap import bootstrap_day_sums, ci95
    from src.method.learned_potential_v2 import config as cfg
    days = np.unique(np.concatenate([dx, dy]))
    S = np.zeros((days.size, 4))
    for k, (v, d) in enumerate(((x, dx), (y, dy))):
        i = np.searchsorted(days, d)
        np.add.at(S[:, 2 * k], i, 1.0)
        np.add.at(S[:, 2 * k + 1], i, v)
    b = bootstrap_day_sums(S, n_boot=cfg.N_BOOT, seed=cfg.SEED)
    return ci95(b[:, 1] / b[:, 0] - b[:, 3] / b[:, 2])


def budget() -> list[dict]:
    """docs/24's downstream formula, as learned_potential/bias_budget.py computes it, with 4b's
    A-hat: each negative-price quarter-hour takes A-hat and p from its hour. Look-alike hours are
    exactly those scored in lookalike_scores.csv."""
    from src.method.day_bootstrap import ci95
    from src.method.learned_potential.bias_budget import _draws
    from src.method.learned_potential.data import load_rows as load_qh
    from src.method.learned_potential_v2 import config as cfg, evaluate as ev, hybrid as hy
    preds = {m: pl.read_parquet(cfg.ART / f"oof_{m}.parquet") for m in ("P0", "H1", "H2")}
    sets = pl.read_parquet(cfg.ART / "domain_scores.parquet").select(
        ["area", "hour_ms", "lookalike", "lookalike_aggregate"])
    hours = hy.load_rows().join(sets, on=["area", "hour_ms"], how="left").filter(
        pl.col("berlin_date").is_between(*map(pl.lit, cfg.EVAL_WINDOW)))
    models = [*preds, "F", "H"]
    la_rows = ev._common(hours.filter(pl.col("lookalike")), models, preds)
    la_agg = ev._aggregate_hours(hours, hours.filter(pl.col("lookalike_aggregate"))["hour_ms"].unique(),
                                 models, preds)
    qh = (load_qh().filter(pl.col("berlin_date").is_between(*map(pl.lit, cfg.EVAL_WINDOW))
                           & (pl.col("price") < cfg.TARGET_PRICE_BELOW))
          .with_columns((pl.col("ts_utc") // hy.HOUR_MS * hy.HOUR_MS).alias("hour_ms"))
          .select(["area", "ts_utc", "hour_ms", "berlin_date", "h"]))
    out = []
    for model in ("H1", "H2"):
        t = qh.join(preds[model].select(["area", "hour_ms", "a_hat_mw", "p", "overlap_ok"]),
                    on=["area", "hour_ms"], how="inner")
        if t.height != qh.height or not ((t["h"] > 0) & (t["a_hat_mw"] > 0)).all():
            raise ValueError("a negative-price quarter-hour lacks H or A-hat")
        for unit in (*cfg.AREAS, "pooled area rows", AGG):
            if unit == AGG:
                q = (t.group_by(["ts_utc", "berlin_date"], maintain_order=True)
                     .agg(pl.col("h", "a_hat_mw").sum(), pl.col("p").mean(), pl.len().alias("n")))
                if not (q["n"] == len(cfg.AREAS)).all():
                    raise ValueError("an aggregate quarter-hour lacks an area")
                q = q.with_columns((pl.col("p") <= cfg.OVERLAP_P).alias("overlap_ok"))
                la = (ev._with_ahat(hours.filter(pl.col("hour_ms").is_in(la_agg.implode())), model, preds)
                      .group_by(["hour_ms", "berlin_date"], maintain_order=True)
                      .agg(pl.col("g", "ahat").sum()))
            else:
                one = pl.lit(True) if unit == "pooled area rows" else pl.col("area") == unit
                q, la = t.filter(one), ev._with_ahat(la_rows.filter(one), model, preds)
            y, dy = np.log(la["g"].to_numpy() / la["ahat"].to_numpy()), la["berlin_date"].to_numpy().astype(str)
            beta, beta_d, n_la_days = _draws(y, dy, cfg.SEED + 1)
            for arm, r in (("trimmed (primary)", q.filter(pl.col("overlap_ok"))),
                           ("untrimmed (sensitivity)", q)):
                x, dx = np.log(r["h"].to_numpy() / r["a_hat_mw"].to_numpy()), r["berlin_date"].to_numpy().astype(str)
                b, b_d, n_days = _draws(x, dx, cfg.SEED)
                lo, hi = ci95(b_d - beta_d)
                jlo, jhi = _joint_ci(x, dx, y, dy)
                out.append({"model": model, "unit": unit, "arm": arm, "n_target_qh": r.height,
                            "n_target_days": n_days, "share_of_target_kept": r.height / q.height,
                            "raw_mean_log_H_over_Ahat": b, "raw_lo": ci95(b_d)[0], "raw_hi": ci95(b_d)[1],
                            "lookalike_mean_log_G_over_Ahat": beta, "n_lookalike_hours": la.height,
                            "n_lookalike_days": n_la_days, "b_hat_H": b - beta, "b_hat_H_lo": lo,
                            "b_hat_H_hi": hi, "joint_days_lo": jlo, "joint_days_hi": jhi, "status": STATUS})
    return out


def sources() -> list[dict]:
    """Each source's |bias| at the estimate and both interval ends, and the B each needs."""
    s = pl.read_csv(REPO_ROOT / "artifacts" / "exp4b_hybrid_potential" / "lookalike_scores.csv")
    def score(m):
        return s.filter((pl.col("model") == m) & (pl.col("unit") == AGG)
                        & pl.col("metric").str.starts_with("bias")).row(0, named=True)
    b = pl.read_csv(BUDGET).filter((pl.col("model") == "H1") & (pl.col("unit") == AGG)
                                   & (pl.col("arm") == "trimmed (primary)")).row(0, named=True)
    h1, h = score("H1"), score("H")
    trip = {"h1_own": (h1["lo"], h1["value"], h1["hi"]),
            "h_clean": (h["hi"], h["value"], h["lo"]),           # by size: G / H is below 1
            "b_hat_H": (b["b_hat_H_lo"], b["b_hat_H"], b["b_hat_H_hi"])}
    return [{"source": k, "end": e, "signed_value": v, "B_size": abs(v), "B_on_grid": ceil_b(v)}
            for k, t in trip.items() for e, v in zip(ENDS, t)]


# ------------------------------------------------------------------ refits
def run() -> None:
    from src.experiments import hirth_audit as ha
    from src.experiments.exp3_real_bounds import arms
    from src.method.bias_robust import grid, redispatch_keep
    from src.method.real_panel import THREE_AREA, git_head, load_panel, run_arm
    _write(BUDGET, budget())
    panel, head, bs = load_panel(THREE_AREA, "H"), git_head(), grid(BMAX)
    months = [a for a in arms(panel) if a[0] != "window"]
    keeps = {v: panel["keep"] if v == "headline" else panel["keep"] & redispatch_keep(panel, v)
             for v in ha.VARIANTS}
    cols = ("period", "lam", "defined", "feasible", "lo", "hi", "eps", "n_qh_lam", "n_event_days")
    mon, win, hir = [], [], []
    for b in bs:
        scaled = {**panel, "f": np.asarray(panel["f"], dtype=float) * np.exp(b)}
        for label, sel, _ in months:
            mon += [{"b": b, **{c: r.get(c) for c in cols}} for r in run_arm(scaled, "main", sel, label, False)]
        win += [{"b": b, **{c: r.get(c) for c in cols}}
                for r in run_arm(scaled, "main", panel["keep"], "window", False)]
        for v, keep in keeps.items():
            hir += ha.arm_cells(panel, keep, b, v, head)
        print(f"b {b:+.2f}", flush=True)
    _write(MONTHLY, mon)
    _write(WINDOW, win)
    _write(HIRTH, hir)


# ------------------------------------------------------------------ summaries
def _cells(path: Path) -> pl.DataFrame:
    return (pl.read_csv(path, infer_schema_length=0)
            .with_columns(pl.col("b", "lo", "hi").cast(pl.Float64, strict=False),
                          (pl.col("feasible") == "True").alias("feasible"))
            .with_columns(pl.col("b").round(4)))


def hull(c: pl.DataFrame, b_lo: float, b_hi: float) -> tuple[float, float]:
    q = c.filter((pl.col("b") >= b_lo - 1e-9) & (pl.col("b") <= b_hi + 1e-9) & pl.col("feasible"))
    if not q.height:
        raise ValueError("no feasible cell")
    return float(q["lo"].min()), float(q["hi"].max())


def configs() -> dict[str, pl.DataFrame]:
    """The pre-registered configuration (refitted here) and docs/26's selected one (its cells)."""
    from src.experiments.bias_regime import NZ_CELLS
    return {"pre-registered (V2)": _cells(WINDOW).with_columns(pl.lit("42").alias("seed")),
            "selected by docs/26 (reading B)": _cells(NZ_CELLS["daily"])}


def _grid_budgets() -> list[float]:
    return [round(i * STEP, 2) for i in range(int(round(BMAX / STEP)) + 1)]


def readings() -> list[dict]:
    from src.method.bias_robust_summary import V2_RULES
    rows = []
    for name, c in configs().items():
        for lam in SYM:
            per = [g for _, g in c.filter(pl.col("lam") == lam).group_by("seed")]
            for B in _grid_budgets():
                hs = [hull(g, -B, B) for g in per]
                lo, hi = (float(np.median([h[i] for h in hs])) for i in (0, 1))
                rows.append({"config": name, "lam": lam, "B": B, "lo": lo, "hi": hi,
                             "holds": bool(V2_RULES[lam][1](lo, hi)),
                             "n_seeds_holding": sum(bool(V2_RULES[lam][1](*h)) for h in hs),
                             "n_seeds": len(hs)})
    return rows


def claims() -> list[dict]:
    """H12, H23 and H24 (main class, bounded) by the audit's own verdict rule."""
    from src.experiments import hirth_audit as ha
    c, rows = _cells(HIRTH), []
    for m in ha.amended_mapping():
        if m["class"] != "main" or m["kind"] != "bounded":
            continue
        for v in ha.VARIANTS:
            for wt in ("unweighted", "weighted"):
                q = c.filter((pl.col("variant") == v)
                             & (pl.col("functional") == f"{m['quantity_type']}|{m['band_key']}|{wt}"))
                for B in _grid_budgets():
                    lo, hi = hull(q, -B, B)
                    rows.append({"claim_id": m["claim_id"], "variant": v, "weighting": wt,
                                 "hirth": ha.claim_share(m), "B": B, "lo": lo, "hi": hi,
                                 "verdict": ha.verdict_at(lo, hi, ha.claim_share(m), m["class"])})
    return rows


def monthly() -> list[dict]:
    """Informative months per functional (width below a quarter of its range) and the C0 verdict rule."""
    c, rows = _cells(MONTHLY).filter(pl.col("defined") == "True"), []
    for lam in ("L1", "L2", "L3", "L4", "L6", "L7"):
        mx = 2.0 if lam == "L6" else 1.0
        g = c.filter(pl.col("lam") == lam)
        ms = sorted(g["period"].unique().to_list())
        for B in _grid_budgets():
            w = {m: hull(g.filter(pl.col("period") == m), -B, B) for m in ms}
            inf = [m for m, (lo, hi) in w.items() if hi - lo < 0.25 * mx]
            rows.append({"lam": lam, "B": B, "n_informative": len(inf), "n_months": len(ms),
                         "identifiable_by_C0": len(inf) >= len(ms) / 2, "months": "|".join(inf)})
    return rows


def signed() -> list[dict]:
    """Second use of b-hat_H: keep its sign. H above A by b means rescaling H by exp(-b), so the
    set is the hull over b in [-upper, -lower], rounded outwards to the grid."""
    from src.experiments import hirth_audit as ha
    from src.method.bias_robust_summary import V2_RULES
    s = {r["end"]: r["signed_value"] for r in sources() if r["source"] == "b_hat_H"}
    lo_b = round(math.floor(round(-s["upper"] / STEP, 6)) * STEP, 2)
    hi_b = round(math.ceil(round(-s["lower"] / STEP, 6)) * STEP, 2)
    rows = []
    for name, c in configs().items():
        for lam in SYM:
            hs = [hull(g, lo_b, hi_b) for _, g in c.filter(pl.col("lam") == lam).group_by("seed")]
            lo, hi = (float(np.median([h[i] for h in hs])) for i in (0, 1))
            rows.append({"item": READING[lam], "config": name, "b_from": lo_b, "b_to": hi_b, "lo": lo,
                         "hi": hi, "verdict": "holds" if V2_RULES[lam][1](lo, hi) else "fails"})
    c = _cells(HIRTH).filter(pl.col("variant") == "headline")
    for m in ha.amended_mapping():
        if m["claim_id"] in ("H23", "H24"):
            for wt in ("unweighted", "weighted"):
                lo, hi = hull(c.filter(pl.col("functional") == f"{m['quantity_type']}|{m['band_key']}|{wt}"), lo_b, hi_b)
                rows.append({"item": f"{m['claim_id']} (Hirth {ha.claim_share(m):.2f}), {wt}",
                             "config": "pre-registered (V2)", "b_from": lo_b, "b_to": hi_b, "lo": lo, "hi": hi,
                             "verdict": ha.verdict_at(lo, hi, ha.claim_share(m), m["class"])})
    return rows


def summarise() -> None:
    _write(SOURCES, sources())
    _write(READINGS, readings())
    _write(CLAIMS, claims())
    _write(MONTHLY_SUMMARY, monthly())
    _write(SIGNED, signed())
    figure()


# ------------------------------------------------------------------ figure
def figure() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    src = {(r["source"], r["end"]): r["B_size"] for r in sources()}
    rd = pl.read_csv(READINGS).filter(pl.col("config") == "pre-registered (V2)")
    cl = pl.read_csv(CLAIMS).filter((pl.col("variant") == "headline") & (pl.col("weighting") == "unweighted"))
    panels = [(lam, rd.filter(pl.col("lam") == lam), READING[lam], line) for lam, line in
              (("L1", None), ("L2", 0.5), ("L3", 0.75), ("L6", 0.5))]
    panels += [(k, cl.filter(pl.col("claim_id") == k), t, v) for k, t, v in
               (("H23", "Curtailment rate, price < 0 (H23)", 0.25), ("H24", "Response rate, price < 0 (H24)", 0.37))]
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.2), sharex=True)
    for ax, (key, d, title, line) in zip(axes.flat, panels):
        band = ax.axvspan(src["b_hat_H", "lower"], src["b_hat_H", "upper"], color="#E4E4E0", lw=0, zorder=0)
        est = ax.axvline(src["b_hat_H", "estimate"], color="#52514E", lw=1.5, zorder=1)
        h1 = ax.axvline(src["h1_own", "estimate"], color="#52514E", lw=1.2, ls=":", zorder=1)
        rng = ax.fill_between(d["B"], d["lo"], d["hi"], color="#0072B2", alpha=0.35, lw=0, zorder=2)
        ax.plot(d["B"], d["lo"], color="#0072B2", lw=2, zorder=3)
        ax.plot(d["B"], d["hi"], color="#0072B2", lw=2, zorder=3)
        if line is not None:
            thr = ax.axhline(line, color="#D55E00", lw=1.5, ls="--", zorder=4)
        ax.set_title(title, loc="left", fontsize=11.5)
        ax.set_xlim(0, BMAX)
        ax.set_ylim((-1, 1) if key == "L6" else (0, 1))
    for ax in axes[1]:
        ax.set_xlabel("bias allowance B")
    for ax in axes[:, 0]:
        ax.set_ylabel("share")
    fig.legend([rng, thr, est, band, h1],
               ["range at B", "threshold, or Hirth's value (H23, H24)", "b̂_H, estimate", "b̂_H, 95% interval",
                "H1's own bias (the S2 number)"], loc="lower center", ncol=5, frameon=False, fontsize=10)
    fig.suptitle("Post-hoc, exploratory: pre-registered model, every range against the bias allowance B",
                 x=0.01, ha="left", fontsize=12.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.98))
    fig.savefig(FIG, dpi=200, metadata={"Software": None})
    plt.close(fig)


# ------------------------------------------------------------------ docs/24c blocks
def _md(head: list[str], rows: list[list[str]]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(r) + " |" for r in rows])


def _src() -> dict:
    return {(r["source"], r["end"]): r for r in pl.read_csv(SOURCES).iter_rows(named=True)}


def sources_table() -> str:
    s = _src()
    return _md(["source", "signed value [95% interval]", "B at the smaller end", "B at the estimate", "B at the larger end"],
               [[SOURCE_TEXT[k], f"{s[k, 'estimate']['signed_value']:+.4f} "
                 f"[{min(s[k, e]['signed_value'] for e in ENDS):+.4f}, {max(s[k, e]['signed_value'] for e in ENDS):+.4f}]",
                 *(f"{s[k, e]['B_on_grid']:.2f}" for e in ENDS)] for k in SOURCE_TEXT])


def budget_table() -> str:
    rows = []
    for r in pl.read_csv(BUDGET).iter_rows(named=True):
        if r["model"] == "H2" and r["unit"] != AGG:
            continue
        rows.append([r["model"], r["unit"], r["arm"], f"{r['n_target_qh']:,} / {r['n_target_days']} ({r['share_of_target_kept']:.1%})",
                     f"{r['raw_mean_log_H_over_Ahat']:+.4f} [{r['raw_lo']:+.4f}, {r['raw_hi']:+.4f}]",
                     f"{r['lookalike_mean_log_G_over_Ahat']:+.4f}",
                     f"{r['b_hat_H']:+.4f} [{r['b_hat_H_lo']:+.4f}, {r['b_hat_H_hi']:+.4f}]",
                     f"[{r['joint_days_lo']:+.4f}, {r['joint_days_hi']:+.4f}]"])
    return _md(["model", "unit", "arm", "negative-price quarter-hours / days (share kept)", "mean log(H/Â)",
                "look-alike mean log(G/Â)", "b̂_H, corrected", "interval with shared day draws"], rows)


def readings_table() -> str:
    s, d = _src(), pl.read_csv(READINGS)
    rows = []
    for cfg_name in d["config"].unique(maintain_order=True):
        for lam in SYM:
            q = {round(r["B"], 2): r for r in d.filter((pl.col("config") == cfg_name) & (pl.col("lam") == lam)).iter_rows(named=True)}
            def cell(B):
                r = q[round(B, 2)]
                seeds = f", {r['n_seeds_holding']}/{r['n_seeds']} seeds" if r["n_seeds"] > 1 else ""
                return f"{'holds' if r['holds'] else '**fails**'} [{r['lo']:.3f}, {r['hi']:.3f}]{seeds}"
            rows.append([cfg_name, READING[lam], cell(0.0), *(cell(s["b_hat_H", e]["B_on_grid"]) for e in ENDS)])
    B = [f"{s['b_hat_H', e]['B_on_grid']:.2f}" for e in ENDS]
    return _md(["model", "reading", "B = 0", f"B = {B[0]} (b̂_H lower)", f"B = {B[1]} (b̂_H estimate)", f"B = {B[2]} (b̂_H upper)"], rows)


def claims_table() -> str:
    s, d = _src(), pl.read_csv(CLAIMS)
    rows = []
    for k in ("H23", "H24", "H12"):
        for (v, wt), g in d.filter(pl.col("claim_id") == k).group_by(["variant", "weighting"], maintain_order=True):
            q = {round(r["B"], 2): r for r in g.iter_rows(named=True)}
            cell = lambda B: f"{q[round(B, 2)]['verdict']} [{q[round(B, 2)]['lo']:.3f}, {q[round(B, 2)]['hi']:.3f}]"
            rows.append([f"{k} ({g['hirth'][0]:.2f})", v, wt, cell(0.0), *(cell(s["b_hat_H", e]["B_on_grid"]) for e in ENDS)])
    B = [f"{s['b_hat_H', e]['B_on_grid']:.2f}" for e in ENDS]
    return _md(["claim (Hirth)", "variant", "weighting", "B = 0", f"B = {B[0]}", f"B = {B[1]}", f"B = {B[2]}"], rows)


def all_sources_table() -> str:
    """Verdict only, pre-registered model, headline unweighted, at every source's B."""
    s = _src()
    rd = {(r["lam"], round(r["B"], 2)): r["holds"] for r in pl.read_csv(READINGS)
          .filter(pl.col("config") == "pre-registered (V2)").iter_rows(named=True)}
    cl = {(r["claim_id"], round(r["B"], 2)): r["verdict"] for r in pl.read_csv(CLAIMS)
          .filter((pl.col("variant") == "headline") & (pl.col("weighting") == "unweighted")).iter_rows(named=True)}
    rows = []
    for k in SOURCE_TEXT:
        for e in ENDS:
            B = round(s[k, e]["B_on_grid"], 2)
            rows.append([SOURCE_TEXT[k], e, f"{B:.2f}", *("holds" if rd[lam, B] else "**fails**" for lam in SYM),
                         cl["H23", B], cl["H24", B]])
    return _md(["source of B", "end", "B", *SYM.values(), "H23", "H24"], rows)


def monthly_table() -> str:
    s = _src()
    Bs = [0.0, *(round(s["b_hat_H", e]["B_on_grid"], 2) for e in ENDS)]
    d = {(r["lam"], round(r["B"], 2)): r for r in pl.read_csv(MONTHLY_SUMMARY).iter_rows(named=True)}
    sym = {**SYM, "L4": "λ₄", "L7": "λ₇"}
    return _md(["quantity", *(f"informative months, B = {B:.2f}" for B in Bs), "identifiable (C0 rule)"],
               [[sym[lam], *(f"{d[lam, B]['n_informative']}/{d[lam, B]['n_months']}" for B in Bs),
                 "yes" if any(d[lam, B]["identifiable_by_C0"] for B in Bs) else "no at every B"] for lam in sorted(sym)])


def signed_table() -> str:
    d = pl.read_csv(SIGNED)
    return _md([f"item, b from {d['b_from'][0]:+.2f} to {d['b_to'][0]:+.2f}", "model", "range", "result"],
               [[r["item"], r["config"], f"[{r['lo']:.3f}, {r['hi']:.3f}]", r["verdict"]] for r in d.iter_rows(named=True)])


TABLES = {"e4bp_sources": sources_table, "e4bp_budget": budget_table, "e4bp_readings": readings_table,
          "e4bp_claims": claims_table, "e4bp_all_sources": all_sources_table, "e4bp_monthly": monthly_table,
          "e4bp_signed": signed_table}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--summarise", action="store_true")
    a = ap.parse_args()
    if a.run:
        run()
    if a.summarise:
        summarise()
        for k, f in TABLES.items():
            print(f"\n{k}\n{f()}")


if __name__ == "__main__":
    main()
