#!/usr/bin/env python3
"""Live inventory: every pool with what is left in it and the models it offers right now.

Spends no quota: it only runs the CLIs' own list and usage commands.
Fails closed: a limit or list that can't be read prints UNKNOWN, never a made-up number.
Usage: python3 pools.py          newest version of each model line, with its effort levels
       python3 pools.py --all    older versions too
Claude's own usage is not here: read it with the get_usage tool.
"""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path.home()
EXTRA = [HOME / ".local" / "bin", HOME / ".grok" / "bin", HOME / ".cursor" / "bin", Path("/opt/homebrew/bin"),
         Path(os.environ.get("LOCALAPPDATA", str(HOME))) / "cursor-agent"]
SUFFIX = re.compile(r"-(none|minimal|low|medium|high|extra-high|xhigh|max|fast|thinking)$")
EFFORTS = ["none", "minimal", "low", "medium", "high", "extra-high", "xhigh", "max"]


def run(*cmd):
    """Output of a CLI command, or None if it is missing, fails or hangs."""
    exe = shutil.which(cmd[0], path=os.pathsep.join([os.environ.get("PATH", "")] + [str(p) for p in EXTRA]))
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *cmd[1:]], capture_output=True, stdin=subprocess.DEVNULL, timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def parse_models(text):
    """'id<TAB>name' (agy) or 'id - name' (cursor-agent) -> [(id, no_zdr)]"""
    out = []
    for line in (text or "").splitlines():
        m = re.match(r"^([a-z0-9][\w.\-]*)(?:\t| - )(.+)$", line.strip())
        if m:
            out.append((m[1], "NO ZDR" in m[2]))
    return out


def split_id(mid):
    """claude-opus-5-5-thinking-high -> ('claude-opus-5-5', 'high')"""
    effort = None
    while True:
        m = SUFFIX.search(mid)
        if not m:
            return mid, effort
        if m[1] in EFFORTS and effort is None:
            effort = m[1]
        mid = mid[: m.start()]


def line_and_version(base):
    """Model line without its version, so versions of one line can be compared."""
    words, version = [], []
    for tok in base.replace("cursor-", "", 1).split("-"):
        if re.fullmatch(r"[a-z]?\d+(?:[.p]\d+)*", tok):
            version += [int(n) for n in re.findall(r"\d+", tok)]
        else:
            words.append(tok)
    return " ".join(sorted(words)), tuple(version)


def condense(models, everything=False):
    """[(id, no_zdr)] -> one text line per model, newest of each line unless everything."""
    bases = {}
    for mid, nz in models:
        base, effort = split_id(mid)
        b = bases.setdefault(base, {"efforts": set(), "nz": False})
        b["nz"] = b["nz"] or nz
        if effort:
            b["efforts"].add(effort)
    newest = {}
    for base in bases:
        line, ver = line_and_version(base)
        if line not in newest or ver > newest[line][0]:
            newest[line] = (ver, base)
    keep = set(bases) if everything else {b for _, b in newest.values()}
    rows = []
    for base, b in bases.items():
        if base in keep:
            eff = "/".join(e for e in EFFORTS if e in b["efforts"])
            rows.append(base + (f" [{eff}]" if eff else "") + (" NO-ZDR" if b["nz"] else ""))
    return rows


def parse_agy_usage(text):
    """-> {'gemini': [...], 'other': [...]} with one readable string per window"""
    pools = {"gemini": [], "other": []}
    for line in (text or "").splitlines():
        c = line.split("\t")
        if len(c) >= 3 and re.fullmatch(r"\d+%", c[2].strip()):
            reset = f" (resets {c[3].strip()})" if len(c) > 3 and c[3].strip() else ""
            window = c[1].replace(" Limit Remaining", "").strip()
            pools["gemini" if "gemini" in c[0].lower() else "other"].append(f"{window} {c[2].strip()} left{reset}")
    return pools


def parse_cursor_usage(text):
    m = re.search(r"Monthly limit:\s*(\d+)%", text or "")
    if not m:
        return None
    r = re.search(r"Next reset:\s*(.+)", text)
    return f"Monthly {100 - int(m[1])}% left" + (f" (resets {r[1].strip()})" if r else "")


def is_cursor_own(mid):
    return bool(re.match(r"(cursor-)?grok-|composer-", mid))


def build(agy_models, agy_usage, cur_models, cur_usage, everything=False):
    agy, cur = parse_models(agy_models), [m for m in parse_models(cur_models) if m[0] != "auto"]
    left, plan = parse_agy_usage(agy_usage), parse_cursor_usage(cur_usage)
    unknown = "UNKNOWN (could not be read)"
    pools = [
        ("Antigravity: Gemini limit", "; ".join(left["gemini"]) or unknown,
         [m for m in agy if m[0].startswith("gemini")]),
        ("Antigravity: other-models limit", "; ".join(left["other"]) or unknown,
         [m for m in agy if not m[0].startswith("gemini")]),
        ("Cursor: own models", f"{plan}, but this can lag: 'Grok Models' on cursor.com/dashboard/billing decides (it shows how much is used)" if plan else unknown,
         [m for m in cur if is_cursor_own(m[0])]),
        ("Cursor: third-party models", "UNKNOWN from the command line. Read 'Other Models' on cursor.com/dashboard/billing (it shows how much is used)",
         [m for m in cur if not is_cursor_own(m[0])]),
    ]
    out = []
    for name, room, models in pools:
        out += [f"== {name} ==", f"left:   {room}",
                "models: " + (", ".join(condense(models, everything)) or "UNKNOWN (list could not be read)"), ""]
    return "\n".join(out)


def main():
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(run, *c) for c in (("agy", "models"), ("agy", "usage"),
                                             ("cursor-agent", "--list-models"), ("grok", "usage"))]
        print(build(*[j.result() for j in jobs], everything="--all" in sys.argv[1:]))
    print("Full id = model + effort, e.g. gemini-4-neon-high. Claude's own limits: get_usage tool.")


if __name__ == "__main__":
    main()
