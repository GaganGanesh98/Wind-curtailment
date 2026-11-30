"""How far λ₁–λ₆ move when the decommissioned split-state units are re-assigned (docs/24 section 4).

    python -m src.experiments.split_state_fix snapshot    # once: values before the fix, from BEFORE_COMMIT
    python -m src.experiments.doc_tables --write          # refreshes the generated table

Before the fix, a unit known only by its federal state (a decommissioned unit, or one of the 669
operating units the snapshot itself puts on the proxy) went whole to the state's proxy TSO. Now it
is split across the state's control areas by the register's capacity shares
(`cohort_shares_daily.allocate_by_register`); the movement is that of both re-assignments together. Only the day-varying-share runs change: docs/24's B = 0
sets and the bias-regime refits with daily shares. The values before the fix are read once from
the artifacts as committed at BEFORE_COMMIT; the values after are read from the current artifacts.
λ₅ is not in these runs.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import polars as pl

REPO = Path(__file__).resolve().parents[2]
BEFORE_COMMIT = "fd93b0d"
OLD = REPO / "artifacts" / "audit_fixes" / "split_state_old.csv"
B0 = "artifacts/audit_fixes/daily_shares_b0_table.csv"
REFIT = "artifacts/bias_regime/refit_summary.csv"
VERD = "artifacts/bias_regime/verdicts.csv"
SYM = {"L1": "λ₁", "L2": "λ₂", "L3": "λ₃", "L4": "λ₄", "L6": "λ₆"}
RB, CM = "reading B, daily shares, 20 seeds", "current model, daily shares, 20 seeds"


def _read(root: Path, f: str) -> pl.DataFrame:
    return pl.read_csv(root / f, infer_schema_length=None)


def values(root: Path = REPO) -> pl.DataFrame:
    """Long table: set, lam, bound, value (interval bounds); and verdict rows."""
    out = []
    b0 = _read(root, B0)
    for r in b0.iter_rows(named=True):
        for k in ("lo", "hi"):
            out.append(("B = 0, daily shares, median over 20 seeds (docs/24)", r["lam"], k,
                        r[f"daily_{k}_median"]))
    s = _read(root, REFIT)
    for cfg, budget, name in ((RB, "B = 0", "reading B, B = 0"),
                              (RB, "current B (H anchor)", "reading B, current B"),
                              (CM, "B = 0", "current model, B = 0"),
                              (CM, "current B (H anchor)", "current model, current B")):
        for r in s.filter((pl.col("config") == cfg) & (pl.col("budget") == budget)).iter_rows(named=True):
            for k in ("lo", "hi"):
                out.append((f"{name}, median over 20 seeds (docs/26)", r["lam"], k, r[f"{k}_median"]))
    for r in _read(root, VERD).iter_rows(named=True):
        out.append(("verdict at the current B, reading B (docs/06b)", r["lam"], "verdict", r["verdict"]))
        out.append(("breakdown, reading B", r["lam"], "breakdown", r["breakdown_median"]))
        out.append(("breakdown range over seeds, reading B", r["lam"], "range", r["breakdown_range"]))
    return (pl.DataFrame(out, schema=["set", "lam", "bound", "value"], orient="row")
            .filter(pl.col("lam").is_in(list(SYM))).with_columns(pl.col("value").cast(pl.String)))


def snapshot(commit: str = BEFORE_COMMIT) -> Path:
    with tempfile.TemporaryDirectory() as t:
        for f in (B0, REFIT, VERD):
            p = Path(t) / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(subprocess.run(["git", "show", f"{commit}:{f}"], cwd=REPO, check=True,
                                         capture_output=True).stdout)
        values(Path(t)).with_columns(pl.lit(commit).alias("commit")).write_csv(OLD)
    return OLD


def joined() -> pl.DataFrame:
    old = pl.read_csv(OLD, infer_schema_length=0).drop("commit")
    return old.join(values(), on=["set", "lam", "bound"], how="full", coalesce=True, suffix="_new")


def movement() -> pl.DataFrame:
    """Numeric bounds only: old, new and the absolute change."""
    j = joined().filter(pl.col("bound").is_in(["lo", "hi"]))
    return j.with_columns(pl.col("value").cast(pl.Float64).alias("old"),
                          pl.col("value_new").cast(pl.Float64).alias("new")).with_columns(
        (pl.col("new") - pl.col("old")).abs().alias("abs_change"))


def verdicts_changed(bounds: tuple[str, ...] = ("verdict", "breakdown", "range")) -> list[str]:
    j = joined().filter(pl.col("bound").is_in(list(bounds)))
    return [f"{SYM.get(r['lam'], r['lam'])} {r['bound']}: {r['value']} -> {r['value_new']}"
            for r in j.iter_rows(named=True) if r["value"] != r["value_new"]]


def _iv(lo, hi) -> str:
    return f"[{lo:.3f}, {hi:.3f}]"


def table() -> str:
    m = movement()
    sets = list(dict.fromkeys(m["set"].to_list()))
    out = ["| set | functional | before the fix | after | largest bound change |", "|---|---|---|---|---|"]
    for st in sets:
        for lam in SYM:
            g = {r["bound"]: r for r in m.filter((pl.col("set") == st) & (pl.col("lam") == lam))
                 .iter_rows(named=True)}
            if not g:
                continue
            out.append(f"| {st} | {SYM[lam]} | {_iv(g['lo']['old'], g['hi']['old'])} "
                       f"| {_iv(g['lo']['new'], g['hi']['new'])} "
                       f"| {max(g['lo']['abs_change'], g['hi']['abs_change']):.4f} |")
    return "\n".join(out)


def note() -> str:
    m = movement()
    per = m.group_by("lam").agg(pl.col("abs_change").max()).sort("lam")
    v = pl.read_csv(REPO / VERD, infer_schema_length=None)
    vc, bc, rc = (verdicts_changed((k,)) for k in ("verdict", "breakdown", "range"))
    return "\n".join([
        "- **Largest change of any interval bound, per functional, over every set above:** "
        + ", ".join(f"{SYM[r['lam']]} {r['abs_change']:.4f}" for r in per.iter_rows(named=True)) + ".",
        ("- **Verdicts at the current B (reading B, 20 seeds): unchanged** ("
         + ", ".join(f"{SYM[r['lam']]} {r['verdict']}" for r in v.iter_rows(named=True)) + ")."
         if not vc else "- **Verdicts CHANGED:** " + "; ".join(vc) + "."),
        ("- **Breakdown medians: unchanged.**" if not bc
         else "- **Breakdown medians CHANGED:** " + "; ".join(bc) + "."),
        ("- **Breakdown ranges over seeds: unchanged.**" if not rc
         else "- **Breakdown range over seeds changed:** " + "; ".join(rc)
         + " (lowest seed's breakdown; the median and the verdict are unchanged)."),
    ])


if __name__ == "__main__":
    if sys.argv[1:] == ["snapshot"]:
        print(f"wrote {snapshot()}")
    else:
        print(table())
        print(note())
