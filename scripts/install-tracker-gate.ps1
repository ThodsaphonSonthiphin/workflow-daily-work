<#
.SYNOPSIS
  Install the tracker gate: copy plugins/dev-workflows/hooks/tracker-gate.py to
  ~/.claude/hooks/ and register it once in ~/.claude/settings.json (ADR 0459).

.DESCRIPTION
  The gate is a PreToolUse hook on Bash|PowerShell that stops a tracker create run
  until the ticket's Task table is complete (ADRs 0454-0458). Plugin installs get it
  from the plugin's hooks.json; this script is for skills used as copies in
  ~/.claude/skills. Running it twice leaves one entry. Restart Claude Code after.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-tracker-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\tracker-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "tracker gate install failed (exit $LASTEXITCODE)" }
