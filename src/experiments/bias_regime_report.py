"""docs/26_bias_regime_results.md and docs/06b's verdict table: generated blocks, every number read
from artifacts/bias_regime/ (and Experiment 4's artifacts for docs/12b's restatement)."""

from __future__ import annotations

import json

import polars as pl

from src.experiments import bias_regime as br

SYM = {"L1": "λ₁", "L2": "λ₂", "L3": "λ₃", "L4": "λ₄", "L6": "λ₆",
       "NZ_0_5": "near-zero [0, 5]", "NZ_5_10": "near-zero (5, 10]", "NZ_10_20": "near-zero (10, 20]"}
TESTED = {"L1": "λ₁ informative (width < 0.25)", "L2": "λ₂ ≥ 0.50", "L3": "λ₃ ≤ 0.75",
          "L6": "λ₆ ≤ 0.50"}
BAND_ORDER = ("> 40", "(20, 40]", "(10, 20]", "(5, 10]", "[0, 5]", "< 0", "p > 20")


def _md(head, rows) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(r) + " |" for r in rows])


def _f(x, p=3) -> str:
    return f"{round(float(x), p) + 0.0:.{p}f}"


def _iv(lo, hi, p=3) -> str:
    return f"[{_f(lo, p)}, {_f(hi, p)}]"


def _bands() -> pl.DataFrame:
    return pl.read_csv(br.BANDS_CSV, infer_schema_length=None)


def bands_table(unit: str = br.AGG) -> str:
    t = _bands().filter(pl.col("unit") == unit)
    rows = []
    for band in BAND_ORDER:
        cells = [band + (" (anchor)" if band == "p > 20" else "")]
        for sample in ("all rows", "no-redispatch rows"):
            r = t.filter((pl.col("sample") == sample) & (pl.col("band") == band)).row(0, named=True)
            cells += [f"{r['n_qh']:,} / {r['n_days']}", f"{_f(r['gap'])} {_iv(r['gap_lo'], r['gap_hi'])}",
                      f"{_f(r['energy_gap'])} {_iv(r['energy_gap_lo'], r['energy_gap_hi'])}"]
        rows.append(cells)
    return _md(["band, €/MWh", "all rows: QH / days", "all rows: gap −mean log(G/H)",
                "all rows: 1 − ΣG/ΣH", "no-redispatch: QH / days",
                "no-redispatch: gap −mean log(G/H)", "no-redispatch: 1 − ΣG/ΣH"], rows)


def bands_areas() -> str:
    t = _bands()
    rows = []
    for unit in ("50Hertz", "Amprion", "TransnetBW"):
        for sample in ("all rows", "no-redispatch rows"):
            q = t.filter((pl.col("unit") == unit) & (pl.col("sample") == sample))
            cells = [unit, sample]
            for band in BAND_ORDER[:6]:
                r = q.filter(pl.col("band") == band).row(0, named=True)
                cells.append(f"{_f(r['gap'])} {_iv(r['gap_lo'], r['gap_hi'])}")
            rows.append(cells)
    z = t.filter(pl.col("n_g_nonpositive") > 0)
    note = (f"\n\nDeviation (docs/25 section 9): TransnetBW has quarter-hours with G = 0, where "
            f"log(G/H) is undefined; its log statistics use the G > 0 rows "
            f"({int(z.filter((pl.col('band') != 'p > 20') & (pl.col('sample') == 'all rows'))['n_g_nonpositive'].sum()):,} "
            f"quarter-hours left out over the six bands, all rows). No other unit has one, and the "
            f"deciding rows (aggregate) have none." if z.height else "")
    return _md(["area", "sample", *[f"gap, {b}" for b in BAND_ORDER[:6]]], rows) + note


def intraday() -> str:
    i = json.loads(br.INTRADAY.read_text())
    return (f"- Source: Netztransparenz, Index Ausgleichsenergiepreis (ID AEP), the volume-weighted "
            f"continuous-intraday price per quarter-hour product, public CSV download, UTC "
            f"(`{i['source']}` is not committed; `data/` never is).\n"
            f"- Rows: the aggregate's no-redispatch quarter-hours with day-ahead price in [0, 5]: "
            f"{i['n_qh']:,} on {i['n_days']} days; ID AEP present for {i['n_with_id_aep']:,}.\n"
            f"- ID AEP below zero in {i['n_id_aep_negative']:,} of them: share "
            f"{_f(i['share_negative'])} {_iv(*i['ci'])} (day-block 95% CI, median over 20 seeds); "
            f"median ID AEP {_f(i['median_id_aep'], 2)} €/MWh.\n"
            f"- Pre-registered threshold for \"most\": a share above {i['majority_threshold']:.2f}. "
            f"Met: {'yes' if i['most_negative'] else 'no'}.")


def decision() -> str:
    d = json.loads(br.DECISION.read_text())
    return (f"- g₀₋₅ (aggregate, no-redispatch rows): {_f(d['g_0_5'], 4)} "
            f"{_iv(*d['g_0_5_ci'], 4)}, on {d['n_qh_0_5']:,} quarter-hours and {d['n_days_0_5']} days.\n"
            f"- p > 20 anchor, same rows: {_f(d['anchor_gap'], 4)} {_iv(*d['anchor_ci'], 4)}; its "
            f"upper bound ranges over {_iv(*d['anchor_ci_hi_range_over_seeds'], 4)} across seeds.\n"
            f"- g₀₋₅ larger than the anchor's upper bound: {'yes' if d['larger'] else 'no'}"
            f"{' (seed-unstable)' if d['seed_unstable'] else ', in every seed'}.\n"
            f"- Intraday prices negative in most of those rows: "
            f"{'yes' if d['intraday'] and d['intraday']['most_negative'] else 'no'}.\n"
            f"- **Branch taken: {d['branch']}.**")


def _summary() -> pl.DataFrame:
    return pl.read_csv(br.SUMMARY, infer_schema_length=None)


def readings(configs=("reading B, daily shares, 20 seeds", "reading B, static shares, seed 42",
                      "current model, daily shares, 20 seeds",
                      "current model, static shares, seed 42"),
             budgets=("B = 0", "current B (H anchor)")) -> str:
    s, k = _summary(), pl.read_csv(br.BREAKS, infer_schema_length=0)
    rows = []
    for c in configs:
        for lam in br.V0_LAMS:
            cells = [c, TESTED[lam]]
            for b in budgets:
                r = s.filter((pl.col("config") == c) & (pl.col("lam") == lam)
                             & (pl.col("budget") == b)).row(0, named=True)
                seeds = f", {r['n_seeds_holding']}/{r['n_seeds']} seeds" if r["n_seeds"] > 1 else ""
                cells.append(f"{_iv(r['lo_median'], r['hi_median'])} "
                             f"{'holds' if r['holds_median'] else 'fails'}{seeds}")
            q = k.filter((pl.col("config") == c) & (pl.col("lam") == lam)).row(0, named=True)
            rng = (f" ({q['breakdown_min']} to {q['breakdown_max']}, {q['stability']})"
                   if int(q["n_seeds"]) > 1 else "")
            cells.append(f"{q['breakdown_median']}{rng}")
            rows.append(cells)
    B = s.filter(pl.col("budget") == "current B (H anchor)")["B"][0]
    return _md(["configuration", "reading", "B = 0 (median over seeds)",
                f"B = {B:.2f}, the current B", "breakdown B on the pre-registered grid"], rows)


def near_zero() -> str:
    s = _summary().filter(pl.col("lam").str.starts_with("NZ"))
    rows = []
    for c in ("reading B, daily shares, 20 seeds", "reading B, static shares, seed 42"):
        for lam in ("NZ_0_5", "NZ_5_10", "NZ_10_20"):
            cells = [c, SYM[lam]]
            for b in ("B = 0", "current B (H anchor)"):
                r = s.filter((pl.col("config") == c) & (pl.col("lam") == lam)
                             & (pl.col("budget") == b)).row(0, named=True)
                cells.append(_iv(r["lo_median"], r["hi_median"]))
            rows.append(cells)
    return _md(["configuration", "response (switched-off share at day-ahead price ≥ 0)",
                "identified set, B = 0", "identified set, current B"], rows)


def section7(configs=("current model, daily shares, 20 seeds",)) -> str:
    s = _summary()
    raw = br.b_hat_budgets()
    rows = []
    for c in configs:
        for label in ("b_hat_H trimmed point", "b_hat_H trimmed upper CI", "b_hat_H untrimmed point",
                      "b_hat_H untrimmed upper CI"):
            for lam in br.V0_LAMS:
                r = s.filter((pl.col("config") == c) & (pl.col("lam") == lam)
                             & (pl.col("budget") == label)).row(0, named=True)
                rows.append([c, f"{label} = {raw[label]:.4f} → B = {r['B']:.2f}", TESTED[lam],
                             f"{_iv(r['lo_median'], r['hi_median'])}",
                             f"{'holds' if r['holds_median'] else 'fails'} "
                             f"({r['n_seeds_holding']}/{r['n_seeds']} seeds)"])
    return _md(["configuration", "budget", "reading", "interval (median over seeds)", "verdict"], rows)


def reading_a_not_selected() -> str:
    s = _summary()
    rows = []
    for lam in br.V0_LAMS:
        r = s.filter((pl.col("config") == "current model, daily shares, 20 seeds")
                     & (pl.col("lam") == lam)
                     & (pl.col("budget") == "B_A (reading A, not selected)")).row(0, named=True)
        rows.append([TESTED[lam], f"{r['B']:.2f}", _iv(r["lo_median"], r["hi_median"]),
                     f"{'holds' if r['holds_median'] else 'fails'} ({r['n_seeds_holding']}/{r['n_seeds']} seeds)"])
    return _md(["reading", "B = B_A on the 0.01 grid", "interval (median over seeds)", "verdict"], rows)


def verdicts_06b() -> str:
    v = pl.read_csv(br.VERDICTS, infer_schema_length=None)
    rows = []
    for r in v.iter_rows(named=True):
        rows.append([SYM[r["lam"]], TESTED[r["lam"]], f"**{r['verdict']}**",
                     f"{r['B_tested']:.2f} (H anchor absolute bias {r['anchor_abs_bias']:.4f}; reading B model)",
                     f"{_iv(r['lo_at_B'], r['hi_at_B'])}, {r['n_seeds_holding_at_B']}/{r['n_seeds']} seeds",
                     f"{r['breakdown_median']} ({r['breakdown_range']})",
                     "yes" if r["breakdown_stability"] == "stable" else "no (seed-unstable)",
                     f"{r['before_verdict']} (breakdown {r['before_breakdown']})",
                     f"{'holds' if r['holds_at_b_hat_point'] else 'fails'} at {r['b_hat_point_B']:.2f}; "
                     f"{'holds' if r['holds_at_b_hat_upper'] else 'fails'} at {r['b_hat_upper_B']:.2f}"])
    rows += [[s, "no reading", "not identifiable", "—", "—", "—", "—", "not identifiable", "—"]
             for s in ("λ₄", "λ₅", "λ₇", "post-Feb-2025 cohort")]
    return _md(["claim", "pre-registered reading", "verdict", "B tested at",
                "interval at that B (median over seeds)", "breakdown B (range over seeds)",
                "breakdown seed-stable", "before docs/26 (pre-registered V2, seed 42)",
                "data-driven B from Experiment 4's b̂_H (secondary, current model)"], rows)


def exp4_naive() -> str:
    from src.method.learned_potential import naive
    n = pl.read_csv(naive.OUT)
    s = pl.read_csv(naive.ART / "lookalike_scores.csv").filter(pl.col("subset") == "all look-alike")
    rows = []
    for unit in ("three-area aggregate", "pooled area rows"):
        def cell(df, model=None, unit=unit):
            q = df.filter((pl.col("unit") == unit) & pl.col("metric").str.starts_with("sigma"))
            if model:
                q = q.filter(pl.col("model") == model)
            r = q.row(0, named=True)
            return f"{_f(r['value'], 4)} {_iv(r['lo'], r['hi'], 4)}"
        rows.append([unit, cell(n), cell(s, "L1"), cell(s, "L2"), cell(s, "N1"), cell(s, "F")])
    return _md(["unit (all look-alike rows)", "σ: F × constant (naive)", "σ: L1", "σ: L2",
                "σ: N1 (appendix)", "σ: F"], rows)


def idaep_split() -> str:
    from src.experiments import bias_regime_idaep_split as sp
    t = pl.read_csv(sp.OUT, infer_schema_length=None)
    rows = [[r["group"], r["cell"], f"{r['n_qh']:,} / {r['n_days']}",
             f"{_f(r['gap'])} {_iv(r['gap_lo'], r['gap_hi'])}", _f(r["energy_gap"])]
            for r in t.iter_rows(named=True)]
    get = lambda g, c: t.filter((pl.col("group") == g) & (pl.col("cell") == c)).row(0, named=True)
    res = get("[0, 5], no redispatch", "ID AEP >= 0")
    neg = get("[0, 5], no redispatch", "ID AEP < 0")
    anc = get("p > 20 anchor, no redispatch", "ID AEP < 0")
    ancp = get("p > 20 anchor, no redispatch", "ID AEP >= 0")
    caveats = [
        "",
        f"- In the deciding rows, the gap is {_f(neg['gap'])} where ID AEP < 0 and {_f(res['gap'])} "
        f"{_iv(res['gap_lo'], res['gap_hi'])} where ID AEP ≥ 0, so a residual gap of {_f(res['gap'])} "
        f"remains where the intraday price was not negative, "
        f"{res['gap'] / get('p > 20 anchor, no redispatch', 'all')['gap']:.1f} times the anchor's: the "
        f"intraday price does not explain the whole low-price gap.",
        f"- {anc['n_qh']:,} anchor rows (price > 20, no redispatch; {anc['n_days']} days) have a "
        f"negative ID AEP, with a gap of {_f(anc['gap'])}; without them the anchor is "
        f"{_f(ancp['gap'])}. So intraday-negative rows also sit inside the anchor, and the "
        f"anchor is not free of the behaviour reading B describes.",
        "- ID AEP is not a market-wide intraday price: it is the volume-weighted price of the last "
        "trades of the quarter-hour product up to 500 MW (topped up from the hour product), "
        "published the day after delivery. It marks a negative intraday market; it does not show "
        "that the plants concerned traded or responded there.",
        "- The split by H / max H is a crude wind-level proxy; the high-wind cells have few days, "
        "and the gap in the anchor rises with wind level on its own.",
        "- Written after the decision of section 3; it changes no branch and no verdict.",
    ]
    return _md(["rows", "cell", "QH / days", "gap −mean log(G/H) [day-block 95% CI]",
                "1 − ΣG/ΣH"], rows) + "\n" + "\n".join(caveats)


TABLES = {"br_bands_agg": bands_table, "br_bands_areas": bands_areas, "br_intraday": intraday,
          "br_decision": decision, "br_readings": readings, "br_near_zero": near_zero,
          "br_section7": section7,
          "br_section7_reading_b": lambda: section7(("reading B, daily shares, 20 seeds",)),
          "br_reading_a": reading_a_not_selected, "br_verdicts_06b": verdicts_06b,
          "exp4_naive": exp4_naive, "br_idaep_split": idaep_split}
