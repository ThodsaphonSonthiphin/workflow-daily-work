"""Tests for the tracker gate PreToolUse hook (ADRs 0454-0461).

Unit tests load hooks/tracker-gate.py as a module; the subprocess tests (Task 3) drive it
exactly as the harness does: the payload as UTF-8 bytes on stdin.
"""

import importlib.util
import json
import os
import subprocess
import sys

import pytest

HOOK = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "hooks", "tracker-gate.py",
)

_spec = importlib.util.spec_from_file_location("tracker_gate", HOOK)
tg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tg)


# ---- Task 1: classify --------------------------------------------------------

ADO = 'dotnet run "C:/s/create-backlog.cs" -- "C:/w/in.json"'


def test_plain_command_is_not_a_create():
    assert tg.classify("git status") == []


def test_ado_run_with_no_dry_run_setting_is_real():
    assert tg.classify(ADO) == [("ado", "C:/w/in.json")]


def test_ado_powershell_dry_run_is_not_checked():
    assert tg.classify('$env:AZDO_DRY_RUN = "true"; ' + ADO) == []


def test_ado_bash_prefix_dry_run_is_not_checked():
    assert tg.classify("AZDO_DRY_RUN=true dotnet run create-backlog.cs -- in.json") == []


def test_ado_explicit_false_is_real():
    assert tg.classify('$env:AZDO_DRY_RUN = "false"; ' + ADO) == [("ado", "C:/w/in.json")]


def test_dry_then_real_in_one_command_checks_the_real_one():
    cmd = ('$env:AZDO_DRY_RUN = "true"; ' + ADO + '; $env:AZDO_DRY_RUN = "false"; '
           'dotnet run "C:/s/create-backlog.cs" -- "C:/w/real.json"')
    assert tg.classify(cmd) == [("ado", "C:/w/real.json")]


def test_ado_input_path_with_spaces():
    cmd = 'dotnet run --no-cache -p:UseAppHost=false "C:/s/create-backlog.cs" -- "C:/My Work/in.json"'
    assert tg.classify(cmd) == [("ado", "C:/My Work/in.json")]


def test_ado_run_with_no_input_path_is_still_a_run():
    assert tg.classify("dotnet run create-backlog.cs") == [("ado", None)]


def test_github_run_is_checked():
    cmd = 'python "C:/s/create_github_issues.py" --input "C:/w/gh.json" --output "C:/w/out.json"'
    assert tg.classify(cmd) == [("gh", "C:/w/gh.json")]


def test_rest_create_powershell_is_direct():
    cmd = 'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/workitems/`$Task?api-version=7.1"'
    assert tg.classify(cmd) == [("direct", None)]


def test_rest_create_curl_encoded_is_direct():
    cmd = "curl -X POST https://dev.azure.com/o/p/_apis/wit/workitems/%24Task?api-version=7.1"
    assert tg.classify(cmd) == [("direct", None)]


def test_rest_read_of_a_work_item_is_not_a_create():
    assert tg.classify("curl https://dev.azure.com/o/p/_apis/wit/workitems/477?api-version=7.1") == []


def test_az_boards_create_is_direct():
    assert tg.classify('az boards work-item create --type Task --title "x"') == [("direct", None)]


def test_gh_issue_create_is_direct():
    assert tg.classify('cd repo; gh issue create --title "x"') == [("direct", None)]


def test_a_search_that_mentions_the_commands_is_not_a_create():
    assert tg.classify('grep -n "gh issue create" SKILL.md') == []
    assert tg.classify("rg create-backlog.cs plugins") == []


def test_assigned_reads_powershell_and_bash_forms():
    assert tg.assigned('$env:AZDO_ORG = "Contoso"; x', "AZDO_ORG") == "Contoso"
    assert tg.assigned("export AZDO_PROJECT=Orders && x", "AZDO_PROJECT") == "Orders"
    assert tg.assigned("x", "AZDO_ORG") is None


# ---- Task 1 fix round 1: a run starts at a launcher; creates inside blocks ----

@pytest.mark.parametrize("cmd", [
    'git add plugins/ado-backlog/scripts/create-backlog.cs && git commit -m "fix: dotnet apphost"',
    'rg -n "dotnet" plugins/ado-backlog/scripts/create-backlog.cs',
    'git commit -m "fix: python 3.9 compat in create_github_issues.py"',
])
def test_mentions_of_launchers_and_scripts_are_not_runs(cmd):
    assert tg.classify(cmd) == []


def test_copy_then_run_counts_only_the_run():
    cmd = ('Copy-Item "$p/create-backlog.cs" "$t/create-backlog.cs"; '
           'dotnet run "$t/create-backlog.cs" -- "$w/in.json"')
    assert tg.classify(cmd) == [("ado", "$w/in.json")]


@pytest.mark.parametrize("cmd, expected", [
    ('py -3 "C:/s/create_github_issues.py" --input "C:/w/gh.json"', [("gh", "C:/w/gh.json")]),
    ("uv run create_github_issues.py --input gh.json", [("gh", "gh.json")]),
    ('& "C:/Python312/python.exe" "C:/s/create_github_issues.py" --input "C:/w/gh.json"',
     [("gh", "C:/w/gh.json")]),
    ("AZDO_DRY_RUN=false dotnet run create-backlog.cs -- in.json", [("ado", "in.json")]),
    ("for f in a b; do dotnet run create-backlog.cs -- $f; done", [("ado", "$f")]),
])
def test_real_runs_are_found_behind_launchers(cmd, expected):
    assert tg.classify(cmd) == expected


@pytest.mark.parametrize("cmd", [
    'for t in a b c; do gh issue create --title "$t"; done',
    'foreach ($t in $titles) { gh issue create --title $t }',
    '$t | ForEach-Object { az boards work-item create --type Task --title $_ }',
    "if true; then gh issue create --title x; fi",
    "cmd /c gh issue create --title x",
    "gh.exe issue create --title x",
])
def test_direct_creates_inside_loops_and_blocks_are_direct(cmd):
    assert tg.classify(cmd) == [("direct", None)]
