# Windows entry; invoked explicitly with powershell.exe, no machine paths.
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$gateEncoding = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $gateEncoding
[Console]::OutputEncoding = $gateEncoding
$OutputEncoding = $gateEncoding
try {
  $gateRoot = (& git rev-parse --show-toplevel 2>$null)
  if ($LASTEXITCODE -ne 0 -or -not $gateRoot) { throw 'Cannot locate repository root' }
  $gateCandidates = @(
    $env:WB_PYTHON,
    (Join-Path $gateRoot '.venv/Scripts/python.exe'),
    (Join-Path $gateRoot 'venv/Scripts/python.exe'),
    'python', 'python3'
  )
  $gatePython = $null
  $gateFallback = $null
  foreach ($gateCandidate in $gateCandidates) {
    if (-not $gateCandidate) { continue }
    $gateResolved = Get-Command $gateCandidate -ErrorAction SilentlyContinue
    if (-not $gateResolved) { continue }
    $gateExe = $gateResolved.Source
    & $gateExe -c 'import sys' 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { continue }
    if (-not $gateFallback) { $gateFallback = $gateExe }
    & $gateExe -c 'import pytest' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $gatePython = $gateExe; break }
  }
  if (-not $gatePython) { $gatePython = $gateFallback }
  if (-not $gatePython) { throw 'Python unavailable; gate not verified' }
  & $gatePython (Join-Path $gateRoot '.codex/hooks/gate.py')
  exit $LASTEXITCODE
} catch {
  $gateFailure = "Codex gate launcher failed; gate not verified: $($_.Exception.Message)"
  $gateRepeated = $false
  try { $gateRepeated = ([Console]::In.ReadToEnd() | ConvertFrom-Json).stop_hook_active }
  catch { }
  if ($gateRepeated) {
    @{systemMessage=$gateFailure} | ConvertTo-Json -Compress
  } else {
    @{decision='block'; reason=$gateFailure} | ConvertTo-Json -Compress
  }
  exit 0
}
