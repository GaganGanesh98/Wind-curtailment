"""docs/24c: the post-hoc budget leaves Experiment 4b's verdict alone, its refits match the
committed cells, and its tables and headline numbers are the artifacts'."""

import polars as pl

from src.experiments import doc_tables, hirth_audit
from src.experiments import exp4b_posthoc_budget as m

DOC = m.REPO_ROOT / "docs" / "24c_exp4b_posthoc_bias_budget.md"
EXP3 = m.REPO_ROOT / "artifacts" / "exp3_german_application"


def _max_gap(a: pl.DataFrame, b: pl.DataFrame, on: list[str], n: int) -> float:
    j = a.join(b, on=on, suffix="_c")
    assert j.height == n, (j.height, n)
    return max((j["lo"] - j["lo_c"]).abs().max(), (j["hi"] - j["hi_c"]).abs().max())


def test_s2_is_still_recorded_as_failed():
    c = pl.read_csv(m.REPO_ROOT / "artifacts" / "exp4b_hybrid_potential" / "criteria.csv", infer_schema_length=0)
    assert c.filter(pl.col("criterion") == "S2")["pass"].to_list() == ["false"]


def test_refits_match_committed_cells():
    w = m._cells(m.WINDOW)
    assert _max_gap(w, m._cells(EXP3 / "bias_robust_full_window_cells.csv"), ["b", "lam"], w.height) < 1e-9
    # M1 is excluded: the committed cells predate the "energy" redispatch spread (docs/24c, Checks).
    h = m._cells(m.HIRTH).filter(pl.col("variant") != "M1")
    assert _max_gap(h, m._cells(hirth_audit.CELLS), ["variant", "b", "functional"], h.height) < 1e-9


def test_doc_tables_are_current():
    blocks = doc_tables.BLOCK.findall(DOC.read_text(encoding="utf-8"))
    assert {b[1] for b in blocks} == set(m.TABLES)
    for _, name, body, _ in blocks:
        assert body.strip() == m.TABLES[name]().strip(), name


def test_headline_numbers_and_survival():
    s = {(r["source"], r["end"]): r for r in m.sources()}
    est = [s["b_hat_H", e]["signed_value"] for e in ("estimate", "lower", "upper")]
    text = DOC.read_text(encoding="utf-8")
    assert "+{:.4f}, 95% interval [+{:.4f}, +{:.4f}]".format(*est) in text
    r = pl.read_csv(m.READINGS).filter(pl.col("config") == "pre-registered (V2)")
    c = pl.read_csv(m.CLAIMS).filter(pl.col("variant") == "headline")
    Bs = [s["b_hat_H", e]["B_on_grid"] for e in ("lower", "estimate", "upper")]
    assert Bs == [0.02, 0.05, 0.08]
    holds = lambda lam: [r.filter((pl.col("lam") == lam) & (pl.col("B") == B))["holds"].item() for B in Bs]
    assert [holds(x) for x in ("L1", "L2", "L3", "L6")] == [
        [True, False, False], [True, True, False], [True, True, True], [True, False, False]]
    verdict = lambda k, w: [c.filter((pl.col("claim_id") == k) & (pl.col("weighting") == w)
                                     & (pl.col("B") == B))["verdict"].item() for B in Bs]
    assert verdict("H23", "unweighted") == ["outside"] * 3
    assert verdict("H23", "weighted") == ["outside", "outside", "supported"]
    assert verdict("H24", "unweighted") == ["supported"] * 3
