"""Cohort capacity shares that vary by day (audit H3, docs/24 section 4).

    python -m src.method.cohort_shares_daily     # writes artifacts/audit_fixes/cohort_shares_daily.csv

Experiment 3 used ONE share per cohort, the 2026-10-31 MaStR snapshot of units in operation
(`ingest_mastr.cohort_shares`, `real_panel._region_shares`), for the whole window. Two things
are wrong with that for a window that starts on 2025-10-01:

1. the fleet grows: the post-Feb-2025 cohort is a much smaller share in October 2025 than at
   the snapshot, and units decommissioned during the window are missing altogether
   (status 35 only -- survivorship);
2. cohort membership moves: a unit leaves support on 31 December of its 20th year after the
   commissioning year (`ingest_mastr.support_ends`), so the 2005 vintage was still in support
   from October to December 2025 and only then became `out_of_support`.

Here a unit is PRESENT on Berlin day d when

    commissioned <= d  AND  (no decommissioning date OR decommissioned > d)

over the onshore units with status 35 (in operation) or 38 (permanently decommissioned, which
always carry `DatumEndgueltigeStilllegung`). Status 31 (in planning) has no commissioning date
and is out. Status 37 (temporarily shut down, 87 units, 44.7 MW in the snapshot, no date) is
left out, as in the static snapshot, and its capacity is reported. Its cohort on day d is
`cohort_of(commissioned, net_kw, pilot, as_of=d)`.

Control area: the register's own (Netzanschlusspunkt) control area for every unit in the
processed snapshot that has one; for a decommissioned unit, the control area of any operating
unit at the same Lokation, else its federal state. Every unit known only by its state -- a
decommissioned unit (`state proxy`) or an operating unit the snapshot itself puts on the proxy
(`snapshot state proxy`, 669 units) -- is split across control areas by that state's register
capacity shares (`allocate_by_register`, `ingest_mastr.register_tso_shares`): in a state served
by one TSO it stays whole, in a state the register shows to be served by several it is counted in
each in proportion. The capacity allocated this way is reported (`STATE_ALLOCATION`).

On the snapshot day itself the present set is exactly the static snapshot's units, so before
the allocation the daily capacities on 2026-10-31 reproduce `mastr_cohort_shares.csv`, and after
it each cohort's four-area total still does (tested). The static shares keep the proxy for the
operating units; only the day-varying shares use the allocation.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from src.method.ingest_mastr import (
    BUNDESLAND_TO_TSO, PROCESSED_DIR, RAW_DIR, cohort_of, load_eeg, load_units,
    register_tso_shares, split_states, support_ends,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = "2026-10-31"
OUT = REPO_ROOT / "artifacts" / "audit_fixes" / "cohort_shares_daily.csv"
UNITS_LOG = REPO_ROOT / "artifacts" / "audit_fixes" / "cohort_shares_daily_units.csv"
STATUS_PRESENT = ("35", "38")
SNAPSHOT_PROXY = "snapshot state proxy"   # in the snapshot, but its control area there is the proxy
PROXY_SOURCES = ("state proxy", SNAPSHOT_PROXY)
START, END = date(2025, 10, 1), date(2026, 10, 31)
AREAS = ("50Hertz", "Amprion", "TransnetBW", "TenneT")


def base_cohort(commissioned: date, net_kw: float, pilot: bool) -> str:
    """`cohort_of` with its only time-dependent branch (out of support) removed."""
    return cohort_of(commissioned, net_kw, pilot, as_of=date(1900, 1, 1))


def load_fleet(snapshot: str = SNAPSHOT) -> pl.DataFrame:
    """Every onshore unit that was or is in operation, with dates, cohort keys and area."""
    snap = RAW_DIR / snapshot
    units = load_units(snap)
    eeg = load_eeg(snap).select(["EegMaStRNummer", "PilotAnlage"])
    onshore = units["WindAnLandOderAufSee"].drop_nulls().value_counts(sort=True).row(0)[0]
    df = (units.filter(pl.col("WindAnLandOderAufSee") == onshore)
          .with_columns(
              pl.col("Nettonennleistung").cast(pl.Float64, strict=False).alias("net_kw"),
              pl.col("Inbetriebnahmedatum").str.strptime(pl.Date, "%Y-%m-%d", strict=False)
                .alias("commissioned"),
              pl.col("DatumEndgueltigeStilllegung").str.strptime(pl.Date, "%Y-%m-%d",
                                                                strict=False)
                .alias("decommissioned"))
          .filter(pl.col("commissioned").is_not_null() & pl.col("net_kw").is_not_null())
          .join(eeg, on="EegMaStRNummer", how="left")
          .with_columns((pl.col("PilotAnlage") == "1").fill_null(False).alias("pilot")))
    snapshot_units = pl.read_parquet(PROCESSED_DIR / f"mastr_wind_{snapshot}.parquet").select(
        ["EinheitMastrNummer", "LokationMaStRNummer", "control_area", "control_area_is_proxy"])
    by_unit = snapshot_units.select("EinheitMastrNummer",
                                    pl.col("control_area").alias("_ca_unit"),
                                    pl.col("control_area_is_proxy").alias("_proxy_unit"))
    by_lok = (snapshot_units.filter(~pl.col("control_area_is_proxy"))
              .group_by("LokationMaStRNummer").agg(pl.col("control_area").first().alias("_ca_lok")))
    proxy = {k: v[1] for k, v in BUNDESLAND_TO_TSO.items()}
    df = (df.join(by_unit, on="EinheitMastrNummer", how="left")
            .join(by_lok, on="LokationMaStRNummer", how="left")
            .with_columns(pl.col("Bundesland").replace_strict(proxy, default=None).alias("_ca_state"))
            .with_columns(
                pl.coalesce(["_ca_unit", "_ca_lok", "_ca_state"]).alias("control_area"),
                pl.when(pl.col("_ca_unit").is_not_null() & pl.col("_proxy_unit"))
                  .then(pl.lit(SNAPSHOT_PROXY))
                  .when(pl.col("_ca_unit").is_not_null()).then(pl.lit("snapshot"))
                  .when(pl.col("_ca_lok").is_not_null()).then(pl.lit("lokation"))
                  .otherwise(pl.lit("state proxy")).alias("control_area_source")))
    df = df.with_columns(
        pl.col("commissioned").map_elements(support_ends, return_dtype=pl.Date).alias("support_end"),
        pl.struct(["commissioned", "net_kw", "pilot"]).map_elements(
            lambda r: base_cohort(r["commissioned"], r["net_kw"], bool(r["pilot"])),
            return_dtype=pl.String).alias("base_cohort"))
    return df.select(["EinheitMastrNummer", "EinheitBetriebsstatus", "commissioned",
                      "decommissioned", "net_kw", "pilot", "control_area",
                      "control_area_source", "support_end", "base_cohort", "Bundesland"])


STATE_ALLOCATION = REPO_ROOT / "artifacts" / "audit_fixes" / "decommissioned_state_allocation.csv"
ALLOCATED = "state register share"


def snapshot_register_shares(snapshot: str = SNAPSHOT) -> pl.DataFrame:
    return register_tso_shares(pl.read_parquet(PROCESSED_DIR / f"mastr_wind_{snapshot}.parquet"))


def allocate_by_register(fleet: pl.DataFrame, shares: pl.DataFrame | None = None) -> pl.DataFrame:
    """Split every unit on the state proxy across its state's control areas.

    A unit present in the window (status 35 or 38) whose control area came from its federal state
    (PROXY_SOURCES: decommissioned, or operating but proxied in the snapshot) becomes one row per control
    area that the register puts any of the state's operating capacity in, with net_kw times that
    area's capacity share, and `control_area_source` = ALLOCATED. In a state served by one TSO
    that is one row with the whole unit, in the proxy's TSO. A state with no register-mapped
    capacity keeps the proxy. Every other unit is unchanged, and total kW is preserved.
    """
    shares = snapshot_register_shares() if shares is None else shares
    hit = (pl.col("EinheitBetriebsstatus").is_in(STATUS_PRESENT)
           & pl.col("control_area_source").is_in(PROXY_SOURCES)
           & pl.col("Bundesland").is_in(shares["Bundesland"].unique().to_list()))
    keep, move = fleet.filter(~hit), fleet.filter(hit)
    moved = (move.drop("control_area")
             .join(shares.rename({"share": "_share"}), on="Bundesland", how="inner")
             .with_columns((pl.col("net_kw") * pl.col("_share")).alias("net_kw"),
                           pl.lit(ALLOCATED).alias("control_area_source"))
             .drop("_share").select(fleet.columns))
    return pl.concat([keep, moved]).sort(["EinheitMastrNummer", "control_area"])


def state_allocation(fleet: pl.DataFrame, shares: pl.DataFrame | None = None) -> pl.DataFrame:
    """Per unit group, state and control area: state-proxy MW before (all in the proxy's TSO) and
    after the register-share allocation. Groups: decommissioned (status 38, `state proxy`) and
    operating (status 35, `snapshot state proxy`)."""
    shares = snapshot_register_shares() if shares is None else shares
    split = split_states(shares)
    names = {k: v[0] for k, v in BUNDESLAND_TO_TSO.items()}
    group = (pl.when(pl.col("EinheitBetriebsstatus") == "38").then(pl.lit("decommissioned"))
             .otherwise(pl.lit("operating")).alias("units_group"))
    proxied = (pl.col("EinheitBetriebsstatus").is_in(STATUS_PRESENT)
               & pl.col("control_area_source").is_in(PROXY_SOURCES))
    keys = ["units_group", "Bundesland", "control_area"]
    before = (fleet.filter(proxied).with_columns(group).group_by(keys)
              .agg(pl.len().alias("units"), (pl.col("net_kw").sum() / 1000.0).alias("mw_proxy")))
    after = (allocate_by_register(fleet, shares)
             .filter(pl.col("EinheitBetriebsstatus").is_in(STATUS_PRESENT)
                     & pl.col("control_area_source").is_in([*PROXY_SOURCES, ALLOCATED]))
             .with_columns(group).group_by(keys)
             .agg((pl.col("net_kw").sum() / 1000.0).alias("mw_allocated")))
    return (before.join(after, on=keys, how="full", coalesce=True)
            .join(shares, on=["Bundesland", "control_area"], how="left")
            .with_columns(pl.col("Bundesland").replace_strict(names, default=None).alias("state"),
                          pl.col("units").fill_null(0), pl.col("mw_proxy").fill_null(0.0),
                          pl.col("mw_allocated").fill_null(0.0),
                          pl.col("Bundesland").is_in(sorted(split)).alias("served_by_more_than_one_tso"))
            .rename({"share": "register_capacity_share"})
            .select(["units_group", "state", "Bundesland", "control_area", "served_by_more_than_one_tso",
                     "register_capacity_share", "units", "mw_proxy", "mw_allocated"])
            .sort(["units_group", "state", "control_area"]))


def present_on(fleet: pl.DataFrame, d: date) -> np.ndarray:
    st = fleet["EinheitBetriebsstatus"].to_numpy()
    com = fleet["commissioned"].to_numpy()
    dec = fleet["decommissioned"].to_numpy()
    d64 = np.datetime64(d)
    return (np.isin(st, STATUS_PRESENT) & (com <= d64) & (np.isnat(dec) | (dec > d64)))


def cohort_on(fleet: pl.DataFrame, d: date) -> np.ndarray:
    """Each unit's cohort on day d: base cohort unless its support has ended."""
    return np.where(fleet["support_end"].to_numpy() < np.datetime64(d), "out_of_support",
                    fleet["base_cohort"].to_numpy())


def daily_capacity(fleet: pl.DataFrame, start: date = START, end: date = END) -> pl.DataFrame:
    """MW per (Berlin day, control area, cohort), and each cohort's share of its area."""
    kw = fleet["net_kw"].to_numpy()
    area = fleet["control_area"].to_numpy().astype(str)
    out, d = [], start
    while d <= end:
        on = present_on(fleet, d)
        coh = cohort_on(fleet, d)
        for a in AREAS:
            m = on & (area == a)
            for c in np.unique(coh[m]):
                out.append({"day": d.isoformat(), "area": a, "cohort": str(c),
                            "capacity_mw": float(kw[m & (coh == c)].sum()) / 1000.0})
        d += timedelta(days=1)
    return pl.DataFrame(out).sort(["day", "area", "cohort"])


def shares_matrix(daily: pl.DataFrame, cohort_ids, areas, days) -> np.ndarray:
    """(K, T) capacity shares of `cohort_ids` within the summed `areas`, per entry of `days`."""
    agg = (daily.filter(pl.col("area").is_in(list(areas)))
           .group_by(["day", "cohort"]).agg(pl.col("capacity_mw").sum()))
    uday = sorted(set(np.asarray(days).astype(str).tolist()))
    missing = set(uday) - set(agg["day"].unique().to_list())
    if missing:
        raise ValueError(f"no daily shares for {len(missing)} days, e.g. {sorted(missing)[:3]}")
    pos = {c: i for i, c in enumerate(cohort_ids)}
    unknown = set(agg["cohort"].unique().to_list()) - set(pos)
    if unknown:
        raise ValueError(f"cohorts not in the panel: {sorted(unknown)}")
    M = np.zeros((len(cohort_ids), len(uday)))
    dix = {d: j for j, d in enumerate(uday)}
    for d, c, mw in agg.filter(pl.col("day").is_in(uday)).iter_rows():
        M[pos[c], dix[d]] += mw
    M = M / M.sum(axis=0, keepdims=True)
    inv = np.array([dix[d] for d in np.asarray(days).astype(str)])
    return M[:, inv]


def load_daily(path: Path = OUT) -> pl.DataFrame:
    return pl.read_csv(path)


PROXY_BY_STATE = REPO_ROOT / "artifacts" / "audit_fixes" / "decommissioned_state_proxy_by_state.csv"


def proxy_by_state(fleet: pl.DataFrame) -> pl.DataFrame:
    """Decommissioned units (status 38) whose control area is the federal-state proxy, by state.

    `n_tsos_in_register` counts the distinct control areas that the snapshot's own register data
    (Netzanschlusspunkt, non-proxy) give for operating units in that state; > 1 means the state is
    served by more than one grid operator, so the proxy can be wrong there (the same set as
    `ingest_mastr.split_states`). These are the units before `allocate_by_register`.
    `register_capacity_share_in_proxy_tso`: share of the state's operating, register-mapped
    capacity that sits in the proxy's TSO -- how often the proxy is right for operating units.
    """
    snap = pl.read_parquet(PROCESSED_DIR / f"mastr_wind_{SNAPSHOT}.parquet").filter(
        ~pl.col("control_area_is_proxy"))
    tsos = snap.group_by("Bundesland").agg(pl.col("control_area").n_unique().alias("n_tsos_in_register"),
                                           pl.col("control_area").unique().sort().str.join("|")
                                           .alias("tsos_in_register"))
    proxy_tso = {k: v[1] for k, v in BUNDESLAND_TO_TSO.items()}
    share = (snap.with_columns(pl.col("Bundesland").replace_strict(proxy_tso, default=None)
                               .alias("_proxy"))
             .group_by("Bundesland")
             .agg((pl.col("net_kw").filter(pl.col("control_area") == pl.col("_proxy")).sum()
                   / pl.col("net_kw").sum()).alias("register_capacity_share_in_proxy_tso")))
    names = {k: v[0] for k, v in BUNDESLAND_TO_TSO.items()}
    d = (fleet.filter((pl.col("EinheitBetriebsstatus") == "38")
                      & (pl.col("control_area_source") == "state proxy"))
         .group_by(["Bundesland", "control_area"])
         .agg(pl.len().alias("units"), (pl.col("net_kw").sum() / 1000.0).alias("mw"),
              (pl.col("decommissioned") >= START).sum().alias("units_decommissioned_in_or_after_window"),
              (pl.col("net_kw").filter(pl.col("decommissioned") >= START).sum() / 1000.0)
              .alias("mw_decommissioned_in_or_after_window"))
         .join(tsos, on="Bundesland", how="left").join(share, on="Bundesland", how="left")
         .with_columns(pl.col("Bundesland").replace_strict(names, default=None).alias("state"),
                       pl.col("n_tsos_in_register").fill_null(0))
         .with_columns((pl.col("n_tsos_in_register") > 1).alias("served_by_more_than_one_tso"))
         .rename({"control_area": "proxy_control_area"})
         .sort("mw", descending=True))
    return d.select(["state", "Bundesland", "proxy_control_area", "units", "mw",
                     "units_decommissioned_in_or_after_window", "mw_decommissioned_in_or_after_window",
                     "n_tsos_in_register", "tsos_in_register",
                     "register_capacity_share_in_proxy_tso", "served_by_more_than_one_tso"])


def main() -> None:
    fleet = load_fleet()
    shares = snapshot_register_shares()
    daily = daily_capacity(allocate_by_register(fleet, shares))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    daily.write_csv(OUT)
    log = (fleet.group_by(["EinheitBetriebsstatus", "control_area_source"])
           .agg(pl.len().alias("units"), (pl.col("net_kw").sum() / 1000.0).alias("mw"),
                (pl.col("decommissioned") >= START).sum().alias("decommissioned_in_or_after_window"))
           .sort(["EinheitBetriebsstatus", "control_area_source"]))
    log.write_csv(UNITS_LOG)
    print(log)
    pb = proxy_by_state(fleet)
    pb.write_csv(PROXY_BY_STATE)
    print(pb)
    al = state_allocation(fleet, shares)
    al.write_csv(STATE_ALLOCATION)
    print(al.filter(pl.col("served_by_more_than_one_tso")))
    print(f"wrote {OUT} ({daily.height} rows)")


if __name__ == "__main__":
    main()
