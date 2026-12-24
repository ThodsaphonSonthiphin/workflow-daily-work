<#
.SYNOPSIS
  Install the scrutinize gate: copy plugins/dev-workflows/hooks/scrutinize-gate.py and
  plugins/dev-workflows/scripts/review_record.py to ~/.claude/hooks/ and register its entries for
  Stop, SubagentStop and PreToolUse (SubagentHandback) in ~/.claude/settings.json (ADR 0490).

.DESCRIPTION
  The gate holds the end of a scrutinize run until its review record checks out. Plugin installs
  get it from the plugin's hooks.json; this script is for skills used as copies in
  ~/.claude/skills. Running it twice leaves one entry for each event. Restart Claude Code after.
  To try it on a scratch copy, set USERPROFILE and HOME to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-scrutinize-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\scrutinize-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "scrutinize gate install failed (exit $LASTEXITCODE)" }
