"""Fixes from the external audit of 29 Nov 2026 (docs/24_audit_fixes.md).

    python -m src.experiments.audit_fixes redispatch     # 1: redispatch units, M0/M1 rerun
    python -m src.experiments.audit_fixes summarise-redispatch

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


# ------------------------------------------------------------------------------ main

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("redispatch", "summarise-redispatch"))
    a = ap.parse_args()
    if a.part == "redispatch":
        run_redispatch()
    elif a.part == "summarise-redispatch":
        summarise_redispatch().write_csv(RD_SUMMARY)


if __name__ == "__main__":
    main()
