# orchestrate

A [Claude Code](https://claude.com/claude-code) skill that turns one Claude chat into a **conductor** for the AI subscriptions you already pay for.

You have Claude, and maybe Cursor, Antigravity or Grok with plan limits you never use up. `orchestrate` reads how much of each plan is left, gives every task to the model best suited to it, runs the work in parallel, checks the results, and ends with a report of what each model used and what it would have cost at API prices.

- **Budget first.** It reads each plan's limits (5-hour, weekly, monthly) before it starts and again before each wave of work.
- **The task picks the model.** No fixed table: it reads the live model lists and decides per task. Usage only decides whether a plan can take it.
- **Your main chat stays free.** If a task is best done by a Claude model, it runs through another account's Claude quota (for example Antigravity's), so your own session limit isn't what runs out.
- **Parallel and isolated.** Workers run in separate git worktrees. The conductor reads every diff and runs the tests itself before anything is merged.
- **A bar, then a gate.** Before any work starts it writes down what "done" means. At the end it checks the result against that list, line by line with evidence, and says **PASS** or **REVISE**. A REVISE becomes the next round's instructions, so "every review comment was addressed" can't pass for "this is good".
- **Idea rounds.** For from-scratch questions it asks several model families for proposals, compares them, and decides.
- **Honest report.** Tokens, time, API-equivalent cost estimate, decisions made, which plans went dry, as text and as a one-file HTML page you can open in any browser.

> This is a skill (instructions plus small helper scripts), not an app. Everything happens in your Claude Code chat. The only visual is the static `report.html` written at the end of a run: it has no live updates or buttons.

## Is it for you?

Yes, if you use Claude Code and also have at least one of: **Cursor** (`cursor-agent`), **Antigravity** (`agy`), **Grok** (`grok`). It is most useful when you have several of them.

Not a fit if you only have Claude, or if you need a hard sandbox: see [Limits](#limits-and-honest-caveats).

## Install

You need Claude Code, `git`, and at least one worker CLI, signed in. Check what you have:

```bash
python3 doctor.py   # after installing, from the skill folder; spends no quota
```

### Option A: plugin (recommended, gets updates)

In Claude Code:

```text
/plugin marketplace add AriyanAzami/claude-orchestrate
/plugin install orchestrate@claude-orchestrate
```

Then restart the session (or run `/reload-plugins`) and type `/orchestrate`.

### Option B: manual copy (no updates)

Copy `plugins/orchestrate/skills/orchestrate/` to `~/.claude/skills/orchestrate/` (Windows: `%USERPROFILE%\.claude\skills\orchestrate`).

### Sign in to your worker CLIs (once per machine)

```bash
cursor-agent login      # Cursor
agy                     # Antigravity: opens its sign-in the first time
grok login              # Grok (optional; shares your Cursor plan)
```

## First run

1. Start Claude Code in a project that is a git repo with no uncommitted work.
2. Type `/orchestrate` and describe a small task, e.g. "write unit tests for `utils/slug.py` using a cheap model, then have a different model review them".
3. It writes down the bar (what "done" means), asking you a question or two if that isn't clear. Then it prints a usage table, picks models, shows a flow diagram, runs the workers, and shows you the diffs. Nothing is merged into your branch without your OK.
4. At the end you get a PASS or REVISE verdict against the bar, then the usage report. Try it on something small first.

## Setup you may want

**Cost estimates.** The report can print what the same tokens would cost at API prices. It never guesses a price. Copy the template and fill in the rates from each vendor's pricing page:

```bash
mkdir -p ~/.orchestrate && cp <skill folder>/prices.json ~/.orchestrate/prices.json
```

Models with no price show as `UNPRICED`. Your copy in `~/.orchestrate/` is never overwritten by updates.

**Your own rules.** Create `~/.orchestrate/rules.md` in plain words: CLIs to avoid, models you prefer, data that must never leave your machine. The skill reads it first and it overrides the built-in defaults (the author's defaults include "never use the Codex or Gemini CLIs" and "writer and reviewer must be different model families").

## Updates

**For users.** Plugin updates are applied when the author publishes a new version.

- Third-party marketplaces do **not** auto-update by default. Turn it on: run `/plugin`, open the **Marketplaces** tab, select `claude-orchestrate`, enable auto-update.
- Or update by hand: `/plugin marketplace update claude-orchestrate`, then `claude plugin update orchestrate@claude-orchestrate`, then `/reload-plugins`.
- See what changed in [CHANGELOG.md](CHANGELOG.md).

**For the author.** Edit the skill, bump `version` in `plugins/orchestrate/.claude-plugin/plugin.json` (only there), add a line to `CHANGELOG.md`, push. Users only receive a new copy when `version` changes.

## Limits and honest caveats

- **No sandbox.** Safety rules are instructions in each worker's brief, not an operating-system sandbox. Workers can read everything in the folders they are given, including `.env` files. The skill checks for secrets and uses copies and worktrees, but read-only modes in `agy` and `grok` are requests, not guarantees. The conductor verifies afterward.
- **Your code goes to third-party tools.** Briefs and files are sent to whichever vendors you route to. Use `~/.orchestrate/rules.md` to restrict that.
- **Costs are estimates.** API-equivalent cost is not your subscription bill, and your plans may charge nothing extra.
- **Things change.** Model ids and CLI flags drift. The skill re-reads the live lists each run, but a vendor can still break something. Run `doctor.py` and report problems as issues.
- **Cursor's usage has no official command.** The skill reads it through `grok usage`, which shares the same login. Confirm it against your cursor.com dashboard once. That number does not show third-party models (GPT, Claude, Gemini) separately: they can refuse with a usage-limit error while the plan still shows room, so the skill reads them from your Cursor billing page when Claude has a signed-in browser, and otherwise treats them as `UNKNOWN`.
- **Claude's own usage** is readable only in the Claude desktop app. In a plain terminal the skill asks you for it or skips it.
- **macOS and Linux:** the bash and Python scripts were ported from the Windows ones and only tested in Git Bash on Windows. If something differs on your machine, please open an issue.
- Headless Cursor and Grok workers cannot run shell commands, so the conductor runs the tests.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| A pool prints `UNKNOWN` | That CLI is missing, signed out, or changed its output. Run `doctor.py`. |
| A worker says files are missing, or reviews nothing | It was given relative paths (`agy` rejects them) or the files are `.gitignore`d. Briefs list files by absolute path; check yours do. |
| A worker reviews a PDF or `.docx` confidently | It probably never opened it. The skill marks non-text files and hands workers extracted text instead. |
| A worker "succeeds" but changed nothing | It tried a shell command and headless mode denied it. Tell it in the brief that it can't run commands. |
| "You've hit your usage limit" | That model or plan is dry until its reset. The skill records it and routes around it. |
| Leftover `orch/*` branches or worktrees | A run was stopped early. `git worktree list`, then remove them once you've merged or dropped the work. |
| Hidden snapshots `refs/orch/*` | Safe to delete: `git for-each-ref refs/orch` then `git update-ref -d <ref>`. |

## Uninstall

`/plugin uninstall orchestrate@claude-orchestrate`, then optionally delete `~/.orchestrate/`.

## Contributing and tests

Issues and small, focused pull requests are welcome. Run the tests with `python3 tests/test_report.py` and `python3 tests/test_dashboard.py`.

## License

[MIT](LICENSE). Not affiliated with Anthropic, Cursor, Google, or xAI. Product names belong to their owners.
