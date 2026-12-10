"""Meeting slides for 11 Dec 2026, built from artifacts/hirth_audit/claim_verdicts.csv
(claims H22-H24, variant headline, unweighted) and Hirth's reply of 9 Dec 2026."""
import csv
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

OUT = Path(__file__).parent
rows = {r["claim_id"]: r for r in csv.DictReader(open("artifacts/hirth_audit/claim_verdicts.csv"))
        if r["variant"] == "headline" and r["weighting"] == "unweighted"}
plt.rcParams.update({"font.size": 14, "axes.spines.top": False, "axes.spines.right": False})
BLUE, VER, GREY = "#0072B2", "#D55E00", "#555555"

# 1. comparison
fig, ax = plt.subplots(figsize=(12, 5.6))
items = [("H23", "Curtailment rate\n(share of all wind potential\nnot produced)"),
         ("H24", "Response rate\n(curtailment ÷ exposure)")]
for i, (cid, lab) in enumerate(items):
    r = rows[cid]
    lo0, hi0 = float(r["lower_B0"]), float(r["upper_B0"])
    lob, hib = float(r["lower_at_comparison_bias"]), float(r["upper_at_comparison_bias"])
    hv = float(r["hirth_value"]) / 100
    ax.plot([lob, hib], [i, i], color=BLUE, lw=2.5, solid_capstyle="butt")
    ax.plot([lo0, hi0], [i, i], color=BLUE, lw=14, solid_capstyle="butt", alpha=0.85)
    ax.plot(hv, i, marker="D", ms=13, color=VER, mec="black", zorder=5)
    ax.text(hv, i - 0.3, f"Hirth {hv:.0%}", ha="center", color=VER, fontsize=13, fontweight="bold")
    ax.text(hi0 + 0.012, i + 0.17, f"ours [{lo0:.3f}, {hi0:.3f}]", fontsize=12, color=BLUE)
    v0, vb = r["verdict_B0"], r["verdict_at_comparison_bias"]
    ax.text(0.585, i, f"no bias allowance: {v0}\nH biased up to 0.035: {vb}", va="center", fontsize=12)
ax.set_yticks(range(len(items)), [l for _, l in items]); ax.invert_yaxis()
ax.set_xlim(0.15, 0.82); ax.set_ylim(1.6, -0.6)
ax.set_xlabel("share")
e = rows["H22"]
ax.set_title(f"Hirth (2026), Table 5, against this thesis. Exposure rate: Hirth 68%, ours "
             f"{float(e['method_value']):.1%}", loc="left", fontsize=13)
ax.legend(handles=[Line2D([], [], color=BLUE, lw=14, alpha=0.85, label="our range, no bias allowance"),
                   Line2D([], [], color=BLUE, lw=2.5, label="our range, H biased by up to 0.035"),
                   Line2D([], [], marker="D", color=VER, mec="black", ls="none", ms=11, label="Hirth's value")],
          loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=3, fontsize=11, frameon=False,
          handlelength=3)
fig.text(0.01, 0.01, "Not like for like: Hirth = onshore + offshore, all Germany, hourly, Jan–Oct 2026. "
         "\nOurs = onshore, 50Hertz + Amprion + TransnetBW, 15-min, Oct 2025–Sep 2026, 97 event days.",
         fontsize=10, color=GREY)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "1_hirth_comparison.png", dpi=200); plt.close(fig)

# 2. methods side by side
lines = [("", "Hirth (2026)", "This thesis"),
         ("Available power", "ERA5 reanalysis + fleet power curve", "TSO Online-Hochrechnung (H),\nquality-assured"),
         ("Calibrated on", "hours with no curtailment incentive:\nday-ahead > 5 €/MWh and\nimbalance > 50 €/MWh", "not calibrated; H's bias measured\nat price ≥ 0 (−0.033)"),
         ("Grid curtailment", "added back; market curtailment\nis the residual", "redispatch R removed:\n(H − G − R) / H"),
         ("Prices 0 to 5 €/MWh", "not used for calibration", "H's gap already 0.195 [0.170, 0.224]\n(docs/26) → reading B"),
         ("Result type", "point estimate", "bounds (partial identification),\nwith a bias budget"),
         ("Scope", "onshore + offshore, all Germany,\nhourly, Jan–Oct 2026", "onshore, 3 of 4 control areas,\n15-min, Oct 2025–Sep 2026")]
fig, ax = plt.subplots(figsize=(12.5, 7.2)); ax.axis("off")
xs = (0.0, 0.22, 0.6); ys = [0.97 - i * 0.142 for i in range(len(lines))]
for j, (a, b, c) in enumerate(lines):
    w = "bold" if j == 0 else "normal"
    ax.text(xs[0], ys[j], a, fontsize=13, fontweight="bold", va="top", transform=ax.transAxes)
    ax.text(xs[1], ys[j], b, fontsize=13, fontweight=w, va="top", transform=ax.transAxes, color=VER if j == 0 else "black")
    ax.text(xs[2], ys[j], c, fontsize=13, fontweight=w, va="top", transform=ax.transAxes, color=BLUE if j == 0 else "black")
    if j: ax.plot([0, 1], [ys[j] + 0.02] * 2, color="#ddd", lw=1, transform=ax.transAxes)
ax.set_title("Two ways to measure what wind could have produced", loc="left", fontsize=15)
fig.savefig(OUT / "2_methods_side_by_side.png", dpi=200); plt.close(fig)
print("ok")
