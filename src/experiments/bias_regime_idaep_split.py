"""NOT PRE-REGISTERED (docs/26 section 9): H's gap split by the sign of the intraday price.

    python -m src.experiments.bias_regime_idaep_split     # writes artifacts/bias_regime/gap_by_idaep.csv

Ported from the audit's scratch script `audit_tmp/a13_gap_by_idaep.py`. On the three-area
aggregate (Experiment 3's kept quarter-hours, quality-assured H), it splits the rows that decided
docs/25's rule -- day-ahead price in [0, 5], no renewable redispatch in any of the three areas -- by
the Netztransparenz ID AEP, and does the same for the p > 20 anchor rows; then it splits both by a
wind-level proxy, H / max H, to see how much of the gap tracks wind level rather than price.

Gap = -mean log(G/H) on rows with G > 0, with a day-block bootstrap 95% CI (5,000 draws), each
bound the median over the 20 seeds of `bounds.MC_SEEDS`; 1 - sum G / sum H on all rows of the cell.
Descriptive only: it was written after the decision and changes no branch or verdict.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from src.experiments import bias_regime as br

OUT = br.OUT / "gap_by_idaep.csv"
LF_BINS_ANCHOR = ((0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01))
LF_BINS_0_5 = ((0.0, 0.5), (0.5, 0.7), (0.7, 1.01))


def gap_stats(g: np.ndarray, h: np.ndarray, day: np.ndarray, m: np.ndarray, seeds=None) -> dict:
    """Gap and energy gap on the rows `m`, with day-block CIs (median over seeds)."""
    from src.method.bounds import MC_SEEDS
    seeds = MC_SEEDS if seeds is None else seeds
    pos = m & (g > 0)
    n = int(m.sum())
    out = {"n_qh": n, "n_days": int(np.unique(day[m]).size), "n_g_nonpositive": int((m & (g <= 0)).sum())}
    if pos.sum() < 2:
        return {**out, "gap": float("nan"), "gap_lo": float("nan"), "gap_hi": float("nan"),
                "energy_gap": float("nan")}
    x = np.log(g[pos] / h[pos])
    u, i = np.unique(day[pos], return_inverse=True)
    i = np.asarray(i).ravel()
    s, k = np.bincount(i, x, u.size), np.bincount(i, minlength=u.size).astype(float)
    los, his = [], []
    for sd in seeds:
        D = np.random.default_rng(sd).integers(0, u.size, (br.N_BOOT, u.size))
        b = -(s[D].sum(1) / k[D].sum(1))
        lo, hi = np.percentile(b, [2.5, 97.5])
        los.append(lo)
        his.append(hi)
    return {**out, "gap": float(-x.mean()), "gap_lo": float(np.median(los)),
            "gap_hi": float(np.median(his)), "energy_gap": float(1.0 - g[m].sum() / h[m].sum())}


def cells(g, h, price, day, no_rd, ida) -> list[tuple[str, str, np.ndarray]]:
    """(group, label, mask) for every cell of the table."""
    fin = np.isfinite(ida)
    b05 = (price >= 0) & (price <= 5) & no_rd
    anc = (price > 20) & no_rd
    lf = h / np.nanmax(h)
    out = [("[0, 5], no redispatch", "all", b05),
           ("[0, 5], no redispatch", "ID AEP < 0", b05 & fin & (ida < 0)),
           ("[0, 5], no redispatch", "ID AEP >= 0", b05 & fin & (ida >= 0)),
           ("[0, 5], no redispatch", "ID AEP >= 10", b05 & fin & (ida >= 10)),
           ("p > 20 anchor, no redispatch", "all", anc),
           ("p > 20 anchor, no redispatch", "ID AEP < 0", anc & fin & (ida < 0)),
           ("p > 20 anchor, no redispatch", "ID AEP >= 0", anc & fin & (ida >= 0))]
    for lo, hi in LF_BINS_ANCHOR:
        out.append(("p > 20 anchor, no redispatch, by H / max H", f"[{lo}, {hi})",
                    anc & (lf >= lo) & (lf < hi)))
    for lo, hi in LF_BINS_0_5:
        for lab, m in (("ID AEP >= 0", fin & (ida >= 0)), ("ID AEP < 0", fin & (ida < 0))):
            out.append(("[0, 5], no redispatch, by H / max H", f"{lab}, [{lo}, {hi})",
                        b05 & m & (lf >= lo) & (lf < hi)))
    return out


def run() -> Path:
    from src.method.real_panel import THREE_AREA, load_panel
    p = load_panel(THREE_AREA, "H")
    u = br.load_units()[br.AGG]
    ts = p["ts_utc"][p["keep"]]
    ida = (pl.DataFrame({"ts_utc": ts}).join(br.load_id_aep(), on="ts_utc", how="left")
           ["id_aep"].to_numpy().astype(float))
    rows = [{"group": grp, "cell": lab, **gap_stats(u["g"], u["h"], u["day"], m)}
            for grp, lab, m in cells(u["g"], u["h"], u["price"], u["day"], u["no_rd"], ida)]
    pl.DataFrame(rows).write_csv(OUT)
    return OUT


if __name__ == "__main__":
    print(f"wrote {run()}")
    print(pl.read_csv(OUT))
