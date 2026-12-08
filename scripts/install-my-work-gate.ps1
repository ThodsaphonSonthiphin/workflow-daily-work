<#
.SYNOPSIS
  Install the my-work gate: copy plugins/ado-backlog/hooks/my-work-gate.py and
  plugins/ado-backlog/scripts/check_my_work.py to ~/.claude/hooks/ and register one Stop
  entry in ~/.claude/settings.json (ADR 0475).

.DESCRIPTION
  The gate holds a turn that ran `my-work.cs --full` until the check record is complete.
  Plugin installs get it from the plugin's hooks.json; this script is for skills used as
  copies in ~/.claude/skills. Running it twice leaves one entry. Restart Claude Code after.
  The target home is the user profile folder: to try it on a scratch copy, set USERPROFILE
  and HOME to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-my-work-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\ado-backlog\hooks\my-work-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "my-work gate install failed (exit $LASTEXITCODE)" }
