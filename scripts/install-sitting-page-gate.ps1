<#
.SYNOPSIS
  Install the Sitting page gate: copy plugins/dev-workflows/hooks/sitting-page-gate.py and
  learn-the-business's check-sitting-page.py to ~/.claude/hooks/ and register the hook once
  in ~/.claude/settings.json (ADR 0473, installed the way ADR 0459 installs the tracker gate).

.DESCRIPTION
  The gate is a PreToolUse hook on the artifact publish tools: it denies a learn-the-business
  Sitting page whose check fails, and a partial edit of one. Plugin installs get it from the
  plugin's hooks.json; this script is for skills used as copies in ~/.claude/skills. Running
  it twice leaves one entry. Restart Claude Code after.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-sitting-page-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\sitting-page-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "Sitting page gate install failed (exit $LASTEXITCODE)" }
