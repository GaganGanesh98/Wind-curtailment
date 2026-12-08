"""Audit fixes H1 and H2 (docs/24 sections 2 and 3): eps over several bootstrap seeds, a
week-block bootstrap, and the Monte Carlo standard error that goes with every reported bound."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from src.method import bounds as bnd
from src.method import functionals as fx


def _toy(seed: int = 0, t: int = 400):
    rng = np.random.default_rng(seed)
    price = rng.uniform(-60, 10, t)
    theta = np.array([[0.0], [-5.0], [-20.0]]) * np.ones((1, t))
    s = (price[None, :] < theta).astype(float)
    depth = np.maximum(0.0, theta - price[None, :]) * s
    shares = np.array([0.5, 0.3, 0.2])
    days = np.array([f"2026-0{1 + i // 120}-{1 + (i // 4) % 28:02d}" for i in range(t)])
    d = bnd.build_design(s, depth, shares)
    c = np.clip(d.X @ np.full(d.n_cols, 0.4) + rng.normal(0, 0.05, d.n_rows), -1, 1)
    r = bnd.point_fit(d, c)["r"]
    return s, depth, shares, days, d, c, r, price


def test_day_block_reproduces_the_preregistered_eps_exactly():
    *_, days, d, c, r, _ = _toy()
    for seed in (42, 3):
        old = bnd.epsilon_from_bootstrap(d, c, days, r, seed=seed)["eps"]
        new = bnd.epsilon_block_bootstrap(d, c, days, r, seed=seed, block="day")["eps"][95.0]
        assert new == old


def test_several_percentiles_come_from_one_draw_set_and_are_ordered():
    *_, days, d, c, r, _ = _toy()
    e = bnd.epsilon_block_bootstrap(d, c, days, r, percentiles=(95.0, 97.5, 99.0))["eps"]
    assert e[95.0] <= e[97.5] <= e[99.0]


def test_week_blocks_are_iso_weeks():
    lab = bnd.block_labels(np.array(["2025-12-29", "2026-01-04", "2026-01-05"]), "week")
    assert lab.tolist() == ["2026-W01", "2026-W01", "2026-W02"]
    with pytest.raises(ValueError):
        bnd.block_labels(np.array(["2026-01-01"]), "month")
    *_, days, d, c, r, _ = _toy()
    e = bnd.epsilon_block_bootstrap(d, c, days, r, block="week")
    assert e["n_blocks"] < np.unique(days[d.rows]).size


def test_mc_summary_reports_the_monte_carlo_standard_error():
    v = np.array([0.10, 0.11, 0.12, 0.13])
    m = bnd.mc_summary(v)
    assert m["median"] == pytest.approx(0.115)
    assert (m["min"], m["max"], m["n_seeds"]) == (0.10, 0.13, 4)
    assert m["mc_sd"] == pytest.approx(np.std(v, ddof=1))
    assert m["mc_se_median"] == pytest.approx(1.2533 * np.std(v, ddof=1) / 2.0)
    assert np.isnan(bnd.mc_summary([np.nan])["mc_se_median"])


def test_mc_seeds_include_the_preregistered_seed():
    assert bnd.MC_SEEDS[0] == bnd.SEED == 42 and len(set(bnd.MC_SEEDS)) == 20


def test_two_dimensional_constant_shares_equal_static_shares():
    s, depth, shares, days, d, c, r, price = _toy()
    d2 = bnd.build_design(s, depth, np.repeat(shares[:, None], s.shape[1], axis=1))
    np.testing.assert_array_equal(d.X, d2.X)
    lv = np.zeros_like(s, dtype=int)
    g1 = fx.group_mean(d, s, depth, lv, shares, ("k0", "k1"))
    g2 = fx.group_mean(d2, s, depth, lv, np.repeat(shares[:, None], s.shape[1], axis=1),
                       ("k0", "k1"))
    np.testing.assert_allclose(g1["lam"], g2["lam"], rtol=0, atol=1e-15)
    with pytest.raises(ValueError):
        bnd.build_design(s, depth, np.ones((3, 5)))


# ----------------------------------------------------------- the committed real-data run

def test_seed_summary_reports_mc_se_for_every_bound():
    from src.experiments.audit_fixes import SEED_BOUNDS, SEED_BREAKDOWNS
    b = pl.read_csv(SEED_BOUNDS)
    for col in ("median", "min", "max", "mc_sd", "mc_se_median", "n_seeds", "seed42",
                "mc_se_below_target"):
        assert col in b.columns
    assert (b["n_seeds"] == 20).all()
    assert b["mc_se_median"].is_finite().all()
    assert ((b["min"] <= b["median"] + 1e-15) & (b["median"] <= b["max"] + 1e-15)).all()
    k = pl.read_csv(SEED_BREAKDOWNS, infer_schema_length=0)
    assert set(k["stability"].to_list()) <= {"stable", "seed-unstable"}
    for r in k.iter_rows(named=True):     # "stable" only if every seed agrees
        assert (r["stability"] == "stable") == (len(r["distinct_breakdowns"].split("|")) == 1)


def test_seed42_column_is_the_preregistered_run():
    from src.experiments.audit_fixes import SEED_BREAKDOWNS
    k = pl.read_csv(SEED_BREAKDOWNS, infer_schema_length=0).filter(pl.col("grid") == "coarse")
    bp = {r["lam"]: r["breakdown_B"] for r in pl.read_csv(
        "artifacts/exp3_german_application/breakdown_points.csv",
        infer_schema_length=0).iter_rows(named=True)}
    for r in k.iter_rows(named=True):
        want = bp[r["lam"]] if bp[r["lam"]].startswith(">") else f"{float(bp[r['lam']]):.2f}"
        assert r["breakdown_seed42"] == want, r["lam"]


@pytest.mark.parametrize("which,ref", [
    ("coarse", "artifacts/exp3_german_application/bias_robust_full_window_cells.csv"),
    ("fine", "artifacts/exp3_german_application/posthoc_breakdown_fine_grid.csv")])
def test_seed42_cells_equal_the_preregistered_cells_bit_for_bit(which, ref):
    from src.experiments.audit_fixes import SEED_CELLS
    c = pl.read_csv(SEED_CELLS[which], infer_schema_length=0).filter(pl.col("seed") == "42")
    r = pl.read_csv(ref, infer_schema_length=0).filter(pl.col("lam").is_in(["L1", "L2", "L3", "L4", "L6"]))
    j = c.join(r, on=["lam", "b"], suffix="_ref")
    assert j.height == r.height == c.height
    for k in ("lo", "hi", "eps"):
        assert (j[k] == j[f"{k}_ref"]).all(), k


def test_eps_sensitivity_table_is_complete_and_marks_the_preregistered_cell():
    from src.experiments.audit_fixes import EPS_TABLE
    t = pl.read_csv(EPS_TABLE)
    assert sorted(set(t["percentile"].to_list())) == [95.0, 97.5, 99.0]
    assert sorted(set(t["block"].to_list())) == ["day", "week"]
    assert t.height == 3 * 2 * 4
    pre = t.filter(pl.col("preregistered"))
    assert pre.height == 4 and (pre["percentile"] == 95.0).all() and (pre["block"] == "day").all()
    for blk in ("day", "week"):
        e = t.filter((pl.col("block") == blk) & (pl.col("lam") == "L1")).sort("percentile")["eps_b0"]
        assert (e.diff().drop_nulls() > 0).all()
    assert set(t.filter(pl.col("block") == "week")["n_blocks"].to_list()) == {35}
    assert set(t.filter(pl.col("block") == "day")["n_blocks"].to_list()) == {97}
