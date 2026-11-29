"""The bias-regime analysis (docs/25 pre-registration, docs/26 results): bands, the intraday parser,
the decision rule and reading B's near-zero design."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import pytest

from src.experiments import bias_regime as br
from src.method import bounds as bnd
from src.method import near_zero as nz


def test_bands_are_the_preregistered_intervals():
    p = np.array([-0.01, 0.0, 5.0, 5.01, 10.0, 10.01, 20.0, 20.01, 40.0, 40.01])
    got = {b[0]: br._in_band(p, *b[1:]) for b in br.BANDS}
    assert got["< 0"].tolist() == [True] + [False] * 9
    assert got["[0, 5]"].tolist() == [False, True, True] + [False] * 7
    assert got["(5, 10]"].tolist() == [False] * 3 + [True, True] + [False] * 5
    assert got["(10, 20]"].tolist() == [False] * 5 + [True, True] + [False] * 3
    assert got["(20, 40]"].tolist() == [False] * 7 + [True, True, False]
    assert got["> 40"].tolist() == [False] * 9 + [True]
    assert (sum(v.astype(int) for v in got.values()) == 1).all()       # a partition


def test_id_aep_parser(tmp_path):
    f = tmp_path / "id.csv"
    f.write_text("﻿Datum von;(Uhrzeit) von;Zeitzone;(Uhrzeit) bis;Zeitzone;ID AEP in EUR/MWh\n"
                 "30.09.2025;22:00;UTC;22:15;UTC;-1.234,50\n30.09.2025;22:15;UTC;22:30;UTC;\n",
                 encoding="utf-8")
    d = br.load_id_aep(f)
    assert d["ts_utc"].to_list() == [1759269600000, 1759270500000]          # 2025-09-30 22:00 UTC
    assert d["id_aep"][0] == pytest.approx(-1234.5) and d["id_aep"][1] is None
    f.write_text(f.read_text(encoding="utf-8").replace(";UTC;22:15;UTC", ";CET;22:15;CET"),
                 encoding="utf-8")
    with pytest.raises(ValueError):
        br.load_id_aep(f)


@pytest.mark.parametrize("larger,intr,branch", [
    (False, None, "1"), (False, True, "1"), (True, None, "4"), (True, False, "2"), (True, True, "3")])
def test_decision_rule_branches(monkeypatch, tmp_path, larger, intr, branch):
    monkeypatch.setattr(br, "comparison", lambda: {"larger": larger})
    monkeypatch.setattr(br, "DECISION", tmp_path / "d.json")
    monkeypatch.setattr(br, "INTRADAY", tmp_path / "i.json")
    if intr is not None:
        (tmp_path / "i.json").write_text(json.dumps({"most_negative": intr}))
    assert br.decide()["branch"][0] == branch


def _toy_design():
    rng = np.random.default_rng(1)
    t = 300
    price = rng.uniform(-60, 30, t)
    theta = np.array([[0.0], [-10.0]]) * np.ones((1, t))
    s = (price[None, :] < theta).astype(float)
    depth = np.maximum(0.0, theta - price[None, :]) * s
    return bnd.build_design(s, depth, np.array([0.6, 0.4])), price


def test_near_zero_design_is_block_diagonal_and_monotone():
    d, price = _toy_design()
    extra = np.flatnonzero((price >= 0) & (price <= 20))
    a = nz.augment(d, extra, price[extra])
    n0 = d.n_cols
    assert a.X.shape == (d.n_rows + extra.size, n0 + 3)
    np.testing.assert_array_equal(a.X[:d.n_rows, :n0], d.X)
    assert (a.X[:d.n_rows, n0:] == 0).all() and (a.X[d.n_rows:, :n0] == 0).all()
    assert (a.X[d.n_rows:, n0:].sum(axis=1) == 1).all()
    r = np.zeros(n0 + 3)
    r[n0:] = [0.3, 0.2, 0.1]                                      # non-increasing in price: ok
    assert (a.A_depth @ r >= 0).all()
    r[n0:] = [0.1, 0.2, 0.3]
    assert (a.A_depth @ r < 0).any()


def test_near_zero_rejects_rows_outside_its_bands():
    d, price = _toy_design()
    with pytest.raises(ValueError):
        nz.augment(d, np.array([0]), np.array([25.0]))


# ---------------------------------------------------------------- committed results

def test_committed_decision_is_branch_3_and_consistent():
    d = json.loads(br.DECISION.read_text())
    assert d["branch"].startswith("3")
    assert d["larger"] and d["g_0_5"] > d["anchor_ci"][1] and not d["seed_unstable"]
    assert d["intraday"]["most_negative"] and d["intraday"]["share_negative"] > 0.5
    assert d["intraday"]["n_qh"] == d["n_qh_0_5"] == 340
    t = pl.read_csv(br.BANDS_CSV, infer_schema_length=None)
    z = t.filter((pl.col("unit") == br.AGG) & (pl.col("sample") == "no-redispatch rows")
                 & (pl.col("band") == "[0, 5]")).row(0, named=True)
    assert z["gap"] == d["g_0_5"] and z["gap_hi"] == d["B_A"]


def test_bands_table_is_complete_and_the_anchor_is_the_union():
    t = pl.read_csv(br.BANDS_CSV, infer_schema_length=None)
    assert t.height == 4 * 2 * 7
    for (unit, sample), g in t.group_by(["unit", "sample"]):
        n = {r["band"]: r["n_qh"] for r in g.iter_rows(named=True)}
        assert n["p > 20"] == n["> 40"] + n["(20, 40]"]
    assert (t.filter(pl.col("unit") != "TransnetBW")["n_g_nonpositive"] == 0).all()


def test_verdicts_follow_the_selected_branch():
    v = pl.read_csv(br.VERDICTS, infer_schema_length=None)
    assert set(v["lam"].to_list()) == set(br.V0_LAMS)
    assert (v["model"] == "reading B, daily shares, 20 seeds").all()
    assert set(v["verdict"].to_list()) <= {"stands", "fails"}
    s = pl.read_csv(br.SUMMARY, infer_schema_length=None)
    for r in v.iter_rows(named=True):
        q = s.filter((pl.col("config") == r["model"]) & (pl.col("lam") == r["lam"])
                     & (pl.col("budget") == "current B (H anchor)")).row(0, named=True)
        assert (r["verdict"] == "stands") == q["holds_median"]
        assert q["n_seeds"] == 20


def test_reading_b_seed42_static_reproduces_from_scratch_at_b0():
    """The committed seed-42 static reading-B cells at b = 0 against a fresh solve (needs data)."""
    from pathlib import Path
    if not Path("data/processed/panel_qh.parquet").exists():
        pytest.skip("panel not on disk")
    from src.method.real_panel import THREE_AREA, arm_rows, load_panel
    p = load_panel(THREE_AREA, "H")
    prob = nz.near_zero_problem(p, "main", p["keep"], "window", False)
    rows = {r["lam"]: r for r in arm_rows(prob, bnd.epsilon_from_bootstrap(
        prob["design"], prob["c_hat"], prob["days"], prob["pf"]["r"]))}
    c = pl.read_csv(br.NZ_CELLS["static"], infer_schema_length=0).filter(pl.col("b") == "0.0")
    for r in c.iter_rows(named=True):
        assert float(r["lo"]) == pytest.approx(rows[r["lam"]]["lo"], abs=1e-12)
        assert float(r["hi"]) == pytest.approx(rows[r["lam"]]["hi"], abs=1e-12)
