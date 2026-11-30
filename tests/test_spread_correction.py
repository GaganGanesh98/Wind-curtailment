"""claude/52 item 1 (docs/24 section 9): the legacy-spread pin is removed and the old-vs-new tables
read the corrected values from the current artifacts."""

from __future__ import annotations

import io
import subprocess

import polars as pl
import pytest

from src.experiments import spread_correction as sc


def _at_legacy(path: str) -> pl.DataFrame:
    try:
        raw = subprocess.run(["git", "show", f"{sc.LEGACY_COMMIT}:{path}"], cwd=sc.REPO, check=True,
                             capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip(f"git history with {sc.LEGACY_COMMIT} not available")
    return pl.read_csv(io.BytesIO(raw), infer_schema_length=None)


def test_no_caller_is_pinned_to_the_legacy_spread():
    for f in ("src/method/learned_potential/data.py", "src/figures.py"):
        assert 'spread="stated_mean"' not in (sc.REPO / f).read_text(encoding="utf-8")


def test_new_column_is_the_current_artifacts():
    v = sc.values()
    c = pl.read_csv(sc.REPO / sc.E4 / "clean_target_counts.csv")
    assert v["clean quarter-hours, 50Hertz, evaluation window"] == c.filter(
        (pl.col("area") == "50Hertz") & (pl.col("period") == "evaluation window"))["clean"][0]
    assert sc.fmt(v["redispatch share of H at price < 0, aggregate (docs/07)"], "pct2") in (
        sc.REPO / "docs/07_limitations_and_future_work.md").read_text(encoding="utf-8")


def test_old_snapshot_matches_the_legacy_commit():
    old = sc.old_values()
    for _, q, f, filt, col, _ in sc.Q:
        d = _at_legacy(f)
        for k, val in filt.items():
            d = d.filter(pl.col(k) == val)
        assert str(d[col][0]) == old[q], q


def test_only_the_two_tracked_clean_counts_changed_and_they_add_34():
    old = _at_legacy(f"{sc.E4}/clean_target_counts.csv")
    new = pl.read_csv(sc.REPO / sc.E4 / "clean_target_counts.csv")
    j = old.join(new, on=["area", "period"], suffix="_new")
    changed = j.filter(pl.col("clean") != pl.col("clean_new"))
    assert sorted(zip(changed["area"], changed["period"])) == [("50Hertz", "evaluation window"),
                                                              ("Amprion", "history")]
    assert sum(sc.clean_rows_added().values()) == 34
    assert (j["clean_new"] >= j["clean"]).all()          # the fix only removes redispatch


def test_cnn_selection_moved_to_the_opposite_corner():
    old, new = sc.old_values(), sc.values()
    assert (old["N1 chosen layers"], old["N1 chosen channels"]) == ("2", "16")
    assert (new["N1 chosen layers"], new["N1 chosen channels"]) == (3, 32)
    ch = sc.selection_loss_changes()
    assert len(ch) == 4 and all(-0.19 < x < -0.06 for x in ch)
    assert "6–19%" in sc.cnn_note() and "opposite one" in sc.cnn_note()


def test_exp4_criteria_unchanged():
    from src.method.learned_potential import report
    sig = {m: report._agg(m, "sigma")["value"] for m in ("L1", "L2", "N1", "F")}
    assert min(("L1", "L2", "N1"), key=sig.get) == "L1" and sig["L1"] < sig["F"]       # S1 passes
    assert sig["L2"] > sig["L1"] and sig["N1"] > sig["L1"]                               # S3 fails
    assert report.selected_model() == "L2"
    b = report._agg("L2", "bias")
    assert not (-0.02 <= b["lo"] and b["hi"] <= 0.02)                                     # S2 fails


def test_q0b_and_bias_regime_verdicts_unchanged():
    old = _at_legacy(f"{sc.AP}/adds_back_verdicts.csv").select(["series", "area", "verdict"])
    new = pl.read_csv(sc.REPO / sc.AP / "adds_back_verdicts.csv").select(["series", "area", "verdict"])
    assert old.sort(["series", "area"]).equals(new.sort(["series", "area"]))
    cols = ["lam", "verdict", "breakdown_median", "holds_at_b_hat_point", "holds_at_b_hat_upper"]
    vo = _at_legacy("artifacts/bias_regime/verdicts.csv").select(cols)
    vn = pl.read_csv(sc.REPO / "artifacts/bias_regime/verdicts.csv", infer_schema_length=None).select(cols)
    assert vo.cast(pl.String).equals(vn.cast(pl.String))


def test_amendment1_units_above_ten_percent_unchanged():
    old = _at_legacy(f"{sc.E4}/domain_overlap.csv")
    new = pl.read_csv(sc.REPO / sc.E4 / "domain_overlap.csv")
    above = lambda d: set(d.filter(pl.col("share_no_overlap") > 0.10)["unit"].to_list())   # noqa: E731
    assert above(old) == above(new) == {"50Hertz", "pooled area rows"}


def test_amendment1_rule_on_both_sets_of_counts():
    """docs/12: the step-1 rule gives the same failed units on the step-1 and regenerated counts,
    the step-1 counts are the ones Amendment 1 was written from (0928c90), and the target totals
    did not change."""
    old, new = sc.old_values(), sc.values()
    assert sc.amendment1_failed(old) == sc.amendment1_failed(new) == ["50Hertz", "pooled area rows"]
    assert [int(old[f"target quarter-hours without overlap (Amendment 1), {u}"]) for u in sc.AM1_UNITS] \
        == [527, 136, 44, 707, 55]
    for u in sc.AM1_UNITS:
        assert int(old[f"target quarter-hours (Amendment 1), {u}"]) == int(new[f"target quarter-hours (Amendment 1), {u}"])
    t = sc.amendment1_rule()
    assert "the same decision" in t and "DIFFERENT" not in t
    assert t.count("**fails**") == 4


def test_amendment1_rule_flags_a_different_decision():
    v = sc.old_values()
    moved = dict(v, **{"target quarter-hours without overlap (Amendment 1), Amprion": "300"})
    assert sc.amendment1_failed(moved) == ["50Hertz", "Amprion", "pooled area rows"]
