"""Re-run archive/src/kill_test.py on the whole panel (2024-01-01 to 2026-10-28).

stats_boot.py was deleted in 6618c1b, so it is read back from git history. Run from the repo root:
    .venv/bin/python docs/results_pack_2026-12-17/kill_test_full_panel.py
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT, OUT = Path.cwd(), Path(__file__).parent / "data"
tmp = Path(tempfile.mkdtemp())
src = subprocess.check_output(["git", "show", "6618c1b^:src/stats_boot.py"], text=True)
(tmp / "stats_boot.py").write_text(src)
sys.path[:0] = [str(tmp), str(ROOT / "archive/src"), str(ROOT / "src/method")]
import smard_config as c
c.PROCESSED_DIR, c.RESULTS_DIR = str(ROOT / "data/processed"), str(tmp)
import kill_test
kill_test.main()
OUT.mkdir(exist_ok=True)
shutil.copy(tmp / "02_bias_by_price_band.csv", OUT / "kill_test_full_panel_bands.csv")
shutil.copy(tmp / "02_robustness_de.csv", OUT / "kill_test_full_panel_robustness.csv")
