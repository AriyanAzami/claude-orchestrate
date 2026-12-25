# Worker commands: macOS/Linux (bash)

Every command saves stderr to `<same name>.err.txt`; without it a refused worker leaves an empty result and no reason. The model IDs only show the syntax: take the model from Step 2, and don't use `--model auto`, which hides which Cursor pool pays.

Same flags as `commands-windows.md`; only the shell syntax differs. Always use `--output-format json`.

```bash
export PATH="$HOME/.local/bin:$HOME/.grok/bin:$PATH"
cd "<project folder>"
brief="<absolute path to brief.md>"
p="Read the file $brief and carry out the task in it."
dir="$(dirname "$brief")"   # keep each run's briefs in their OWN folder; every worker can read all of it
run="<run dir>"             # result files: <app>__<model>__<label>.json

# Cursor, read-only (review, questions, ideas)
cursor-agent -p --trust --mode ask --add-dir "$dir" --model grok-4.7-high --output-format json "$p" > "$run/cursor__grok-4.7-high__review.json" 2> "$run/cursor__grok-4.7-high__review.err.txt"

# Cursor, can edit files (no shell headless: say in the brief "Claude runs the tests")
cursor-agent -p --trust --add-dir "$dir" --model composer-2.5 --output-format json "$p" > "$run/cursor__composer-2.5__api.json" 2> "$run/cursor__composer-2.5__api.err.txt"

# Antigravity, review or ideas: run it from a COPY of the files (no read-only mode)
cd "$copy" && agy --add-dir "$copy" --add-dir "$dir" --model gemini-4-neon-high --output-format json --print-timeout 15m -p "$p" > "$run/agy__gemini-4-neon-high__ideas.json" 2> "$run/agy__gemini-4-neon-high__ideas.err.txt"

# Antigravity running Opus 5.5 (other-models limit), can edit files (run from the project folder or worktree)
agy --mode accept-edits --add-dir "$PWD" --add-dir "$dir" --model claude-opus-5-5-high --output-format json --print-timeout 15m -p "$p" > "$run/agy__claude-opus-5-5-high__feature.json" 2> "$run/agy__claude-opus-5-5-high__feature.err.txt"

# Grok, native CLI headless (same cursor.com login, counts against the Cursor pool)
grok -p "$p" --output-format json -m grok-4.7 --add-dir "$dir" > "$run/grok__grok-4.7__critique.json" 2> "$run/grok__grok-4.7__critique.err.txt"
```

Launch independent workers as separate background commands so they run in parallel. The notes in `gotchas.md` (empty `SUCCESS` from `agy`, no shell in headless mode) apply on every OS.

The grok line was tested (read-only prompt, JSON with token usage works; it prints a harmless "Hooks loaded with 1 error" warning on stderr). Its `--help` lists `--permission-mode plan`, but that is untested here as a read-only guarantee, so use it for questions and critiques; for anything that must not edit, use `cursor-agent --model grok-4.7-high --mode ask` instead.
