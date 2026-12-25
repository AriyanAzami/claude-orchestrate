# Final report

1. Run `pools.py` and `get_usage` again, and re-read both Cursor lines on the billing page. Show **before and after** per pool, and what is left, with reset times.
2. Run the report script (see "Platform" in `SKILL.md`) on the run dir for tokens and wall time per worker. The report also prints an **API-equivalent cost** estimate when a price table exists (`~/.orchestrate/prices.json`, else the template `prices.json` in the skill folder). Models with no price show as `UNPRICED`; never invent a rate, and tell the user which models to add. Say it is what the tokens would cost at API rates, not their subscription bill.
3. Show a table: worker, app, model, task, wall time, tokens, pool used.
4. List what Opus did itself, how many points of the Claude 5-hour window the run used, and that figure per finished task, so runs can be compared.
5. List decisions made: advice adopted, advice rejected, and any routing surprise (a model that was weak or strong at a task). Include pools that went dry (with reset time), handoffs between workers, any `NEEDS INPUT` questions, and each quality-gate verdict with its round.
6. Show the final flow diagram.
7. **Report page.** Write `run-info.json` in the run folder (before/after usage for every pool as % **remaining**, `dry` pools, and `decisions`, taken from the ledger), then run `python3 "<skill dir>/dashboard.py" "<run dir>" --info "<run dir>/run-info.json" --out "<run dir>/report.html"` and tell the user where the file is. It is one self-contained HTML page: usage before and after, flow, workers table with cost, decisions. Format of `run-info.json`:
   ```json
   {"title": "...", "goal": "...",
    "pools": [{"name": "Antigravity: Claude + GPT", "window": "5-hour", "before": 100, "after": 95, "resets": "in 4h"}],
    "dry": [{"pool": "Cursor: third-party models", "until": "Dec 23"}],
    "decisions": ["one line per routing choice and why"]}
   ```
