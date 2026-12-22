<#
.SYNOPSIS
  Install the Practice card gate: copy plugins/dev-workflows/hooks/practice-card-gate.py and
  plugins/dev-workflows/scripts/practice_card_record.py to ~/.claude/hooks/, register one Stop
  entry in ~/.claude/settings.json (ADR 0483) and write the /std command to ~/.claude/commands/.

.DESCRIPTION
  The gate holds a turn that ran the usual-practice skill until the card record checks out.
  Plugin installs get it from the plugin's hooks.json; this script is for skills used as
  copies in ~/.claude/skills, which also have no plugin command (D-054). Running it twice
  leaves one entry. Restart Claude Code after. The target home is the user profile folder:
  to try it on a scratch copy, set USERPROFILE and HOME to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-practice-card-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\practice-card-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "Practice card gate install failed (exit $LASTEXITCODE)" }
