"""Old vs new numbers after removing the legacy-spread pin (docs/24 section 9, docs/12b correction).

    python -m src.experiments.spread_correction snapshot   # once: legacy values from LEGACY_COMMIT
    python -m src.experiments.doc_tables --write           # refreshes the generated tables

Commit 13ab804 pinned Experiment 4's clean set, figure 01 and Q0b's gap shares to the legacy
redispatch spread ("stated_mean"); claude/52 item 1 removed the pin, so all three now use the
corrected spread ("energy", docs/24 section 1). The legacy values are read once from the artifacts
as committed at LEGACY_COMMIT (the last commit before the regeneration) and stored in OLD; the new
values are always read from the current artifacts, so the tables check the new artifacts.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import polars as pl

REPO = Path(__file__).resolve().parents[2]
LEGACY_COMMIT = "4663507"
OLD = REPO / "artifacts" / "audit_fixes" / "spread_correction_old.csv"
E4 = "artifacts/exp4_learned_potential"
AP = "artifacts/available_power_estimate"
AGG = "50Hertz+Amprion+TransnetBW"
ALL = "all look-alike"
SIG, BIAS = "sigma (sd log G/Â)", "bias (mean log G/Â)"
NAIVE = "NAIVE (F × exp(median y), per area)"

AM1_UNITS = ("50Hertz", "Amprion", "TransnetBW", "pooled area rows", "aggregate (mean p over the areas)")

# (group, quantity, file, row filters, column, format)
Q = [
    ("exp4", "clean quarter-hours, 50Hertz, evaluation window", f"{E4}/clean_target_counts.csv",
     {"area": "50Hertz", "period": "evaluation window"}, "clean", "int"),
    ("exp4", "clean quarter-hours, Amprion, history", f"{E4}/clean_target_counts.csv",
     {"area": "Amprion", "period": "history"}, "clean", "int"),
    *[("exp4", f"target quarter-hours without overlap (Amendment 1), {u}", f"{E4}/domain_overlap.csv",
       {"unit": u}, "n_no_overlap", "int")
      for u in AM1_UNITS],
    *[("amend", f"target quarter-hours (Amendment 1), {u}", f"{E4}/domain_overlap.csv",
       {"unit": u}, "n_target", "int") for u in AM1_UNITS],
    ("exp4", "50Hertz negative-price quarter-hours with a clean look-alike", f"{E4}/overlap_diagnosis.csv",
     {"area": "50Hertz"}, "share_target_with_overlap", "pct1"),
    ("exp4", "aggregate look-alike σ, naive F × constant", f"{E4}/naive_baseline.csv",
     {"subset": ALL, "unit": "three-area aggregate", "metric": SIG}, "value", "f4"),
    *[("exp4", f"aggregate look-alike σ, {m}", f"{E4}/lookalike_scores.csv",
       {"subset": ALL, "model": m, "unit": "three-area aggregate", "metric": SIG}, "value", "f4")
      for m in ("L1", "L2", "N1", "F")],
    ("exp4", "pooled look-alike σ, naive F × constant", f"{E4}/naive_baseline.csv",
     {"subset": ALL, "unit": "pooled area rows", "metric": SIG}, "value", "f4"),
    ("exp4", "pooled look-alike σ, L1", f"{E4}/lookalike_scores.csv",
     {"subset": ALL, "model": "L1", "unit": "pooled area rows", "metric": SIG}, "value", "f4"),
    ("exp4", "aggregate look-alike bias, L2 (S2)", f"{E4}/lookalike_scores.csv",
     {"subset": ALL, "model": "L2", "unit": "three-area aggregate", "metric": BIAS}, "value", "f4"),
    ("exp4", "σ needed for a ±0.02 bias interval (L1)", f"{E4}/expectation_before_n1.csv",
     {"kind": "sigma_needed", "model": "L1"}, "sigma_needed", "f3"),
    *[("exp4", f"N1 selection loss, {la} × {ch}", f"{E4}/cnn_selection.csv",
       {"layers": la, "channels": ch}, "median_pinball_weighted", "f4")
      for la, ch in ((2, 16), (2, 32), (3, 16), (3, 32))],
    ("exp4", "N1 chosen layers", f"{E4}/cnn_selection.csv", {"chosen": True}, "layers", "int"),
    ("exp4", "N1 chosen channels", f"{E4}/cnn_selection.csv", {"chosen": True}, "channels", "int"),
    ("exp4", "b̂_H, aggregate, trimmed, corrected", f"{E4}/bias_budget.csv",
     {"unit": "three-area aggregate", "arm": "trimmed (primary)"}, "corrected", "f4"),
    ("exp4", "b̂_H, aggregate, trimmed, corrected, CI upper", f"{E4}/bias_budget.csv",
     {"unit": "three-area aggregate", "arm": "trimmed (primary)"}, "corrected_hi", "f4"),
    ("exp4", "Â arm, λ₁ upper bound at B = 0", f"{E4}/exp3_arm_readings.csv", {"lam": "L1"}, "A_hi_B0", "f3"),
    ("exp4", "Â arm, λ₂ lower bound at B = 0", f"{E4}/exp3_arm_readings.csv", {"lam": "L2"}, "A_lo_B0", "f3"),
    ("bias", "b̂_H budget, point (rounded up)", "artifacts/bias_regime/verdicts.csv", {"lam": "L1"},
     "b_hat_point_B", "f2"),
    ("bias", "b̂_H budget, CI upper (rounded up)", "artifacts/bias_regime/verdicts.csv", {"lam": "L1"},
     "b_hat_upper_B", "f2"),
    *[("q0b", f"Q0b D, {a}", f"{AP}/adds_back_verdicts.csv", {"series": "quality-assured", "area": a},
       "D", "f4") for a in (AGG, "50Hertz", "Amprion", "TransnetBW", "TenneT")],
    *[("q0b", f"Q0b verdict, {a}", f"{AP}/adds_back_verdicts.csv", {"series": "quality-assured", "area": a},
       "verdict", "str") for a in (AGG, "TenneT")],
    ("q0b", "gap share of H at price < 0, aggregate", f"{AP}/gap_shares.csv",
     {"series": "quality-assured", "area": AGG, "estimator": "H", "set": "price < 0"}, "gap_share", "f4"),
    ("q0b", "redispatch share of H at price < 0, aggregate (docs/07)", f"{AP}/gap_shares.csv",
     {"series": "quality-assured", "area": AGG, "estimator": "H", "set": "price < 0"}, "r_share", "pct2"),
    ("q0b", "bias of H against G + R, price ≥ 0", f"{AP}/h_anchor_by_series.csv",
     {"anchor": "H, G+R", "series": "quality-assured", "sample": "price >= 0"}, "bias", "f4"),
]


def _row(path: Path, filt: dict, col: str):
    d = pl.read_csv(path, infer_schema_length=None)
    for k, v in filt.items():
        d = d.filter(pl.col(k) == v)
    if d.height != 1:
        raise ValueError(f"{path.name} {filt}: {d.height} rows, want 1")
    return d[col][0]


def values(root: Path = REPO) -> dict[str, object]:
    return {q: _row(root / f, filt, col) for _, q, f, filt, col, _ in Q}


def snapshot(commit: str = LEGACY_COMMIT) -> Path:
    """Read the legacy values from the artifacts as committed at `commit`."""
    with tempfile.TemporaryDirectory() as t:
        for f in sorted({q[2] for q in Q}):
            out = Path(t) / f
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(subprocess.run(["git", "show", f"{commit}:{f}"], cwd=REPO, check=True,
                                           capture_output=True).stdout)
        v = values(Path(t))
    pl.DataFrame({"quantity": list(v), "value": [str(x) for x in v.values()],
                  "commit": commit}).write_csv(OLD)
    return OLD


def old_values() -> dict[str, str]:
    return dict(pl.read_csv(OLD, infer_schema_length=0).select(["quantity", "value"]).iter_rows())


def fmt(v, kind: str) -> str:
    if kind == "str":
        return str(v)
    if kind == "int":
        return f"{int(float(v)):,}"
    x = float(v)
    if kind.startswith("pct"):
        return f"{x:.{int(kind[3:])}%}"
    return f"{round(x, int(kind[1:])) + 0.0:.{int(kind[1:])}f}"


def _where(f: str, filt: dict) -> str:
    return f"`{Path(f).name}`, " + ", ".join(f"{k} = {v}" for k, v in filt.items())


def table(groups: tuple[str, ...]) -> str:
    old, new = old_values(), values()
    out = ["| quantity | legacy spread (pinned) | corrected spread | file, row |", "|---|---|---|---|"]
    for g, q, f, filt, _, kind in Q:
        if g in groups:
            out.append(f"| {q} | {fmt(old[q], kind)} | {fmt(new[q], kind)} | {_where(f, filt)} |")
    return "\n".join(out)


def selection_loss_changes() -> list[float]:
    """Relative change of every N1 selection loss, new / old - 1."""
    old, new = old_values(), values()
    return [float(new[q]) / float(old[q]) - 1 for _, q, *_ in Q if q.startswith("N1 selection loss")]


def clean_rows_added() -> dict[str, int]:
    old, new = old_values(), values()
    return {q: int(new[q]) - int(old[q]) for _, q, *_ in Q if q.startswith("clean quarter-hours")}


def _chosen(v) -> str:
    return f"{int(float(v['N1 chosen layers']))} × {int(float(v['N1 chosen channels']))}"


def exp4_note() -> str:
    a = clean_rows_added()
    parts = ", ".join(f"{q.removeprefix('clean quarter-hours, ')} {n:+d}" for q, n in a.items())
    return (f"- **Clean set.** Removing the pin made {sum(a.values())} more area quarter-hours clean "
            f"({parts}): renewable reduction measures that fail the unit check and state zero energy no "
            f"longer count as redispatch. Everything downstream of the clean set was refitted (domain "
            f"classifier, L1, L2, N1, scoring, b̂_H, the Experiment 3 arm).")


def cnn_note() -> str:
    old, new = old_values(), values()
    c = selection_loss_changes()
    lo, hi = min(abs(x) for x in c), max(abs(x) for x in c)
    sign = "all lower" if all(x < 0 for x in c) else ("all higher" if all(x > 0 for x in c) else "mixed")
    return (f"- **Architecture choice is not stable.** Correcting {sum(clean_rows_added().values())} "
            f"redispatch quarter-hours changed every selection loss by {int(lo * 100)}–{round(hi * 100)}% "
            f"({lo:.1%} to {hi:.1%}, {sign}) and flipped the chosen architecture from {_chosen(old)} to "
            f"{_chosen(new)}, so the CNN's architecture choice is not stable. {_chosen(new)} is the upper "
            f"corner of the selection grid, so the selection is still at a grid edge, now the opposite one. "
            f"The grid is not widened and the CNN is not refitted: it is an appendix model.")


def amendment1_failed(v: dict) -> list[str]:
    """Amendment 1's step-1 rule: the overlap check fails in every unit whose share of target
    quarter-hours without overlap is above OVERLAP_STOP_SHARE."""
    from src.method.learned_potential.config import OVERLAP_STOP_SHARE
    return [u for u in AM1_UNITS
            if int(float(v[f"target quarter-hours without overlap (Amendment 1), {u}"]))
            / int(float(v[f"target quarter-hours (Amendment 1), {u}"])) > OVERLAP_STOP_SHARE]


def amendment1_rule() -> str:
    """The step-1 rule applied to the step-1 counts (legacy spread) and to the regenerated ones."""
    from src.method.learned_potential.config import OVERLAP_STOP_SHARE
    old, new = old_values(), values()
    name = {"aggregate (mean p over the areas)": "three-area aggregate"}

    def cell(v, u):
        n = int(float(v[f"target quarter-hours without overlap (Amendment 1), {u}"]))
        N = int(float(v[f"target quarter-hours (Amendment 1), {u}"]))
        return f"{n:,} of {N:,} = {n / N:.1%}", ("**fails**" if n / N > OVERLAP_STOP_SHARE else "passes")

    out = [f"| unit | step 1 (legacy spread, `{LEGACY_COMMIT}`) | check at {OVERLAP_STOP_SHARE:.0%} "
           "| regenerated (corrected spread) | check at 10% |".replace("10%", f"{OVERLAP_STOP_SHARE:.0%}"),
           "|---|---|---|---|---|"]
    for u in AM1_UNITS:
        (a, ca), (b, cb) = cell(old, u), cell(new, u)
        out.append(f"| {name.get(u, u)} | {a} | {ca} | {b} | {cb} |")
    fo, fn = amendment1_failed(old), amendment1_failed(new)
    said = {"pooled area rows": "the pooled area rows", **name}
    units = lambda f: " and ".join(said.get(u, u) for u in f) or "no unit"   # noqa: E731
    out.append("")
    out.append(f"The rule fails the check in {units(fo)} on the step-1 counts and in {units(fn)} on the "
               "regenerated counts: "
               + ("the same decision. The amendment's changes C1 to C6 were decided on that set, so they "
                  "stand as written." if fo == fn else
                  "a DIFFERENT decision. The amendment was decided on the step-1 set and must be revisited."))
    return "\n".join(out)


def exp4_table() -> str:
    return table(("exp4", "bias"))


def q0b_table() -> str:
    return table(("q0b",))


if __name__ == "__main__":
    if sys.argv[1:] == ["snapshot"]:
        print(f"wrote {snapshot()}")
    print(table(("exp4", "bias", "q0b")))
