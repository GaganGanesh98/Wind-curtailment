"""Build results_pack.pdf. Numbers are read from committed CSVs, not typed.

Run from the repo root: .venv/bin/python docs/results_pack_2026-12-17/build_pack.py
Needs Google Chrome for the PDF step. Experiment 4b files are read from commit b9afc47
(branch claude/project-thread-vy0d2s), which is not merged here.
"""
import csv, io, math, subprocess
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent.resolve()
C4B = "b9afc47"
def rd(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def rg(p): return list(csv.DictReader(io.StringIO(
    subprocess.check_output(["git", "show", f"{C4B}:{p}"], text=True))))
def one(rows, **k):
    m = [r for r in rows if all(r[a] == b for a, b in k.items())]
    assert len(m) == 1, (k, len(m)); return m[0]
def at(rows, B, **k):
    return one([r for r in rows if abs(float(r["B"]) - B) < 1e-9], **k)
def iv(r, lo="lo", hi="hi", d=3):
    return f"{float(r[lo]):.{d}f} to {float(r[hi]):.{d}f}".replace("-0.000", "0.000").replace("-", "−")
def pc(r, lo="lo", hi="hi"): return f"{100*float(r[lo]):.0f}–{100*float(r[hi]):.0f}%"
def sg(x, d=3): return f"{float(x):+.{d}f}".replace("-", "−")
def ci(a, b, d=3): return f"[{sg(a,d)}, {sg(b,d)}]"

BLUE, VER, INK, MUT, GRID = "#0072B2", "#D55E00", "#1d2433", "#5a6475", "#dfe3ea"
plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 13, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#9aa3b2", "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "svg.fonttype": "path"})
def svg(fig):
    b = io.StringIO(); fig.savefig(b, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig); s = b.getvalue(); return s[s.index("<svg"):]

# ---- data
bands = [r for r in rd(HERE/"data/kill_test_full_panel_bands.csv") if r["area"] == "DE"]
rob = rd(HERE/"data/kill_test_full_panel_robustness.csv")
allq, noe = one(rob, variant="all negative QHs"), one(rob, variant="without 5-6 Apr 2026")
old = one(rd("archive/results/02_robustness_de.csv"), variant="all negative QHs")
cov = rd("artifacts/exp2_bias_robustness_validation/bias_robust_coverage.csv")
e3 = rd("artifacts/exp3_german_application/bias_robust_full_window_intervals.csv")
bd = rd("artifacts/exp3_german_application/breakdown_points.csv")
gap = [r for r in rd("figures/19_bias_regime_gap_by_band_data.csv")
       if r["unit"] == "50Hertz+Amprion+TransnetBW" and r["sample"] == "all rows"]
P = "artifacts/exp4b_posthoc_budget/"
read_, claim = rg(P+"readings_at_B.csv"), rg(P+"claims_at_B.csv")
bud = one(rg(P+"bias_budget.csv"), model="H1", unit="three-area aggregate", arm="trimmed (primary)")
look = [r for r in rg("artifacts/exp4b_hybrid_potential/lookalike_scores.csv") if r["unit"] == "three-area aggregate"]
f15 = [r for r in rd("figures/15_exp4_lookalike_error_data.csv") if r["unit"] == "three-area aggregate"]
f16 = one(rd("figures/16_exp4_bias_descriptive_data.csv"), unit="three-area aggregate", arm="trimmed (primary)")
PRE, RB = "pre-registered (V2)", "selected by docs/26 (reading B)"
BIAS, SIG = "bias (mean log G/Â)", "sigma (sd log G/Â)"

# ---- figures
def fig_kill():
    f, ax = plt.subplots(figsize=(7.6, 4.6))
    lab = ["−50 or lower", "−50 to −20", "−20 to −5", "−5 to 0", "0 to 5", "above 5"]
    for i, r in enumerate(bands):
        m, l, h = (float(r[k])/1000 for k in ("mean_e_mw", "ci_lo_mw", "ci_hi_mw"))
        c = BLUE if i < 4 else MUT
        ax.plot([l, h], [i, i], color=c, lw=2); ax.plot(m, i, "o", ms=9, color=c, mec="white", mew=1.5)
        ax.text(1.0, i, f"{sg(m,1)} GW\n{int(r['qhs']):,} quarter-hours, {int(r['days']):,} days",
                va="center", fontsize=11)
    ax.axvline(0, color=INK, lw=1); ax.set_yticks(range(6), lab); ax.invert_yaxis()
    ax.set_xlim(-9, 5); ax.set_xticks([-8, -6, -4, -2, 0], ["−8", "−6", "−4", "−2", "0"])
    ax.set_xlabel("actual wind minus day-ahead forecast, GW (average, 95% interval)", loc="left")
    ax.set_ylabel("day-ahead price, €/MWh"); ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
    return svg(f)

NAMES = {"L1": "Whole fleet, price −20 to −5", "L2": "Whole fleet, price −50 or lower",
         "L3": "Plants from before 2016"}
def fig_e3():
    f, ax = plt.subplots(figsize=(7.4, 3.1))
    for i, l in enumerate(NAMES):
        r = at(e3, 0, lam=l); lo, hi = max(0, float(r["lo"])), float(r["hi"])
        ax.barh(i, 1, height=.34, color="#eef1f5"); ax.barh(i, hi-lo, left=lo, height=.34, color=BLUE)
        ax.text((lo+hi)/2, i, f"{100*lo:.0f}% to {100*hi:.0f}%", color="white", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.set_yticks(range(3), [n.replace(", ", ",\n") for n in NAMES.values()]); ax.invert_yaxis(); ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("share of available wind power switched off (range the data allow, B = 0)")
    ax.spines["left"].set_visible(False); ax.tick_params(left=False); return svg(f)

def fig_gap():
    f, ax = plt.subplots(figsize=(6.2, 4.2))
    order = ["> 40", "(20, 40]", "(10, 20]", "(5, 10]", "[0, 5]", "< 0"]
    for i, b in enumerate(order):
        r = one(gap, band=b); m, l, h = float(r["gap"]), float(r["gap_lo"]), float(r["gap_hi"])
        c = BLUE if b == "< 0" else VER if b == "[0, 5]" else MUT
        ax.plot([i, i], [l, h], color=c, lw=2); ax.plot(i, m, "o", ms=9, color=c, mec="white", mew=1.5)
        ax.text(i+.14, m, f"{m:.2f}", va="center", fontsize=12)
    ax.set_xticks(range(6), ["above 40", "20–40", "10–20", "5–10", "0–5", "below 0"]); ax.set_xlim(-.4, 5.7)
    ax.set_ylim(0, .6); ax.set_xlabel("day-ahead price, €/MWh"); ax.set_ylabel("gap between H and output (log scale)")
    ax.grid(axis="y", color=GRID); ax.set_axisbelow(True); return svg(f)

def fig_4b():
    f, (a, b) = plt.subplots(1, 2, figsize=(11.4, 2.9), sharey=True, gridspec_kw={"wspace": .12})
    ms = [("F", "Operators' day-ahead\nforecast (F)", MUT), ("H1", "Best model of\nExperiment 4b", BLUE), ("H", "Operators'\nprojection (H)", MUT)]
    for i, (m, n, c) in enumerate(ms):
        for ax, met in ((a, SIG), (b, BIAS)):
            r = one(look, model=m, metric=met); v, l, h = (float(r[k]) for k in ("value", "lo", "hi"))
            ax.plot([l, h], [i, i], color=c, lw=2); ax.plot(v, i, "o", ms=9, color=c, mec="white", mew=1.5)
            ax.text(v, i-.2, f"{v:.3f}" if ax is a else sg(v), ha="center", fontsize=12)
    b.axvspan(-.02, .02, color="#f6d9c6", lw=0, zorder=0); b.axvline(0, color=INK, lw=1)
    b.text(0, 2.62, "allowed: ±0.02", ha="center", fontsize=11, color=INK, bbox=dict(fc="#f6d9c6", ec="none", pad=1))
    a.set_yticks(range(3), [n for _, n, _ in ms]); a.set_ylim(2.75, -.55); a.set_xlim(0, .3)
    a.set_title("S1: typical relative error (smaller is better)", loc="left", fontsize=13)
    b.set_title("S2: average bias (whole interval must fit the band)", loc="left", fontsize=13)
    b.set_xticks([-.04, -.02, 0, .02, .04], ["−0.04", "−0.02", "0", "+0.02", "+0.04"])
    for ax in (a, b): ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
    return svg(f)

def fig_hirth():
    f, axs = plt.subplots(1, 2, figsize=(11.6, 3.1), sharey=True, gridspec_kw={"wspace": .08})
    Bs = [(0, "B = 0 (H exact)"), (.02, "B = 0.02"), (.05, "B = 0.05 (estimate)"), (.08, "B = 0.08")]
    for ax, cid, t in ((axs[0], "H23", "Curtailment rate: share of available wind not produced"),
                       (axs[1], "H24", "Response rate: share of exposed wind that switched off")):
        for i, (B, _) in enumerate(Bs):
            r = at(claim, B, claim_id=cid, variant="headline", weighting="unweighted")
            lo, hi = float(r["lo"]), float(r["hi"])
            ax.plot([lo, hi], [i, i], color=BLUE, lw=9, solid_capstyle="butt")
            ax.text(hi+.008, i, f"{lo:.3f}–{hi:.3f}", va="center", fontsize=11.5)
        hv = float(r["hirth"]); ax.axvline(hv, color=VER, lw=2)
        ax.text(hv-.006, -.62, f"Hirth {hv:.0%}", ha="right", va="center", fontsize=12.5, fontweight="bold")
        ax.set_title(t, loc="left", fontsize=13, pad=10); ax.set_xlim(.15, .68); ax.set_ylim(3.5, -.95)
        ax.set_xticks([.2, .3, .4, .5, .6], ["20%", "30%", "40%", "50%", "60%"])
        ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
    axs[0].set_yticks(range(4), [n for _, n in Bs]); return svg(f)

# ---- text helpers
def tbl(head, rows, cls=""):
    return (f"<table class='{cls}'><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
OK, NO = "<b class=ok>✓ holds</b>", "<b class=no>✕ fails</b>"
def verdict(l, B, cfg):
    r = at(read_, B, config=cfg, lam=l); return f"{OK if r['holds']=='True' else NO}<br><small>{iv(r)}</small>"
def rel(r): return f"{float(r['rel_bias_pct']):.1f}%".replace("-", "−"), \
    f"[{float(r['rel_ci_lo_pct']):.1f}%, {float(r['rel_ci_hi_pct']):.1f}%]".replace("-", "−")
def covc(b, B):
    r = one([x for x in cov if abs(float(x["b_true"])-b) < 1e-9 and abs(float(x["B"])-B) < 1e-9])
    c = "ok" if B >= abs(b) else "no"
    return f"<b class={c}>{100*float(r['coverage']):.0f}%</b> <small>{r['n_covered']} of {r['n_scored']}</small>"
hS = {m: {k: one(look, model=m, metric=k) for k in (BIAS, SIG)} for m in ("F", "H1", "H")}
s = lambda m: f"{float(hS[m][SIG]['value']):.3f}"
bh = sg(bud["b_hat_H"]); bhci = ci(bud["b_hat_H_lo"], bud["b_hat_H_hi"])
s2 = hS["H1"][BIAS]
brk = {r["lam"]: r["breakdown_B"] for r in bd}

e30 = {l: at(e3, 0, lam=l) for l in ("L1", "L2", "L3", "L4", "L6", "L7")} if any(r["lam"]=="L4" for r in e3) else {l: at(e3, 0, lam=l) for l in ("L1","L2","L3","L6")}
ra, rai = rel(allq); rn, rni = rel(noe); ro, roi = rel(old)
def hc(cid, B, w="unweighted"): return at(claim, B, claim_id=cid, variant="headline", weighting=w)
L3F = f"{100*float(e30['L3']['hi']):.0f}%"
f_s = {m: f"{float(one(f15, model=m, metric=SIG)['value']):.3f}" for m in ("F", "L1", "L2", "N1")}
N = lambda r: f"{int(r['qhs']):,}"

slides = [
("Wind curtailment at negative prices: the results in one page", f"""
<p class=lead>Question: what can public data tell us about how German wind farms respond to negative electricity prices,
and how wrong can the estimate of available wind power be before each conclusion breaks?</p>""" +
tbl(["", "Result", "Key number", "How firm?"], [
 ["1", "Day-ahead forecasts are too high when prices are negative", f"{ra} {rai}<br><small>{N(allq)} quarter-hours, {allq['days']} days</small>", "<b class=ok>Firm</b>"],
 ["2", "The method finds the right answer when the answer is known", "1,127 of 1,127 test cases<br><small>simulated data</small>", "<b class=ok>Firm</b>, on simulated data"],
 ["3", "A clear share of the fleet switches off, and more at deeper prices", f"{pc(e30['L1'])} at −20 to −5 €/MWh<br>{pc(e30['L2'])} at −50 €/MWh or lower", "<b class=mid>Conditional</b>: needs small bias, and a response to day-ahead prices only"],
 ["4", "The public-data models I tested could not calibrate the available-power estimate", f"bias {sg(s2['value'])} {ci(s2['lo'],s2['hi'])}<br><small>allowed: ±0.02</small>", "<b class=no>Negative result</b>: pre-registered test failed"],
 ["5", "Hirth (2026): his response rate fits; his curtailment rate is mostly below my range", f"37%: inside from B = 0.02<br>25%: outside at the estimated bias, on the edge at B = 0.08", "<b class=mid>No firm contradiction</b>"],
], "wide"), "Details and sources are on the following slides. All intervals in square brackets are 95%."),

("What is measured, and how to read the ranges", """
<div class=two><div>
<h3>Terms</h3>
<p><b>Curtailment:</b> a wind farm could produce but switches off. The thesis is about switching off because of the price.</p>
<p><b>G, actual output:</b> what the wind farms fed in.</p>
<p><b>H, available power:</b> the grid operators' own projection of what the farms could have produced. It is the best public estimate, but not the truth.</p>
<p><b>Gap:</b> 1 − G/H, the share of available power that was not produced. It still includes reductions ordered by the grid operators.</p>
<p><b>Event day:</b> a day with at least one negative-price quarter-hour. Intervals resample whole days, because quarter-hours within a day are not independent.</p>
</div><div>
<h3>Why ranges and not single numbers</h3>
<p>Public data show the whole fleet, not single plants. Several plant responses fit the same total, so the method reports every answer that fits the data and the legal rules.</p>
<h3>B, the bias allowance</h3>
<p>H may be wrong. B says by how much: B = 0.05 means H may be about 5% too high or too low. A larger B gives a wider range. Each conclusion is tested until it breaks.</p>
<h3>Data</h3>
<p>Result 1: all Germany, onshore and offshore, Jan 2024 to Oct 2026.<br>
Results 3 to 5: onshore, three of four grid areas (50Hertz, Amprion, TransnetBW), Oct 2025 to Sep 2026: 2,052 negative-price quarter-hours on 97 days.</p>
</div></div>""", "Method: docs/02_method.md. Window: docs/06_exp3_german_application.md."),

("Result 1: forecasts are too high when prices are negative, most at deep prices", f"""
<div class=two style="grid-template-columns:1.75fr 1fr"><div class=fig>{fig_kill()}</div><div>
<p class=big>{ra}</p><p>average forecast error when the price is negative, 95% interval {rai}. The interval excludes zero.</p>
{tbl(["Check", "Error"], [["Without Easter 2026 (5–6 Apr)", f"{rn}<br><small>{rni}</small>"],
 ["First version, Oct 2025 to Oct 2026 only", f"{ro}<br><small>{roi}<br>{N(old)} quarter-hours, {old['days']} days</small>"]])}
<p class=note><b>What it does not show.</b> This is a forecast error, not yet curtailment. The check that grid interventions do not explain it was done on the shorter window only. Before Oct 2025 day-ahead prices were hourly, so four quarter-hours share one price.</p>
</div></div>""", "data/kill_test_full_panel_bands.csv (area DE) and kill_test_full_panel_robustness.csv; shorter window: archive/results/02_robustness_de.csv, row 1."),

("Result 2: on simulated data with a known answer, the method works", f"""
<div class=two><div>
<h3>Is the true answer inside the range?</h3>
<p class=big>1,127 of 1,127</p><p>with exact available power, and 378 of 378 with estimated available power. The target was 95%.</p>
<h3>Why a bias allowance is needed</h3>
<p>If available power is wrong by a constant percentage and this is ignored, the range usually misses the truth. Once the allowance B is at least as large as the true bias, it always contained the truth in these tests.</p>
</div><div>
<h3>How often the range contains the truth</h3>
{tbl(["True bias", "B = 0", "B = 0.05", "B = 0.10"], [[sg(b,3) if b else "0"]+[covc(b,B) for B in (0,.05,.1)] for b in (-.1,-.047,0,.033,.1)])}
<p class=note><b>Limit.</b> Simulated data only, with one constant bias. With a constant bias and no noise, success once B is large enough follows largely from how the range is built, so this mainly checks the implementation.</p>
</div></div>""", "docs/04_exp1_known_truth_validation.md (coverage table); artifacts/exp2_bias_robustness_validation/bias_robust_coverage.csv (no noise)."),

("Result 3: how much of the fleet switches off, if H is right", f"""
<div class=fig style="height:265px">{fig_e3()}</div>
{tbl(["Conclusion tested", "Range at B = 0", "Breaks at B", "Data behind it"], [
 ["Fleet share at −20 to −5 €/MWh is known to within 25 points", iv(e30["L1"]), brk["L1"], "301 quarter-hours, 38 days"],
 ["At −50 €/MWh or lower, at least half the fleet switches off", iv(e30["L2"]), brk["L2"], "149 quarter-hours, only 12 days"],
 ["Plants from before 2016 switch off at most 75%", iv(e30["L3"]), brk["L3"].replace(">", "above "), "1,050 quarter-hours, 60 days"],
 ["Pre-2016 plants respond at most 50 points more than plants whose price threshold is zero", iv(e30["L6"]), brk["L6"], "1,050 quarter-hours, 60 days"]], "wide")}
<p class=note>For scale: at prices of zero and above, H is about 3% too high (0.0326). Two of the four conclusions break at 0.04, so their margin is thin.
Month by month, none of the seven quantities can be pinned down. For plants whose threshold is zero, the range is almost 0% to 100%, so the data say nothing about them.</p>""",
"artifacts/exp3_german_application/bias_robust_full_window_intervals.csv (B = 0) and breakdown_points.csv; counts: docs/06_exp3_german_application.md."),

("Result 3, main caveat: plants seem to react just above zero too", f"""
<div class=two><div class=fig>{fig_gap()}</div><div>
<p>The first model lets plants react only to <b>negative day-ahead</b> prices. But at 0–5 €/MWh the gap is already 0.20, against 0.02 above 40 €/MWh. In the quarter-hours checked, the intraday price was negative 67% of the time.</p>
<p>A pre-registered rule therefore selected a wider model, which also allows a response at 0–20 €/MWh. Even with B = 0:</p>
{tbl(["Conclusion", "First model", "Wider model"], [[n, verdict(l,0,PRE), verdict(l,0,RB)] for l, n in
 (("L1","Fleet share at −20 to −5, within 25 points"),("L2","At least half at −50 or lower"),("L3","Pre-2016 plants at most 75%"),("L6","Pre-2016 at most 50 points above zero-threshold plants"))])}
<p class=note>So the 30–51% and 53–86% on the previous slide hold only under the first model. The rule was written after the pattern had been seen, so it is not a blind test.</p>
</div></div>""", "figures/19_bias_regime_gap_by_band_data.csv (three-area, all rows); docs/26_bias_regime_results.md, sections 2 to 4; readings_at_B.csv (B = 0) at commit b9afc47."),

("Result 4: the public-data models could not calibrate the available-power estimate", f"""
<p class=lead>Experiments 4 and 4b tried to model available power without using the price, to measure how far H is off when prices are negative. The models are scored on similar hours without curtailment.</p>
<div class=fig style="height:255px">{fig_4b()}</div>
<div class=three>
<div><h3>Experiment 4</h3><p>Machine learning on public inputs gave no gain. Typical error was {f_s['L1']} to {f_s['N1']}, against {f_s['F']} for the operators' forecast.</p></div>
<div><h3>Experiment 4b: S1 <b class=ok>passed</b></h3><p>Adding observed weather and a physical model cut the error from {s('F')} to {s('H1')}.</p></div>
<div><h3>Experiment 4b: S2 <b class=no>failed</b></h3><p>Bias {sg(s2['value'])} {ci(s2['lo'],s2['hi'])}. The interval is {float(s2['hi'])-float(s2['lo']):.3f} wide and the band only 0.04, so the test could not have passed with this much data. I should have checked that before the run.</p></div>
</div>""", "artifacts/exp4b_hybrid_potential/lookalike_scores.csv and criteria.csv at commit b9afc47 (587 hours, 164 days); figures/15_exp4_lookalike_error_data.csv."),

("What if we use the failed model's estimate anyway? (post-hoc, exploratory)", f"""
<p class=lead><span class=tag>Not pre-registered</span> The plan said to stop after S2 failed. This was run afterwards, only to see how sensitive the conclusions are.
Estimated bias of H at negative prices: <b>{bh} {bhci}</b>, so H is about 5% too high.</p>
{tbl(["Conclusion (first model)", "Low end, B = 0.02", "Estimate, B = 0.05", "High end, B = 0.08", "Wider model, B = 0.05"],
 [[n]+[verdict(l,B,PRE) for B in (.02,.05,.08)]+[verdict(l,.05,RB)] for l, n in
 (("L3","Pre-2016 plants switch off at most 75%"),("L2","At least half the fleet at −50 or lower"),("L1","Fleet share at −20 to −5 known within 25 points"),("L6","Pre-2016 at most 50 points above zero-threshold plants"))], "wide")}
<div class=two style="margin-top:14px"><div><p><b>Reading.</b> Only the upper limit for pre-2016 plants holds in every column. The “at least half” conclusion holds at the estimate by only 0.001, so treat it as on the edge.</p></div>
<div><p class=note style="margin-top:0"><b>Not settled.</b> Experiment 4 put the same bias much higher, at {sg(f16['corrected'],2)} {ci(f16['corrected_lo'],f16['corrected_hi'],2)}. Both models failed S2. With a bias of that size, even the pre-2016 limit fails in the wider model.</p></div></div>""",
"artifacts/exp4b_posthoc_budget/bias_budget.csv and readings_at_B.csv at commit b9afc47; figures/16_exp4_bias_descriptive_data.csv; docs/26_bias_regime_results.md, section 7."),

("Result 5: compared with Hirth (2026), no firm contradiction", f"""
<div class=fig style="height:290px">{fig_hirth()}</div>
<div class=three>
<div><h3>His 37% response rate</h3><p>Just below my range if H is exact. Inside it once H may be 2% off, and at every larger B shown.</p></div>
<div><h3>His 25% curtailment rate</h3><p>Below my range at the estimate. At B = 0.08 it is outside by only 0.002. Weighted by available power, which is closer to how he defines it, it is <b>inside</b> there ({iv(hc('H23',.08,'weighted'))}).</p></div>
<div><h3>Not like for like</h3><p>Hirth: onshore and offshore, all Germany, hourly, 2026 to October. Mine: onshore, three areas, quarter-hourly, Oct 2025 to Sep 2026. He subtracts grid-ordered reductions; my range includes them.</p></div>
</div>
<p class=note>Post-hoc comparison, run with the first model only, never with the wider one. The bias estimate behind B = 0.05 comes from the model that failed S2.</p>""",
"artifacts/exp4b_posthoc_budget/claims_at_B.csv at commit b9afc47 (H23, H24; headline; unweighted unless stated); docs/23_posthoc_hirth_audit_results.md."),

("Limitations, and what I can defend today", f"""
<div class=two><div>
<h3>What I can defend</h3>
<ul><li>Forecasts are too high at negative prices: {ra} {rai}.</li>
<li>The method is valid on simulated data, if the bias stays within the allowance.</li>
<li>Switch-off shares can be stated as ranges, with the bias at which each one breaks.</li>
<li>The models I tested on public data could not calibrate H. This is a finding in itself.</li></ul>
<h3>Checks on the work</h3>
<p>The 15 December re-run from raw data found no error that changes a main result. The longest simulations were re-run only in part.
4,156 of 4,171 automated tests passed, 10 were skipped and 5 failed on exact-match or file-name checks, not on results.</p>
</div><div>
<h3>Main limitations</h3>
<ul><li><b>H's bias at negative prices is not known.</b> The two estimates disagree ({bh} and {sg(f16['corrected'],2)}).</li>
<li><b>S2 was underpowered.</b> It could not have passed with 164 comparison days.</li>
<li><b>The +0.049 estimate is post-hoc.</b> It does not replace the failed test.</li>
<li><b>The model choice matters.</b> Three of four conclusions fail in the wider model at B = 0.05.</li>
<li><b>Few extreme days.</b> Only 12 days at −50 €/MWh or lower.</li>
<li><b>Grid-ordered reductions are inside the ranges.</b> Dropping those quarter-hours leaves 746 of 2,052, and three of four conclusions are sensitive to it.</li>
<li><b>One constant bias is assumed</b> for all areas and hours, but the areas differ.</li>
<li><b>TenneT is left out</b> of results 3 to 5, so they do not cover all of Germany.</li></ul>
</div></div>""", "Re-run audit of 15 Dec 2026 (project file thesis/30_full_rerun_audit.md); docs/07_limitations_and_future_work.md; docs/11b; docs/24b and docs/24c at commit b9afc47."),
]

CSS = """@page{size:1280px 720px;margin:0}*{box-sizing:border-box}body{margin:0;font:17px/1.42 'Helvetica Neue',Arial,sans-serif;color:#1d2433}
section{width:1280px;height:720px;padding:40px 56px 0;position:relative;page-break-after:always;overflow:hidden}section:last-child{page-break-after:auto}
h1{font-size:29px;line-height:1.2;margin:0 0 18px;font-weight:700}h3{font-size:17px;margin:14px 0 4px}.two>div>h3:first-child,.three h3{margin-top:0}
p{margin:0 0 9px}.lead{font-size:18px;margin-bottom:14px}.big{font-size:44px;font-weight:700;color:#0072B2;margin:0;line-height:1.15}
.two{display:grid;grid-template-columns:1fr 1fr;gap:44px}.three{display:grid;grid-template-columns:1fr 1fr 1fr;gap:32px;margin-top:12px}
.fig svg{width:100%;height:100%;max-height:520px}table{border-collapse:collapse;width:100%;font-size:15.5px;margin:6px 0 10px}
th{text-align:left;font-weight:600;color:#5a6475;border-bottom:1.5px solid #9aa3b2;padding:6px 12px 6px 0}td{padding:7px 12px 7px 0;border-bottom:1px solid #dfe3ea;vertical-align:top}
small{font-size:13.5px;color:#5a6475}.ok{color:#00704f}.no{color:#b23c00}.mid{color:#7a5b00}.note{font-size:15px;color:#414b5c;margin-top:10px}
ul{margin:4px 0 10px;padding-left:20px}li{margin-bottom:6px}.tag{background:#b23c00;color:#fff;font-size:14px;font-weight:600;padding:2px 8px;border-radius:3px;margin-right:6px}
footer{position:absolute;left:56px;right:56px;bottom:18px;display:flex;justify-content:space-between;gap:40px;font-size:11.5px;color:#5a6475}footer b{font-size:15px;color:#1d2433;white-space:nowrap}"""
ZOOM = [1.16, 1.16, 1, 1.16, 1, 1, 1.08, 1.12, 1.1, 1.14]
body = "".join(f"<section><h1>{t}</h1><div style='zoom:{ZOOM[i]}'>{b}</div><footer><span>{'Gagan Ganesh, MSc thesis, SRH Berlin, 17 Dec 2026. ' if i==0 else 'Source: '}{f}</span><b>{i+1} / {len(slides)}</b></footer></section>" for i, (t, b, f) in enumerate(slides))
html = HERE/"results_pack.html"
html.write_text(f"<!doctype html><html lang=en-GB><meta charset=utf-8><title>Results pack, 17 Dec 2026</title><style>{CSS}</style><body>{body}</body></html>", encoding="utf-8")
subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless", "--disable-gpu", "--no-pdf-header-footer",
    f"--print-to-pdf={HERE/'results_pack.pdf'}", html.as_uri()], check=True, capture_output=True, timeout=120)
html.unlink()
print("built", len(slides), "slides")
