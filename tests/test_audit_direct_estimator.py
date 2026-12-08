"""Audit fix H4 (docs/24 section 5): the direct band-mean estimator of c-hat for λ₁ and λ₂, with
a day-block bootstrap CI, reported beside the identified set."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from src.experiments import audit_fixes as af


def test_band_mean_ci_by_hand():
    c = np.array([0.2, 0.4, 0.6, 0.8])
    d = np.array(["a", "a", "b", "b"])
    r = af.band_mean_ci(c, d, n_boot=2000)
    assert r["estimate"] == pytest.approx(0.5) and (r["n_qh"], r["n_days"]) == (4, 2)
    # two days with means 0.3 and 0.7: resamples give 0.3, 0.5 or 0.7
    assert r["ci_lo"] == pytest.approx(0.3) and r["ci_hi"] == pytest.approx(0.7)


def test_one_day_gives_a_degenerate_ci():
    r = af.band_mean_ci(np.array([0.1, 0.3]), np.array(["x", "x"]))
    assert r["ci_lo"] == r["ci_hi"] == pytest.approx(0.2)


def test_committed_direct_estimates():
    """λ₁ 0.408 [0.370, 0.444] on 301 QH / 38 days; λ₂ 0.687 [0.635, 0.731] on 149 / 12."""
    l1, l2 = af.direct_at("L1", 0.0), af.direct_at("L2", 0.0)
    assert (l1["n_qh"], l1["n_days"], l2["n_qh"], l2["n_days"]) == (301, 38, 149, 12)
    assert [round(l1[k], 3) for k in ("estimate", "ci_lo", "ci_hi")] == [0.408, 0.370, 0.444]
    assert [round(l2[k], 3) for k in ("estimate", "ci_lo", "ci_hi")] == [0.687, 0.635, 0.731]


def test_direct_sample_is_the_functional_sample():
    s = {r["lam"]: r for r in pl.read_csv(
        "artifacts/exp3_german_application/sample_sizes.csv").iter_rows(named=True)}
    for lam in ("L1", "L2"):
        d = af.direct_at(lam, 0.0)
        assert (d["n_qh"], d["n_days"]) == (s[lam]["n_qh"], s[lam]["n_event_days"])


def test_hull_widens_with_B_and_contains_b0():
    for lam in ("L1", "L2"):
        prev = af.direct_at(lam, 0.0)
        for B in (0.01, 0.04, 0.15):
            h = af.direct_at(lam, B)
            assert h["hull_lo"] <= prev["hull_lo"] + 1e-15 and h["hull_hi"] >= prev["hull_hi"] - 1e-15
            prev = h
    assert af.direct_cell("L3") == "—"


def test_direct_column_is_in_every_exp3_results_table():
    for doc in ("docs/06_exp3_german_application.md", "docs/10_posthoc_breakdown_grid.md",
                "docs/11b_redispatch_sensitivity_results.md"):
        assert "direct estimate" in open(doc, encoding="utf-8").read(), doc


@pytest.mark.needs_data("data/processed/panel_qh.parquet")
def test_direct_rows_reproduce_the_committed_b0_values():
    from src.method.real_panel import THREE_AREA, load_panel
    p = load_panel(THREE_AREA, "H")
    got = {r["lam"]: r for r in af.direct_rows(p, p["keep"], "headline", [0.0])}
    for lam in ("L1", "L2"):
        ref = af.direct_at(lam, 0.0)
        for k in ("estimate", "ci_lo", "ci_hi", "n_qh", "n_days"):
            assert got[lam][k] == pytest.approx(ref[k], rel=1e-12), (lam, k)


def test_direct_estimator_is_labelled_with_its_validity():
    label = ("valid only under the day-ahead-only exposure model; not valid under reading B")
    for doc in ("docs/06_exp3_german_application.md", "docs/10_posthoc_breakdown_grid.md",
                "docs/11b_redispatch_sensitivity_results.md", "docs/26_bias_regime_results.md"):
        text = " ".join(open(doc, encoding="utf-8").read().split())
        assert label in text, doc
