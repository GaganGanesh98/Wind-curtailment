"""NOT PRE-REGISTERED (docs/26 section 9): the gap split by the sign of the intraday price."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from src.experiments import bias_regime_idaep_split as sp


def test_gap_stats_by_hand():
    g = np.array([90.0, 80.0, 100.0, 0.0])
    h = np.array([100.0, 100.0, 100.0, 50.0])
    day = np.array(["a", "a", "b", "b"])
    m = np.array([True, True, True, True])
    r = sp.gap_stats(g, h, day, m, seeds=(42,))
    x = np.log(np.array([0.9, 0.8, 1.0]))                    # the G = 0 row is left out of the log
    assert r["gap"] == pytest.approx(-x.mean())
    assert r["n_qh"] == 4 and r["n_g_nonpositive"] == 1 and r["n_days"] == 2
    assert r["energy_gap"] == pytest.approx(1 - 270 / 350)   # every row in the energy gap
    assert r["gap_lo"] <= r["gap"] <= r["gap_hi"]


def test_cells_split_the_deciding_rows_and_the_anchor():
    rng = np.random.default_rng(0)
    n = 500
    price = rng.uniform(-10, 60, n)
    ida = rng.normal(5, 20, n)
    h = rng.uniform(1, 100, n)
    no_rd = rng.random(n) > 0.3
    c = {(grp, lab): m for grp, lab, m in sp.cells(h * 0.9, h, price, None, no_rd, ida)}
    for grp in ("[0, 5], no redispatch", "p > 20 anchor, no redispatch"):
        allm = c[(grp, "all")]
        assert ((c[(grp, "ID AEP < 0")] | c[(grp, "ID AEP >= 0")]) == allm).all()
        assert not (c[(grp, "ID AEP < 0")] & c[(grp, "ID AEP >= 0")]).any()
    assert (c[("[0, 5], no redispatch", "ID AEP >= 10")] <= c[("[0, 5], no redispatch", "ID AEP >= 0")]).all()


def test_committed_split_values():
    t = pl.read_csv(sp.OUT, infer_schema_length=None)
    get = lambda g, c: t.filter((pl.col("group") == g) & (pl.col("cell") == c)).row(0, named=True)
    allr = get("[0, 5], no redispatch", "all")
    neg, pos = get("[0, 5], no redispatch", "ID AEP < 0"), get("[0, 5], no redispatch", "ID AEP >= 0")
    assert (neg["n_qh"], pos["n_qh"], allr["n_qh"]) == (228, 112, 340)    # docs/26 section 2: 228 of 340
    assert round(pos["gap"], 3) == 0.094
    assert get("p > 20 anchor, no redispatch", "ID AEP < 0")["n_qh"] == 251
    a = get("p > 20 anchor, no redispatch", "all")
    assert a["n_qh"] == 24800 and round(a["gap"], 4) == round(
        pl.read_csv("artifacts/bias_regime/gap_by_band.csv", infer_schema_length=None).filter(
            (pl.col("unit") == "50Hertz+Amprion+TransnetBW") & (pl.col("sample") == "no-redispatch rows")
            & (pl.col("band") == "p > 20"))["gap"][0], 4)


@pytest.mark.needs_data("data/processed/panel_qh.parquet",
                        "data/raw/netztransparenz/id_aep/id_aep_2025-10-01_2026-10-01_utc_dl2026-11-29.csv")
def test_split_reproduces(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "OUT", tmp_path / "s.csv")
    sp.run()
    assert (tmp_path / "s.csv").read_bytes() == open("artifacts/bias_regime/gap_by_idaep.csv", "rb").read()
