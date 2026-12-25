#!/usr/bin/env python3
"""Checks pools.py parsing with sample CLI output. Runs no CLI.
Run: python3 tests/test_pools.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins" / "orchestrate" / "skills" / "orchestrate"))
import pools  # noqa: E402

AGY = "Fetching available models...\ngemini-4-neon-high\tGemini Neon (High)\ngemini-4-neon-low\tGemini Neon (Low)\nclaude-opus-5-5-high\tClaude Opus 5.5 (High)\n"
AGY_USE = "Gemini Models\tWeekly Limit Remaining\t73%\t2027-01-01T00:00:00Z\nClaude and GPT models\tFive Hour Limit Remaining\t0%\t\n"
CUR = ("Available models\n\nauto - Auto (default)\ncomposer-2.5 - Composer 2.5 (current)\ngrok-4.7-high - Grok 4.7 High\n"
       "cursor-grok-4.6-high - Grok 4.6\nclaude-opus-5-6-high - Claude Opus 5.6 High\nclaude-opus-5-thinking-high-fast - Claude Opus 5\n"
       "claude-4.6-opus-high - Claude Opus 4.6\nclaude-fable-5-2-max - Fable (NO ZDR)\nglm-5.2-high - GLM\nglm-5p3-high - GLM\n")
CUR_USE = "Plan: Pro\nMonthly limit: 60%\nNext reset: January 22\n"

sections = dict(s.split(" ==\n", 1) for s in pools.build(AGY, AGY_USE, CUR, CUR_USE).split("== ")[1:])
own, third = sections["Cursor: own models"], sections["Cursor: third-party models"]
gem, other = sections["Antigravity: Gemini limit"], sections["Antigravity: other-models limit"]
checks = {
    "gemini limit and efforts": "Weekly 73% left" in gem and "gemini-4-neon [low/high]" in gem and "claude" not in gem,
    "other limit": "Five Hour 0% left" in other and "claude-opus-5-5 [high]" in other,
    "used converted to left": "Monthly 40% left" in own,
    "own limit points to the billing page": "can lag" in own and "billing" in own,
    "own models, newest only": "composer-2.5" in own and "grok-4.7 [high]" in own and "4.6" not in own,
    "third-party is unknown": "left:   UNKNOWN" in third and "40%" not in third,
    "newest of each line": "claude-opus-5-6 [high]" in third and "claude-4.6-opus" not in third and "glm-5p3" in third and "glm-5.2" not in third,
    "no-ZDR kept": "claude-fable-5-2 [max] NO-ZDR" in third,
    "auto dropped": "auto" not in own + third,
    "--all keeps old": "claude-4.6-opus" in pools.build(AGY, AGY_USE, CUR, CUR_USE, everything=True),
    "fails closed": "%" not in pools.build(None, None, None, None) and pools.build(None, None, None, None).count("could not be read") == 7,
}
bad = [k for k, ok in checks.items() if not ok]
if bad:
    print("FAILED:", *bad, sep="\n  ")
    print(pools.build(AGY, AGY_USE, CUR, CUR_USE))
    sys.exit(1)
print("OK: pools.py passes", len(checks), "checks")
