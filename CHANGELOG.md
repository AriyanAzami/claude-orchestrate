# Changelog

## 0.1.0

First public release.

- Usage-first budgeting across Claude, Cursor (and Grok), and the two Antigravity pools; fail-closed usage scripts for Windows (`usage.ps1`) and macOS/Linux (`usage.sh`).
- Per-task routing from live model lists; idea rounds; whole-project waves with a stated ceiling.
- Parallel workers in git worktrees, hidden-ref snapshots, per-pool concurrency caps, resume after interruption, hand-off when a pool runs dry.
- Final report with tokens, wall time, and API-equivalent cost from a user-editable price table (`~/.orchestrate/prices.json`). Unknown models show as unpriced.
- User rules file (`~/.orchestrate/rules.md`) that overrides defaults and survives updates.
- `doctor.py` preflight check and a fixture test for the report scripts.
