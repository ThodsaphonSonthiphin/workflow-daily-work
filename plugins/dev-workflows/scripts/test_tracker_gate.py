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


# ---- Task 2: Task table, Decision maps, home lines ---------------------------

TABLE = """# Task table - ado-12

| Line | What the ticket asks | Task | Waits on |
|---|---|---|---|
| AC-1 | All product codes loaded with their active flag | `t1` `t3` `t5` | |
| AC-2 | All price templates loaded and linked to their codes | `t2` `t4` `t5` | |
| L-1 | A code is inactive when either source flag says so | `t3` | |
| Env: UAT | Do the work again in UAT | not needed | |
| Env: Production | Do the work again in Production | `e1` | |
"""


def test_parse_task_table_reads_rows_and_skips_header_and_separator():
    rows = tg.parse_task_table(TABLE.replace("\n", "\r\n"))
    assert [r[0] for r in rows] == ["AC-1", "AC-2", "L-1", "Env: UAT", "Env: Production"]
    assert rows[0] == ("AC-1", "`t1` `t3` `t5`", "")


def test_complete_table_has_no_problems():
    assert tg.table_problems(tg.parse_task_table(TABLE)) == []


def test_line_that_waits_is_a_problem():
    t = TABLE + "| Spec-3 | Optional refresh from the live API | | `12-api-refresh` |\n"
    assert tg.table_problems(tg.parse_task_table(t)) == [
        "Spec-3 waits on 12-api-refresh", "Spec-3 has no Task"]


def test_not_needed_is_allowed_only_on_an_env_line():
    t = TABLE + "| AC-3 | A search returns its code | not needed | |\n"
    assert tg.table_problems(tg.parse_task_table(t)) == [
        "AC-3: 'not needed' is allowed only on an Env: line"]


def test_empty_table_is_a_problem():
    assert tg.table_problems(tg.parse_task_table("# Task table - ado-12\n")) == [
        "the Task table has no lines"]


def test_table_keys_split_env_lines():
    allk, envk = tg.table_keys(tg.parse_task_table(TABLE))
    assert allk == {"t1", "t2", "t3", "t4", "t5", "e1"}
    assert envk == {"e1"}


def _ticket(path, status, touches):
    path.write_text(
        f"---\ntitle: x\ntype: grilling\nstatus: {status}\n---\n\n## Question\n\n"
        f"What is it? {touches}\n", encoding="utf-8")
    return str(path)


def test_open_decisions_match_the_ticket_number_whole(tmp_path):
    f = _ticket(tmp_path / "12-api-refresh.md", "open", "Touches #12 Spec-3.")
    assert tg.open_decisions([f], 12) == ["12-api-refresh"]
    assert tg.open_decisions([f], 1) == []


def test_open_decisions_count_claimed_and_skip_closed(tmp_path):
    a = _ticket(tmp_path / "a.md", "claimed", "Touches #11 AC-2 and #12.")
    b = _ticket(tmp_path / "b.md", "closed", "Touches #12.")
    assert tg.open_decisions([a, b], 12) == ["a"]


def test_config_line_project_file_wins_over_home(tmp_path):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_text("Runbooks: D:\\global\n", encoding="utf-8")
    proj = tmp_path / "proj"
    (proj / "sub").mkdir(parents=True)
    (proj / "CLAUDE.md").write_text("# x\n\nRunbooks: D:\\project\n", encoding="utf-8")
    assert tg.config_line("Runbooks", str(proj / "sub"), str(home)) == ("D:\\project", str(proj))
    assert tg.config_line("Runbooks", str(tmp_path), str(home)) == ("D:\\global", None)


def test_config_line_ignores_a_line_quoted_in_prose(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("Name one (`Runbooks: <folder>`).\n", encoding="utf-8")
    assert tg.config_line("Runbooks", str(tmp_path), str(tmp_path / "nohome")) == (None, None)


def test_tracker_folder():
    assert tg.tracker_folder("ado", "Contoso", "Orders") == "ado-contoso-orders"
    assert tg.tracker_folder("ado", "Contoso", "My Project") == "ado-contoso-my-project"
    assert tg.tracker_folder("gh", "Contoso", "shop") == "gh-contoso-shop"


def test_ticket_files_absolute_map_home(tmp_path):
    d = tmp_path / "ado-contoso-orders" / "decision-map" / "ado-10-x" / "tickets"
    d.mkdir(parents=True)
    f = _ticket(d / "12-a.md", "open", "Touches #12.")
    assert tg.ticket_files(str(tmp_path), None, "C:/elsewhere", "ado-contoso-orders") == [f]


def test_ticket_files_default_is_the_project_docs(tmp_path):
    d = tmp_path / "docs" / "decision-map" / "m" / "tickets"
    d.mkdir(parents=True)
    f = _ticket(d / "12-a.md", "open", "Touches #12.")
    assert tg.ticket_files(None, None, str(tmp_path), "ado-contoso-orders") == [f]


# ---- Task 2 fix round 1 -------------------------------------------------------

def _raw(path, text):
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_touches_paragraph_finds_number_after_wrapped_text(tmp_path):
    f = _ticket(tmp_path / "a.md", "open", "Touches Spec-3 and the\nlive refresh of #12.")
    assert tg.open_decisions([f], 12) == ["a"]


def test_touches_paragraph_finds_number_after_parenthesis(tmp_path):
    f = _ticket(tmp_path / "a.md", "open", "Touches AC-1 (e.g. the codes) and #12.")
    assert tg.open_decisions([f], 12) == ["a"]


def test_number_before_touches_does_not_count(tmp_path):
    f = _ticket(tmp_path / "a.md", "open", "See #12 for background. Touches #11.")
    assert tg.open_decisions([f], 12) == []


def test_next_paragraph_after_touches_does_not_count(tmp_path):
    f = _ticket(tmp_path / "a.md", "open", "Touches #11.\n\nLater paragraph about #12.")
    assert tg.open_decisions([f], 12) == []


def test_quoted_open_status_counts_as_open(tmp_path):
    f = _ticket(tmp_path / "a.md", '"open"', "Touches #12.")
    assert tg.open_decisions([f], 12) == ["a"]


def test_missing_status_counts_as_open(tmp_path):
    f = _raw(tmp_path / "a.md", "---\ntitle: x\n---\n\n## Question\n\nTouches #12.\n")
    assert tg.open_decisions([f], 12) == ["a"]


def test_unreadable_ticket_raises_instead_of_being_skipped(tmp_path):
    d = tmp_path / "x.md"
    d.mkdir()
    with pytest.raises(OSError):
        tg.open_decisions([str(d)], 12)


def test_three_cell_row_is_reported_as_malformed():
    t = TABLE + "| Spec-3 | Optional refresh | `12-api-refresh` |\n"
    problems = tg.table_problems(tg.parse_task_table(t))
    assert any(p.startswith("Spec-3") for p in problems)
    assert any("malformed row" in p for p in problems)


def test_row_with_empty_line_cell_is_reported_as_malformed():
    t = TABLE + "|  | x | `t1` | |\n"
    problems = tg.table_problems(tg.parse_task_table(t))
    assert any(p.startswith("?") for p in problems)


def test_bare_name_line_does_not_take_the_next_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("Runbooks:\n\nThe next paragraph.\n", encoding="utf-8")
    assert tg.config_line("Runbooks", str(tmp_path), str(tmp_path / "nohome")) == (None, None)


def test_backticked_not_needed_is_not_a_key():
    t = TABLE + "| AC-3 | z | `not needed` | |\n"
    rows = tg.parse_task_table(t)
    assert tg.table_problems(rows) == ["AC-3: 'not needed' is allowed only on an Env: line"]
    assert "not needed" not in tg.table_keys(rows)[0]


def test_tracker_folder_rejects_an_unknown_kind():
    with pytest.raises(ValueError):
        tg.tracker_folder("jira", "Contoso", "Orders")


def test_ticket_files_escapes_brackets_in_the_project_folder(tmp_path):
    proj = tmp_path / "proj [old]"
    d = proj / "docs" / "decision-map" / "m" / "tickets"
    d.mkdir(parents=True)
    f = _ticket(d / "12-a.md", "open", "Touches #12.")
    assert tg.ticket_files(None, None, str(proj), "ado-contoso-orders") == [f]
