<#
.SYNOPSIS
  Install the PR gate: copy plugins/dev-workflows/hooks/pr-gate.py to ~/.claude/hooks/ and
  register one PreToolUse entry in ~/.claude/settings.json (ADR 0482). A PostToolUse or Stop
  entry an older install left is removed (D-045).

.DESCRIPTION
  The gate checks every `gh pr create`, and a `gh pr edit` that changes the title or the
  description, before it runs (ADRs 0481, 0482).
  Plugin installs get it from the plugin's hooks.json; this script is for skills used as
  copies in ~/.claude/skills. Running it twice leaves one entry per event. Restart Claude
  Code after. The target home is the user profile folder: to try it on a scratch copy, set
  USERPROFILE and HOME to a temp folder before running.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-pr-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\pr-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "PR gate install failed (exit $LASTEXITCODE)" }
