"""Experiment 4's naive baseline (audit H5, docs/26): F times one constant per area.

    python -m src.method.learned_potential.naive     # writes naive_baseline.csv

Â_naive = F * exp(c_area,m), where c_area,m is the median of y = log(G / F) over that area's
clean training rows for evaluation month m -- the same expanding window, embargo and clean set
the learned models train on (`data.train_mask`). One parameter per area and fold, no features.
Scored with `scoring._aggregate_metrics` and `scoring._row_metrics`, on the same look-alike rows
and with the same day-block bootstrap as L1, L2 and N1, so the σ are comparable.

Not pre-registered in docs/12: it was added after the audit, and is reported as a baseline only.
"""

from __future__ import annotations

import numpy as np
import polars as pl

from src.method.learned_potential import config as cfg
from src.method.learned_potential.data import ART, eval_months, load_rows, train_mask
from src.method.learned_potential import scoring as sc

OUT = ART / "naive_baseline.csv"
MODEL = "NAIVE (F × exp(median y), per area)"


def predictions() -> pl.DataFrame:
    rows = load_rows()
    out = []
    for m in eval_months():
        tm = train_mask(rows, m)
        for a in cfg.AREAS:
            y = rows.filter(tm & (pl.col("area") == a))["y"]
            c = float(y.median())
            sel = rows.filter((pl.col("area") == a) & (pl.col("month") == m))
            out.append(sel.select(["area", "ts_utc", (pl.col("f_onshore_mw") * np.exp(c))
                                   .alias("a_hat_mw")]).with_columns(pl.lit(m).alias("month"),
                                                                     pl.lit(c).alias("c")))
    return pl.concat(out)


def score() -> pl.DataFrame:
    ev = sc._eval_rows()
    p = predictions()
    preds = {MODEL: p}
    ts = ev.filter(pl.col("lookalike_aggregate"))["ts_utc"].unique()
    out = [{"subset": "all look-alike", "model": MODEL, "unit": "three-area aggregate", **m}
           for m in sc._aggregate_metrics(ev, ts, MODEL, preds)]
    r = ev.filter(pl.col("lookalike")).join(p.select(["area", "ts_utc", "a_hat_mw"]),
                                            on=["area", "ts_utc"], how="inner")
    r = r.with_columns((pl.col("g") / pl.col("a_hat_mw")).log().alias("e"))
    out += [{"subset": "all look-alike", "model": MODEL, "unit": "pooled area rows", **m}
            for m in sc._row_metrics(r, "F")]
    return pl.DataFrame(out)


def main() -> None:
    s = score()
    s.write_csv(OUT)
    print(s)


if __name__ == "__main__":
    main()
