"""Tests for the tracker gate PreToolUse hook (ADRs 0454-0461).

Unit tests load hooks/tracker-gate.py as a module; the subprocess tests (Task 3) drive it
exactly as the harness does: the payload as UTF-8 bytes on stdin.
"""

import importlib.util
import json
import os
import re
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

# The file as the plan stage leaves it: the lines, the enabling work, and what each Task
# comes after (ADRs 0495, 0496).
TASKS = """
## Tasks

| Task | What it does | After |
|---|---|---|
| `t1` | Load the codes | - |
| `t2` | Load the templates | `t1` |
| `t3` | The inactive rule | `t1` |
| `t4` | Link the templates | `t2` |
| `t5` | The check query | `t3` `t4` |
"""
EN_NONE = "| En: none | No enabling work | not needed | |\n"
FULL = TABLE + EN_NONE + TASKS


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


# ---- Task 3: the hook end to end ------------------------------------------------

@pytest.fixture
def world(tmp_path):
    """A home whose CLAUDE.md names the runbook home and Map home, an ADO tracker
    project ado-contoso-orders with ticket #12's complete Task table, and a map."""
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    rb = tmp_path / "rb"
    (home / ".claude" / "CLAUDE.md").write_text(
        f"Runbooks: {rb}\nDecision maps: {rb}\n", encoding="utf-8")
    tables = rb / "ado-contoso-orders" / "task-tables"
    tables.mkdir(parents=True)
    (tables / "ado-12.md").write_text(FULL, encoding="utf-8")
    tickets = rb / "ado-contoso-orders" / "decision-map" / "ado-10-shop" / "tickets"
    tickets.mkdir(parents=True)
    _ticket(tickets / "12-done.md", "closed", "Touches #12 AC-1.")
    work = tmp_path / "work"
    work.mkdir()
    return {"home": home, "rb": rb, "tables": tables, "tickets": tickets, "work": work}


def _input(world, items, parent=12, name="in.json"):
    plan = {"org": "Contoso", "project": "Orders", "items": items}
    if parent is not None:
        plan["parent"] = {"id": parent}
    path = world["work"] / name
    path.write_text(json.dumps(plan), encoding="utf-8")
    return str(path)


def _item(key, typ="Task", source=None):
    it = {"key": key, "type": typ, "fields": {"System.Title": key}}
    if source is not None:
        it["source"] = source
    return it


TRACKER_ENV = ("AZDO_ORG", "AZDO_PROJECT", "GH_OWNER", "GH_REPO")


def run_hook(world, command, tool="PowerShell", raw=None, extra_env=None):
    payload = raw if raw is not None else json.dumps(
        {"tool_name": tool, "tool_input": {"command": command}, "cwd": str(world["work"])})
    # the developer's own tracker variables never change a result
    env = {k: v for k, v in os.environ.items() if k not in TRACKER_ENV}
    env.update(USERPROFILE=str(world["home"]), HOME=str(world["home"]))
    env.update(extra_env or {})
    p = subprocess.run([sys.executable, "-I", HOOK], input=payload.encode("utf-8"),
                       capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    out = p.stdout.decode("utf-8").strip()
    return json.loads(out)["hookSpecificOutput"] if out else None


def _real(path):
    return f'$env:AZDO_DRY_RUN = "false"; dotnet run "C:/s/create-backlog.cs" -- "{path}"'


def test_complete_plan_passes_with_no_output(world):
    path = _input(world, [_item("t1"), _item("t2")])
    assert run_hook(world, _real(path)) is None


def test_plain_command_passes(world):
    assert run_hook(world, "git status", tool="Bash") is None


def test_other_tool_is_ignored(world):
    assert run_hook(world, "dotnet run create-backlog.cs", tool="Read") is None


def test_missing_task_table_denies(world):
    path = _input(world, [_item("t1")], parent=13)
    out = run_hook(world, _real(path))
    assert out["permissionDecision"] == "deny"
    assert "#13: no Task table at" in out["permissionDecisionReason"]


def test_open_decision_ticket_denies(world):
    _ticket(world["tickets"] / "12-api-refresh.md", "open", "Touches #12 Spec-3.")
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    assert "Decision tickets still open: 12-api-refresh" in out["permissionDecisionReason"]


def test_incomplete_line_denies(world):
    (world["tables"] / "ado-12.md").write_text(
        TABLE + "| Spec-3 | Optional refresh | | `12-api-refresh` |\n", encoding="utf-8")
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    assert "#12: Spec-3 waits on 12-api-refresh" in out["permissionDecisionReason"]


def test_key_not_in_table_denies(world):
    out = run_hook(world, _real(_input(world, [_item("t1"), _item("t9")])))
    assert "#12: item t9 is not named in the Task table" in out["permissionDecisionReason"]


def test_run_that_names_no_ticket_denies(world):
    out = run_hook(world, _real(_input(world, [_item("t1")], parent=None)))
    assert "names no ticket" in out["permissionDecisionReason"]


def test_dry_run_is_not_checked(world):
    path = _input(world, [_item("t9")], parent=99)
    cmd = f'$env:AZDO_DRY_RUN = "true"; dotnet run "C:/s/create-backlog.cs" -- "{path}"'
    assert run_hook(world, cmd) is None


def test_environment_task_on_env_line_passes(world):
    path = _input(world, [_item("e1", source=12)], parent=500)
    assert run_hook(world, _real(path)) is None


def test_environment_task_not_on_env_line_denies(world):
    out = run_hook(world, _real(_input(world, [_item("t1", source=12)], parent=500)))
    assert "#12: item t1 is not named on an Env: line" in out["permissionDecisionReason"]


def test_new_environment_story_passes_when_an_env_line_names_a_task(world):
    path = _input(world, [_item("story-prod", typ="User Story", source=12)], parent=400)
    assert run_hook(world, _real(path)) is None


def test_new_environment_story_denies_when_no_env_line_names_a_task(world):
    t = TABLE.replace("| Env: Production | Do the work again in Production | `e1` | |\n", "")
    (world["tables"] / "ado-12.md").write_text(t, encoding="utf-8")
    path = _input(world, [_item("story-prod", typ="User Story", source=12)], parent=400)
    out = run_hook(world, _real(path))
    assert "no Env: line names a Task" in out["permissionDecisionReason"]


def test_github_run_with_parent_is_checked(world):
    tables = world["rb"] / "gh-contoso-shop" / "task-tables"
    tables.mkdir(parents=True)
    (tables / "gh-12.md").write_text(FULL, encoding="utf-8")
    plan = {"owner": "Contoso", "repo": "shop", "milestone": "m", "parent": 12,
            "items": [{"key": "t1", "title": "x"}]}
    path = world["work"] / "gh.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    cmd = f'python "C:/s/create_github_issues.py" --input "{path}"'
    assert run_hook(world, cmd) is None
    plan["items"][0]["key"] = "t9"
    path.write_text(json.dumps(plan), encoding="utf-8")
    assert "item t9 is not named" in run_hook(world, cmd)["permissionDecisionReason"]


def test_direct_create_denies(world):
    out = run_hook(world, 'az boards work-item create --type Task --title "x"')
    assert "ADR 0456" in out["permissionDecisionReason"]


def test_missing_input_file_denies(world):
    out = run_hook(world, _real(str(world["work"] / "nope.json")))
    assert "cannot read the input file" in out["permissionDecisionReason"]


def test_bad_payload_fails_closed(world):
    out = run_hook(world, "", raw="{not json")
    assert out["permissionDecision"] == "deny"
    assert "fail closed" in out["permissionDecisionReason"]


def test_command_tracker_project_beats_input(world):
    (world["rb"] / "ado-other-orders").mkdir()
    path = _input(world, [_item("t1")])
    out = run_hook(world, '$env:AZDO_ORG = "Other"; ' + _real(path))
    assert "ado-other-orders" in out["permissionDecisionReason"]


def test_environment_tracker_project_beats_input(world):
    (world["rb"] / "ado-other-orders").mkdir()
    path = _input(world, [_item("t1")])
    out = run_hook(world, _real(path), extra_env={"AZDO_ORG": "Other"})
    assert "ado-other-orders" in out["permissionDecisionReason"]


def test_input_tracker_project_used_when_environment_absent(world):
    path = _input(world, [_item("t1")])
    assert run_hook(world, _real(path), extra_env={}) is None


def test_no_tracker_project_denies(world):
    path = world["work"] / "noorg.json"
    path.write_text(json.dumps({"items": [_item("t1")], "parent": {"id": 12}}),
                    encoding="utf-8")
    out = run_hook(world, _real(str(path)))
    assert "cannot tell the tracker project" in out["permissionDecisionReason"]


def test_no_runbooks_line_denies(world):
    (world["home"] / ".claude" / "CLAUDE.md").write_text(
        f"Decision maps: {world['rb']}\n", encoding="utf-8")
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    assert "no 'Runbooks:' line" in out["permissionDecisionReason"]


def test_no_items_denies(world):
    out = run_hook(world, _real(_input(world, [])))
    assert "the run has no items" in out["permissionDecisionReason"]


def test_relative_input_path_is_read_from_the_work_folder(world):
    _input(world, [_item("t1"), _item("t2")], name="in.json")
    assert run_hook(world, _real("in.json")) is None


def test_two_tickets_in_one_run_are_each_checked(world):
    path = _input(world, [_item("t1"), _item("e1", source=12), _item("x1", source=13)])
    reason = run_hook(world, _real(path))["permissionDecisionReason"]
    assert "#13: no Task table" in reason
    assert "#12:" not in reason


def test_unreadable_decision_ticket_fails_closed(world):
    (world["tickets"] / "12-broken.md").mkdir()
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    assert out["permissionDecision"] == "deny"
    assert "fail closed" in out["permissionDecisionReason"]


def test_run_level_deny_names_the_input_remedy(world):
    out = run_hook(world, _real(_input(world, [_item("t1")], parent=None)))
    reason = out["permissionDecisionReason"]
    assert "Task table line" not in reason
    assert "Fix the create run's input or command, then run again." in reason


def test_plan_deny_names_the_plan_remedy(world):
    _ticket(world["tickets"] / "12-api-refresh.md", "open", "Touches #12 Spec-3.")
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    assert "Task table line" in out["permissionDecisionReason"]


# ---- Task 4: install --------------------------------------------------------------

def _install(home):
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home))
    p = subprocess.run([sys.executable, "-I", HOOK, "--install"], capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))


def _gate_entries(settings):
    return [e for e in settings["hooks"]["PreToolUse"] if tg.is_gate_entry(e)]


def test_install_copies_the_script_and_adds_one_entry(tmp_path):
    (tmp_path / ".claude").mkdir()
    s = _install(tmp_path)
    assert (tmp_path / ".claude" / "hooks" / "tracker-gate.py").exists()
    assert _gate_entries(s) == [tg.user_entry()]
    hook = tg.user_entry()["hooks"][0]
    assert tg.user_entry()["matcher"] == (
        "Bash|PowerShell|mcp__.*__(create_issue|issue_write|wit_create_work_item"
        "|wit_add_child_work_items)")
    assert hook["onFailure"] == "block" and hook["shell"] == "powershell"
    assert hook["command"] == 'python -I "$env:USERPROFILE\\.claude\\hooks\\tracker-gate.py"'
    assert hook["timeout"] == 30
    assert hook["type"] == "command"


def test_install_twice_keeps_one_entry_and_the_rest(tmp_path):
    (tmp_path / ".claude").mkdir()
    other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo hi"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"permissions": {"defaultMode": "auto"}, "hooks": {"PreToolUse": [other]}}),
        encoding="utf-8")
    _install(tmp_path)
    s = _install(tmp_path)
    assert s["permissions"] == {"defaultMode": "auto"}
    assert s["hooks"]["PreToolUse"][0] == other
    assert len(_gate_entries(s)) == 1
    assert (tmp_path / ".claude" / "settings.json.bak-tracker-gate").exists()


def test_install_replaces_an_old_gate_entry_in_place(tmp_path):
    (tmp_path / ".claude").mkdir()
    old = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python old/tracker-gate.py"}]}
    last = {"matcher": "Edit", "hooks": [{"type": "command", "command": "echo x"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"hooks": {"PreToolUse": [old, last]}}), encoding="utf-8")
    s = _install(tmp_path)
    assert s["hooks"]["PreToolUse"] == [tg.user_entry(), last]


def test_install_collapses_duplicate_gate_entries_and_keeps_the_other(tmp_path):
    (tmp_path / ".claude").mkdir()
    gate_a = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python a/tracker-gate.py"}]}
    other = {"matcher": "Edit", "hooks": [{"type": "command", "command": "echo x"}]}
    gate_b = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python b/tracker-gate.py"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"hooks": {"PreToolUse": [gate_a, other, gate_b]}}), encoding="utf-8")
    s = _install(tmp_path)
    assert s["hooks"]["PreToolUse"] == [tg.user_entry(), other]


def test_install_keeps_the_first_backup_across_installs(tmp_path):
    (tmp_path / ".claude").mkdir()
    original = {"permissions": {"defaultMode": "auto"}}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(original), encoding="utf-8")
    _install(tmp_path)
    _install(tmp_path)
    backup = tmp_path / ".claude" / "settings.json.bak-tracker-gate"
    assert json.loads(backup.read_text(encoding="utf-8")) == original


def test_plugin_hooks_json_registers_the_gate():
    path = os.path.join(os.path.dirname(HOOK), "hooks.json")
    with open(path, encoding="utf-8") as fh:
        hooks = json.load(fh)["hooks"]
    entry = hooks["PreToolUse"][0]
    assert entry["matcher"] == tg.user_entry()["matcher"]
    assert "tracker-gate.py" in entry["hooks"][0]["command"]
    assert entry["hooks"][0]["onFailure"] == "block"
    assert "SessionStart" in hooks


# ---- Final fix wave: A. a missing payload fails closed ------------------------------

@pytest.mark.parametrize("raw", [
    "",
    "{}",
    "[]",
    '{"tool_name": "Bash"}',
    '{"tool_name": "PowerShell", "tool_input": {}}',
    '{"tool_name": "Bash", "tool_input": "git status"}',
])
def test_a_missing_or_broken_payload_fails_closed(world, raw):
    out = run_hook(world, "", raw=raw)
    assert out["permissionDecision"] == "deny"
    assert "fail closed" in out["permissionDecisionReason"]


def test_another_tool_with_no_input_passes(world):
    assert run_hook(world, "", raw='{"tool_name": "Read"}') is None


# ---- Final fix wave: B. creates named in quoted text or heredoc bodies ---------------

@pytest.mark.parametrize("cmd", [
    r'grep -n "gh issue create\|az boards work-item create" plugins/dev-workflows/hooks/tracker-gate.py',
    'grep -E "x|gh issue create" file.md',
    'git commit -m "fix: the gate; gh issue create is stopped"',
    'git commit -m "docs (dotnet run create-backlog.cs)"',
    "git commit -F - <<'EOF'\nsubject\n\ndotnet run create-backlog.cs -- now\nEOF",
    "git commit -F - <<'EOF'\ndotnet run create-backlog.cs -- now\nEOF\ngit log -1",
    "cat <<-EOF > note.md\n\tx; gh issue create --title t\n\tEOF",
    "$m = @'\ngh issue create --title x\n'@; git commit -m $m",
    '$m = @"\nfix; python create_github_issues.py --input a.json\n"@\r\ngit commit -m $m',
    "git commit -m 'see: az boards work-item create'",
])
def test_creates_named_in_quotes_or_heredoc_bodies_are_not_creates(cmd):
    assert tg.classify(cmd) == []


@pytest.mark.parametrize("cmd", [
    r'grep -n "gh issue create\|az boards work-item create" plugins/dev-workflows/hooks/tracker-gate.py',
    'git commit -m "fix: the gate; gh issue create is stopped"',
    "git commit -F - <<'EOF'\nsubject\n\ndotnet run create-backlog.cs -- now\nEOF",
    "$m = @'\ngh issue create --title x\n'@; git commit -m $m",
])
def test_quoted_mentions_pass_the_hook(world, cmd):
    assert run_hook(world, cmd, tool="Bash") is None


@pytest.mark.parametrize("cmd", [
    'curl -X POST "https://dev.azure.com/o/p/_apis/wit/workitems/$Task?api-version=7.1"',
    "echo x; gh issue create --title t",
    'echo "a;b"; gh issue create --title "t"',
    "cat <<'EOF' > a.md\nnote\nEOF\ngh issue create --title t",
])
def test_creates_outside_quotes_are_still_direct(cmd):
    assert tg.classify(cmd) == [("direct", None)]


def test_a_run_after_a_here_string_that_writes_another_file_is_checked():
    cmd = ("$j = @'\n{\"items\": []}\n'@\nSet-Content other.json $j\n"
           '$env:AZDO_DRY_RUN = "false"; dotnet run "C:/s/create-backlog.cs" -- "in.json"')
    assert tg.classify(cmd) == [("ado", "in.json")]


def test_a_run_after_a_here_string_denies_an_incomplete_plan(world):
    path = _input(world, [_item("t9")])
    cmd = ("$j = @'\n{\"items\": []}\n'@\nSet-Content other.json $j\n" + _real(path))
    out = run_hook(world, cmd)
    assert "#12: item t9 is not named in the Task table" in out["permissionDecisionReason"]


# ---- Final fix wave: C. deny wording, CRLF continuation, install, project order -----

def test_run_deny_does_not_say_the_plan_is_not_complete(world):
    reason = run_hook(world, _real(_input(world, [_item("t1")], parent=None)))[
        "permissionDecisionReason"]
    assert "nothing was created" in reason
    assert "the plan is not complete" not in reason


def test_plan_deny_says_the_plan_is_not_complete(world):
    _ticket(world["tickets"] / "12-api-refresh.md", "open", "Touches #12 Spec-3.")
    reason = run_hook(world, _real(_input(world, [_item("t1")])))["permissionDecisionReason"]
    assert "nothing was created - the plan is not complete" in reason


def test_github_command_with_crlf_backtick_continuations_keeps_its_input(world):
    tables = world["rb"] / "gh-contoso-shop" / "task-tables"
    tables.mkdir(parents=True)
    (tables / "gh-12.md").write_text(FULL, encoding="utf-8")
    plan = {"owner": "Contoso", "repo": "shop", "parent": 12,
            "items": [{"key": "t1", "title": "x"}]}
    path = world["work"] / "gh.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    cmd = (f'python "C:/s/create_github_issues.py" `\r\n'
           f'  --input  "{path}" `\r\n'
           f'  --output "{world["work"] / "out.json"}"')
    assert tg.classify(cmd) == [("gh", str(path))]
    assert run_hook(world, cmd) is None


def test_install_keeps_other_hooks_in_a_mixed_gate_entry(tmp_path):
    (tmp_path / ".claude").mkdir()
    other_hook = {"type": "command", "command": "echo hi"}
    old_gate = {"type": "command", "command": "python old/tracker-gate.py"}
    dup = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python b/tracker-gate.py"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [other_hook, old_gate]}, dup]}}),
        encoding="utf-8")
    s = _install(tmp_path)
    pre = s["hooks"]["PreToolUse"]
    assert pre[0]["hooks"][0] == other_hook
    gate_hooks = [h for e in pre for h in e["hooks"] if "tracker-gate.py" in h["command"]]
    assert gate_hooks == [tg.user_entry()["hooks"][0]]


def test_command_org_beats_environment_org(world):
    (world["rb"] / "ado-cmd-orders").mkdir()
    (world["rb"] / "ado-env-orders").mkdir()
    path = _input(world, [_item("t1")])
    out = run_hook(world, '$env:AZDO_ORG = "Cmd"; ' + _real(path), extra_env={"AZDO_ORG": "Env"})
    assert "ado-cmd-" in out["permissionDecisionReason"]
    assert "ado-env-" not in out["permissionDecisionReason"]


def test_github_environment_owner_beats_input_owner(world):
    (world["rb"] / "gh-other-shop").mkdir()
    (world["rb"] / "gh-contoso-shop").mkdir()
    plan ={"owner": "Contoso", "repo": "shop", "parent": 12,
            "items": [{"key": "t1", "title": "x"}]}
    path = world["work"] / "gh.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    cmd = f'python "C:/s/create_github_issues.py" --input "{path}"'
    out = run_hook(world, cmd, extra_env={"GH_OWNER": "Other"})
    assert "gh-other-shop" in out["permissionDecisionReason"]


# ---- Final fix wave: D. the plugin hook falls back from python3 to python -----------

def test_plugin_hooks_json_runs_python3_then_python():
    path = os.path.join(os.path.dirname(HOOK), "hooks.json")
    with open(path, encoding="utf-8") as fh:
        entry = json.load(fh)["hooks"]["PreToolUse"][0]
    assert entry["hooks"][0]["command"] == (
        'python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/tracker-gate.py" 2>/dev/null'
        ' || python -I "${CLAUDE_PLUGIN_ROOT}/hooks/tracker-gate.py"')


# ---- Final fix wave: F. a Task cell may carry the created Task's id ----------------

def test_task_cells_with_ids_are_complete_and_keyed_by_the_backticks():
    t = ("| Line | What | Task | Waits on |\n|---|---|---|---|\n"
         "| AC-1 | a | `t1` #480 | |\n"
         "| AC-2 | b | `t1` `t3` #481 #482 | |\n")
    rows = tg.parse_task_table(t)
    assert tg.table_problems(rows) == []
    keys = tg.table_keys(rows)[0]
    assert {"t1", "t3"} <= keys
    assert not any("#" in k for k in keys)


# ---- ADR 0476: changes to existing tickets ------------------------------------------------

UPD = 'dotnet run --no-cache -p:UseAppHost=false "C:/s/update-ticket.cs" -- "C:/w/ops.json"'


@pytest.mark.parametrize("cmd", [
    UPD,
    '$env:AZDO_DRY_RUN = "false"; ' + UPD,
    "AZDO_DRY_RUN=false dotnet run update-ticket.cs -- ops.json",
])
def test_a_real_update_run_asks(cmd):
    assert tg.update_verdict(cmd)[0] == "ask"


@pytest.mark.parametrize("cmd", [
    '$env:AZDO_DRY_RUN = "true"; ' + UPD,
    "AZDO_DRY_RUN=true dotnet run update-ticket.cs -- ops.json",
    "git log --grep update-ticket.cs",
    'Get-Content "C:/s/update-ticket.cs"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/_apis/wit/workItems/406/updates?api-version=7.1"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments?$top=1"',
])
def test_reads_and_dry_runs_pass(cmd):
    assert tg.update_verdict(cmd) is None


@pytest.mark.parametrize("cmd", [
    "az boards work-item update --id 406 --fields System.Tags=x",
    "az boards work-item relation remove --id 406 --relation-type predecessor --target-id 460",
    'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1" -Body $b',
    'curl -X PATCH "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1" -d @p.json',
    'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments?api-version=7.1-preview.4" -Body $c',
    'az rest --method patch --url "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1"',
])
def test_direct_updates_are_denied(cmd):
    verdict, reason = tg.update_verdict(cmd)
    assert verdict == "deny" and "update-ticket.cs" in reason


def _ops_file(folder):
    (folder / "ops.json").write_text(json.dumps({"operations": [
        {"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked", "comment": "Unblocked: x."},
        {"ticket": 399, "rev": 12, "op": "add-tag", "tag": "Blocked"}]}), encoding="utf-8")


def test_the_ask_reason_lists_the_operations(tmp_path):
    # ADR 0476: the person approves the operations, not a script name
    _ops_file(tmp_path)
    verdict, reason = tg.update_verdict("dotnet run update-ticket.cs -- ops.json", str(tmp_path))
    assert verdict == "ask" and reason.startswith(tg.UPDATE_ASK)
    assert "Operations: remove-tag #430; add-tag #399." in reason


def test_an_unreadable_input_still_asks_with_the_fixed_text(tmp_path):
    assert tg.update_verdict("dotnet run update-ticket.cs -- missing.json", str(tmp_path)) == ("ask", tg.UPDATE_ASK)
    (tmp_path / "bad.json").write_text("not json", encoding="utf-8")
    assert tg.update_verdict("dotnet run update-ticket.cs -- bad.json", str(tmp_path)) == ("ask", tg.UPDATE_ASK)


def _hook(command, home):
    payload = {"tool_name": "PowerShell", "tool_input": {"command": command}, "cwd": str(home)}
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home))
    p = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(payload).encode("utf-8"),
                       capture_output=True, env=env)
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_the_hook_answers_ask_and_deny(tmp_path):
    out = _hook(UPD, tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"
    out = _hook("az boards work-item update --id 406 --state Closed", tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert _hook('$env:AZDO_DRY_RUN = "true"; ' + UPD, tmp_path) is None


def test_the_hook_reads_the_input_from_the_payload_cwd(tmp_path):
    _ops_file(tmp_path)
    out = _hook("dotnet run update-ticket.cs -- ops.json", tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"
    assert "remove-tag #430; add-tag #399" in out["hookSpecificOutput"]["permissionDecisionReason"]


# ---- ADR 0476 fix round 1: bypasses found by the reviewer's probe --------------------------

RUN = "dotnet run update-ticket.cs -- ops.json"


@pytest.mark.parametrize("cmd", [
    "$env:AZDO_DRY_RUN='true'; $env:AZDO_DRY_RUN='false'; " + RUN,
    "$env:AZDO_DRY_RUN='true'; [Environment]::SetEnvironmentVariable('AZDO_DRY_RUN','false'); " + RUN,
    "$env:AZDO_DRY_RUN='true'; Set-Item Env:AZDO_DRY_RUN 'false'; " + RUN,
    "$env:AZDO_DRY_RUN='true'; ${env:AZDO_DRY_RUN}='false'; " + RUN,
    "export AZDO_DRY_RUN=false; AZDO_DRY_RUN=true " + RUN + "; " + RUN,
    "AZDO_DRY_RUN=true " + RUN + " && " + RUN,
    "pwsh -c \"$env:AZDO_DRY_RUN='false'; " + RUN + "\"",
    'powershell -Command "' + RUN + '"',
    "bash -c 'AZDO_DRY_RUN=false " + RUN + "'",
    "$env:AZDO_DRY_RUN='false'; & \"C:\\Program Files\\dotnet\\dotnet.exe\" run update-ticket.cs -- ops.json",
    "dotnet update-ticket.cs -- ops.json",
    'dotnet run --file "C:\\s\\update-ticket.cs" -- ops.json',
    'dotnet run "C:\\s\\update-ticket.cs" -- "C:\\w\\ops.json"',
    'cmd /c "' + RUN + '"',
    'Write-Host "AZDO_DRY_RUN=true"; ' + RUN,
    "env AZDO_DRY_RUN=false " + RUN,
    "Start-Process dotnet -ArgumentList 'run','update-ticket.cs','--','ops.json' -Wait -NoNewWindow",
    "& " + RUN,
    "$env:AZDO_DRY_RUN='true'; dotnet run update-ticket.cs -e AZDO_DRY_RUN=false -- ops.json",
    RUN + "; $env:AZDO_DRY_RUN='true'",
])
def test_every_probe_bypass_asks(cmd):
    assert tg.update_verdict(cmd)[0] == "ask"


@pytest.mark.parametrize("cmd", [
    "AZDO_DRY_RUN=true " + RUN,
    "$env:AZDO_DRY_RUN='true'; " + RUN,
    '$env:AZDO_DRY_RUN="true"; ' + RUN,
    "$env:AZDO_DRY_RUN=true; " + RUN,
    "export AZDO_DRY_RUN=true; " + RUN,
])
def test_the_plain_dry_forms_give_no_decision(cmd):
    assert tg.update_verdict(cmd) is None


@pytest.mark.parametrize("cmd", [
    '$id=406; Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/$($id)?api-version=7.1" -Body $b',
    'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/${id}?api-version=7.1" -Body $b',
    '$u = "https://dev.azure.com/o/_apis/wit/workitems/" + $id + "?api-version=7.1"; Invoke-RestMethod -Method Patch -Uri $u -Body $b',
    'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/$id?api-version=7.1" -Body $b',
    "$p = @{Method='Patch'; Uri='https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1'; Body=$b}; Invoke-RestMethod @p",
    'Invoke-RestMethod -Method:Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/406" -Body $b',
    "az devops invoke --area wit --resource workItems --route-parameters id=406 --http-method PATCH --in-file p.json",
    'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/_apis/wit/`$batch?api-version=7.1" -Body $b',
    'Invoke-RestMethod -Method Delete -Uri "https://dev.azure.com/o/p/_apis/wit/workitems/406?api-version=7.1"',
    "az boards work-item delete --id 406 --yes",
    'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments/12?api-version=7.1-preview.4" -Body $c',
    "az.cmd boards work-item update --id 406 --state Closed",
    "python -c \"import requests; requests.patch('https://dev.azure.com/o/_apis/wit/workitems/406', json=b)\"",
    'pwsh -c "az boards work-item update --id 406 --state Closed"',
    'curl --request PATCH "https://dev.azure.com/o/_apis/wit/workitems/406"',
    'az rest --http-method PATCH --url "https://dev.azure.com/o/_apis/wit/workitems/406"',
])
def test_direct_changes_are_denied_whatever_the_spelling(cmd):
    assert tg.update_verdict(cmd)[0] == "deny"


@pytest.mark.parametrize("cmd", [
    'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/workitemsbatch?api-version=7.1" -Body $b',
    'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/wiql?api-version=7.1" -Body $q',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments"; Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/wiql?api-version=7.1" -Body $q',
    'curl -s "https://dev.azure.com/o/p/_apis/wit/workitems/406/comments"; curl -s -d @q.json "https://dev.azure.com/o/p/_apis/wit/wiql"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/_apis/wit/workitems/$id?api-version=7.1"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/_apis/wit/workitems/406"; gh api -X PATCH repos/o/r/pulls/5 -f title=x',
])
def test_reads_are_not_denied(cmd):
    assert tg.update_verdict(cmd) is None


def test_the_ask_reason_names_the_file_it_read(tmp_path):
    _ops_file(tmp_path)
    _, reason = tg.update_verdict(RUN, str(tmp_path))
    assert os.path.abspath(str(tmp_path / "ops.json")) in reason


@pytest.mark.parametrize("cmd", [
    "cd sub; " + RUN,
    "Set-Location sub; " + RUN,
    "pushd sub && " + RUN,
    "Set-Content ops.json '{}'; " + RUN,
    "echo x > ops.json; " + RUN,
    "Copy-Item other.json ops.json; " + RUN,
])
def test_a_folder_change_or_a_write_of_the_file_warns(tmp_path, cmd):
    _ops_file(tmp_path)
    verdict, reason = tg.update_verdict(cmd, str(tmp_path))
    assert verdict == "ask" and "read it before you answer" in reason
    assert "Operations:" not in reason


# ---- final fix wave F8: a git command describing the gate is not a direct update -----------

@pytest.mark.parametrize("cmd", [
    'git commit -m "fix(dev-workflows): deny -Method Patch to _apis/wit/workitems/ outside update-ticket.cs"',
    "git add -A; git commit -q -m 'the gate denies Invoke-RestMethod -Method Patch -Uri .../_apis/wit/workitems/406'",
    'git -C repo commit -m "curl -X PATCH https://dev.azure.com/o/_apis/wit/workitems/406"',
])
def test_a_git_command_that_names_a_direct_update_is_not_denied(cmd):
    assert tg.update_verdict(cmd) is None


def test_a_quoted_uri_on_a_direct_update_is_still_denied():
    cmd = 'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/p/_apis/wit/workitems/406?api-version=7.1"'
    assert tg.update_verdict(cmd)[0] == "deny"
    assert tg.update_verdict('git status; ' + cmd)[0] == "deny"


# ---- Review fix wave (ADR 0462) -----------------------------------------------------

GHS = "C:/s/create_github_issues.py"
WI = "_apis/wit/" + "workitems/$Task"


# 1. a create_github_issues.py command with no --input flag is not a run

@pytest.mark.parametrize("cmd", [
    f"python -m py_compile {GHS}",
    f"python -I {GHS} --help",
    f"uv run ruff check {GHS}",
    "python -m pytest plugins/github-backlog/scripts/test_create_github_issues.py -q",
])
def test_github_script_maintenance_is_not_a_run(cmd):
    assert tg.classify(cmd) == []


@pytest.mark.parametrize("cmd, path", [
    (f'python "{GHS}" --input=gh.json --output out.json', "gh.json"),
    (f'python "{GHS}" --inp gh.json --output out.json', "gh.json"),
    (f'python "{GHS}" --output out.json --input "C:/w/gh.json"', "C:/w/gh.json"),
])
def test_github_input_flag_forms_are_runs(cmd, path):
    assert tg.classify(cmd) == [("gh", path)]


# 2. a work item create URL counts only with an HTTP client as a command word

@pytest.mark.parametrize("cmd", [
    f"cat > notes.md <<'EOF'\nthe gate stops POST {WI}\nsee the pull requests.\nEOF",
    f'git commit -m "docs: curl to {WI} is denied"',
    f"echo 'Invoke-RestMethod {WI}'",
    f"python -m pytest -k {WI}",
])
def test_a_create_url_with_no_http_client_command_is_not_a_create(cmd):
    assert tg.classify(cmd) == []


@pytest.mark.parametrize("cmd", [
    f'$u = "https://dev.azure.com/o/p/{WI}?api-version=7.1"; $r = Invoke-RestMethod -Method Patch -Uri $u',
    f'curl.exe -X PATCH "https://dev.azure.com/o/p/{WI}"',
    f'az rest --method patch --url "https://dev.azure.com/o/p/{WI}"',
    f"python - <<'EOF'\nimport requests\nrequests.patch('https://dev.azure.com/o/p/{WI}')\nEOF",
])
def test_a_create_url_with_an_http_client_command_is_direct(cmd):
    assert tg.classify(cmd) == [("direct", None)]


# 5. an assignment inside quoted text is not an assignment

def test_a_quoted_dry_run_text_does_not_hide_a_real_run():
    cmd = 'echo "use AZDO_DRY_RUN=true first"; ' + ADO
    assert tg.classify(cmd) == [("ado", "C:/w/in.json")]


def test_assigned_ignores_text_in_quotes():
    assert tg.assigned('echo "AZDO_ORG=x"; $env:AZDO_ORG = "y"', "AZDO_ORG") == "y"
    assert tg.assigned("echo 'AZDO_ORG=x'", "AZDO_ORG") is None


def test_print_patch_is_not_a_real_run():
    assert tg.classify('$env:AZDO_PRINT_PATCH = "true"; ' + ADO) == []


# 6. an empty-marker Waits on cell waits on nothing

@pytest.mark.parametrize("mark", ["-", "\u2014", "\u2013", "none", "None", "n/a", "N/A"])
def test_an_empty_waits_on_marker_is_empty(mark):
    t = TABLE + f"| AC-3 | c | `t6` | {mark} |\n"
    assert tg.table_problems(tg.parse_task_table(t)) == []


# 7. a Touches range names every ticket in it

@pytest.mark.parametrize("touches", [
    "Touches #194-#197.", "Touches #194\u2013#197.", "Touches #194 - #197.", "Touches #194-197.",
])
def test_a_touches_range_names_every_ticket_in_it(tmp_path, touches):
    f = _ticket(tmp_path / "a.md", "open", touches)
    assert tg.open_decisions([f], 195) == ["a"]
    assert tg.open_decisions([f], 197) == ["a"]
    assert tg.open_decisions([f], 198) == []
    assert tg.open_decisions([f], 19) == []


# 8. quotes may span lines; a comment is quiet to the end of its line

@pytest.mark.parametrize("cmd", [
    'git commit -m "fix(gate): wording\n\ngh issue create is denied now"',
    "git commit -m 'subject\n\ndotnet run create-backlog.cs -- in.json'",
    'git commit -m "subject\r\n\r\npython create_github_issues.py --input a.json"',
    "git status  # then gh issue create --title x",
    "# gh issue create --title x\ngit status",
])
def test_multi_line_quotes_and_comments_are_quiet(cmd):
    assert tg.classify(cmd) == []


@pytest.mark.parametrize("cmd", [
    "git status # note\ngh issue create --title x",
    'echo "a\nb"\ngh issue create --title x',
    "echo a#b; gh issue create --title x",
    'echo "never closed\ngh issue create --title x',
])
def test_creates_after_a_comment_or_a_closed_quote_are_direct(cmd):
    assert tg.classify(cmd) == [("direct", None)]


def test_powershell_backslash_does_not_escape_a_quote():
    cmd = '$p = "C:\\tmp\\"; gh issue create --title "x"'
    assert tg.classify(cmd, shell="powershell") == [("direct", None)]


# 4. scope: only tracker projects with a folder in the runbook home, or an unknown one

@pytest.mark.parametrize("cmd, targets", [
    ("gh issue create --repo fabrikam/tools --title t", [("gh", "fabrikam", "tools")]),
    ("gh issue create --repo=github.com/fabrikam/tools", [("gh", "fabrikam", "tools")]),
    ("gh issue create -R 'fabrikam/tools' --title t", [("gh", "fabrikam", "tools")]),
    ("gh issue create --title t", [None]),
    ("gh issue create --repo $r --title t", [None]),
    ("az boards work-item create --org https://dev.azure.com/Contoso/ --project Orders",
     [("ado", "Contoso", "Orders")]),
    ("az boards work-item create --organization=https://contoso.visualstudio.com -p 'My Project'",
     [("ado", "contoso", "My Project")]),
    ("az boards work-item create --project Orders --type Task", [None]),
    (f"curl -X POST https://dev.azure.com/Contoso/My%20Project/{WI}",
     [("ado", "Contoso", "My Project")]),
    (f'curl -X POST "https://contoso.visualstudio.com/Orders/{WI}"', [("ado", "contoso", "Orders")]),
    (f'curl -X POST "https://dev.azure.com/$org/Orders/{WI}"', [None]),
    (f'$u = "{WI}"; Invoke-RestMethod -Method Patch -Uri $u', [None]),
])
def test_direct_targets(cmd, targets):
    assert tg.direct_targets(cmd) == targets


@pytest.mark.parametrize("cmd", [
    "gh issue create --help",
    "gh issue create -h",
    "az boards work-item create --help",
])
def test_help_of_a_create_command_is_not_a_create(cmd):
    assert tg.classify(cmd) == []
    assert tg.direct_targets(cmd) == []


def test_direct_create_on_a_repo_with_no_runbook_folder_passes(world):
    assert run_hook(world, "gh issue create --repo fabrikam/tools --title t --body b") is None


def test_direct_create_on_a_repo_with_a_runbook_folder_denies(world):
    (world["rb"] / "gh-contoso-shop").mkdir()
    reason = run_hook(world, "gh issue create -R Contoso/shop --title t")["permissionDecisionReason"]
    assert "gh-contoso-shop" in reason and "ADR 0456" in reason


def test_direct_create_with_no_target_denies_and_asks_for_one(world):
    reason = run_hook(world, "gh issue create --title t")["permissionDecisionReason"]
    assert "--repo" in reason and "ADR 0462" in reason


@pytest.mark.parametrize("cmd", [
    "az boards work-item create --org https://dev.azure.com/Contoso --project Orders --type Task",
    f'curl -X POST "https://dev.azure.com/Contoso/Orders/{WI}?api-version=7.1"',
    f'Invoke-RestMethod -Method Patch -Uri "https://contoso.visualstudio.com/Orders/{WI}"',
])
def test_ado_direct_creates_in_a_gated_project_deny(world, cmd):
    assert "ado-contoso-orders" in run_hook(world, cmd)["permissionDecisionReason"]


@pytest.mark.parametrize("cmd", [
    'az boards work-item create --org https://dev.azure.com/Fabrikam --project "Other Things"',
    f'curl -X POST "https://dev.azure.com/Fabrikam/Other%20Things/{WI}"',
])
def test_ado_direct_creates_elsewhere_pass(world, cmd):
    assert run_hook(world, cmd) is None


def test_a_project_name_with_spaces_maps_to_its_folder(world):
    (world["rb"] / "ado-fabrikam-other-things").mkdir()
    cmd = f'curl -X POST "https://dev.azure.com/Fabrikam/Other%20Things/{WI}"'
    assert "ado-fabrikam-other-things" in run_hook(world, cmd)["permissionDecisionReason"]


def test_one_gated_create_among_others_denies(world):
    (world["rb"] / "gh-contoso-shop").mkdir()
    cmd = "gh issue create -R fabrikam/tools --title a; gh issue create -R Contoso/shop --title b"
    assert "gh-contoso-shop" in run_hook(world, cmd)["permissionDecisionReason"]


def test_a_create_run_for_a_project_with_no_runbook_folder_passes(world):
    path = world["work"] / "fab.json"
    path.write_text(json.dumps({"org": "Fabrikam", "project": "X", "parent": {"id": 5},
                                "items": [_item("t9")]}), encoding="utf-8")
    assert run_hook(world, _real(str(path))) is None


def test_a_runbook_home_that_does_not_exist_denies(world):
    (world["home"] / ".claude" / "CLAUDE.md").write_text(
        f"Runbooks: {world['rb'] / 'missing'}\n", encoding="utf-8")
    reason = run_hook(world, "gh issue create -R fabrikam/tools --title t")[
        "permissionDecisionReason"]
    assert "does not exist" in reason


def test_a_direct_create_with_no_runbooks_line_denies(world):
    (world["home"] / ".claude" / "CLAUDE.md").write_text("x\n", encoding="utf-8")
    reason = run_hook(world, "gh issue create -R fabrikam/tools --title t")[
        "permissionDecisionReason"]
    assert "Runbooks:" in reason


def test_the_shell_of_the_tool_picks_the_escape_rule(world):
    out = run_hook(world, '$p = "C:\\tmp\\"; gh issue create --title "x"', tool="PowerShell")
    assert out["permissionDecision"] == "deny"


# 3. MCP creates are gated like direct creates

def _mcp(world, tool, tool_input):
    return run_hook(world, "", raw=json.dumps(
        {"tool_name": tool, "tool_input": tool_input, "cwd": str(world["work"])}))


@pytest.mark.parametrize("tool, tool_input", [
    ("mcp__plugin_github_github__issue_write",
     {"method": "create", "owner": "Contoso", "repo": "shop", "title": "t"}),
    ("mcp__plugin_github_github__issue_write", {"owner": "Contoso", "repo": "shop", "title": "t"}),
    ("mcp__github__create_issue", {"owner": "Contoso", "repo": "shop", "title": "t"}),
])
def test_mcp_github_create_in_a_gated_repo_denies(world, tool, tool_input):
    (world["rb"] / "gh-contoso-shop").mkdir()
    reason = _mcp(world, tool, tool_input)["permissionDecisionReason"]
    assert "gh-contoso-shop" in reason and "ADR 0456" in reason


def test_mcp_github_update_passes(world):
    (world["rb"] / "gh-contoso-shop").mkdir()
    assert _mcp(world, "mcp__plugin_github_github__issue_write",
                {"method": "update", "owner": "Contoso", "repo": "shop", "issue_number": 3}) is None


def test_mcp_github_create_elsewhere_passes(world):
    assert _mcp(world, "mcp__github__create_issue",
                {"owner": "fabrikam", "repo": "tools", "title": "t"}) is None


@pytest.mark.parametrize("tool", ["mcp__ado__wit_create_work_item",
                                  "mcp__ado__wit_add_child_work_items"])
def test_mcp_ado_create_in_a_gated_project_denies(world, tool):
    out = _mcp(world, tool, {"project": "Orders", "workItemType": "Task"})
    assert "ado-contoso-orders" in out["permissionDecisionReason"]


def test_mcp_ado_create_elsewhere_passes(world):
    assert _mcp(world, "mcp__ado__wit_create_work_item",
                {"project": "Other", "workItemType": "Task"}) is None


@pytest.mark.parametrize("tool_input", [{}, None, {"workItemType": "Task"}])
def test_mcp_create_with_no_target_denies(world, tool_input):
    out = _mcp(world, "mcp__ado__wit_create_work_item", tool_input)
    assert out["permissionDecision"] == "deny"


def test_another_mcp_tool_passes(world):
    assert _mcp(world, "mcp__github__get_issue", {"owner": "Contoso", "repo": "shop"}) is None


@pytest.mark.parametrize("name", [
    "Bash", "PowerShell", "mcp__plugin_github_github__issue_write", "mcp__github__create_issue",
    "mcp__ado__wit_create_work_item", "mcp__ado__wit_add_child_work_items",
])
def test_the_matcher_covers_the_gated_tools(name):
    assert re.fullmatch(tg.user_entry()["matcher"], name)


# ---- the order of the Tasks: En lines and the ## Tasks table (ADRs 0493, 0495, 0496) ----

def _order(text):
    return tg.order_problems(text, tg.parse_task_table(text))


def test_full_file_has_no_order_problems_and_its_lines_stop_at_the_tasks_heading():
    assert _order(FULL) == []
    assert [r[0] for r in tg.parse_task_table(FULL)][-1] == "En: none"
    assert tg.table_problems(tg.parse_task_table(FULL)) == []


def test_a_table_that_never_answers_the_enabling_question_is_a_problem():
    assert _order(TABLE + TASKS) == [
        "the Task table has no En-n line and no `En: none` line: name the work "
        "that must exist first, or say there is none (ADR 0495)"]


def test_an_en_line_with_a_task_answers_it():
    t = TABLE + "| En-1 | The shared table | `t0` | |\n" + TASKS + "| `t0` | Create the table | - |\n"
    assert _order(t) == []


def test_an_en_line_with_no_task_does_not_answer_it():
    t = TABLE + "| En-1 | The shared table | | |\n" + TASKS
    assert any("no En-n line" in p for p in _order(t))


def test_no_tasks_table_is_a_problem():
    assert _order(TABLE + EN_NONE) == [
        "the Task table file has no `## Tasks` table: every Task needs a row "
        "that says what it comes after (ADR 0496)"]


def test_an_empty_after_cell_is_not_decided_yet():
    t = FULL.replace("| `t1` | Load the codes | - |", "| `t1` | Load the codes | |")
    assert _order(t) == ["`t1` has no After cell: write `-` when it comes after nothing"]


def test_a_task_of_a_line_with_no_row_and_a_row_named_on_no_line():
    t = FULL.replace("| `t3` | The inactive rule | `t1` |\n", "") + "| `t9` | Extra | - |\n"
    assert _order(t) == ["`t3` has no row in ## Tasks", "`t9` in ## Tasks is named on no line",
                         "`t5` comes after `t3`, which has no row in ## Tasks"]


def test_an_env_line_key_needs_no_row():
    assert "`e1` has no row in ## Tasks" not in _order(FULL)


def test_a_cycle_and_a_self_reference_are_problems():
    t = FULL.replace("| `t1` | Load the codes | - |", "| `t1` | Load the codes | `t5` |")
    assert any(p.startswith("the After cells form a cycle: ") for p in _order(t))
    t = FULL.replace("| `t1` | Load the codes | - |", "| `t1` | Load the codes | `t1` |")
    assert "`t1` comes after itself" in _order(t)


def test_two_rows_for_one_task_and_a_malformed_row():
    t = FULL + "| `t1` | Again | - |\n| no key | x | - |\n"
    assert "`t1` has two rows in ## Tasks" in _order(t)
    assert any(p.startswith("malformed row:") for p in _order(t))


def test_create_run_of_the_tickets_own_tasks_is_denied_without_the_order(world):
    (world["tables"] / "ado-12.md").write_text(TABLE, encoding="utf-8")
    out = run_hook(world, _real(_input(world, [_item("t1")])))
    reason = out["permissionDecisionReason"]
    assert out["permissionDecision"] == "deny"
    assert "#12: the Task table has no En-n line" in reason
    assert "#12: the Task table file has no `## Tasks` table" in reason


def test_environment_story_run_is_not_asked_for_the_order(world):
    (world["tables"] / "ado-12.md").write_text(TABLE, encoding="utf-8")
    path = _input(world, [_item("s1", typ="User Story", source=12), _item("e1", source=12)],
                  parent=None)
    assert run_hook(world, _real(path)) is None
