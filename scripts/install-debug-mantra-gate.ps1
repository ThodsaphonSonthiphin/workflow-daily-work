<#
.SYNOPSIS
  Install the debug-mantra gate: copy plugins/dev-workflows/hooks/debug-mantra-gate.py and
  plugins/dev-workflows/scripts/debug_mantra_record.py to ~/.claude/hooks/ and register one Stop
  entry in ~/.claude/settings.json (ADRs 0484, 0486).

.DESCRIPTION
  The gate holds every answer of an open debug session until the debug record shows all four
  steps. Plugin installs get it from the plugin's hooks.json; this script is for skills used as
  copies in ~/.claude/skills. Running it twice leaves one entry. Restart Claude Code after. The
  target home is the user profile folder: to try it on a scratch copy, set USERPROFILE and HOME
  to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-debug-mantra-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\debug-mantra-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "debug-mantra gate install failed (exit $LASTEXITCODE)" }
