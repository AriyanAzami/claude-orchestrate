#!/usr/bin/env python3
"""Writes one self-contained HTML page (no server, no internet) summarising an orchestrate run.

Usage: python3 dashboard.py <run dir> [--info run-info.json] [--out report.html]

<run dir> holds the worker results (<app>__<model>__<label>.json), exactly as for report.py.
--info is optional and is written by the conductor: pool usage before/after (as % remaining),
dry pools, decisions. Without it the page still shows workers, tokens, time and cost.
"""
import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report  # noqa: E402  (same folder)

e = html.escape
APP = {"cursor": "Cursor", "agy": "Antigravity", "grok": "Grok"}

CSS = """
:root{color-scheme:dark;--bg:#0d0f12;--card:#161a1f;--line:#262c34;--tx:#e6e9ee;--mut:#8b95a3;--ok:#3ecf8e;--warn:#f5a524;--bad:#f15b5b;--acc:#6ea8ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.5 system-ui,Segoe UI,sans-serif;padding:28px}
.wrap{max-width:1040px;margin:0 auto}h1{font-size:20px;margin:0 0 4px}h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin:0 0 12px}
.sub{color:var(--mut);margin-bottom:22px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin-bottom:16px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.kpi b{display:block;font-size:22px}.kpi span{color:var(--mut);font-size:12px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}th{color:var(--mut);font-weight:500;font-size:12px}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}tr:last-child td{border-bottom:0}
.pill{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;border:1px solid var(--line)}.done{color:var(--ok);border-color:#235c42}.unp{color:var(--warn);border-color:#6b4c10}
.pool{display:grid;grid-template-columns:230px 1fr 190px;gap:14px;align-items:center;padding:7px 0}.bar{height:10px;border-radius:6px;background:#1f252c;position:relative;overflow:hidden}
.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px}.bar .b{background:#33404f}.bar .a{background:var(--acc)}.pool small{color:var(--mut)}
.flow{display:flex;flex-direction:column;align-items:center;gap:8px}.row{display:flex;gap:12px;flex-wrap:wrap;justify-content:center}.box{border:1px solid var(--line);border-radius:8px;padding:8px 12px;min-width:190px;text-align:center;background:#12161a}
.box small{display:block;color:var(--mut)}.arrow{color:var(--mut)}.warn{border-left:3px solid var(--warn);padding-left:12px;color:var(--warn)}li{margin:3px 0}.mut{color:var(--mut)}
.banner{background:#2a2410;border:1px solid #6b4c10;color:var(--warn);padding:8px 12px;border-radius:8px;margin-bottom:16px}
@media(max-width:760px){.kpis{grid-template-columns:repeat(2,1fr)}.pool{grid-template-columns:1fr}}
"""


def fmt(n):
    return f"{n:,.0f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--info")
    ap.add_argument("--out", default="report.html")
    a = ap.parse_args()
    run = Path(a.run)
    rows, skipped = report.collect(run)
    info = {}
    if a.info and Path(a.info).is_file():
        info = json.loads(Path(a.info).read_text(encoding="utf-8-sig"))
    pf = report.price_file()
    table = json.loads(pf.read_text(encoding="utf-8-sig")) if pf else None
    costs = [report.cost(r, table) if table else None for r in rows]
    priced = [c for c in costs if c is not None]
    fresh = sum(r["inp"] + r["out"] + r["think"] for r in rows)
    cache = sum(r["cr"] + r["cw"] for r in rows)
    longest = max((r["secs"] for r in rows), default=0)
    cum = sum(r["secs"] for r in rows)

    out = [f"<!doctype html><meta charset=utf-8><title>{e(info.get('title', 'Orchestrate run'))}</title><style>{CSS}</style><div class=wrap>"]
    out.append(f"<h1>{e(info.get('title', 'Orchestrate run'))}</h1><div class=sub>{e(info.get('goal', ''))}</div>")
    if info.get("banner"):
        out.append(f"<div class=banner>{e(info['banner'])}</div>")

    cost_txt = f"~${sum(priced):,.2f}" if priced else "no prices yet"
    cost_sub = f"{len(priced)} of {len(rows)} workers priced" if rows else ""
    out.append("<div class='card kpis'>"
               f"<div class=kpi><b>{len(rows)}</b><span>workers</span></div>"
               f"<div class=kpi><b>{fmt(fresh)}</b><span>fresh tokens (+{fmt(cache)} cache)</span></div>"
               f"<div class=kpi><b>{longest:.1f}s</b><span>longest worker ({cum:.1f}s combined)</span></div>"
               f"<div class=kpi><b>{cost_txt}</b><span>API-equivalent, {cost_sub}</span></div></div>")

    pools = info.get("pools", [])
    if pools:
        out.append("<div class=card><h2>Usage: % remaining, before and after</h2>")
        for p in pools:
            b, af = p.get("before"), p.get("after")
            change = (af - b) if (b is not None and af is not None) else None
            out.append(f"<div class=pool><div>{e(p['name'])}<br><small>{e(p.get('window', ''))}</small></div>"
                       f"<div><div class=bar><i class=b style='width:{b or 0}%'></i></div><div class=bar style='margin-top:4px'><i class=a style='width:{af or 0}%'></i></div></div>"
                       f"<div>{b}% &rarr; {af}%"
                       + (f" <small>({change:+d} pts)</small>" if change else "")
                       + (f"<br><small>resets {e(p['resets'])}</small>" if p.get("resets") else "") + "</div></div>")
        out.append("<div class=mut style='font-size:12px'>top bar = before, blue bar = after</div></div>")

    for d in info.get("dry", []):
        out.append(f"<div class='card warn'>Pool dry: {e(d['pool'])} until {e(d.get('until', '?'))}</div>")

    out.append("<div class=card><h2>Flow</h2><div class=flow><div class=box>Conductor<small>plan and route</small></div><div class=arrow>&darr;</div><div class=row>")
    for r in rows:
        out.append(f"<div class=box>{e(APP.get(r['app'], r['app']))}<small>{e(r['model'])}</small><small>{e(r['task'])}</small><span class='pill done'>done {r['secs']}s</span></div>")
    out.append("</div><div class=arrow>&darr;</div><div class=box>Conductor<small>read diffs, run tests, merge</small></div></div></div>")

    out.append("<div class=card><h2>Workers</h2><table><tr><th>App</th><th>Model</th><th>Task</th><th class=n>Time</th><th class=n>Input</th><th class=n>Output</th><th class=n>Thinking</th><th class=n>Cache</th><th class=n>Est. cost</th></tr>")
    for r, c in zip(rows, costs):
        cc = f"~${c:,.4f}" if c is not None else "<span class='pill unp'>unpriced</span>"
        out.append(f"<tr><td>{e(APP.get(r['app'], r['app']))}</td><td>{e(r['model'])}</td><td>{e(r['task'])}</td><td class=n>{r['secs']}s</td>"
                   f"<td class=n>{fmt(r['inp'])}</td><td class=n>{fmt(r['out'])}</td><td class=n>{fmt(r['think'])}</td><td class=n>{fmt(r['cr'] + r['cw'])}</td><td class=n>{cc}</td></tr>")
    out.append("</table><div class=mut style='margin-top:10px;font-size:12px'>Cost is what the same tokens would cost at API rates, not your subscription bill."
               + (f" Price table: {e(str(pf))}" if pf else " No price table found.") + "</div></div>")

    if info.get("decisions"):
        out.append("<div class=card><h2>Decisions</h2><ul>" + "".join(f"<li>{e(d)}</li>" for d in info["decisions"]) + "</ul></div>")
    if skipped:
        out.append("<div class='card warn'>Not counted: " + e("; ".join(skipped)) + "</div>")
    out.append("</div>")
    Path(a.out).write_text("".join(out), encoding="utf-8")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
