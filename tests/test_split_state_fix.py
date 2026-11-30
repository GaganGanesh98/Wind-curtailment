"""Step 3 (docs/24 section 4): the split-state re-assignment and how far λ₁–λ₆ move."""

from __future__ import annotations

import polars as pl

from src.experiments import split_state_fix as ssf


def test_before_snapshot_covers_every_set_and_functional():
    old = pl.read_csv(ssf.OLD, infer_schema_length=0)
    assert (old["commit"] == ssf.BEFORE_COMMIT).all()
    new = ssf.values()
    assert set(map(tuple, old.select(["set", "lam", "bound"]).rows())) == set(
        map(tuple, new.select(["set", "lam", "bound"]).rows()))


def test_movement_is_read_from_the_current_artifacts():
    m = ssf.movement()
    b0 = pl.read_csv(ssf.REPO / ssf.B0)
    r = m.filter(pl.col("set").str.starts_with("B = 0") & (pl.col("lam") == "L1") & (pl.col("bound") == "lo"))
    assert r["new"][0] == b0.filter(pl.col("lam") == "L1")["daily_lo_median"][0]
    assert (m["abs_change"] >= 0).all() and m["abs_change"].is_not_null().all()


def test_note_reports_verdict_changes_plainly():
    n = ssf.note()
    vc = ssf.verdicts_changed(("verdict",))
    assert ("Verdicts at the current B (reading B, 20 seeds): unchanged" in n) == (not vc)
    assert ("Verdicts CHANGED" in n) == bool(vc)


def test_both_reassignments_change_no_verdict_or_median():
    """Decommissioned split-state units and operating proxy units together (30 Nov 2026): no
    verdict and no breakdown median moves; only λ₆'s lowest seed breakdown under reading B
    (0.01 -> 0.00). Bounds move by less than 0.001."""
    assert ssf.verdicts_changed(("verdict", "breakdown")) == []
    assert ssf.verdicts_changed(("range",)) == ["λ₆ range: 0.01 to 0.02 -> 0.00 to 0.02"]
    assert float(ssf.movement()["abs_change"].max()) < 0.001
