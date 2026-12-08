"""Audit fix M6 (docs/24 section 6): RQ1's −9.1% is onshore + offshore, and every place it is
quoted says so, with the onshore-only figure beside it."""

from __future__ import annotations

import re
from pathlib import Path

import polars as pl
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RQ1 = REPO_ROOT / "artifacts" / "audit_fixes" / "rq1_bias_label.csv"
#: every file that quotes the RQ1 −9.1% (found by grep on 29 Nov 2026)
QUOTING = ("archive/docs/01_thesis_brief.md", "archive/docs/04_rq1_killtest_note_v3.md",
           "archive/docs/06_pivot_mechanism_aware_censoring.md", "archive/docs/CLAUDE_CODE_PROMPT.md",
           "archive/docs/PROJECT_CONTEXT.md", "archive/docs/R1_reconciliation.md",
           "archive/src/censoring/metrics.py", "src/method/stage_a/latent_model.py")
NINE = re.compile(r"[−-]9\.1%")


def test_committed_values():
    r = {x["scope"]: x for x in pl.read_csv(RQ1).iter_rows(named=True)}
    assert round(100 * r["onshore + offshore"]["rel_bias"], 1) == -9.1
    assert round(100 * r["onshore only"]["rel_bias"], 1) == -10.2
    assert [round(100 * r["onshore only"][k], 1) for k in ("ci_lo", "ci_hi")] == [-13.9, -6.4]
    assert r["onshore only"]["n_qh"] == r["onshore + offshore"]["n_qh"] == 2059
    assert r["onshore only"]["n_days"] == 99


@pytest.mark.parametrize("path", QUOTING)
def test_every_quote_is_labelled(path):
    lines = (REPO_ROOT / path).read_text(encoding="utf-8").splitlines()
    hits = [i for i, l in enumerate(lines) if NINE.search(l)]
    assert hits, f"{path} no longer quotes −9.1%; update QUOTING"
    for i in hits:
        window = " ".join(lines[max(0, i - 2): i + 8])
        assert "onshore + offshore" in window and "10.2" in window, (path, i + 1, lines[i])


@pytest.mark.needs_data("data/processed/panel_qh.parquet")
def test_rq1_reproduces(tmp_path, monkeypatch):
    from src.experiments import audit_fixes as af
    monkeypatch.setattr(af, "RQ1", tmp_path / "rq1.csv")
    af.run_rq1()
    assert (tmp_path / "rq1.csv").read_bytes() == RQ1.read_bytes()
