---
name: orchestrate
description: Use when the user types /orchestrate, or wants a project or large task run across several AI subscriptions at once. Covers budgeting by remaining usage, routing each task to the best model (Cursor, Antigravity, Grok, GPT, Gemini, Opus), parallel work, multi-model idea rounds, delegating, splitting, racing, reviews or second opinions, and a final usage and cost report.
---

# Orchestrate

This chat runs on Claude Opus, the expensive pool. Opus is the **conductor**: it keeps the big picture, routes work, checks results and decides. Cheaper or unused subscriptions (Cursor, Antigravity, Grok) do the bulk reading, coding, ideation and review. Opus codes itself only when that is the better call (see "Opus works too").

Goals, in order: (1) spend Opus tokens as little as possible, (2) use up the other subscriptions that would otherwise go unused, (3) give each task to the model best at it, (4) end with a report of what was used.

## Keep the conductor cheap

Parallel workers save time, not Claude usage: every extra worker is another result to check. In a measured run three workers barely moved their pools while this chat used 22 points of its 5-hour window. So:

- **One project per chat.** Every step re-reads the whole chat. When a project ends, or an unrelated one starts, tell the user to open a new chat. If work remains, first save the ledger in `<project>/.orchestrate/` so the new chat can resume from it (don't commit it unless the user wants that).
- **Group small jobs.** Put related small jobs in one numbered brief for one worker. A single tiny edit is cheaper done here.
- **Short reports.** Builders reply in under 200 words: files changed, what is not done, what they are unsure of. Reviewers give at most 8 findings, each with `file:line`, a failing scenario and the smallest fix.
- **Tests print failures only.** Send the full output to a log in the run folder; show the exit code, the totals and the failing lines. The exit code decides. If it is not 0 and nothing matched, open the log.
- **Read the final diff, not every step.** Fixes go back to the builder (see "Build, review, fix").

## Extra files (read only when needed)

| File in `<skill dir>` | Read it |
|---|---|
| `commands-windows.md` or `commands-unix.md` | before the first launch; only the one for this OS |
| `gotchas.md` | when a worker fails, returns nothing or behaves oddly |
| `final-report.md` | when the work is done, before the final report |

## Pools

A pool is a budget that runs out on its own clock. Know them before routing anything.

| Pool | What it runs | How to read it | Reads as |
|---|---|---|---|
| **Claude** | Opus/Sonnet in this chat and subagents | `get_usage` tool (`mcp__ccd_session_mgmt__get_usage`; load with ToolSearch if deferred) | % **used**: 5-hour, weekly |
| **Cursor: own models** (also the `grok` CLI) | Grok, Composer | The billing page: see "Reading Cursor's limits". `pools.py` (through `grok usage`, same cursor.com login) is the fallback and can lag | % **used**, monthly. `cursor-agent` and `grok` draw on the same plan, so don't count them as two budgets. |
| **Cursor: third-party models** | GPT, Claude, Gemini, Kimi, GLM, DeepSeek and every other model that isn't Grok or Composer | **No command shows it**, but the billing page does | % **used**, monthly. It can be empty while the plan % shows room |
| **Antigravity: Gemini limit** | the Gemini models in `agy models` | `pools.py` (through `agy usage`) | % **left**: 5-hour, weekly |
| **Antigravity: other-models limit** | every non-Gemini model in `agy models`. The CLI calls it "Claude and GPT", but the list decides: it has shown only Claude models | `pools.py` (through `agy usage`) | % **left**: 5-hour, weekly, separate from the Gemini limit |

Antigravity therefore gives **two independent budgets, both readable**. Using up one leaves the other untouched, so work can run on both at once. Claude models there and in Cursor don't use this chat's quota.

Size matters more than the percentage. Measured: two parallel Opus workers on a real feature emptied Antigravity's other-models 5-hour window in about 3 minutes, while three long Gemini reviews used about 27% of the Gemini one.

### Reading Cursor's limits
`https://cursor.com/dashboard/billing` shows two lines, "N% of Grok Models" (own models) and "N% of Other Models" (third-party). Both are % **used**, so left = 100 - N. **This page decides for both pools.** The command line has shown 100% left when the page showed 2% used.

- If a browser tool is available and the user is signed in there, open the page at Step 0, wait a few seconds for the numbers to draw (read again if only the menu shows), read the two lines, and close the tab. Read only: don't click the upgrade, plan, payment or additional-usage controls.
- Without a browser, or when signed out, ask the user for the two numbers. Otherwise use `pools.py` for own models and say it may lag, and keep third-party `UNKNOWN`.
- Never take a login cookie or token out of the browser to script this.

### Platform (Windows or macOS/Linux)

This skill folder works on both. Pick by OS (`$OS`/`uname`):

| | Windows | macOS / Linux |
|---|---|---|
| Pools: limits and current models | `python "<skill dir>\pools.py"` | `python3 "<skill dir>/pools.py"` |
| Limits only, when there is no Python | `powershell -NoProfile -File "<skill dir>\usage.ps1"` | `bash "<skill dir>/usage.sh"` |
| Token report | `powershell -NoProfile -File "<skill dir>\report.ps1" -RunDir "<run dir>"` | `python3 "<skill dir>/report.py" "<run dir>"` |
| Worker commands | `commands-windows.md` | `commands-unix.md` |
| Needs | PowerShell | bash, python3, git |

`<skill dir>` is the folder this SKILL.md was loaded from: Claude Code prints it as "Base directory for this skill" when the skill loads. It differs between a manual install (`~/.claude/skills/orchestrate`) and a plugin install, so never hard-code it.

The macOS/Linux scripts were ported from the Windows ones and checked here only in Git Bash on Windows; run them once on the Mac and fix anything that differs (CLI install locations, `agy usage` format). `get_usage` (Claude's own usage) exists only in the Claude desktop app; in a plain terminal, ask the user for their Claude usage or skip it and say so. The login for each CLI (`cursor-agent login`, `agy`, `grok login`) must be done once per machine.

## Step 0: Usage baseline and budget (always first)

1. Run `pools.py` (see "Platform" above) and call `get_usage`. `pools.py` prints every pool with its **% left** and the models it offers now; `get_usage` reports % used, so convert (left = 100 - used). Read both Cursor limits from the billing page. Show the user one small table: pool, window, % left, resets in. For an `UNKNOWN` pool, ask before sending it anything big; a single small worker is fine.
2. Save the numbers in the ledger (below). They are the "before" values for the final report.
3. Decide the budget:
   - **The task picks the model; usage only decides whether that pool can take it.** Don't send work to a pool just because it has the most room. A pool is a constraint, not a goal.
   - **Protect this chat's Claude pool for conducting.** When a task is best done by a Claude model, look first at Claude models in the other pools. Match the task's size to what is left there: a large feature poured into a small pool dies half done and gets repeated here anyway.
   - **If the chosen pool is low** (under about 10% remaining, or a 5-hour window nearly empty), move the task to another pool that offers the same or an equivalent model, and note the swap in the ledger. Don't retry into a dry pool. If no pool offers an equivalent, tell the user.
   - Spare capacity elsewhere is worth using when two models would do the task equally well. That is a tiebreaker only.
4. Re-check usage before every new wave of workers, because a big run can drain a pool.

If a pool can't be read (error, not logged in), say so and treat it as unknown: one small task there first, then re-check.

**Usage checks are passive.** Read usage only with the usage commands. Never "test" a pool by running a model or opening a session on it: that spends the quota you are trying to measure.

## Step 1: Ledger (the big picture)

Create `orchestration.md` in the scratchpad (or `<project>/.orchestrate/` if the user wants it kept). Update it at every state change. It is how Opus keeps the whole project in view without re-reading everything, and it survives a context compaction.

```markdown
# Orchestration: <project>
Goal: ...
Bar (what "good" means, written before wave 1):
- login works with the existing session store; no new dependency
- `npm test` and `npm run lint` pass
Usage before: Claude 5h 16% / wk 73% | Cursor plan 27% mo, third-party UNKNOWN | agy Gemini 99% / 95% | agy other models 100% / 98%

| # | Task | Owner (app, model) | Mode | Depends on | Status | Result file | Run id / PID | Started |
|---|------|--------------------|------|-----------|--------|-------------|--------------|---------|
| 1 | API routes | cursor, grok-4.7-high | edit, worktree A | - | running | out/cursor__...__api.json | api-1 / 4120 | 14:02 |

Dry pools: <pool> until <reset time> (from a quota error)
Snapshot ref: refs/orch/snap-<run id>
Decisions: ...
Open questions: ...
Rejected advice: ...
```

`Run id` is a label you choose once per worker and never reuse; it names the result file and the worktree. Write the row **before** launching the worker, and fill in the PID after.

**Write the bar before any worker starts.** It is the list of things that must be true for the work to count as done, written so that someone who never saw this chat could check each one. "Clean login feature" is not a bar. "Login works with the existing session store, adds no dependency, and `npm test` passes" is. Ask the user one or two questions if "done" is not clear from the request. Every brief quotes the bar, and the quality gate (below) judges against it. If the user changes the goal mid-run, change the bar first.

Also show the flow diagram (see Visualization).

### Resuming (after a context compaction, a crash, or a new session)

Workers run in separate processes and survive this chat. When a ledger already exists, **reconcile before launching anything**: for every row that says `running` or `waiting`, check (a) whether its PID is still alive, (b) whether its result file exists and parses, (c) whether its worktree has a diff. Then set the row to `done`, `failed` or `still running` from that evidence. Never relaunch a worker whose first launch might have worked; a second launch can run the same edit twice. Only rerun when there is no process, no result file and no diff.

## Step 2: Route each task to a model

**No model, app or pool is a default for any kind of work.** Coding does not "go to" one model, and neither does review. Two coding tasks in the same run can rightly go to different models, and the same task can go elsewhere tomorrow. Decide each task from what it needs and what is available right now, and decide its shape (one worker, split, race, council) the same way.

A model the user names wins. Otherwise, for each task:

1. **Describe the task.** One line in the ledger covering what matters for this one: reasoning depth, how much must be read, how clear the spec is, what a mistake costs, taste (UI, naming, writing), language or framework, whether it needs a shell or tests, and expected size (small, medium, large).
2. **Look at what exists now.** Use the `pools.py` output from Step 0: every pool, what is left, and its current models with their effort levels. Never route from memory or from the examples in this file.
3. **Shortlist two or three candidates** from different families where possible, each as model + effort + pool. For each, say why it suits *this* task and what could go wrong. Judge on:
   - **Fit:** the model's strengths against the task line. Hints from the user's experience, which evidence overrides: GPT for decisions, Opus for coding, Gemini for a different viewpoint and large context, Grok as a contrarian.
   - **Room:** can the pool finish a task this size? The same model may sit in two pools (Gemini and Claude are in both Antigravity and Cursor), so choose the pool as well as the model.
   - **Certainty:** when candidates fit about equally, prefer a pool whose limit can be read. Compare reset clocks too: a pool that refills in hours is cheaper to spend than one that refills monthly.
   - **Results so far:** how that model did earlier in this run on similar work.
   - **Effort:** low or medium for mechanical work, high or xhigh for hard reasoning, max only when a mistake is costly.
4. **Choose the shape from the task.**
   - Several small related jobs: one worker, one numbered brief.
   - Clear and self-contained: one worker, checked with tests and the diff.
   - Risky (accounts, login, saved data, deletion, payments, a public release): a builder plus a reviewer (see "Build, review, fix").
   - Parts that don't share files: split, and route **each part separately**; parts often need different models.
   - High stakes with several plausible approaches: race two families.
   - Nobody knows the answer yet: idea round.
   - Too big for every suitable pool: split it smaller until a part fits. If it can't be split, Opus does it here.
5. **Record it** in the ledger: `task needs -> chosen model, effort, pool, shape; why; runner-up`. The runner-up is where the task goes if the pool refuses.
6. **Re-decide between waves.** Re-run `pools.py`, and use what the last wave showed: weak diffs, slow runs, refusals. Move the remaining tasks accordingly.

Self-check before launching a wave: if every task went to the same model, or a choice has no reason tied to its task line, redo step 3 for it.

If you can't tell which model suits an open-ended task, run it as an **idea round** (below) and let the results show which model was strongest, then route follow-up work accordingly.

**Your own rules come first.** If `~/.orchestrate/rules.md` exists, read it before routing: anything in it (CLIs to avoid, models to prefer, data limits, your own priors) overrides the defaults below. It lives outside the skill folder, so updating the skill never overwrites it.

Default rules (the author's; replace them in your rules file if yours differ):
- Writer and reviewer must be **different model families**.
- Never send private code to a Cursor model marked `NO ZDR` (no zero-data-retention guarantee).
- Never use Codex CLI or Gemini CLI.
- If a chosen model ID fails, re-read the model lists, take the closest current model of the same family and effort, and tell the user about the swap.
- If the user asks for "the best X", take the newest version of that family in the current list.

## Modes

### Delegate / Review / Race / Split
- **Delegate:** one worker, edit mode.
- **Review:** one model writes, a *different family* reviews read-only.
- **Race:** same brief to two workers, each in its own worktree. Compare, keep one.
- **Split:** independent parts in parallel, each in its own worktree. Parts that touch the same files go one after another.

### Build, review, fix
For risky jobs. Several of these can run side by side, one per worktree, spread over different pools.

1. **Build.** The builder works in its own worktree. Opus runs the tests and commits the result on the `orch/` branch.
2. **Review.** A different family reviews that diff read-only against the bar, following the code around it. Save the diff as a file and list it in the brief. An Antigravity reviewer gets a copy, since it has no read-only mode.
3. **Filter.** Opus opens the lines each finding cites and drops what is wrong or out of scope, with the reason under `Rejected advice:`. Never pass findings on unchecked: reviewers invent some.
4. **Fix.** The real findings go to the builder's model as a new brief with the diff, in the same worktree. For a bug, ask for a test that fails without the fix. Opus fixes it here only when it is a few lines.
5. **Re-check.** Run the tests again. If the fix is more than a few lines, the reviewer sees the new part once more. At most 2 rounds (see "Review loops").

A problem the reviewer finds that was there before this work goes to the ledger. Fix it now only if the bar depends on it; otherwise report it.

### Whole-project run (the main use)
For "build/continue this project":
1. Opus reads the goal and the repo just enough to split the work. Do not read everything yourself; make a worker produce a repo summary for you if it is large.
2. Write the plan into the ledger: tasks, owners, dependencies. Independent tasks form a **wave**; run each wave in parallel.
3. Run waves: usage check, briefs, parallel workers in their own worktrees, check each result (risky jobs through "Build, review, fix"), merge, run tests, next wave. After the last wave, run the quality gate on the whole result.
4. **Set parallelism from room and size.** For each pool, launch only as many workers as its remaining limit can finish at their expected size, never more than 3 at once, and queue the rest in the ledger as `waiting`. For an `UNKNOWN` pool, or a pool that small runs drain visibly, that means 1. Different pools can run side by side. Tasks that share a file run one at a time. Also cap by disk: see "Where copies live".
5. **State a ceiling before wave 1** and tell the user: stop when any pool in use would drop under 10% remaining, or after a number of waves you name (default 5). Don't stop for confirmation between waves otherwise; stop for the user on a conflict, a failed check, a secret, a safety-block violation, or the ceiling. Workers' work is committed only to `orch/` branches; merging into the user's own branch still needs their OK.

### Idea round (council) for "generate something from scratch"
Use when no one knows the answer yet (a design, a name, an architecture, a UI).
1. Brief the same open question to 3 or more workers from different families, in parallel, read-only. Choose the families and models for this question (Step 2), from the current model lists and what the pools can take, not from a fixed trio. Cap each reply (about 600 words), ask for: the proposal, 3 risks, what they'd cut.
2. **Cross-critique (optional, only for big decisions):** send each worker the other proposals and ask for one paragraph on what is wrong with them and whether it changes their own plan.
3. Opus compares, says which parts of which proposal it adopts and which it rejects, and why. Verify factual claims in the code before relying on them. The decision is Opus's, with the user's override. For a deadlocked, high-stakes choice, ask the user.
4. Record adopted and rejected ideas in the ledger and in the final report.

### Opus works too
Opus must not just wait. While workers run, Opus does the work that is cheap for it or too risky to delegate: the integration glue, the tricky 20 lines, reading worker diffs, running tests, answering the user. Opus codes a task itself when: it's tiny, it needs this conversation's context, it touches a secret, no suitable pool has room, or a worker failed twice. Don't let Opus burn tokens on long thinking that a GPT or Gemini worker could do on a pool that would otherwise go unused.

## Workflow (every run)

0. **Usage baseline and budget** (above). Check the toolchain the workers need (compilers, test runners) exists.
1. **Secrets check.** Look for `.env*`, keys, tokens, credentials, database dumps in anything the worker can read. A worker can read its whole workspace, so leaving a file out of the brief does not hide it. If present, run the worker in a copy without them. If the task needs one, ask the user first. Never paste a secret into a brief.
2. **Brief.** Workers cannot see this chat. Write a brief file in the scratchpad: goal, the bar (copied from the ledger), project path, relevant files, constraints, out of scope, how to verify, what to report back.
   - **List every file by absolute path**, never "look in src/" or a relative path. `agy`'s file tool rejects relative paths, and file search that honours `.gitignore` skips ignored files, so a worker told to look in a folder can report the files missing and then review nothing.
   - **Mark files a worker can't read as text** (PDF, `.docx`, images, spreadsheets) with `[not plain text]`. Handed a PDF, a worker will write a full report about material it never opened. If the task needs what's inside, extract the text yourself into a markdown file next to the brief and list that instead. For reviews, name the exact tool versions CI uses. Cap replies (see "Keep the conductor cheap"; ideas about 600 words). End every brief with the safety block. Have workers do the bulk reading; Opus is the expensive part. Headless workers cannot ask questions, so tell each one: if it is blocked or needs a decision, stop and make the first line of its reply `NEEDS INPUT:` followed by the question, instead of guessing. After each run, search the result for that line; if found, answer it and send a follow-up brief.
3. **Snapshot** before an edit run, so worker changes can be told apart from the user's and a bad run can be undone. In git projects save a hidden ref, which adds no commit and touches no branch or working file:
   ```bash
   sha=$(git stash create); sha=${sha:-$(git rev-parse HEAD)}   # stash create prints nothing when the tree is clean
   git update-ref refs/orch/snap-<run id> "$sha"
   # later: git diff refs/orch/snap-<run id>   shows everything changed since the snapshot
   ```
   `git stash create` ignores untracked files, so also record `git status --porcelain` in the ledger. With no git, copy the files instead. Delete the ref (`git update-ref -d refs/orch/snap-<run id>`) when the work is merged or rejected.
4. **Run** (commands file for this OS). Use `run_in_background` for anything beyond a quick question, and launch independent workers in the same message so they run in parallel. Save each result as `<run dir>\<app>__<model>__<label>.json` (needed by the report).
5. **Check.** Read the actual diff, look for new or deleted files the worker did not mention, run the tests yourself. A worker's summary is a claim, not evidence. Treat review findings as leads and verify each. For a worker that was supposed to be **read-only**, confirm it: compare `git status --porcelain` and `git diff refs/orch/snap-<run id>` in every folder it could reach (a "read-only" flag, especially with `agy` or `grok`, is a request, not a guarantee). Any change is a safety-block violation.
6. **Quality gate** against the bar (below). `REVISE` sends the "must change" list back out as the next round.
7. **Usage after + report** (`final-report.md`). Before any commit in the user's project, read its own commit rules (`CLAUDE.md`, `CONTRIBUTING.md`, recent log); they beat your defaults on message length, trailers and branches.

### Before every launch
- `agy` can still edit files without `--mode`: give an Antigravity review a **copy**, never the real folder.
- Headless workers can't run shell commands. Say so in the brief and run the tests yourself.
- `SUCCESS` from `agy` is not proof: check that the reply is not empty, `denied_actions` is absent and `git status` shows the edits.
- If one Cursor third-party model refuses with a usage limit, treat all of them as dry until the reset.

### Safety block

There is no OS sandbox on Windows and workers can reach outside their folder, so append this to every brief:

```text
Rules:
- Work only inside <folder>. Do not read or change anything outside it, except this brief.
- Do not read .env files, keys or credentials.
- Do not delete files, install packages, commit, push, deploy, or call paid or production services.
- Do not add any mention of AI tools, assistants or models to any file, code comment or commit message you write. Your reply to me is exempt: name tools and models freely there.
- If the task seems to need any of the above, stop and say so in your reply.
```

If a worker broke a rule, stop and tell the user what it did before running anything else.

**Permissions only go down.** A worker's mode can never exceed what the user has allowed this session. Don't add `--force`, `--yolo`, `--dangerously-skip-permissions` or `--always-approve` to get around a denied action; a worker blocked by a denial reports back (`NEEDS INPUT:`) and Opus does that step itself or asks the user. Record each worker's mode (read-only, accept-edits, edit) in the ledger. Never claim a worker was sandboxed or read-only unless the check above showed it.

### Quality gate
Run it after the checks in step 5, before telling the user anything is done. It answers one question: does the work meet the bar in the ledger as it stands now? Not "did we improve it" and not "did we address every review finding": work can absorb every finding and still miss the goal.

1. **Read the bar first, then the work.** Reading the diff first makes you judge it on its own terms.
2. **Take each line of the bar in turn:** met or not met, with the evidence (a quoted line, a test result, a command's output). A line with no evidence is not met.
3. **Then the honest question:** if the user shipped this today, would it do the job? If not, say what stops it, even when every line is met. The bar is a floor.
4. **Verdict: `PASS` or `REVISE`, nothing in between.** "Mostly there" is `REVISE`. If you cannot decide, the bar is vague: fix the bar and say so. Every unmet line names its fix. Separate "must change" from "not blocking"; preferences never trigger another round on their own. Don't fail work that meets the bar because you can imagine something better.
5. Opus may have written part of the work and chose or merged the rest, so it is not a neutral judge. When the work goes out (a release, a PR, anything the user can't take back), also ask a reviewer from a **different family** than the writer to judge it against the bar only, ending with `PASS` or `REVISE`. Where it holds the work to a goal the user doesn't have, say so and move on.

Write the verdict into the ledger. On `REVISE`, the "must change" list is the brief for the next round. On `PASS`, tell the user plainly that it is done, where it is, and what changed.

### Review loops
At most 2 review-and-fix rounds. If findings remain after the second, stop and show them to the user. Give each round's reviewer the earlier findings and verdicts (file paths), so it does not repeat them, and make round 2 narrow: the "must change" list, not "is this good?" again. A reviewer asked the same open question twice invents problems to justify the round. When you drop a finding, write the reason under `Rejected advice:` so the next round does not relitigate it.

### When a worker fails mid-task
Quota, login, crash or timeout: first diff what it already changed (it may have left half-finished edits). Don't rerun blindly (see "Resuming"). Then:

1. **Classify the error.** Read the result file **and** its `.err.txt` twin; an empty result file means the reason is in the twin. A quota or rate-limit message ("limit", "quota", "usage", "429", "try again in", "resets at") is a **usage limit**, not a generic failure: don't retry into that pool. Write the pool and its reset time into the ledger's `Dry pools:` line, re-read usage, and route around it until then. A login or auth error is different: tell the user, since only they can fix it. A timeout or crash may be retried once.
2. **Hand off, don't restart.** Write `handoff.md` in the run folder: the original brief, what is already done (the worker's diff so far), what is left, and any decisions made. Give the next worker that file plus the brief, so it continues instead of redoing the work. Prefer a model from another family and another pool; record the swap in the ledger.
3. If no pool can take it, finish it in this chat. Tell the user which app and the exact error.

**Stopping.** If the user cancels, or the run is abandoned, stop the workers you started by their recorded PID (and only those) before anything else, and mark their rows `cancelled`. A leftover worker keeps spending a pool and may keep editing.

## Race and split

Worktrees start from the last commit, so check first, in the project folder:

- `git rev-parse --is-inside-work-tree` fails (no git): use one scratchpad copy per worker instead.
- `git status --porcelain` prints anything: worktrees would miss that work. Ask the user whether to commit first or use copies.

```powershell
# one worktree per worker, outside the project folder
git worktree add -b orch/cursor "<scratchpad>\wt-cursor" HEAD
git worktree add -b orch/agy    "<scratchpad>\wt-agy"    HEAD
```

### Where copies live
Worktrees, dependencies and builds are many small reads and writes, so keep active copies on an **SSD**. On Windows, check with `Get-PhysicalDisk | Select FriendlyName, MediaType`; don't pick a drive on free space alone. Before each wave, check the free space and create only as many copies as leave about 10 GB free. Remove each worktree as soon as its work is merged or rejected. A hard disk is fine for finished logs and reports.

Run each worker from its own worktree. After checking a worker's diff, commit it on its `orch/` branch yourself.

**Merging.** Race: take only the winner. Split: merge one branch at a time and run the tests after each.

```powershell
git merge --no-commit --no-ff orch/cursor   # inspect and test before it becomes a commit
git merge --abort                           # if it conflicts or tests fail
```

Show the user the result and get their OK before committing to their branch. On a conflict, say which files and how you propose to resolve it. Remove worktrees and `orch/` branches only after the work is merged or the user has rejected it.

## Visualization

Show a flow diagram in a code block: once before the first worker starts, again each time a worker finishes or fails, and in the final report. One box per worker with app, model, task, status. Draw only workers in this run, with arrows matching the real order (side by side = parallel, stacked = sequential).

Status: `○ waiting`, `◐ running`, `● done`, `✕ failed`. Mark `● done` only after the process has returned, and the Check box `● done` only after you verified the work.

```text
                 ┌──────────────────────┐
                 │  OPUS · plan         │
                 │  ● done              │
                 └──────────┬───────────┘
                ┌───────────┴────────────┐
                ▼                        ▼
     ┌─────────────────────┐  ┌─────────────────────┐
     │ CURSOR              │  │ ANTIGRAVITY         │
     │ grok-4.7-high       │  │ gemini-4-neon-high  │
     │ build login API     │  │ build login page    │
     │ ● done  2m 10s      │  │ ◐ running           │
     └──────────┬──────────┘  └──────────┬──────────┘
                └───────────┬────────────┘
                            ▼
                 ┌──────────────────────┐
                 │  OPUS · check        │
                 │  ○ waiting           │
                 └──────────────────────┘
```

## Scripts in this skill folder

- `pools.py` prints every pool's remaining limit together with the models it offers now (newest of each line; `--all` for older ones). Spends no quota.
- `usage.ps1` / `usage.sh` are the limits-only fallback without Python: they print Antigravity and Cursor (via grok) usage as % remaining, and Cursor third-party models as `UNKNOWN`. Their Cursor figure can lag the billing page. Claude's usage comes from `get_usage`.
- `report.ps1` / `report.py` sum tokens and wall time from worker JSON results, and estimate API-equivalent cost from the price table.
- `dashboard.py` writes the one-file HTML report page (needs python3 on any OS).
- `prices.json` is a template of USD-per-million-token rates, all `null`. Users copy it to `~/.orchestrate/prices.json` and fill it in.
- `doctor.py` checks that git, python and each worker CLI are installed, before any quota is spent: `python3 "<skill dir>/doctor.py"`.
