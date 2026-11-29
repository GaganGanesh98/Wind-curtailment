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
processed snapshot; for a decommissioned unit, the control area of any operating unit at the
same Lokation, else the federal-state proxy (`ingest_mastr.BUNDESLAND_TO_TSO`). The capacity on
the proxy is reported.

On the snapshot day itself the present set is exactly the static snapshot's units, so the
daily shares on 2026-10-31 reproduce `mastr_cohort_shares.csv` (tested).
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from src.method.ingest_mastr import (
    BUNDESLAND_TO_TSO, PROCESSED_DIR, RAW_DIR, cohort_of, load_eeg, load_units, support_ends,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = "2026-10-31"
OUT = REPO_ROOT / "artifacts" / "audit_fixes" / "cohort_shares_daily.csv"
UNITS_LOG = REPO_ROOT / "artifacts" / "audit_fixes" / "cohort_shares_daily_units.csv"
STATUS_PRESENT = ("35", "38")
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
                                    pl.col("control_area").alias("_ca_unit"))
    by_lok = (snapshot_units.filter(~pl.col("control_area_is_proxy"))
              .group_by("LokationMaStRNummer").agg(pl.col("control_area").first().alias("_ca_lok")))
    proxy = {k: v[1] for k, v in BUNDESLAND_TO_TSO.items()}
    df = (df.join(by_unit, on="EinheitMastrNummer", how="left")
            .join(by_lok, on="LokationMaStRNummer", how="left")
            .with_columns(pl.col("Bundesland").replace_strict(proxy, default=None).alias("_ca_state"))
            .with_columns(
                pl.coalesce(["_ca_unit", "_ca_lok", "_ca_state"]).alias("control_area"),
                pl.when(pl.col("_ca_unit").is_not_null()).then(pl.lit("snapshot"))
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
    served by more than one grid operator, so the proxy can be wrong there. `in_split_states` is
    `ingest_mastr.SPLIT_STATES`, the ingest's hand-written list, shown beside it.
    `register_capacity_share_in_proxy_tso`: share of the state's operating, register-mapped
    capacity that sits in the proxy's TSO -- how often the proxy is right for operating units.
    """
    from src.method.ingest_mastr import SPLIT_STATES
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
                       pl.col("n_tsos_in_register").fill_null(0),
                       pl.col("Bundesland").is_in(list(SPLIT_STATES)).alias("in_split_states"))
         .with_columns((pl.col("n_tsos_in_register") > 1).alias("served_by_more_than_one_tso"))
         .rename({"control_area": "proxy_control_area"})
         .sort("mw", descending=True))
    return d.select(["state", "Bundesland", "proxy_control_area", "units", "mw",
                     "units_decommissioned_in_or_after_window", "mw_decommissioned_in_or_after_window",
                     "n_tsos_in_register", "tsos_in_register",
                     "register_capacity_share_in_proxy_tso", "served_by_more_than_one_tso",
                     "in_split_states"])


def main() -> None:
    fleet = load_fleet()
    daily = daily_capacity(fleet)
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
    print(f"wrote {OUT} ({daily.height} rows)")


if __name__ == "__main__":
    main()
