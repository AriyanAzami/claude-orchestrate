#!/usr/bin/env python3
"""Checks report.py against fixture results (both token formats) and a fixture price table.
Run: python3 tests/test_report.py
"""
import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
report = root.parent / "plugins" / "orchestrate" / "skills" / "orchestrate" / "report.py"
env = dict(os.environ, ORCH_PRICES=str(root / "fixtures" / "prices.json"), PYTHONIOENCODING="utf-8")
out = subprocess.run([sys.executable, str(report), str(root / "fixtures" / "run")],
                     capture_output=True, text=True, env=env, encoding="utf-8").stdout
print(out)
expect = [
    "Fresh tokens (input + output + thinking): 1,700,000",   # 1.1M cursor-style + 600k agy-style
    "Cache tokens (read + write, reported separately, not added above): 1,000,000",
    "~$3.10 across 2 of 2 workers",                         # 1.20 (composer, effort suffix stripped) + 1.90 (gemini)
    "~$1.2000",
    "~$1.9000",
]
bad = [e for e in expect if e not in out]
if bad:
    print("FAILED, missing:", *bad, sep="\n  ")
    sys.exit(1)
print("OK: report.py matches", len(expect), "expectations")
