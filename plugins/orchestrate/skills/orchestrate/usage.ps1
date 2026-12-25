# Prints the usage of the pools Claude can route work to, ALL AS "% REMAINING", in one go.
# Claude's own usage is NOT here: read it with the get_usage tool (it reports % used; remaining = 100 - used).
# Fails closed: a pool that can't be read prints UNKNOWN, never an empty or made-up number.
# Usage: powershell -File usage.ps1
$env:Path = "$env:LOCALAPPDATA\cursor-agent;$env:Path"

function Read-Pool([scriptblock]$cmd) {
  $lines = & $cmd 2>$null
  if ($LASTEXITCODE -ne 0 -or -not $lines) { return $null }
  return ($lines | Out-String) -split "`r?`n" | Where-Object { $_.Trim() }
}

"== Antigravity (agy usage) =="
$agy = Read-Pool { agy usage }
$parsed = @()
foreach ($l in $agy) {
  $c = $l -split "`t"
  if ($c.Count -ge 3 -and $c[2] -match '^\d+%$') { $parsed += [pscustomobject]@{ Pool=$c[0]; Window=$c[1]; Remaining=$c[2]; Resets=$c[3] } }
}
if ($parsed) { $parsed | ForEach-Object { "{0,-22} {1,-28} {2,-5} remaining, resets {3}" -f $_.Pool, $_.Window, $_.Remaining, $_.Resets } }
else { "UNKNOWN: agy usage failed or its format changed. Do not spend against this pool without asking." }

""
"== Cursor plan (via grok usage; same cursor.com login, shared by cursor-agent AND grok; can lag cursor.com/dashboard/billing) =="
$g = Read-Pool { & "$env:USERPROFILE\.grok\bin\grok.exe" usage }
$m = $g | Select-String -Pattern 'Monthly limit:\s*(\d+)%' | Select-Object -First 1
if ($m) {
  $used = [int]$m.Matches[0].Groups[1].Value
  $reset = ($g | Select-String -Pattern 'Next reset:\s*(.+)' | Select-Object -First 1).Matches[0].Groups[1].Value
  "Monthly                      {0}% remaining ({1}% used), resets {2}" -f (100 - $used), $used, $reset
  "Third-party models (GPT, Claude, Gemini, ...)  UNKNOWN: not shown by any command, and can be empty while the plan shows room."
} else { "UNKNOWN: grok usage failed or its format changed. Do not spend against this pool without asking." }
