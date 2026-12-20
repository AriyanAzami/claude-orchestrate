# Sums tokens and time for every worker result in a run folder.
# Worker output files must be named  <app>__<model>__<label>.json  (app = cursor | agy | grok).
# Usage: powershell -File report.ps1 -RunDir <folder with the .json files>
param([Parameter(Mandatory)][string]$RunDir)
$skipped = @()
# Price table: the user's own copy wins (survives plugin updates); the bundled prices.json is only a template.
$pf = @($env:ORCH_PRICES, (Join-Path $HOME '.orchestrate\prices.json'), (Join-Path $PSScriptRoot 'prices.json')) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
$table = $null
if ($pf) { try { $table = Get-Content $pf -Raw | ConvertFrom-Json } catch { "WARNING: could not read price table $pf; showing tokens only" } }
function Get-Price($model) {
  if (-not $table -or -not $table.models) { return $null }
  $n = $model.ToLower(); $base = ($n -replace '-fast$', '') -replace '-(none|minimal|low|medium|high|xhigh|max)$', ''
  foreach ($c in @($n, $base)) { $hit = $table.models.PSObject.Properties | Where-Object { $_.Name.ToLower() -eq $c }; if ($hit) { return $hit.Value } }
  foreach ($p in $table.models.PSObject.Properties) { if ($p.Name.Contains('*') -and (($n -like $p.Name.ToLower()) -or ($base -like $p.Name.ToLower()))) { return $p.Value } }
  return $null
}
function Get-Cost($r) {   # USD, or $null if a needed rate is missing. Thinking bills as output.
  $p = Get-Price $r.Model; if (-not $p) { return $null }
  $total = 0.0
  foreach ($pair in @(@('input', $r.In), @('output', ($r.Out + $r.Think)), @('cache_read', $r.CacheRead), @('cache_write', $r.CacheWrite))) {
    if ($pair[1]) { if ($null -eq $p.($pair[0])) { return $null }; $total += $pair[1] * $p.($pair[0]) / 1e6 }
  }
  return $total
}
$rows = foreach ($f in Get-ChildItem $RunDir -Filter '*__*__*.json') {
  $app, $model, $label = ($f.BaseName -split '__', 3)
  try { $j = Get-Content $f.FullName -Raw | ConvertFrom-Json } catch { $skipped += "$($f.Name) (not valid JSON)"; continue }
  $u = $j.usage
  if (-not $u) { $skipped += "$($f.Name) (no usage field)"; continue }
  if ($null -ne $u.inputTokens) {            # cursor-agent / grok style
    $in = [double]$u.inputTokens; $out = [double]$u.outputTokens
    $think = [double]$u.reasoningTokens
    $cr = [double]$u.cacheReadTokens; $cw = [double]$u.cacheWriteTokens
    $secs = [math]::Round($j.duration_ms / 1000, 1)
  } elseif ($null -ne $u.input_tokens) {     # agy style
    $in = [double]$u.input_tokens; $out = [double]$u.output_tokens; $think = [double]$u.thinking_tokens
    $cr = [double]$u.cache_read_tokens; $cw = 0
    $secs = [math]::Round($j.duration_seconds, 1)
  } else { $skipped += "$($f.Name) (unknown usage schema)"; continue }
  [pscustomobject]@{ App = $app; Model = $model; Task = $label; Secs = $secs; In = $in; Out = $out
                     Think = $think; CacheRead = $cr; CacheWrite = $cw }
}
if (-not $rows) { 'No worker result files could be read in ' + $RunDir } else {
  $rows | Format-Table -AutoSize
  $fresh = ($rows | ForEach-Object { $_.In + $_.Out + $_.Think } | Measure-Object -Sum).Sum
  $cache = ($rows | ForEach-Object { $_.CacheRead + $_.CacheWrite } | Measure-Object -Sum).Sum
  'Fresh tokens (input + output + thinking): {0:N0}' -f $fresh
  'Cache tokens (read + write, reported separately, not added above): {0:N0}' -f $cache
  if ($table) {
    $costs = foreach ($r in $rows) { [pscustomobject]@{ Row = $r; Cost = (Get-Cost $r) } }
    $priced = @($costs | Where-Object { $null -ne $_.Cost })
    $sum = ($priced | Measure-Object Cost -Sum).Sum
    if ($priced.Count) { 'API-equivalent cost (price table: {0}): ~${1:N2} across {2} of {3} workers' -f $pf, $sum, $priced.Count, @($rows).Count }
    else { 'API-equivalent cost (price table: {0}): no worker could be priced yet' -f $pf }
    foreach ($c in $costs) { '  {0}/{1}/{2}: {3}' -f $c.Row.App, $c.Row.Model, $c.Row.Task, $(if ($null -ne $c.Cost) { '~${0:N4}' -f $c.Cost } else { 'UNPRICED (add this model to the price table)' }) }
    '  This is what the same tokens would cost at API rates, not your subscription bill.'
  } else { 'Cost: no price table found. Copy prices.json to ~/.orchestrate/prices.json and fill in rates to enable it.' }
  'Cumulative worker time (parallel workers add up): {0:N1}s; the longest single worker is {1:N1}s' -f (($rows | Measure-Object Secs -Sum).Sum), (($rows | Measure-Object Secs -Maximum).Maximum)
}
if ($skipped) { ''; 'WARNING: these result files were NOT counted: ' + ($skipped -join '; ') }
