"""Results tables embedded in the active docs, generated from the committed artifacts.

    python -m src.experiments.doc_tables            # print every table
    python -m src.experiments.doc_tables --write    # refresh the marked blocks in docs/

Each table sits in its doc between `<!-- generated:NAME -->` and `<!-- /generated -->`.
`tests/test_reported_numbers.py` regenerates every block and requires it to match the doc
exactly, so a hand edit to a generated figure fails the suite.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import polars as pl

from src.method.read_results import load

REPO_ROOT = Path(__file__).resolve().parents[2]
ART = REPO_ROOT / "artifacts"
AP, E1, E2, E3 = (ART / "available_power_estimate", ART / "exp1_known_truth_validation",
                  ART / "exp2_bias_robustness_validation", ART / "exp3_german_application")
SYM = {"L1": "λ₁", "L2": "λ₂", "L3": "λ₃", "L4": "λ₄", "L5": "λ₅", "L6": "λ₆", "L7": "λ₇"}
QTY = {"L1": "fleet switched-off share, price in (−20, −5] €/MWh", "L2": "fleet switched-off share, price ≤ −50 €/MWh",
       "L3": "pre-2016 cohort response", "L4": "merged θ ≡ 0 group (collinear pair)",
       "L5": "counterfactual energy, GWh (threshold moved to 0)", "L6": "cohort contrast λ₃ − λ₄",
       "L7": "one member of the collinear pair"}


def _md(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def available_power_anchors() -> str:
    """H on both series (h_anchor_by_series.csv) and F, at price >= 0. Labelled by series:
    until 22 Nov 2026 this table called the operational row 'quality-assured'."""
    # The G + R row stays in the CSV but is not shown: R includes solar and offshore (docs/07).
    b = pl.read_csv(AP / "h_anchor_by_series.csv", infer_schema_length=None).filter(
        (pl.col("sample") == "price >= 0") & (pl.col("anchor") != "H, G+R"))
    a = pl.read_csv(AP / "error_anchors.csv", infer_schema_length=None).with_columns(
        *(pl.col(c).cast(pl.Float64, strict=False) for c in ("sigma", "sigma_lo", "sigma_hi", "bias")))
    t = a.filter((pl.col("anchor") == "T") & (pl.col("area") == "DE") & (pl.col("series") == "onshore")
                 & (pl.col("sample") == "price >= 0")).row(0, named=True)
    names = {("quality-assured", "H"): "projection H, quality-assured (primary)",
             ("quality-assured", "T|H-matched"): "day-ahead forecast F, same quarter-hours",
             ("quality-assured", "H, G+R"): "projection H against G + R (redispatch added back)",
             ("operational", "H"): "projection H, operational (for comparison)",
             ("operational", "T|H-matched"): "day-ahead forecast F, same quarter-hours"}
    rows = []
    for r in b.iter_rows(named=True):
        rows.append([names[(r["series"], r["anchor"])], f"{r['first_date']} to {r['last_date']}",
                     r["area"], f"{r['n_qh']:,}", str(r["n_days"]), f"{r['sigma']:.4f}",
                     f"[{r['sigma_lo']:.4f}, {r['sigma_hi']:.4f}]", f"{r['bias']:+.4f}",
                     f"[{r['bias_lo']:+.4f}, {r['bias_hi']:+.4f}]"])
    rows.append(["day-ahead forecast F, all quarter-hours", f"from {t['window_start']}", "DE",
                 f"{int(t['n_qh']):,}", str(int(t["n_days"])), f"{t['sigma']:.4f}",
                 f"[{t['sigma_lo']:.4f}, {t['sigma_hi']:.4f}]", f"{t['bias']:+.4f}",
                 f"[{float(t['bias_lo']):+.4f}, {float(t['bias_hi']):+.4f}]"])
    return _md(["estimate", "window", "area", "quarter-hours", "event days", "σ", "95% interval",
                "bias", "95% interval"], rows)


def available_power_adds_back() -> str:
    v = pl.read_csv(AP / "adds_back_verdicts.csv", infer_schema_length=0).filter(
        pl.col("series") == "quality-assured")
    order = {"50Hertz+Amprion+TransnetBW": 0, "50Hertz": 1, "Amprion": 2, "TransnetBW": 3, "TenneT": 4}
    rows = []
    for r in sorted(v.iter_rows(named=True), key=lambda r: order.get(r["area"], 9)):
        area = r["area"] + (" (excluded from the aggregate)" if r["area"] == "TenneT" else "")
        rows.append([area, f"{float(r['D']):+.4f}", f"[{float(r['D_lo']):+.4f}, {float(r['D_hi']):+.4f}]",
                     r["verdict"]])
    return _md(["area", "D", "95% interval", "verdict"], rows)


def _m(x: float, places: int) -> str:
    """A signed number with a typographic minus, as the docs write it."""
    return f"{x:.{places}f}".replace("-", "−")


def _h_rows() -> tuple[dict, dict, dict]:
    from src.experiments.available_power_anchors import primary_h
    return primary_h(), primary_h(series="operational"), primary_h(anchor="H, G+R")


def h_grid_note() -> str:
    """For pre-registered grid points calibrated on the operational series (Phase 2, 22 Nov 2026)."""
    q, o, _ = _h_rows()
    return (f"The grid values σ = {o['sigma']:.3f} and b = {_m(o['bias'], 3)} are the operational "
            f"series' values; the quality-assured series gives σ {q['sigma']:.4f} and bias "
            f"{_m(q['bias'], 4)} (`docs/03_available_power_estimate.md`).")


def h_scale_line() -> str:
    q, o, r = _h_rows()
    return (f"- For scale only: H's measured bias on price ≥ 0 quarter-hours is {_m(q['bias'], 4)} "
            f"(quality-assured series, Experiment 3 window; operational series {_m(o['bias'], 4)}; "
            f"against G + R {_m(r['bias'], 4)}); its bias during negative prices is not measured.")


def h_limitations() -> str:
    q, o, _ = _h_rows()
    return (f"- **H is not ground truth.** It behaves as if market curtailment is added back "
            f"(available-power\n  estimate), but not every projected-minus-observed difference is "
            f"voluntary curtailment, and its\n  σ = {q['sigma']:.3f} (quality-assured series; "
            f"operational {o['sigma']:.3f}) is a lower bound on its error.\n"
            f"- **The bias of H at negative prices cannot be measured.** It was measured at positive "
            f"prices\n  only ({_m(q['bias'], 4)}, quality-assured; operational {_m(o['bias'], 4)}); "
            f"experiment 3 therefore reports how much bias\n  each reading survives, not whether it holds.")


def redispatch_caveats() -> str:
    """docs/07: what R contains, read from redispatch_checks.csv and Q0b's gap_shares.csv."""
    c = pl.read_csv(AP / "redispatch_checks.csv")
    u = c.filter(pl.col("check") == "unit_check").row(0, named=True)
    comp = {r["item"]: r["share"] for r in c.filter(pl.col("check") == "composition").iter_rows(named=True)}
    g = pl.read_csv(AP / "gap_shares.csv", infer_schema_length=None).filter(
        (pl.col("series") == "quality-assured") & (pl.col("area") == "50Hertz+Amprion+TransnetBW")
        & (pl.col("estimator") == "H") & (pl.col("set") == "price < 0")).row(0, named=True)
    return (f"- **The redispatch series mixes in solar and offshore.** R is every renewable "
            f"reduction measure in the\n  Netztransparenz export; in the three areas "
            f"{comp['distribution-cluster aggregate (_CR_)']:.0%} of its energy is "
            f"distribution-cluster aggregates (which\n  carry solar), "
            f"{comp['offshore wind park (OWP)']:.0%} offshore wind parks and "
            f"{comp['substation (UW)']:.0%} substations "
            f"(`artifacts/available_power_estimate/redispatch_checks.csv`).\n  Q0b's and the kill "
            f"test's redispatch controls therefore over-subtract, which makes their conclusions\n"
            f"  conservative, and the {float(g['r_share']):.2%} redispatch share of H at negative "
            f"prices is an upper bound that\n  includes non-wind. Open: {u['count']:,} of "
            f"{u['of']:,} renewable reduction measures fail the check that mean MW times\n"
            f"  duration equals the stated MWh (more than 2% apart).")


def posthoc_06b_line() -> str:
    from src.experiments.exp3_posthoc_breakdown import comparison_values
    q = list(comparison_values().values())[1]
    return (f"Post-hoc (`docs/10_posthoc_breakdown_grid.md`): on a finer bias grid λ₁ and λ₆ hold at "
            f"H's measured bias of {q:.4f}, with almost no margin. The verdicts above are those of "
            f"the pre-registered 0.01 grid and stay as they are.")


def exp3_window() -> str:
    """docs/06: Experiment 3's window, areas and counts, and why some months have no row."""
    w = pl.read_csv(E3 / "window_months.csv")
    r0 = pl.read_csv(E3 / "bias_robust_full_window_cells.csv", infer_schema_length=0).row(0, named=True)
    kept = w.filter(pl.col("kept_qh") > 0)
    arms = kept.filter(pl.col("monthly_arm"))["month"].to_list()
    no_neg = kept.filter(~pl.col("monthly_arm"))["month"].to_list()
    no_mv = w.filter(~pl.col("market_value_published"))
    mv_txt = "; ".join(f"{r['month']} has {r['negative_qh_panel']} negative-price quarter-hours in "
                       f"the panel but no published market value, so it is outside the window"
                       for r in no_mv.iter_rows(named=True))
    import calendar
    y, m = (int(x) for x in kept["month"][-1].split("-"))
    last = f"{kept['month'][-1]}-{calendar.monthrange(y, m)[1]:02d}"
    return (f"- Window: {kept['month'][0]}-01 to {last} (Berlin dates; the last quarter-hour "
            f"starts 23:45), 50Hertz + Amprion + TransnetBW: {int(r0['n_qh_period']):,} quarter-hours, "
            f"{int(r0['n_neg_qh']):,} with a negative price on {int(r0['n_event_days'])} event days. "
            f"Monthly rows: {', '.join(arms)}. {' and '.join(no_neg)} have a market value but no "
            f"negative-price quarter-hour, so they have no monthly arm. {mv_txt}.")


def policy_verdict_rule() -> str:
    from src.experiments.exp3_policy_use import first_grid_at_or_above, h_anchor
    b = abs(h_anchor()["bias"])
    return (f"A verdict is robust when the reading still holds at B = {first_grid_at_or_above(b):.2f}, "
            f"the first tested allowance at or above H's measured bias of {b:.4f} (quality-assured "
            f"series), fragile when it breaks at or below that, and not identifiable when the "
            f"quantity has no reading.")


def exp1_coverage() -> str:
    rows = []
    for name, f in (("exact potential", "exact_potential_cells.csv"),
                    ("estimated potential", "estimated_potential_cells.csv")):
        d = load(E1 / f).filter(pl.col("cov").is_not_null())
        rows.append([name, f"{int(d['cov'].sum())}/{d.height}", f"{float(d['cov'].mean()):.3f}"])
    q = (pl.read_csv(E1 / "noise_dial_summary.csv").filter(pl.col("lam") == "L1")
           .sort(["noise", "sigma"], descending=[True, False]))
    for r in q.iter_rows(named=True):
        kind = "i.i.d." if r["noise"] == "iid" else "AR(1)"
        rows.append([f"noise dial, {kind} σ = {r['sigma']:g}", "—", f"{r['level_coverage']:.3f}"])
    return _md(["setting", "covered / scored", "coverage"], rows)


def exp1_informative() -> str:
    q = pl.read_csv(E1 / "noise_dial_summary.csv").filter(pl.col("noise") == "iid")
    sig = (0.0, 0.066, 0.18, 0.35)
    rows = []
    for lam in SYM:
        cells = []
        for s in sig:
            r = q.filter((pl.col("lam") == lam) & (pl.col("sigma") == s)).row(0, named=True)
            cells.append(f"{r['n_informative']}/{r['n_cells']}")
        rows.append([SYM[lam]] + cells)
    return _md(["functional", "σ = 0", "σ = 0.066 (H, operational)", "σ = 0.18 (F)", "σ = 0.35"], rows)


def exp2_bias_dial() -> str:
    c = pl.read_csv(E2 / "bias_dial_coverage.csv").filter(
        ~((pl.col("dial") == "q2b") & (pl.col("sigma") == 0.0))).sort(["sigma", "b"])
    rows = [[f"{r['sigma']:g}", f"{r['b']:+.3f}", f"{r['n_covered']}/{r['n_scored']}",
             f"{r['level_coverage']:.3f}", str(r["n_informative_and_missed"])] for r in c.iter_rows(named=True)]
    return _md(["σ", "bias b", "covered", "coverage", "informative and missed"], rows)


def exp2_bias_robust() -> str:
    c = pl.read_csv(E2 / "bias_robust_coverage.csv").sort(["b_true", "B"])
    rows = []
    for r in c.iter_rows(named=True):
        applies = str(r["criterion_applies"]).lower() == "true"
        rows.append([f"{r['B']:.2f}", f"{r['b_true']:+.3f}", f"{r['n_covered']}/{r['n_scored']}",
                     f"{r['coverage']:.3f}", "PASS" if applies and str(r["passes"]).lower() == "true"
                     else ("FAIL" if applies else "—")])
    return _md(["budget B", "true bias", "covered", "coverage", "criterion"], rows)


def _fmt(v: float, lam: str) -> str:
    places = 1 if lam == "L5" else 3
    return f"{round(v, places) + 0.0:.{places}f}"


def exp3_results() -> str:
    """docs/06's table. Since 22 Nov 2026 the B = 0 interval, the pre-registered reading V2
    tests, the largest B at which that reading holds (and the interval there) and the
    breakdown B are separate columns, so a B = 0 bound is never read as the robust one."""
    t = pl.read_csv(E3 / "results_table.csv", infer_schema_length=None).filter(pl.col("kind") == "quantity")
    rd = {r["lam"]: r for r in pl.read_csv(E3 / "readings_table.csv", infer_schema_length=None).iter_rows(named=True)}
    ss = {r["lam"]: r for r in pl.read_csv(E3 / "sample_sizes.csv").iter_rows(named=True)}
    rows = []
    for r in t.iter_rows(named=True):
        lam = r["lam"]
        interval = (f"[{_fmt(r['window_lo'], lam)}, {_fmt(r['window_hi'], lam)}]"
                    if r["window_lo"] is not None else "undefined")
        n = ss[lam]
        if lam in rd:
            h = rd[lam]
            tested = h["reading_tested"]
            hb = "none" if h["largest_B_holds"] is None else f"{h['largest_B_holds']:.2f}"
            hi = ("—" if h["largest_B_holds"] is None
                  else f"[{_fmt(h['lo_at_largest_B'], lam)}, {_fmt(h['hi_at_largest_B'], lam)}]")
            bk = str(h["breakdown_B"])
        else:
            tested, hb, hi, bk = "none pre-registered", "—", "—", "—"
        verdict = r["verdict"] + (f"; {r['sub_label']}" if r["sub_label"] else "")
        from src.experiments.audit_fixes import direct_cell
        d0 = direct_cell(lam)
        dB = (direct_cell(lam, float(rd[lam]["largest_B_holds"]))
              if lam in rd and rd[lam]["largest_B_holds"] is not None else d0)
        rows.append([SYM[lam], QTY[lam], interval, d0, f"{n['n_qh']:,} / {n['n_event_days']}",
                     tested, hb, hi, dB, bk, f"{r['real_H_k']}/{r['real_H_n']}", verdict])
    return _md(["quantity", "what it is", "full-window interval, H, B = 0",
                "direct estimate: band mean of ĉ [day-block 95% CI], B = 0 (valid only under the day-ahead-only exposure model; not valid under reading B)",
                "quarter-hours / event days", "pre-registered reading tested",
                "largest B at which it holds", "interval at that B",
                "direct estimate: CI hull over b in [−B, B] at that B (valid only under the day-ahead-only exposure model; not valid under reading B)", "breakdown B",
                "informative months, H", "monthly verdict (C0 rule)"], rows)


def _ex(s: str) -> str:
    return s.replace("|", "/")


def exp3_data_requirement() -> str:
    t = pl.read_parquet(ART / "exp3_data_requirement.parquet")
    rows = [[r["quantity"], r["sigma_label"], f"{r['sigma_H']:.3f}",
             r["largest_informative_B_label"],
             r["breakdown_B"] + (f" ({r['reading']})" if r["reading"] else ""), r["needs"]]
            for r in t.iter_rows(named=True)]
    return _md(["quantity", "highest informative σ (synthetic, best case)", "H's measured σ",
                "largest informative B on real data", "breakdown B (V0 reading)",
                "accuracy needed"], rows)


def exp3_policy_use() -> str:
    t = pl.read_parquet(ART / "exp3_policy_use.parquet")
    rows = [[r["row"], r["question"], f"{r['cohorts']} ({', '.join(r['rule_ids'].split('|'))})",
             r["range"], r["verdict"] + (f" (breakdown {r['breakdown_B']})"
                                         if r["breakdown_B"] not in ("", "no reading") else ""),
             r["data_requirement"]] for r in t.iter_rows(named=True)]
    return _md(["quantity", "policy question", "EEG cohort(s) (rule rows)",
                "current range, full window, B = 0", "verdict", "data requirement"], rows)


def exp3_policy_rules() -> str:
    import csv
    t = pl.read_parquet(ART / "exp3_policy_use.parquet")
    ids = sorted({i for r in t["rule_ids"].to_list() for i in r.split("|")})
    with open(REPO_ROOT / "data" / "reference" / "eeg_negative_price_rules.csv", newline="",
              encoding="utf-8") as fh:
        rr = {r["rule_id"]: r for r in csv.DictReader(fh)}
    rows = [[i, f"{rr[i]['commissioning_from'] or '…'} to {rr[i]['commissioning_to'] or '…'}",
             _ex(rr[i]["trigger"]), _ex(rr[i]["legal_basis"])] for i in ids]
    return _md(["rule", "commissioned", "trigger", "legal source (legal_basis column)"], rows)


def _sc():
    from src.experiments import spread_correction
    return spread_correction


TABLES = {"available_power_anchors": available_power_anchors,
          "available_power_adds_back": available_power_adds_back,
          "exp1_coverage": exp1_coverage, "exp1_informative": exp1_informative,
          "exp2_bias_dial": exp2_bias_dial, "exp2_bias_robust": exp2_bias_robust,
          "exp3_results": exp3_results, "exp3_data_requirement": exp3_data_requirement,
          "exp3_policy_use": exp3_policy_use, "exp3_policy_rules": exp3_policy_rules,
          "h_grid_note": h_grid_note, "h_scale_line": h_scale_line,
          "h_limitations": h_limitations, "policy_verdict_rule": policy_verdict_rule,
          "redispatch_caveats": redispatch_caveats, "posthoc_06b_line": posthoc_06b_line,
          "exp3_window": exp3_window,
          "exp4_design": lambda: __import__("src.method.learned_potential.config",
                                            fromlist=["design_text"]).design_text(),
          "exp4_amendment1": lambda: __import__("src.method.learned_potential.amendments",
                                                fromlist=["amendment1_text"]).amendment1_text(),
          "exp4_selection": lambda: _lp().selection_table(),
          "exp4_folds": lambda: _lp().folds_table(),
          "exp4_lookalike_all": lambda: _lp().lookalike_table("all look-alike"),
          "exp4_lookalike_sunny": lambda: _lp().lookalike_table("sunny look-alike days"),
          "exp4_criteria_step2": lambda: _lp().criteria(("L1", "L2")),
          "exp4_notes_step2": lambda: _lp().selection_note() + "\n" + _lp().sunny_note(),
          "exp4_expectation": lambda: _lp().expectation_note(),
          "exp4_cnn_selection": lambda: _lp().cnn_selection_table(),
          "exp4_cnn_grid_edge": lambda: _lp().cnn_selection_note(),
          "spread_correction_exp4": lambda: _sc().exp4_table(),
          "spread_correction_exp4_note": lambda: _sc().exp4_note(),
          "spread_correction_cnn_note": lambda: _sc().cnn_note(),
          "spread_correction_q0b": lambda: _sc().q0b_table(),
          "spread_correction_amendment1": lambda: _sc().amendment1_rule(),
          "split_state_movement": lambda: __import__("src.experiments.split_state_fix",
                                                     fromlist=["table"]).table(),
          "split_state_note": lambda: __import__("src.experiments.split_state_fix",
                                                 fromlist=["note"]).note(),
          "exp4_cnn_trace": lambda: _lp().trace_table(),
          "exp4_cnn_trace_note": lambda: _lp().trace_note(),
          "exp4_criteria_step3": lambda: _lp().criteria(("L1", "L2", "N1")),
          "exp4_bias_table": lambda: _lp().bias_table(),
          "exp4_arm_table": lambda: _lp().arm_table(),
          "exp4_arm_note": lambda: _lp().arm_note(),
          "exp4_summary": lambda: _lp().summary_text(),
          "exp4_subq_answer": lambda: _lp().subquestion_answer(),
          "exp4_limitations": lambda: _lp().limitations_text(),
          "exp4_future_work": lambda: _lp().future_work_text(),
          "rd_samples": lambda: _rs().table_samples(), "rd_rule": lambda: _rs().table_rule(),
          "rd_l1_widths": lambda: _rs().table_l1_widths(),
          "rd_l2_diagnosis": lambda: _rs().table_l2_diagnosis(), "rd_note": lambda: _rs().note(),
          "rd_docs07_line": lambda: _rs().docs07_line(),
          "posthoc_grid_design": lambda: _ph().design_text(),
          "posthoc_grid_results": lambda: _ph().results_table(),
          "posthoc_l1_edge": lambda: _ph().l1_edge_table(),
          "posthoc_grid_note": lambda: _ph().results_note(),
          "posthoc_docs06_line": lambda: _ph().docs06_line(),
          "hirth_mapping": lambda: _ha().mapping_table(),
          "hirth_mapping_counts": lambda: _ha().mapping_counts(),
          "hirth_design": lambda: _ha().design_text(),
          "hirth_amend_shares": lambda: _ha().amendment_shares_table(),
          "hirth_amend_classes": lambda: _ha().amendment_class_lines(),
          "hirth_counts": lambda: _ha().results_counts(),
          "hirth_results_main": lambda: _ha().results_main(),
          "hirth_results_plain": lambda: _ha().results_plain(),
          "hirth_results_cross": lambda: _ha().results_cross(),
          "hirth_exposure_line": lambda: _ha().exposure_line(),
          "hirth_product": lambda: _ha().product_table(),
          "hirth_product_note": lambda: _ha().product_note(),
          "hirth_masked_days": lambda: _ha().masked_days_note(),
          "exp4b_design": lambda: _e4b().design_text(),
          "exp4b_inputs": lambda: _e4b().inputs_text(),
          "exp4b_redispatch": lambda: _e4bf().redispatch_text(),
          "exp4b_clean": lambda: _e4bf().clean_text(),
          "exp4b_fleet": lambda: _e4bf().fleet_text(),
          "exp4b_dwd": lambda: _e4bf().dwd_text(),
          **{k: (lambda k=k: _af().TABLES[k]()) for k in (
              "audit_redispatch", "audit_seeds_mc", "audit_seeds_b0", "audit_seeds_breakdowns",
              "audit_eps_table", "audit_shares_values", "audit_shares_b0", "audit_direct",
              "audit_shares_proxy_by_state", "audit_shares_state_allocation", "audit_shares_operating_proxy",
              "audit_rq1")}}


TABLES.update({k: (lambda k=k: _brr().TABLES[k]()) for k in (
    "br_bands_agg", "br_bands_areas", "br_intraday", "br_decision", "br_readings", "br_near_zero",
    "br_section7", "br_section7_reading_b", "br_reading_a", "br_verdicts_06b", "exp4_naive",
    "br_idaep_split")})


def _brr():
    from src.experiments import bias_regime_report
    return bias_regime_report


def _af():
    from src.experiments import audit_fixes_report
    return audit_fixes_report


def _lp():
    from src.method.learned_potential import report
    return report


def _rs():
    from src.experiments import exp3_redispatch_sensitivity
    return exp3_redispatch_sensitivity


def _ph():
    from src.experiments import exp3_posthoc_breakdown
    return exp3_posthoc_breakdown


def _e4b():
    from src.method.learned_potential_v2 import config
    return config


def _e4bf():
    from src.method.learned_potential_v2 import facts
    return facts


def _ha():
    from src.experiments import hirth_audit
    return hirth_audit


TABLES.update({k: (lambda k=k: _e4bp().TABLES[k]()) for k in (
    "e4bp_sources", "e4bp_budget", "e4bp_readings", "e4bp_claims", "e4bp_all_sources",
    "e4bp_monthly", "e4bp_signed")})


def _e4bp():
    from src.experiments import exp4b_posthoc_budget
    return exp4b_posthoc_budget


BLOCK = re.compile(r"(<!-- generated:([a-z0-9_]+) -->\n)(.*?)(<!-- /generated -->)", re.S)


def refresh(text: str) -> str:
    return BLOCK.sub(lambda m: m.group(1) + TABLES[m.group(2)]() + "\n" + m.group(4), text)


def blocks(text: str) -> dict[str, str]:
    """The tables currently embedded in a doc, by name."""
    return {m.group(2): m.group(3) for m in BLOCK.finditer(text)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--table", choices=sorted(TABLES), help="print one table only")
    args = ap.parse_args()
    if args.table:
        print(TABLES[args.table]())
        return
    if not args.write:
        for k, f in TABLES.items():
            print(f"\n{k}\n{f()}")
        return
    for p in sorted((REPO_ROOT / "docs").glob("*.md")) + [REPO_ROOT / "README.md"]:
        t = p.read_text(encoding="utf-8")
        u = refresh(t)
        if u != t:
            p.write_text(u, encoding="utf-8")
            print("refreshed", p.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
