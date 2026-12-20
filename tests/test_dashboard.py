#!/usr/bin/env python3
"""Generates the HTML report from fixtures and checks the key facts appear.
Run: python3 tests/test_dashboard.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
dash = root.parent / "plugins" / "orchestrate" / "skills" / "orchestrate" / "dashboard.py"
env = dict(os.environ, ORCH_PRICES=str(root / "fixtures" / "prices.json"), PYTHONIOENCODING="utf-8")
with tempfile.TemporaryDirectory() as t:
    info = Path(t) / "run-info.json"
    info.write_text('{"title":"T <b>x</b>","pools":[{"name":"P","window":"5-hour","before":90,"after":80}],'
                    '"dry":[{"pool":"Q","until":"Dec 1"}],"decisions":["because"]}', encoding="utf-8")
    out = Path(t) / "r.html"
    r = subprocess.run([sys.executable, str(dash), str(root / "fixtures" / "run"), "--info", str(info), "--out", str(out)],
                       capture_output=True, text=True, env=env, encoding="utf-8")
    page = out.read_text(encoding="utf-8") if out.exists() else ""
expect = ["~$3.10", "90% &rarr; 80%", "(-10 pts)", "Pool dry: Q until Dec 1", "because", "composer-2.5-high", "T &lt;b&gt;x&lt;/b&gt;"]
bad = [e for e in expect if e not in page]
if r.returncode or bad:
    print("FAILED", r.stderr, "missing:", bad)
    sys.exit(1)
print("OK: dashboard.py matches", len(expect), "expectations (and escapes HTML)")
