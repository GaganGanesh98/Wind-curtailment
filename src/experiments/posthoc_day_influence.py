"""POST-HOC, NOT PRE-REGISTERED (10 Dec 2026): leave-one-event-day-out influence on H's gap share.

Question: does any single event day drive the gap shares of figure 03 (aggregate, H,
quality-assured series)? In particular 2026-04-05, the day figure 01 shows, which carries 24.8%
of the forecast-bias check's negative-quarter-hour error.

For each set (price < 0 and the four negative bands) the statistic is the committed one,
gap share = sum(H - G - R) / sum(H) (`available_power.gap_share`). It is recomputed with each
event day of the set left out in turn. Reported: the full value (checked against
`artifacts/available_power_estimate/gap_shares.csv`), the range over the leave-one-out values,
the day whose removal moves it most, the value without 2026-04-05, and the jackknife standard
error sqrt((n-1)/n * sum((t_i - mean t)^2)) next to the committed bootstrap interval.

Nothing committed earlier is changed. Run: python -m src.experiments.posthoc_day_influence
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from src.method.available_power import AGG_NAME, BAND_ORDER, gap_share, load_frames
from src.method.day_bootstrap import band_of

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "artifacts" / "posthoc_day_influence"
COMMITTED = REPO / "artifacts" / "available_power_estimate" / "gap_shares.csv"
SERIES = "quality-assured"
FOCUS_DAY = "2026-04-05"


def committed_rows() -> dict[str, dict]:
    with COMMITTED.open() as f:
        return {r["set"]: r for r in csv.DictReader(f)
                if r["series"] == SERIES and r["area"] == AGG_NAME and r["estimator"] == "H"}


def influence(df, mask: np.ndarray) -> dict:
    h = df["hr_mw"].to_numpy().astype(float)
    g = df["act_onshore_mw"].to_numpy().astype(float)
    r = df["rd_mw"].to_numpy().astype(float)
    days = df["berlin_date"].to_numpy().astype(str)
    m = np.asarray(mask, dtype=bool)
    uniq, idx = np.unique(days[m], return_inverse=True)
    num = np.bincount(idx, weights=(h - g - r)[m], minlength=uniq.size)
    den = np.bincount(idx, weights=h[m], minlength=uniq.size)
    full = num.sum() / den.sum()
    loo = (num.sum() - num) / (den.sum() - den)
    n = uniq.size
    se = float(np.sqrt((n - 1) / n * ((loo - loo.mean()) ** 2).sum()))
    k = int(np.argmax(np.abs(loo - full)))
    focus = float(loo[list(uniq).index(FOCUS_DAY)]) if FOCUS_DAY in uniq else float("nan")
    return {"n_days": n, "full": float(full), "loo_min": float(loo.min()),
            "loo_max": float(loo.max()), "most_influential_day": str(uniq[k]),
            "value_without_it": float(loo[k]), "shift_without_it": float(loo[k] - full),
            "value_without_2026_04_05": focus, "jackknife_se": se}


def plot(df, masks: dict, rows: list[dict]) -> Path:
    """Leave-one-out values per set, against the committed bootstrap CI."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    h = df["hr_mw"].to_numpy().astype(float)
    g = df["act_onshore_mw"].to_numpy().astype(float)
    r = df["rd_mw"].to_numpy().astype(float)
    d = df["berlin_date"].to_numpy().astype(str)
    lab = {"price < 0": "all negative", "band (-5,0)": "(\u22125, 0)",
           "band [-20,-5]": "(\u221220, \u22125]", "band [-50,-20]": "(\u221250, \u221220]",
           "band <=-50": "\u2264 \u221250"}
    plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(9, 4.8))
    jitter = np.random.default_rng(0)
    for i, row in enumerate(rows):
        m = masks[row["set"]]
        u, idx = np.unique(d[m], return_inverse=True)
        num = np.bincount(idx, (h - g - r)[m])
        den = np.bincount(idx, h[m])
        loo = (num.sum() - num) / (den.sum() - den)
        ax.plot([row["boot_ci_lo"], row["boot_ci_hi"]], [i, i], color="#0072B2", lw=7, alpha=0.3,
                solid_capstyle="butt")
        ax.scatter(loo, i + jitter.uniform(-0.15, 0.15, loo.size), s=12, color="#555555", zorder=3)
        ax.plot(row["full"], i, marker="D", ms=9, color="#D55E00", mec="black", zorder=4)
        if FOCUS_DAY in u:
            ax.plot(loo[list(u).index(FOCUS_DAY)], i, marker="x", ms=10, color="black", mew=2,
                    zorder=5)
        ax.text(1.0, i, f"  {row['n_days']} days", va="center", fontsize=11,
                transform=ax.get_yaxis_transform())
    ax.set_yticks(range(len(rows)), [lab[x["set"]] for x in rows])
    ax.invert_yaxis()
    ax.set_xlabel("gap share  \u03a3(H \u2212 G \u2212 R) / \u03a3H")
    ax.set_ylabel("day-ahead price band, \u20ac/MWh")
    ax.legend(handles=[
        Line2D([], [], color="#0072B2", lw=7, alpha=0.3, label="committed 95% day-block bootstrap CI"),
        Line2D([], [], marker="D", color="#D55E00", mec="black", ls="none", label="full sample"),
        Line2D([], [], marker="o", color="#555555", ls="none", ms=4, label="one event day left out"),
        Line2D([], [], marker="x", color="black", ls="none", mew=2, label=f"{FOCUS_DAY} left out")],
        loc="upper right", fontsize=10, frameon=False)
    ax.set_title("Post-hoc, not pre-registered: leave-one-event-day-out, H, three areas",
                 fontsize=12, loc="left")
    fig.tight_layout()
    out = OUT / "gap_share_leave_one_day_out.png"
    fig.savefig(out, dpi=200)
    return out


def main() -> None:
    df = load_frames(SERIES)[AGG_NAME]
    price = df["price_eur_mwh"].to_numpy().astype(float)
    band = band_of(price).astype(str)
    sets = [("price < 0", price < 0.0)] + [(f"band {b}", band == b) for b in BAND_ORDER]
    ref = committed_rows()
    rows = []
    for name, m in sets:
        st = gap_share(df, m, "H")
        inf = influence(df, m)
        c = ref[name]
        assert abs(st["gap_share"] - float(c["gap_share"])) < 1e-12, (name, st, c)
        assert abs(inf["full"] - st["gap_share"]) < 1e-12
        rows.append({"set": name, "n_qh": st["n_qh"], **inf,
                     "boot_ci_lo": float(c["ci_lo"]), "boot_ci_hi": float(c["ci_hi"]),
                     "label": "post-hoc, not pre-registered"})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "gap_share_leave_one_day_out.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print(plot(df, dict(sets), rows))


if __name__ == "__main__":
    main()
