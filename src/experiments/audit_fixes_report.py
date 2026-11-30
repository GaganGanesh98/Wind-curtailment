"""docs/24_audit_fixes.md: the generated blocks, every number read from artifacts/audit_fixes/.

    python -m src.experiments.doc_tables --write      # refreshes docs/24 with every other doc
"""

from __future__ import annotations

import polars as pl

from src.experiments import audit_fixes as af

SYM = {"L1": "λ₁", "L2": "λ₂", "L3": "λ₃", "L4": "λ₄", "L6": "λ₆"}
TESTED = {"L1": "λ₁ informative (width < 0.25)", "L2": "λ₂ ≥ 0.50", "L3": "λ₃ ≤ 0.75",
          "L6": "λ₆ ≤ 0.50"}


def _md(head: list[str], rows: list[list[str]]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(r) + " |" for r in rows])


def _f(x: float, p: int = 3) -> str:
    return f"{round(float(x), p) + 0.0:.{p}f}"


def _iv(lo: float, hi: float, p: int = 3) -> str:
    return f"[{_f(lo, p)}, {_f(hi, p)}]"


# ------------------------------------------------------------------ 1. redispatch

def redispatch() -> str:
    from src.method.redispatch_checks import OUT as CHECKS
    u = pl.read_csv(CHECKS).filter(pl.col("check") == "unit_check").row(0, named=True)
    t = {r["spread"]: r for r in pl.read_csv(af.RD_TOTALS).iter_rows(named=True)}
    s = {(r["spread"], r["mask"]): r for r in pl.read_csv(af.RD_SAMPLES).iter_rows(named=True)}
    o, n = t["stated_mean"], t["energy"]
    lines = [
        f"- Measures failing the unit check: {u['count']:,} of {u['of']:,} renewable reduction "
        f"measures (`artifacts/available_power_estimate/redispatch_checks.csv`). They are now "
        f"spread at stated MWh / actual duration; passing measures keep their stated mean MW.",
        "",
        _md(["three-area R energy, GWh", "old: stated mean MW", "new: energy / duration", "change"],
            [["every measure the reader parses (the audit's total)",
              f"{o['gwh_all_measures']:,.1f}", f"{n['gwh_all_measures']:,.1f}",
              f"{n['gwh_all_measures'] / o['gwh_all_measures'] - 1:+.1%}"],
             ["Experiment 3 window (Berlin dates)", f"{o['gwh_exp3_window']:,.1f}",
              f"{n['gwh_exp3_window']:,.1f}", f"{n['gwh_exp3_window'] / o['gwh_exp3_window'] - 1:+.1%}"]]),
        "",
        _md(["mask", "quarter-hours, old → new", "negative-price quarter-hours, old → new",
             "event days, old → new"],
            [[m, f"{s[('stated_mean', m)]['n_qh']:,} → {s[('energy', m)]['n_qh']:,}",
              f"{s[('stated_mean', m)]['n_neg_qh']:,} → {s[('energy', m)]['n_neg_qh']:,}",
              f"{s[('stated_mean', m)]['n_event_days']} → {s[('energy', m)]['n_event_days']}"]
             for m in ("M0", "M1")]),
        "",
    ]
    v = pl.read_csv(af.RD_SUMMARY, infer_schema_length=0)
    rows = []
    for r in v.iter_rows(named=True):
        rows.append([TESTED[r["lam"]], r["arm"],
                     f"{_iv(float(r['lo_B0_old']), float(r['hi_B0_old']), 4)} → "
                     f"{_iv(float(r['lo_B0_new']), float(r['hi_B0_new']), 4)}",
                     f"{'yes' if r['holds_B0_old'] == 'true' else 'no'} → "
                     f"{'yes' if r['holds_B0_new'] == 'true' else 'no'}",
                     f"{r['breakdown_old']} → {r['breakdown_new']}",
                     f"{'yes' if r['sensitive_old'] == 'true' else 'no'} → "
                     f"{'yes' if r['sensitive_new'] == 'true' else 'no'}"])
    lines.append(_md(["reading", "mask", "interval at B = 0, old → new", "holds at B = 0",
                      "breakdown B", "sensitive (docs/11 rule)"], rows))
    same = all(r["breakdown_old"] == r["breakdown_new"] and r["holds_B0_old"] == r["holds_B0_new"]
               and r["sensitive_old"] == r["sensitive_new"] for r in v.iter_rows(named=True))
    lines += ["", f"- Verdicts, breakdowns and sensitivity labels under M0 and M1: "
                  f"{'unchanged' if same else 'CHANGED, see the table'}."]
    return "\n".join(lines)


# ------------------------------------------------------------------ 2. seed noise

def _seed_bounds() -> pl.DataFrame:
    return pl.read_csv(af.SEED_BOUNDS).filter(pl.col("grid") == "coarse")


def seeds_b0() -> str:
    b = _seed_bounds().filter(pl.col("B") == 0.0)
    g = {(r["lam"], r["side"]): r for r in b.iter_rows(named=True)}
    rows = []
    for lam in af.SEED_LAMS:
        lo, hi = g[(lam, "lo")], g[(lam, "hi")]
        rows.append([SYM[lam], _iv(lo["seed42"], hi["seed42"]), _iv(lo["median"], hi["median"]),
                     f"{_iv(lo['min'], lo['max'])} / {_iv(hi['min'], hi['max'])}",
                     f"{lo['mc_se_median']:.4f} / {hi['mc_se_median']:.4f}",
                     f"{lo['mc_sd']:.4f} / {hi['mc_sd']:.4f}"])
    e = g[("eps", "eps_b0")]
    rows.append(["ε", _f(e["seed42"], 4), _f(e["median"], 4), _iv(e["min"], e["max"], 4),
                 f"{e['mc_se_median']:.5f}", f"{e['mc_sd']:.5f}"])
    return _md(["quantity, B = 0", "seed 42 (pre-registered)", "median over seeds",
                "min–max over seeds (lower / upper)", "MC SE of the median (lower / upper)",
                "single-seed MC sd (lower / upper)"], rows)


def seeds_mc() -> str:
    b = pl.read_csv(af.SEED_BOUNDS)
    n = int(b["n_seeds"].min())
    worst = b.sort("mc_se_median", descending=True).row(0, named=True)
    sd = b.sort("mc_sd", descending=True).row(0, named=True)
    return (f"- Seeds: {n} (the pre-registered 42 and 1 to 19), each with the pre-registered "
            f"5,000 day-block draws and the 95th percentile. Rows summarised: "
            f"{b.height:,} (functional × side × B on both grids, and ε).\n"
            f"- Largest MC SE of a reported median: {worst['mc_se_median']:.4f} "
            f"({SYM.get(worst['lam'], worst['lam'])} {'upper' if worst['side'] == 'hi' else 'lower'}"
            f" bound, B = {worst['B']:.4f}, {worst['grid']} grid); below the 0.002 target for "
            f"{int(b['mc_se_below_target'].sum()):,} of {b.height:,} rows.\n"
            f"- Largest single-seed MC sd: {sd['mc_sd']:.4f} "
            f"({SYM.get(sd['lam'], sd['lam'])} {'upper' if sd['side'] == 'hi' else 'lower'} bound): "
            f"the Monte Carlo error of a one-seed result such as the pre-registered run.")


def seeds_breakdowns() -> str:
    k = pl.read_csv(af.SEED_BREAKDOWNS, infer_schema_length=0)
    rows = []
    for r in k.sort(["grid", "lam"], descending=[False, False]).iter_rows(named=True):
        grid = "pre-registered 0.01" if r["grid"] == "coarse" else "post-hoc 0.0025 (docs/10)"
        rows.append([TESTED[r["lam"]], grid, r["breakdown_seed42"], r["breakdown_median"],
                     f"{r['breakdown_min']} to {r['breakdown_max']}",
                     r["distinct_breakdowns"].replace("|", ", "), r["stability"],
                     f"{r['n_seeds_holding_at_anchor']} of {r['n_seeds']} at B = "
                     f"{float(r['anchor_needs_B']):.4f}"])
    return _md(["reading", "grid", "breakdown, seed 42", "breakdown, median over seeds",
                "range over seeds", "distinct values", "label",
                "seeds in which it holds at the B the H anchor's bias needs"], rows)


# ------------------------------------------------------------- 3. eps sensitivity

def eps_table() -> str:
    t = pl.read_csv(af.EPS_TABLE, infer_schema_length=None)
    rows = []
    for r in t.sort(["lam", "block", "percentile"]).iter_rows(named=True):
        rows.append([TESTED[r["lam"]], f"{r['block']} ({r['n_blocks']} blocks)",
                     f"{r['percentile']:g}" + (" (pre-registered)" if r["preregistered"] else ""),
                     _f(r["eps_b0"], 4), _iv(r["lo_B0"], r["hi_B0"]),
                     "yes" if r["holds_B0"] else "no", r["breakdown"]])
    return _md(["reading", "bootstrap block", "percentile", "ε at b = 0 (median over seeds)",
                "interval at B = 0", "holds at B = 0", "breakdown B (0.01 grid)"], rows)


# --------------------------------------------------------------- 4. daily shares

def _share(day: str, cohort: str) -> float:
    from src.method.cohort_shares_daily import load_daily
    d = load_daily().filter((pl.col("day") == day) & pl.col("area").is_in(list(af.THREE)))
    return float(d.filter(pl.col("cohort") == cohort)["capacity_mw"].sum() / d["capacity_mw"].sum())


def _static(cohort: str) -> float:
    s = pl.read_csv(af.REPO_ROOT / "artifacts" / "method_inputs" / "mastr_cohort_shares.csv").filter(
        pl.col("area").is_in(list(af.THREE)))
    return float(s.filter(pl.col("cohort") == cohort)["capacity_mw"].sum() / s["capacity_mw"].sum())


def shares_values() -> str:
    from src.method.cohort_shares_daily import UNITS_LOG, load_daily
    u = pl.read_csv(UNITS_LOG, schema_overrides={"EinheitBetriebsstatus": pl.String})
    d38 = u.filter(pl.col("EinheitBetriebsstatus") == "38")
    d37 = u.filter(pl.col("EinheitBetriebsstatus") == "37")
    proxy = u.filter((pl.col("EinheitBetriebsstatus") == "38")
                     & (pl.col("control_area_source") == "state proxy"))
    d = load_daily().filter(pl.col("area").is_in(list(af.THREE)))
    oos = lambda day: float(d.filter((pl.col("day") == day)
                                     & (pl.col("cohort") == "out_of_support"))["capacity_mw"].sum())
    rows = [[day, f"{_share(day, 'post_feb2025_qh'):.1%}", f"{_share(day, 'out_of_support'):.1%}"]
            for day in ("2025-10-01", "2025-12-31", "2026-01-01", "2026-04-01", "2026-09-30")]
    rows.append(["static snapshot (2026-10-31), the pre-registered run",
                 f"{_static('post_feb2025_qh'):.1%}", f"{_static('out_of_support'):.1%}"])
    return "\n".join([
        _md(["day", "post-Feb-2025 cohort, share of three-area capacity",
             "out-of-support cohort, share"], rows),
        "",
        f"- Decommissioned units (status 38) now counted while they operated: "
        f"{int(d38['units'].sum()):,} units, {d38['mw'].sum():,.1f} MW nationally, of which "
        f"{int(d38['decommissioned_in_or_after_window'].sum()):,} were decommissioned on or after "
        f"2025-10-01. Their control area is the federal-state proxy for "
        f"{int(proxy['units'].sum()):,} units ({proxy['mw'].sum():,.1f} MW).",
        f"- Temporarily shut down units (status 37, no date), left out as in the snapshot: "
        f"{int(d37['units'].sum())} units, {d37['mw'].sum():.1f} MW.",
        f"- The 2005 vintage leaves support on 2026-01-01: three-area out-of-support capacity "
        f"rises by {oos('2026-01-01') - oos('2025-12-31'):,.1f} MW overnight. In the static run it "
        f"was out of support for the whole window.",
    ])


def shares_proxy_by_state() -> str:
    from src.method.cohort_shares_daily import PROXY_BY_STATE
    t = pl.read_csv(PROXY_BY_STATE, schema_overrides={"Bundesland": pl.String})
    rows = [[r["state"], r["proxy_control_area"], f"{r['units']:,}", f"{r['mw']:,.1f}",
             f"{r['units_decommissioned_in_or_after_window']:,} / "
             f"{r['mw_decommissioned_in_or_after_window']:,.1f}",
             f"{r['n_tsos_in_register']} ({r['tsos_in_register'].replace('|', ', ')})",
             f"{r['register_capacity_share_in_proxy_tso']:.1%}",
             "**yes**" if r["served_by_more_than_one_tso"] else "no"] for r in t.iter_rows(named=True)]
    rows.append(["total", "", f"{int(t['units'].sum()):,}", f"{t['mw'].sum():,.1f}",
                 f"{int(t['units_decommissioned_in_or_after_window'].sum()):,} / "
                 f"{t['mw_decommissioned_in_or_after_window'].sum():,.1f}", "", "", ""])
    flagged = t.filter(pl.col("served_by_more_than_one_tso"))
    return (_md(["federal state", "proxy control area", "units", "MW",
                 "of which decommissioned on or after 2025-10-01: units / MW",
                 "control areas of the state's operating units in the register",
                 "operating capacity in the proxy's control area", "served by more than one TSO"], rows)
            + f"\n\nStates served by more than one TSO hold {int(flagged['units'].sum()):,} of these "
              f"units ({flagged['mw'].sum():,.1f} MW). Each of them is now split across its state's "
              f"control areas by the register's capacity shares (table below); the units in the other "
              f"states keep the proxy, which the register confirms there.")


def shares_state_allocation() -> str:
    from src.method.cohort_shares_daily import STATE_ALLOCATION
    t = pl.read_csv(STATE_ALLOCATION, schema_overrides={"Bundesland": pl.String}).filter(
        pl.col("served_by_more_than_one_tso"))
    rows = [[r["units_group"], r["state"], r["control_area"], f"{r['register_capacity_share']:.2%}",
             f"{r['mw_proxy']:,.1f}", f"{r['mw_allocated']:,.1f}",
             f"{r['mw_allocated'] - r['mw_proxy']:+,.1f}"] for r in t.iter_rows(named=True)]
    lines = []
    for g, what in (("decommissioned", "decommissioned capacity (over the units' whole operating lives; "
                                       "only the days a unit was still operating inside the window enter "
                                       "the shares)"),
                    ("operating", "operating capacity (present on every day after commissioning)")):
        tg = t.filter(pl.col("units_group") == g)
        moved = float((tg["mw_allocated"] - tg["mw_proxy"]).clip(lower_bound=0).sum())
        by_area = (tg.group_by("control_area").agg((pl.col("mw_allocated") - pl.col("mw_proxy")).sum().alias("d"))
                   .sort("control_area"))
        lines.append(f"- {g.capitalize()} units: {int(tg['units'].sum()):,} units, {moved:,.1f} MW of {what} "
                     "changes control area ("
                     + ", ".join(f"{r['control_area']} {r['d']:+,.1f}" for r in by_area.iter_rows(named=True))
                     + " MW).")
    return (_md(["units", "federal state", "control area", "register capacity share", "MW on the proxy",
                 "MW after allocation", "change"], rows) + "\n\n" + "\n".join(lines))


def shares_operating_proxy() -> str:
    from src.method.cohort_shares_daily import SNAPSHOT_PROXY, UNITS_LOG
    u = pl.read_csv(UNITS_LOG, schema_overrides={"EinheitBetriebsstatus": pl.String}).filter(
        (pl.col("EinheitBetriebsstatus") == "35") & (pl.col("control_area_source") == SNAPSHOT_PROXY))
    return (f"**Operating units on the proxy (30 Nov 2026, second step).** The snapshot itself puts "
            f"{int(u['units'].item()):,} operating units ({float(u['mw'].item()):,.1f} MW, "
            f"`artifacts/audit_fixes/cohort_shares_daily_units.csv`, row `35, {SNAPSHOT_PROXY}`) on the "
            "federal-state proxy, because the register gives them no grid connection.")


def shares_b0() -> str:
    t = pl.read_csv(af.SHARES_TABLE)
    rows = []
    for r in t.iter_rows(named=True):
        lam = r["lam"]
        rows.append([SYM[lam], _iv(r["static_lo_seed42"], r["static_hi_seed42"]),
                     _iv(r["daily_lo_seed42"], r["daily_hi_seed42"]),
                     _iv(r["static_lo_median"], r["static_hi_median"]),
                     _iv(r["daily_lo_median"], r["daily_hi_median"]),
                     f"{_iv(r['daily_lo_min'], r['daily_lo_max'])} / "
                     f"{_iv(r['daily_hi_min'], r['daily_hi_max'])}"])
    return _md(["functional, B = 0", "old: static shares, seed 42", "new: daily shares, seed 42",
                "old, median over seeds", "new, median over seeds",
                "new, min–max over seeds (lower / upper)"], rows)


# ------------------------------------------------------------- 5. direct estimator

def direct() -> str:
    rd = {r["lam"]: r for r in pl.read_csv(
        af.REPO_ROOT / "artifacts" / "exp3_german_application" / "readings_table.csv",
        infer_schema_length=None).iter_rows(named=True)}
    iv = pl.read_csv(af.REPO_ROOT / "artifacts" / "exp3_german_application"
                     / "bias_robust_full_window_intervals.csv")
    rows = []
    for lam in ("L1", "L2"):
        d0 = af.direct_at(lam, 0.0)
        s0 = iv.filter((pl.col("lam") == lam) & (pl.col("B") == 0.0)).row(0, named=True)
        Bb = float(rd[lam]["breakdown_B"])
        sb = iv.filter((pl.col("lam") == lam) & ((pl.col("B") - Bb).abs() < 1e-9)).row(0, named=True)
        db = af.direct_at(lam, Bb)
        rows.append([SYM[lam], f"{d0['n_qh']} / {d0['n_days']}", _iv(s0["lo"], s0["hi"]),
                     f"{_f(d0['estimate'])} {_iv(d0['ci_lo'], d0['ci_hi'])}",
                     f"{_f(s0['hi'] - s0['lo'])} / {_f(d0['ci_hi'] - d0['ci_lo'])}",
                     f"{Bb:.2f}", _iv(sb["lo"], sb["hi"]), _iv(db["hull_lo"], db["hull_hi"])])
    return _md(["functional", "quarter-hours / event days", "identified set, B = 0",
                "direct: band mean of ĉ [day-block 95% CI]", "width: set / direct CI",
                "pre-registered breakdown B", "identified set at that B",
                "direct CI hull over b in [−B, B]"], rows)


# --------------------------------------------------------------------- 6. RQ1

def rq1() -> str:
    r = {x["scope"]: x for x in pl.read_csv(af.RQ1).iter_rows(named=True)}
    rows = [[k, f"{v['n_qh']:,} / {v['n_days']}", f"{v['mean_e_mw']:,.1f}", f"{v['mean_f_mw']:,.1f}",
             f"{100 * v['rel_bias']:.1f}% [{100 * v['ci_lo']:.1f}, {100 * v['ci_hi']:.1f}]"]
            for k, v in r.items()]
    return _md(["scope (DE, 2025-10-01 to 2026-10-28, price < 0)", "quarter-hours / event days",
                "mean G − F, MW", "mean F, MW", "relative bias [day-block 95% CI]"], rows)


TABLES = {"audit_redispatch": redispatch, "audit_seeds_mc": seeds_mc, "audit_seeds_b0": seeds_b0,
          "audit_seeds_breakdowns": seeds_breakdowns, "audit_eps_table": eps_table,
          "audit_shares_values": shares_values, "audit_shares_b0": shares_b0,
          "audit_shares_proxy_by_state": shares_proxy_by_state,
          "audit_shares_state_allocation": shares_state_allocation,
          "audit_shares_operating_proxy": shares_operating_proxy,
          "audit_direct": direct, "audit_rq1": rq1}
