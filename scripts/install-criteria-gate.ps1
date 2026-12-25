<#
.SYNOPSIS
  Install the criteria gate: copy plugins/dev-workflows/hooks/criteria-gate.py and
  plugins/dev-workflows/scripts/criteria_table.py to ~/.claude/hooks/ and register its entries for
  Stop, SubagentStop and PreToolUse (SubagentHandback, AskUserQuestion) in ~/.claude/settings.json (ADRs 0490, 0491).

.DESCRIPTION
  The gate holds the end of a review-pr run until its Criteria table checks out. Plugin installs
  get it from the plugin's hooks.json; this script is for skills used as copies in
  ~/.claude/skills. Running it twice leaves one entry for each event. Restart Claude Code after.
  To try it on a scratch copy, set USERPROFILE and HOME to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-criteria-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\criteria-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "criteria gate install failed (exit $LASTEXITCODE)" }
