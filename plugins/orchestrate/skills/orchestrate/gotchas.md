# Gotchas

Read this when a worker fails, returns nothing, or behaves oddly.

| Problem | What to do |
|---|---|
| `Sandbox mode is enabled but not available` | Cursor's sandbox is macOS/Linux only. Omit `--sandbox`. |
| Edit mode has no OS sandbox here | Run only in the project folder or a worktree, and say "stay inside this folder" in the brief. |
| Tempted by `--force`, `--yolo`, `--dangerously-skip-permissions`, `--always-approve` | Only if the user explicitly asks. |
| `agy --mode plan` exits after narrating its first steps | Don't use it for reviews. |
| `agy -p` with no `--mode` still creates and edits files | Never point an Antigravity review at the user's real folder. Use a copy. |
| `agy` can't find the project when `--add-dir` is passed | Pass the working folder as an `--add-dir` too. |
| A worker reports files as missing, or reviews nothing | Seen in SyncAgent: `agy` rejects relative paths, and its file search skips `.gitignore`d files. Give every file by absolute path in the brief. |
| A worker writes a confident report on a PDF or `.docx` | It never opened it. Mark non-text files in the brief and give it extracted text instead. |
| Error text in stderr names the wrong cause | Seen in SyncAgent: a quota refusal showed up as an unrelated plugin warning on the last stderr line. Read the CLI's structured result (`--output-format json`: `status`, error fields, `denied_actions`) before classifying a failure. |
| Long prompt breaks on quoting | Keep the prompt to one line pointing at the brief file. |
| Cursor edit run reports "shell rejected" | Expected in headless mode. Claude runs the tests. |
| `agy -p` returns `"status":"SUCCESS"` with an empty `response`, changes nothing, and exits 0 | Seen in a real run. It tried a shell command and headless mode auto-denied it; the JSON has `denied_actions` and the `.output` says `no output produced`. Never trust `SUCCESS` alone: check that `response` is non-empty, `denied_actions` is absent, and `git status` shows edits. Fix by telling it in the brief that it cannot run shell commands (never offer "run the tests if you can"). Don't use `--dangerously-skip-permissions` unless the user asks. |
| `sed -i` on Windows with `core.autocrlf=true` turns CRLF into LF | Edit with code that keeps line endings; check `git diff --stat` for whole-file rewrites. |
| Cursor's command line shows more room than there is | Seen in a real run: `grok usage` said 100% left while the billing page said 2% used. Trust the billing page for both Cursor limits; use `grok usage` only when the page can't be read. Cursor JSON results show tokens but not plan percent. |
| `grok usage` and `agy usage` read in opposite directions | `usage.ps1` already converts both to % remaining. `get_usage` (Claude) is % used: convert it yourself. |
| Antigravity is slow (about 10 min per review) | Start it first, in the background. Cursor reviews take a few minutes. |
| Parallel workers draining one pool | Re-check usage before each wave. |
| Opus through `agy` is not cheap on its pool | Measured in a real project: two parallel Opus workers took the 5-hour window from 100% to 0% in about 3 minutes and the weekly one from 74% to 24%, with no usable code. Also measured: one small task (about 10k fresh tokens, 80k cached) cost about 5 points of that pool's 5-hour window, versus about 1 point for the same-size Gemini run. Use it for the work that needs Opus, not for mechanical edits (Cursor `composer-2.5` did the easy task in 11s). |
| Photos from a phone | Strip EXIF (GPS) before committing them. |
| Commit attribution | Follow the user's wishes over default co-author trailers. Make sure no worker adds AI mentions. |
| Cursor shows % remaining but a model refuses with "You've hit your usage limit" | Seen in two real runs: the plan read 40% remaining while Opus and then GPT were refused until the monthly reset; in a later run GPT was refused while Composer and Grok worked. Mark **all** Cursor third-party models dry until the reset, not just the one that refused, then re-route the task with Step 2 using the pools that are left. |
| A worker answers `NEEDS INPUT` about its own safety rules | Seen in a real run: "no mention of AI tools" was read as covering the reply itself. The safety block now says the reply to Opus is exempt. If it happens again, answer it and rerun. |
| Login error | Tell the user which app and the exact error. Cursor re-login: `cursor-agent login`. |
| Quota or rate-limit error | Not a login problem. Mark the pool dry until its reset time and route around it (see "When a worker fails mid-task"). |
| Worker sits waiting for an answer it can never get | Headless workers can't ask. Briefs tell them to reply `NEEDS INPUT: <question>` and stop. |
