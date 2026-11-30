"""Audit fix H3 (docs/24 section 4): cohort shares that vary by day, from commissioning and
decommissioning dates, instead of the 2026-10-31 snapshot."""

from __future__ import annotations

from datetime import date

import numpy as np
import polars as pl
import pytest

from src.method import cohort_shares_daily as csd

RAW = "data/raw/mastr/2026-10-31/EinheitenWind.xml"
THREE = ("50Hertz", "Amprion", "TransnetBW")


def _fleet(rows):
    df = pl.DataFrame(rows, schema={"EinheitMastrNummer": pl.String,
                                    "EinheitBetriebsstatus": pl.String,
                                    "commissioned": pl.Date, "decommissioned": pl.Date,
                                    "net_kw": pl.Float64, "pilot": pl.Boolean,
                                    "control_area": pl.String}, orient="row")
    return df.with_columns(
        pl.col("commissioned").map_elements(csd.support_ends, return_dtype=pl.Date).alias("support_end"),
        pl.struct(["commissioned", "net_kw", "pilot"]).map_elements(
            lambda r: csd.base_cohort(r["commissioned"], r["net_kw"], r["pilot"]),
            return_dtype=pl.String).alias("base_cohort"))


def test_presence_uses_commissioning_and_decommissioning_dates():
    f = _fleet([("a", "35", date(2025, 11, 1), None, 1000.0, False, "Amprion"),
                ("b", "38", date(2010, 1, 1), date(2026, 3, 1), 2000.0, False, "Amprion"),
                ("c", "37", date(2010, 1, 1), None, 500.0, False, "Amprion"),
                ("d", "31", date(2027, 1, 1), None, 500.0, False, "Amprion")])
    assert csd.present_on(f, date(2025, 10, 1)).tolist() == [False, True, False, False]
    assert csd.present_on(f, date(2026, 2, 28)).tolist() == [True, True, False, False]
    assert csd.present_on(f, date(2026, 3, 1)).tolist() == [True, False, False, False]


def test_the_2005_vintage_is_in_support_until_the_end_of_2025():
    f = _fleet([("v", "35", date(2005, 6, 1), None, 1500.0, False, "Amprion")])
    assert csd.cohort_on(f, date(2025, 10, 1))[0] == "pre2016_in_support_no_s51"
    assert csd.cohort_on(f, date(2025, 12, 31))[0] == "pre2016_in_support_no_s51"
    assert csd.cohort_on(f, date(2026, 1, 1))[0] == "out_of_support"
    # the static snapshot (as_of 2026-10-31) has it out of support all window
    assert csd.cohort_of(date(2005, 6, 1), 1500.0, False) == "out_of_support"


def test_base_cohort_matches_cohort_of_while_in_support():
    for c, kw, p in ((date(2017, 3, 1), 3500.0, False), (date(2022, 6, 1), 400.0, False),
                     (date(2025, 3, 1), 5000.0, False), (date(2019, 1, 1), 3000.0, True)):
        assert csd.base_cohort(c, kw, p) == csd.cohort_of(c, kw, p, as_of=date(2026, 10, 31))


def test_shares_matrix_sums_to_one_and_aligns_to_days():
    d = pl.DataFrame({"day": ["2026-01-01"] * 2 + ["2026-01-02"] * 2,
                      "area": ["Amprion", "50Hertz"] * 2, "cohort": ["x", "y", "x", "x"],
                      "capacity_mw": [1.0, 3.0, 2.0, 2.0]})
    M = csd.shares_matrix(d, ["x", "y"], ("Amprion", "50Hertz"),
                          np.array(["2026-01-02", "2026-01-01", "2026-01-01"]))
    np.testing.assert_allclose(M, [[1.0, 0.25, 0.25], [0.0, 0.75, 0.75]])
    with pytest.raises(ValueError):
        csd.shares_matrix(d, ["x", "y"], ("Amprion",), np.array(["2026-01-03"]))


# ------------------------------------------------------------- against a direct count

def _committed_share(day: str, cohort: str) -> float:
    d = csd.load_daily().filter((pl.col("day") == day) & pl.col("area").is_in(list(THREE)))
    return float(d.filter(pl.col("cohort") == cohort)["capacity_mw"].sum() / d["capacity_mw"].sum())


@pytest.mark.needs_data(RAW, "data/processed/mastr_wind_2026-10-31.parquet")
@pytest.mark.parametrize("day", ["2025-10-01", "2026-09-30"])
def test_post_feb2025_share_against_a_direct_count(day):
    """Unit by unit with cohort_of itself, no vectorisation: present units in the three areas
    on `day`, capacity of those in post_feb2025_qh over the total."""
    d = date.fromisoformat(day)
    fleet = csd.allocate_by_register(csd.load_fleet())
    tot = num = 0.0
    for r in fleet.iter_rows(named=True):
        if r["EinheitBetriebsstatus"] not in ("35", "38") or r["control_area"] not in THREE:
            continue
        if r["commissioned"] > d or (r["decommissioned"] is not None and r["decommissioned"] <= d):
            continue
        tot += r["net_kw"]
        if csd.cohort_of(r["commissioned"], r["net_kw"], bool(r["pilot"]), as_of=d) == "post_feb2025_qh":
            num += r["net_kw"]
    assert _committed_share(day, "post_feb2025_qh") == pytest.approx(num / tot, abs=1e-12)


def test_post_feb2025_share_values():
    """Committed values (docs/24): 3.9% on 2025-10-01, 11.8% on 2026-09-30 (11.9% before the
    operating proxy units were re-assigned), against the static 12.5% the pre-registered run used
    for the whole window."""
    assert round(_committed_share("2025-10-01", "post_feb2025_qh"), 3) == 0.039
    assert round(_committed_share("2026-09-30", "post_feb2025_qh"), 3) == 0.118


def _static():
    return pl.read_csv("artifacts/method_inputs/mastr_cohort_shares.csv").filter(
        pl.col("area").is_in(list(csd.AREAS)))


def test_snapshot_day_keeps_each_cohorts_four_area_total():
    """On 2026-10-31 the present set is the snapshot's in-operation units. The daily shares split
    the operating proxy units across areas and the static ones do not, so per area they differ;
    each cohort's four-area total is the same (rounded there to 0.1 MW per area)."""
    st = _static().group_by("cohort").agg(pl.col("capacity_mw").sum(), pl.len().alias("n"))
    d = (csd.load_daily().filter(pl.col("day") == "2026-10-31")
         .group_by("cohort").agg(pl.col("capacity_mw").sum().alias("capacity_mw_daily")))
    j = st.join(d, on="cohort", how="full", coalesce=True)
    assert j.filter(pl.col("capacity_mw").is_null() | pl.col("capacity_mw_daily").is_null()).height == 0
    assert ((j["capacity_mw"] - j["capacity_mw_daily"]).abs() <= 0.05 * j["n"] + 1e-9).all()


@pytest.mark.needs_data(RAW, "data/processed/mastr_wind_2026-10-31.parquet")
def test_snapshot_day_reproduces_the_static_shares_before_the_allocation():
    """Without the register-share allocation the daily capacities on 2026-10-31 equal
    `mastr_cohort_shares.csv` area by area."""
    d = csd.daily_capacity(csd.load_fleet(), date(2026, 10, 31), date(2026, 10, 31))
    j = _static().join(d, on=["area", "cohort"], how="full", coalesce=True, suffix="_daily")
    assert j.filter(pl.col("capacity_mw").is_null() | pl.col("capacity_mw_daily").is_null()).height == 0
    assert ((j["capacity_mw"] - j["capacity_mw_daily"]).abs() <= 0.05 + 1e-9).all()


def test_2005_vintage_moves_cohort_on_new_year_in_the_committed_shares():
    d = csd.load_daily().filter(pl.col("area").is_in(list(THREE)))
    oos = lambda day: float(d.filter((pl.col("day") == day) & (pl.col("cohort") == "out_of_support"))
                            ["capacity_mw"].sum())
    pre = lambda day: float(d.filter((pl.col("day") == day)
                                     & (pl.col("cohort") == "pre2016_in_support_no_s51"))["capacity_mw"].sum())
    jump = oos("2026-01-01") - oos("2025-12-31")
    assert jump > 500.0                                     # the 2005 vintage leaves support
    assert pre("2025-12-31") - pre("2026-01-01") == pytest.approx(jump, abs=1.0)


def test_state_proxy_table_adds_up_to_the_units_log():
    """Decommissioned units on the federal-state proxy, by state: totals equal the units log, and
    the multi-TSO flag is exactly 'more than one control area in the register'."""
    t = pl.read_csv(csd.PROXY_BY_STATE, schema_overrides={"Bundesland": pl.String})
    u = pl.read_csv(csd.UNITS_LOG, schema_overrides={"EinheitBetriebsstatus": pl.String}).filter(
        (pl.col("EinheitBetriebsstatus") == "38") & (pl.col("control_area_source") == "state proxy"))
    assert int(t["units"].sum()) == int(u["units"].sum())
    assert t["mw"].sum() == pytest.approx(float(u["mw"].sum()), abs=1e-6)
    assert t["Bundesland"].is_unique().all()
    assert (t["served_by_more_than_one_tso"] == (t["n_tsos_in_register"] > 1)).all()
    assert ((t["register_capacity_share_in_proxy_tso"] > 0)
            & (t["register_capacity_share_in_proxy_tso"] <= 1)).all()
    assert (t["units_decommissioned_in_or_after_window"] <= t["units"]).all()


@pytest.mark.needs_data(RAW, "data/processed/mastr_wind_2026-10-31.parquet")
def test_state_proxy_table_reproduces():
    got = csd.proxy_by_state(csd.load_fleet())
    ref = pl.read_csv(csd.PROXY_BY_STATE, schema_overrides={"Bundesland": pl.String})
    assert got.select(["state", "units", "n_tsos_in_register"]).equals(
        ref.select(["state", "units", "n_tsos_in_register"]).cast(got.select(["state", "units", "n_tsos_in_register"]).schema))
    assert got["mw"].to_list() == pytest.approx(ref["mw"].to_list(), abs=1e-9)


# ------------------------------------------------- split states from the register (step 3)

def _reg(rows):
    return pl.DataFrame(rows, schema={"Bundesland": pl.String, "control_area": pl.String,
                                      "control_area_is_proxy": pl.Boolean, "net_kw": pl.Float64},
                        orient="row")


def test_register_shares_and_split_states():
    from src.method.ingest_mastr import register_tso_shares, split_states
    u = _reg([("A", "TenneT", False, 300.0), ("A", "Amprion", False, 100.0),
              ("A", "TenneT", True, 999.0),                      # proxy rows do not count
              ("B", "50Hertz", False, 50.0)])
    sh = register_tso_shares(u)
    got = {(r["Bundesland"], r["control_area"]): r["share"] for r in sh.iter_rows(named=True)}
    assert got == {("A", "TenneT"): 0.75, ("A", "Amprion"): 0.25, ("B", "50Hertz"): 1.0}
    assert split_states(sh) == {"A"}


def test_no_hand_written_split_list():
    from src.method import ingest_mastr
    assert not hasattr(ingest_mastr, "SPLIT_STATES")
    src = (csd.REPO_ROOT / "src/method/ingest_mastr.py").read_text(encoding="utf-8")
    assert "Brandenburg, Lower Saxony and Hesse" not in src


def _units(rows):
    return pl.DataFrame(rows, schema={"EinheitMastrNummer": pl.String, "EinheitBetriebsstatus": pl.String,
                                      "net_kw": pl.Float64, "control_area": pl.String,
                                      "control_area_source": pl.String, "Bundesland": pl.String},
                        orient="row")


def test_allocation_splits_only_decommissioned_proxy_units_and_keeps_kw():
    shares = pl.DataFrame({"Bundesland": ["A", "A", "B"], "control_area": ["TenneT", "Amprion", "50Hertz"],
                           "share": [0.75, 0.25, 1.0]})
    f = _units([("u1", "38", 1000.0, "TenneT", "state proxy", "A"),     # split 750 / 250
                ("u2", "38", 400.0, "50Hertz", "state proxy", "B"),     # one TSO: unchanged
                ("u3", "35", 800.0, "TenneT", "snapshot", "A"),         # operating: unchanged
                ("u4", "38", 200.0, "TenneT", "lokation", "A"),         # register-mapped: unchanged
                ("u5", "38", 100.0, "Amprion", "state proxy", "C"),     # no register data: proxy
                ("u6", "35", 2000.0, "TenneT", csd.SNAPSHOT_PROXY, "A"),  # operating on the proxy: split
                ("u7", "37", 50.0, "TenneT", "state proxy", "A")])      # status 37, never present: unchanged
    a = csd.allocate_by_register(f, shares)
    u6 = {r["control_area"]: r["net_kw"] for r in a.filter(pl.col("EinheitMastrNummer") == "u6").iter_rows(named=True)}
    assert u6 == {"TenneT": 1500.0, "Amprion": 500.0}
    assert a["net_kw"].sum() == pytest.approx(f["net_kw"].sum())
    u1 = {r["control_area"]: r["net_kw"] for r in a.filter(pl.col("EinheitMastrNummer") == "u1").iter_rows(named=True)}
    assert u1 == {"TenneT": 750.0, "Amprion": 250.0}
    assert a.filter(pl.col("EinheitMastrNummer") == "u2").select(["net_kw", "control_area"]).rows() == [(400.0, "50Hertz")]
    for u in ("u3", "u4", "u5", "u7"):
        assert a.filter(pl.col("EinheitMastrNummer") == u).drop("control_area_source").equals(
            f.filter(pl.col("EinheitMastrNummer") == u).drop("control_area_source"))
    assert set(a.filter(pl.col("EinheitMastrNummer").is_in(["u1", "u2", "u6"]))["control_area_source"]) == {csd.ALLOCATED}


def test_committed_allocation_preserves_each_states_capacity():
    t = pl.read_csv(csd.STATE_ALLOCATION, schema_overrides={"Bundesland": pl.String})
    assert set(t["units_group"]) == {"decommissioned", "operating"}
    per = t.group_by(["units_group", "Bundesland"]).agg(pl.col("mw_proxy").sum(), pl.col("mw_allocated").sum())
    assert ((per["mw_proxy"] - per["mw_allocated"]).abs() < 1e-6).all()
    pb = pl.read_csv(csd.PROXY_BY_STATE, schema_overrides={"Bundesland": pl.String})
    flagged = set(pb.filter(pl.col("served_by_more_than_one_tso"))["Bundesland"].to_list())
    assert set(t.filter(pl.col("served_by_more_than_one_tso"))["Bundesland"].to_list()) == flagged
    assert int(pb.filter(pl.col("served_by_more_than_one_tso"))["units"].sum()) == 1778
    single = t.filter(~pl.col("served_by_more_than_one_tso"))
    assert ((single["mw_allocated"] - single["mw_proxy"]).abs() < 1e-6).all()


@pytest.mark.needs_data(RAW, "data/processed/mastr_wind_2026-10-31.parquet")
def test_committed_allocation_reproduces():
    got = csd.state_allocation(csd.load_fleet())
    ref = pl.read_csv(csd.STATE_ALLOCATION, schema_overrides={"Bundesland": pl.String})
    assert got["mw_allocated"].to_list() == pytest.approx(ref["mw_allocated"].to_list(), abs=1e-9)
    assert got.select(["Bundesland", "control_area", "units"]).rows() == ref.select(
        ["Bundesland", "control_area", "units"]).rows()


def test_operating_proxy_units_are_allocated():
    """The 669 operating units (2,423.2 MW) the snapshot puts on the state proxy are in the
    allocation, and they match the units log."""
    t = pl.read_csv(csd.STATE_ALLOCATION, schema_overrides={"Bundesland": pl.String}).filter(
        pl.col("units_group") == "operating")
    u = pl.read_csv(csd.UNITS_LOG, schema_overrides={"EinheitBetriebsstatus": pl.String}).filter(
        (pl.col("EinheitBetriebsstatus") == "35") & (pl.col("control_area_source") == csd.SNAPSHOT_PROXY))
    assert int(t["units"].sum()) == int(u["units"].item()) == 669
    assert t["mw_proxy"].sum() == pytest.approx(float(u["mw"].item()), abs=1e-6)
    assert round(float(u["mw"].item()), 1) == 2423.2
    assert t["mw_allocated"].sum() == pytest.approx(t["mw_proxy"].sum(), abs=1e-6)
