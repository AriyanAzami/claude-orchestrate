# Changelog

## 0.5.0

From a run in which the workers barely touched their limits and the conductor used most of its own:

- New "Build, review, fix" loop for risky jobs: a builder, a reviewer from another model family, findings checked before they go back to the builder, at most 2 rounds. Several can run in parallel.
- New "Keep the conductor cheap" rules: one project per chat, small jobs grouped in one brief, short worker reports, tests that print failures only.
- Both Cursor limits are read from the billing page. The command line can lag behind it.
- Project commit rules are read before committing.
- `SKILL.md` is shorter: the commands for each OS, the gotchas and the final report moved to files that are read only when needed.

## 0.4.0

From a real project run in which six coding launches on Cursor and Antigravity produced no usable code:

- Cursor is now two pools: its own models (Grok, Composer) and third-party models. No command reports the second one, so the scripts print it as `UNKNOWN` and the skill reads it from the Cursor billing page in a signed-in browser. One refusal marks all third-party models dry.
- Routing is decided per task, with no default model for any kind of work: describe the task, shortlist candidates from the live lists, weigh fit, room, readability of the limit and results so far, pick the shape (one, split, race, council), and re-decide between waves.
- New `pools.py`: one quota-free command that prints each pool's remaining limit with the models it offers now. Antigravity's two limits are shown as separate pools.
- Worker commands save stderr to `.err.txt` next to each result, so a refused worker leaves a reason.
- Worktrees belong on an SSD, limited by free space, and are removed after merge.

## 0.3.0

Ported from SyncAgent 3.0:

- The bar: the ledger records what "good" means before wave 1, and every brief quotes it.
- Quality gate: after the checks, judge the work against the bar line by line and return `PASS` or `REVISE`. `REVISE` becomes the next round's brief. Outgoing work also gets a different-family reviewer judging against the bar.
- Review loops pass earlier findings to the next reviewer, keep round 2 narrow, and log dropped advice.
- Briefs list files by absolute path (`agy` rejects relative paths) and mark non-text files, which workers otherwise "review" without opening.
- Gotchas: missing-file reports, reports on unopened PDFs, misleading stderr.
- Fixed the Platform table, which a paragraph had split in two, and two "see Platform below" references.

## 0.2.0

- New one-file HTML report page (`dashboard.py`): usage before and after, flow, workers table with estimated cost, decisions, dry pools. The skill writes `run-info.json` and generates it at the end of a run.
- Safety block: the reply to the conductor is exempt from the "no AI mentions" rule (a worker stopped to ask about it).
- Gotcha: Cursor can refuse one model with a usage-limit error while the plan shows room.

## 0.1.0

First public release.

- Usage-first budgeting across Claude, Cursor (and Grok), and the two Antigravity pools; fail-closed usage scripts for Windows (`usage.ps1`) and macOS/Linux (`usage.sh`).
- Per-task routing from live model lists; idea rounds; whole-project waves with a stated ceiling.
- Parallel workers in git worktrees, hidden-ref snapshots, per-pool concurrency caps, resume after interruption, hand-off when a pool runs dry.
- Final report with tokens, wall time, and API-equivalent cost from a user-editable price table (`~/.orchestrate/prices.json`). Unknown models show as unpriced.
- User rules file (`~/.orchestrate/rules.md`) that overrides defaults and survives updates.
- `doctor.py` preflight check and a fixture test for the report scripts.
