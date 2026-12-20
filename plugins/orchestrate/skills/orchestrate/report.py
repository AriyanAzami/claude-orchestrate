#!/usr/bin/env python3
"""macOS/Linux twin of report.ps1: sums tokens and time for every worker result in a run folder.

Worker output files must be named  <app>__<model>__<label>.json  (app = cursor | agy | grok).
Usage: python3 report.py <run dir>
"""
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

EFFORT = re.compile(r"-(none|minimal|low|medium|high|xhigh|max)$")


def price_file():
    """User's own table wins (it survives plugin updates); the bundled prices.json is only a template."""
    for c in (os.environ.get("ORCH_PRICES"), Path.home() / ".orchestrate" / "prices.json",
              Path(__file__).with_name("prices.json")):
        if c and Path(c).is_file():
            return Path(c)
    return None


def lookup(models, name):
    """Exact id, then id without effort/fast suffix, then glob keys (e.g. 'gpt-6.3-astra*')."""
    n = name.lower()
    base = EFFORT.sub("", re.sub(r"-fast$", "", n))
    for cand in (n, base):
        if cand in models:
            return models[cand]
    for key, val in models.items():
        if "*" in key and (fnmatch.fnmatch(n, key.lower()) or fnmatch.fnmatch(base, key.lower())):
            return val
    return None


def cost(r, table):
    """USD for one worker, or None if a rate it needs is missing. Thinking tokens bill as output."""
    p = lookup(table.get("models", {}), r["model"]) if table else None
    if not p:
        return None
    need = [("input", r["inp"]), ("output", r["out"] + r["think"]), ("cache_read", r["cr"]), ("cache_write", r["cw"])]
    total = 0.0
    for key, n in need:
        if n and p.get(key) is None:
            return None
        if n:
            total += n * p[key] / 1_000_000
    return total


def load(path: Path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(raw.decode(enc))
        except (UnicodeError, ValueError):
            continue
    return None


def collect(run: Path):
    """Parse every <app>__<model>__<label>.json in a run folder -> (rows, skipped)."""
    rows, skipped = [], []
    for f in sorted(run.glob("*__*__*.json")):
        app, model, label = (f.stem.split("__", 2) + ["", ""])[:3]
        j = load(f)
        if not isinstance(j, dict):
            skipped.append(f"{f.name} (not valid JSON)")
            continue
        u = j.get("usage")
        if not u:
            skipped.append(f"{f.name} (no usage field)")
            continue
        if "inputTokens" in u:  # cursor-agent / grok style
            r = dict(inp=u["inputTokens"], out=u.get("outputTokens", 0), think=u.get("reasoningTokens", 0),
                     cr=u.get("cacheReadTokens", 0), cw=u.get("cacheWriteTokens", 0),
                     secs=round(j.get("duration_ms", 0) / 1000, 1))
        elif "input_tokens" in u:  # agy style
            r = dict(inp=u["input_tokens"], out=u.get("output_tokens", 0), think=u.get("thinking_tokens", 0),
                     cr=u.get("cache_read_tokens", 0), cw=0, secs=round(j.get("duration_seconds", 0), 1))
        else:
            skipped.append(f"{f.name} (unknown usage schema)")
            continue
        rows.append(dict(app=app, model=model, task=label, **r))
    return rows, skipped


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 report.py <run dir>")
        return 2
    run = Path(sys.argv[1])
    rows, skipped = collect(run)
    pf = price_file()
    table = None
    if pf:
        try:
            table = json.loads(pf.read_text(encoding="utf-8-sig"))
        except ValueError:
            print(f"WARNING: could not read price table {pf}; showing tokens only")
    if not rows:
        print(f"No worker result files could be read in {run}")
    else:
        hdr = f"{'App':<7}{'Model':<24}{'Task':<20}{'Secs':>7}{'In':>9}{'Out':>8}{'Think':>8}{'CacheRead':>11}{'CacheWrite':>11}"
        print(hdr)
        print("-" * len(hdr))
        for r in rows:
            print(f"{r['app']:<7}{r['model']:<24}{r['task']:<20}{r['secs']:>7}{r['inp']:>9}{r['out']:>8}"
                  f"{r['think']:>8}{r['cr']:>11}{r['cw']:>11}")
        fresh = sum(r["inp"] + r["out"] + r["think"] for r in rows)
        cache = sum(r["cr"] + r["cw"] for r in rows)
        print()
        print(f"Fresh tokens (input + output + thinking): {fresh:,}")
        print(f"Cache tokens (read + write, reported separately, not added above): {cache:,}")
        if table:
            costs = [(r, cost(r, table)) for r in rows]
            priced = [c for _, c in costs if c is not None]
            head = f"~${sum(priced):,.2f} across {len(priced)} of {len(rows)} workers" if priced else "no worker could be priced yet"
            print(f"API-equivalent cost (price table: {pf}): {head}")
            for r, c in costs:
                print(f"  {r['app']}/{r['model']}/{r['task']}: " + (f"~${c:,.4f}" if c is not None else "UNPRICED (add this model to the price table)"))
            print("  This is what the same tokens would cost at API rates, not your subscription bill.")
        else:
            print("Cost: no price table found. Copy prices.json to ~/.orchestrate/prices.json and fill in rates to enable it.")
        print(f"Cumulative worker time (parallel workers add up): {sum(r['secs'] for r in rows):.1f}s; "
              f"the longest single worker is {max(r['secs'] for r in rows):.1f}s")
    if skipped:
        print()
        print("WARNING: these result files were NOT counted: " + "; ".join(skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
