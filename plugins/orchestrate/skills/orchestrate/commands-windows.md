# Worker commands: Windows (PowerShell)

Run these from PowerShell. Git Bash does not find `cursor-agent`, and that launch fails at once with "No such file or directory" (no quota spent).

`cursor-agent` may not be on an older session's PATH, so prepend it. Always use `--output-format json` so the result carries token usage.

Every command also saves stderr to `<same name>.err.txt`. Without it a refused worker leaves an empty result file and no reason. In PowerShell, judge success by `$LASTEXITCODE` and the result file, not by `$?`, which turns false whenever anything is written to stderr.

The model IDs below only show the syntax; take the model from Step 2. Don't use `--model auto` for budgeted work: it hides which Cursor pool pays.

```powershell
$env:Path = "$env:LOCALAPPDATA\cursor-agent;$env:Path"
Set-Location "<project folder>"
$brief = "<absolute path to brief.md>"
$p = "Read the file $brief and carry out the task in it."
$dir = Split-Path $brief   # keep each run's briefs in their OWN folder (e.g. <run>\briefs\), never the shared scratchpad root: every worker can read all of $dir
$run = "<run dir>"   # result files go here, named <app>__<model>__<label>.json

# Cursor, read-only (review, questions, ideas)
cursor-agent -p --trust --mode ask --add-dir $dir --model grok-4.7-high --output-format json $p > "$run\cursor__grok-4.7-high__review.json" 2> "$run\cursor__grok-4.7-high__review.err.txt"

# Cursor, can edit files. It cannot run shell commands headless without --force,
# so say in the brief "Claude runs the tests".
cursor-agent -p --trust --add-dir $dir --model composer-2.5 --output-format json $p > "$run\cursor__composer-2.5__api.json" 2> "$run\cursor__composer-2.5__api.err.txt"

# Cursor, own isolated worktree handled by the CLI (alternative to git worktree add)
cursor-agent -p --trust -w task-api --add-dir $dir --model composer-2.5 --output-format json $p > "$run\cursor__composer-2.5__api.json" 2> "$run\cursor__composer-2.5__api.err.txt"

# Antigravity, review or ideas. No working read-only mode (see gotchas.md):
# first copy the files under review to a new scratchpad folder.
$copy = "<new scratchpad folder holding a copy of the files under review>"
Set-Location $copy
agy --add-dir $copy --add-dir $dir --model gemini-4-neon-high --output-format json --print-timeout 15m -p $p > "$run\agy__gemini-4-neon-high__ideas.json" 2> "$run\agy__gemini-4-neon-high__ideas.err.txt"

# Antigravity running Opus 5.5 (other-models limit), can edit files (from the project folder or worktree)
$proj = (Get-Location).Path
agy --mode accept-edits --add-dir $proj --add-dir $dir --model claude-opus-5-5-high --output-format json --print-timeout 15m -p $p > "$run\agy__claude-opus-5-5-high__feature.json" 2> "$run\agy__claude-opus-5-5-high__feature.err.txt"

# Grok, native CLI headless (same cursor.com login, counts against the Cursor pool)
& "$env:USERPROFILE\.grok\bin\grok.exe" -p $p --output-format json -m grok-4.7 --add-dir $dir > "$run\grok__grok-4.7__critique.json" 2> "$run\grok__grok-4.7__critique.err.txt"
```

Copy a repo for a review (tracked and new files, minus ignored), in bash (`$C` = the empty destination folder):
`git ls-files -co --exclude-standard | while IFS= read -r f; do mkdir -p "$C/$(dirname "$f")"; cp "$f" "$C/$f"; done`
