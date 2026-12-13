"""Experiment 4b, the pre-registered run (docs/24): domain classifier, hyperparameter selection,
twelve rolling-origin folds of H1 and H2, P0, look-alike scores, selection and S1 to S4.

    python -m src.method.learned_potential_v2.run      # writes artifacts/exp4b_hybrid_potential/

Nothing is chosen here that docs/24 does not fix: the grid, the selection fold, the folds, the
scores and the criteria are the pre-registered ones, read from `config.py`. The run refuses to
start unless `require_inputs()` passes (every ERA5 month on disk and checked) and the DWD lag
file exists. Downstream steps (b̂_H, B̂, the Experiment 3 re-run) are pre-registered only for a
passing S2 and are not run here.
"""

from __future__ import annotations

import json
import time

import polars as pl

from src.method.learned_potential_v2 import config as cfg
from src.method.learned_potential_v2 import evaluate as ev
from src.method.learned_potential_v2 import hybrid as hy

OUT = cfg.ART


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def input_checks(d: pl.DataFrame) -> pl.DataFrame:
    """Counts that must look right before anything is fitted: rows, valid, clean, target, and
    missing inputs per area, history and evaluation window."""
    span = (pl.when(pl.col("berlin_date") >= cfg.EVAL_WINDOW[0]).then(pl.lit("evaluation window"))
            .otherwise(pl.lit("history")))
    feats = [c for c in cfg.ALLOWED_FEATURES if c != "area"]
    return (d.with_columns(span.alias("span")).group_by(["span", "area"]).agg(
        pl.len().alias("hours"), pl.col("valid").sum(), pl.col("clean").sum(), pl.col("target").sum(),
        (pl.col("clean") & pl.col("target")).sum().alias("clean_and_target"),
        pl.col("h").is_null().sum().alias("h_missing"), pl.col("f").is_null().sum().alias("f_missing"),
        *[pl.col(c).is_null().sum().alias(f"{c}_missing") for c in feats],
        pl.col("p_phys_cf").max().alias("p_phys_cf_max"), pl.col("p_phys_cf").min().alias("p_phys_cf_min"),
    ).sort(["span", "area"]))


def main() -> None:
    hy.require_inputs()
    if not hy.DWD_LAG.exists():
        raise SystemExit("run `hybrid --lag-check` first: the DWD lag is fixed before any fit")
    _log(f"DWD lag {hy.dwd_lag()} h")
    d = hy.load_rows()
    chk = input_checks(d)
    chk.write_csv(OUT / "input_checks.csv")
    if chk["clean_and_target"].sum():
        raise SystemExit("an hour is both clean and target")
    _log(f"rows {d.height}; clean {int(d['clean'].sum())}; target {int(d['target'].sum())}")

    s = hy.domain(d)
    s.select(["area", "hour_ms", "berlin_date", "p", "w", "lookalike", "lookalike_aggregate"]) \
     .write_parquet(OUT / "domain_scores.parquet")
    _log(f"domain done; look-alike rows {int(s['lookalike'].sum())}, "
         f"aggregate hours {s.filter(pl.col('lookalike_aggregate'))['hour_ms'].n_unique()}")

    preds, sel_rows, fold_rows = {"P0": hy.p0(s)}, [], []
    for name, weighted in hy.MODELS.items():
        params, table = hy.select(s, weighted)
        sel_rows += [{"model": name, **r, "chosen": all(r[k] == v for k, v in params.items())} for r in table]
        _log(f"{name} selected {params}")
        parts = []
        for m in hy.eval_months():
            f = hy.run_fold(s, m, params, weighted)
            fold_rows.append({"model": name, "month": m, "train_last_day": f["train_last_day"][0],
                              "n_train": int(f["n_train"][0]), "n_scored": f.height})
            parts.append(f)
            _log(f"{name} {m} trained on {int(f['n_train'][0])} rows")
        preds[name] = pl.concat(parts)
        preds[name].write_parquet(OUT / f"oof_{name}.parquet")
    preds["P0"].write_parquet(OUT / "oof_P0.parquet")
    pl.DataFrame(sel_rows).write_csv(OUT / "selection.csv")
    pl.DataFrame(fold_rows).write_csv(OUT / "fold_training.csv")

    sc = ev.score(s, preds)
    sc.write_csv(OUT / "lookalike_scores.csv")
    crit = ev.criteria(sc)
    sel = next(c["model"] for c in crit if c["criterion"] == "selected")
    s4 = ev.s4(s, preds, sel)
    crit = ev.criteria(sc, s4)
    pl.DataFrame(crit, infer_schema_length=None).with_columns(pl.all().cast(pl.String)).write_csv(OUT / "criteria.csv")
    (OUT / "run_meta.json").write_text(json.dumps({"dwd_lag_h": hy.dwd_lag(), "selected": sel, "s4": s4}, indent=1))
    for c in crit:
        _log(str(c))


if __name__ == "__main__":
    main()
