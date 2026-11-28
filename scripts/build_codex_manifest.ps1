# Explicit code-generation helper; the normal drift checker is read-only.
param([switch]$AcceptReviewedChanges)
$ErrorActionPreference = 'Stop'
$migrationRoot = Split-Path $PSScriptRoot -Parent
$migrationOutput = Join-Path $migrationRoot '.codex/migration.json'
if ((Test-Path -LiteralPath $migrationOutput) -and -not $AcceptReviewedChanges) {
  throw 'Review the diff first; -AcceptReviewedChanges is required to replace the baseline.'
}
$migrationEncoding = New-Object System.Text.UTF8Encoding($false, $true)
function Get-MigrationHash([string]$RelativePath) {
  $migrationBytes = [System.IO.File]::ReadAllBytes((Join-Path $migrationRoot $RelativePath))
  if ([Array]::IndexOf($migrationBytes, [byte]0) -lt 0) {
    try {
      $migrationText = $migrationEncoding.GetString($migrationBytes).Replace("`r`n", "`n")
      $migrationBytes = $migrationEncoding.GetBytes($migrationText)
    } catch [System.Text.DecoderFallbackException] { }
  }
  $migrationSha = [System.Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($migrationSha.ComputeHash($migrationBytes))).Replace('-', '').ToLowerInvariant() }
  finally { $migrationSha.Dispose() }
}
function Get-MigrationInventory($Roots) {
  foreach ($migrationRel in $Roots) {
    $migrationPath = Join-Path $migrationRoot $migrationRel
    if (Test-Path -LiteralPath $migrationPath -PathType Leaf) {
      $migrationRel
    } elseif (Test-Path -LiteralPath $migrationPath -PathType Container) {
      Get-ChildItem -LiteralPath $migrationPath -File -Recurse -Force |
        Where-Object { $_.FullName -notmatch '[\\/]__pycache__[\\/]' -and $_.Extension -ne '.pyc' } |
        ForEach-Object { $_.FullName.Substring($migrationRoot.Length + 1).Replace('\', '/') }
    }
  }
}
$migrationSourceRoots = @('CLAUDE.md', '.claude/settings.json', '.claude/hooks', '.claude/skills')
$migrationGuide = @(Get-ChildItem (Join-Path $migrationRoot 'docs/guides') -File -Filter 'Codex*')
if ($migrationGuide.Count -ne 1) { throw 'Expected one Codex migration guide' }
$migrationTargetRoots = @(
  'AGENTS.md', '.agents/skills', '.codex/hooks', '.codex/hooks.json',
  'scripts/check_codex_migration.py', 'scripts/build_codex_manifest.ps1',
  'test_codex_migration.py', ('docs/guides/' + $migrationGuide[0].Name)
)
$migrationSources = @(Get-MigrationInventory $migrationSourceRoots)
$migrationTargets = @(Get-MigrationInventory $migrationTargetRoots | Sort-Object)
$migrationSeen = @{}
$migrationFiles = @(
  foreach ($migrationTarget in $migrationTargets) {
    $migrationSource = $null
    if ($migrationTarget.StartsWith('.agents/skills/')) {
      $migrationCandidate = $migrationTarget.Replace('.agents/skills/', '.claude/skills/')
      if ($migrationSources -contains $migrationCandidate) { $migrationSource = $migrationCandidate }
    } elseif ($migrationTarget -eq 'AGENTS.md') { $migrationSource = 'CLAUDE.md'
    } elseif ($migrationTarget -eq '.codex/hooks.json') { $migrationSource = '.claude/settings.json'
    } elseif ($migrationTarget -eq '.codex/hooks/gate.py') { $migrationSource = '.claude/hooks/gate.py'
    } elseif ($migrationTarget -in @('.codex/hooks/gate.sh', '.codex/hooks/gate.ps1')) { $migrationSource = '.claude/hooks/gate.sh' }
    $migrationSourceHash = if ($migrationSource) { Get-MigrationHash $migrationSource } else { $null }
    $migrationTargetHash = Get-MigrationHash $migrationTarget
    if ($migrationSource) { $migrationSeen[$migrationSource] = $true }
    $migrationNote = if (-not $migrationSource) { 'Codex addition' } elseif ($migrationSourceHash -eq $migrationTargetHash) { 'Complete resource copy' } else { 'Codex adaptation; see migration guide' }
    [ordered]@{
      source = $migrationSource; source_sha256 = $migrationSourceHash
      target = $migrationTarget; target_sha256 = $migrationTargetHash; note = $migrationNote
    }
  }
  foreach ($migrationSource in $migrationSources) {
    if (-not $migrationSeen.ContainsKey($migrationSource)) {
      throw "Source has no target: $migrationSource"
    }
  }
)
$migrationManifest = [ordered]@{
  schema_version = 1
  source_commit = (& git -C $migrationRoot rev-parse HEAD)
  hash_rule = 'SHA-256; UTF-8 text CRLF normalized to LF; binary unchanged'
  skill_count = @(Get-ChildItem (Join-Path $migrationRoot '.claude/skills') -Directory).Count
  source_roots = $migrationSourceRoots; target_roots = $migrationTargetRoots
  files = $migrationFiles
}
$migrationJson = $migrationManifest | ConvertTo-Json -Depth 8
[System.IO.File]::WriteAllText($migrationOutput, $migrationJson + "`n", (New-Object System.Text.UTF8Encoding($false)))
Write-Output "Recorded $($migrationFiles.Count) files; baseline generation only, sources were not edited."
