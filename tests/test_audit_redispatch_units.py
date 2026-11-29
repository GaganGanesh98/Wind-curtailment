"""Audit fix M3 (docs/24 section 1): a measure that fails the unit check is spread at
energy / actual duration, not at its stated mean MW over the full span."""

from __future__ import annotations

import pytest

from src.method.projection_and_redispatch import (
    QH_MS, fails_unit_check, measure_mw, spread_measures,
)

# A hand-made measure that fails the check: 4 h span (10:00 to 14:00 UTC), stated mean 50 MW,
# stated energy 150 MWh. 50 MW x 4 h = 200 MWh, 33% above 150, so the check fails.
# Energy-preserving MW = 150 MWh / 4 h = 37.5 MW, on each of the 16 quarter-hours.
FAILING = {"start_date": "01.03.2026", "start_time": "10:00", "end_date": "01.03.2026",
           "end_time": "14:00", "mean_mw": "50", "energy_mwh": "150", "instructing": "50Hertz"}
# A passing one: 2 h, 30 MW, 60 MWh (30 x 2 = 60 exactly).
PASSING = {"start_date": "01.03.2026", "start_time": "12:00", "end_date": "01.03.2026",
           "end_time": "14:00", "mean_mw": "30", "energy_mwh": "60", "instructing": "50Hertz"}


def test_unit_check_by_hand():
    assert fails_unit_check(50.0, 150.0, 4.0)
    assert not fails_unit_check(30.0, 60.0, 2.0)
    assert not fails_unit_check(30.0, 60.0 * 1.019, 2.0)     # inside the 2% tolerance
    assert fails_unit_check(30.0, 60.0 * 1.021 + 0.1, 2.0)


def test_measure_mw_by_hand():
    assert measure_mw(50.0, 150.0, 4.0, "energy") == pytest.approx(37.5, abs=1e-12)
    assert measure_mw(50.0, 150.0, 4.0, "stated_mean") == 50.0
    assert measure_mw(30.0, 60.0, 2.0, "energy") == 30.0      # passing: the stated mean is kept
    with pytest.raises(ValueError):
        measure_mw(1.0, 1.0, 1.0, "bogus")


def test_spread_preserves_the_stated_energy_of_a_failing_measure():
    df = spread_measures([FAILING], None, "energy")
    assert df.height == 16
    assert df["rd_mw"].to_list() == pytest.approx([37.5] * 16, abs=1e-12)
    assert df["rd_mw"].sum() * 0.25 == pytest.approx(150.0, abs=1e-9)      # MWh preserved
    old = spread_measures([FAILING], None, "stated_mean")
    assert old["rd_mw"].sum() * 0.25 == pytest.approx(200.0, abs=1e-9)     # the old overstatement


def test_overlapping_measures_add_and_timestamps_are_utc():
    df = spread_measures([FAILING, PASSING], None, "energy").sort("ts_utc")
    from datetime import datetime, timezone
    t10 = int(datetime(2026, 3, 1, 10, tzinfo=timezone.utc).timestamp() * 1000)
    t12 = t10 + 8 * QH_MS
    v = dict(zip(df["ts_utc"].to_list(), df["rd_mw"].to_list()))
    assert v[t10] == pytest.approx(37.5)
    assert v[t12] == pytest.approx(37.5 + 30.0)
    assert max(v) == t10 + 15 * QH_MS                       # the end instant is exclusive


def test_days_filter():
    assert spread_measures([FAILING], {"2026-03-02"}, "energy").height == 0
    assert spread_measures([FAILING], {"2026-03-01"}, "energy").height == 16


@pytest.mark.needs_data("data/raw/netztransparenz/redispatch_2025-10-01_2026-10-28_UTC_dl2026-10-29.csv")
def test_committed_totals_reproduce_and_the_fix_lowers_r():
    import polars as pl
    from src.experiments.audit_fixes import RD_TOTALS, redispatch_totals
    ref = {r["spread"]: r for r in pl.read_csv(RD_TOTALS).iter_rows(named=True)}
    for r in redispatch_totals():
        assert r["gwh_all_measures"] == pytest.approx(ref[r["spread"]]["gwh_all_measures"], rel=1e-12)
    assert ref["energy"]["gwh_all_measures"] < ref["stated_mean"]["gwh_all_measures"]
    # the audit's figures: 3,209 vs 2,883 GWh, three areas, every parsed measure
    assert round(ref["stated_mean"]["gwh_all_measures"]) == 3209
    assert round(ref["energy"]["gwh_all_measures"]) == 2883
