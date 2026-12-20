#!/usr/bin/env python3
"""Preflight check for the orchestrate skill. Spends no quota: it only looks for programs and files.

Usage: python3 doctor.py
"""
import os
import shutil
import sys
from pathlib import Path

home = Path.home()
extra = [home / ".local" / "bin", home / ".grok" / "bin", home / ".cursor" / "bin", Path("/opt/homebrew/bin"),
         Path(os.environ.get("LOCALAPPDATA", "")) / "cursor-agent"]
path = os.pathsep.join([os.environ.get("PATH", "")] + [str(p) for p in extra if str(p)])


def find(*names):
    for n in names:
        hit = shutil.which(n, path=path)
        if hit:
            return hit
    return None


checks = [
    ("git", find("git"), "required: worktrees and snapshots"),
    ("python3", sys.executable, "required for report.py on macOS/Linux"),
    ("cursor-agent", find("cursor-agent"), "Cursor pool (run: cursor-agent login)"),
    ("agy", find("agy"), "Antigravity pools (run: agy once to sign in)"),
    ("grok", find("grok"), "optional; shares the Cursor pool (run: grok login)"),
]
bad = 0
for name, hit, note in checks:
    print(f"{'OK     ' if hit else 'MISSING'} {name:<13} {hit or note}")
    bad += 0 if hit or name == "grok" else 1
skill = Path(__file__).resolve().parent
prices = [os.environ.get("ORCH_PRICES"), home / ".orchestrate" / "prices.json"]
mine = next((p for p in prices if p and Path(p).is_file()), None)
print(f"{'OK     ' if mine else 'NOTE   '} price table   {mine or 'none yet: copy ' + str(skill / 'prices.json') + ' to ' + str(home / '.orchestrate' / 'prices.json') + ' to enable cost estimates'}")
rules = home / ".orchestrate" / "rules.md"
print(f"{'OK     ' if rules.is_file() else 'NOTE   '} rules file    {rules if rules.is_file() else 'none (defaults apply); optional: ' + str(rules)}")
print("\nNeed at least one worker CLI (cursor-agent or agy) plus git. Missing items above can be skipped if you won't use that pool.")
sys.exit(1 if bad >= 3 else 0)
