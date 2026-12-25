#!/usr/bin/env bash
# macOS/Linux twin of usage.ps1. Prints the pools Claude can route work to, ALL AS "% REMAINING".
# Claude's own usage is NOT here: read it with the get_usage tool (it reports % used; remaining = 100 - used).
# Fails closed: a pool that can't be read prints UNKNOWN, never an empty or made-up number.
# Usage: bash usage.sh
export PATH="$HOME/.local/bin:$HOME/.grok/bin:$HOME/.cursor/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

echo "== Antigravity (agy usage) =="
out=$(agy usage 2>/dev/null | tr -d '\r'); rc=${PIPESTATUS[0]}
table=""
if [ "$rc" -eq 0 ] && [ -n "$out" ]; then
  table=$(printf '%s\n' "$out" | awk -F'\t' 'NF>=3 && $3 ~ /^[0-9]+%$/ { printf "%-22s %-28s %-5s remaining, resets %s\n", $1, $2, $3, $4 }')
fi
if [ -n "$table" ]; then echo "$table"; else echo "UNKNOWN: agy usage failed or its format changed. Do not spend against this pool without asking."; fi

echo
echo "== Cursor plan (via grok usage; same cursor.com login, shared by cursor-agent AND grok; can lag cursor.com/dashboard/billing) =="
GROK=$(command -v grok || echo "$HOME/.grok/bin/grok")
g=$("$GROK" usage 2>/dev/null | tr -d '\r'); grc=${PIPESTATUS[0]}
used=""
if [ "$grc" -eq 0 ] && [ -n "$g" ]; then
  used=$(printf '%s\n' "$g" | sed -n 's/.*Monthly limit: *\([0-9][0-9]*\)%.*/\1/p' | head -1)
fi
if [ -n "$used" ]; then
  reset=$(printf '%s\n' "$g" | sed -n 's/.*Next reset: *\(.*\)/\1/p' | head -1)
  printf 'Monthly                      %s%% remaining (%s%% used), resets %s\n' "$((100 - used))" "$used" "$reset"
  echo "Third-party models (GPT, Claude, Gemini, ...)  UNKNOWN: not shown by any command, and can be empty while the plan shows room."
else
  echo "UNKNOWN: grok usage failed or its format changed. Do not spend against this pool without asking."
fi
