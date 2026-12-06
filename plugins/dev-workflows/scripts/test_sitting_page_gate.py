"""Tests for the Sitting page gate PreToolUse hook (ADR 0473).

Unit tests load hooks/sitting-page-gate.py as a module; the subprocess tests drive it as
the harness does: the payload as UTF-8 bytes on stdin.
"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.normpath(os.path.join(HERE, "..", "hooks"))
HOOK = os.path.join(HOOKS, "sitting-page-gate.py")
TEMPLATE = os.path.normpath(os.path.join(HERE, "..", "skills", "learn-the-business", "references", "sitting-page.html"))

_spec = importlib.util.spec_from_file_location("sitting_page_gate", HOOK)
gate_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate_mod)

sys.path.insert(0, HERE)
from test_sitting_page import make_home  # noqa: E402  the same made-up home as the check's tests

SLUG = "f7d4358f-cd1e-457e-aa6b-aefcf990cc7a"
TOOL = "mcp__claude-artifacts__"


def template():
    with open(TEMPLATE, encoding="utf-8") as fh:
        return fh.read()


def broken():
    return template().replace('"quote": "assignTo: caseOwner"', '"quote": "assignTo: admin"')


def run_gate(payload, home):
    return gate_mod.gate(payload, home, here=HOOKS)


def test_another_tool_passes(tmp_path):
    assert run_gate({"tool_name": "Bash", "tool_input": {"command": "ls"}}, make_home(tmp_path)) is None


def test_a_page_with_no_sitting_block_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": "<!DOCTYPE html><p>hi</p>"}}
    assert run_gate(p, make_home(tmp_path)) is None


def test_a_good_sitting_page_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    assert run_gate(p, make_home(tmp_path)) is None


def test_a_failing_publish_version_is_denied_with_the_reasons(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": broken()}}
    reason = run_gate(p, make_home(tmp_path))
    assert reason and "ADR 0473" in reason and "f1 ②" in reason and "assignTo: admin" in reason


def test_a_failing_publish_files_is_denied(tmp_path):
    f = tmp_path / "page.html"
    f.write_text(broken(), encoding="utf-8")
    p = {"tool_name": TOOL + "publish_files", "tool_input": {"files": [{"as": "index.html", "path": str(f)}]}}
    assert "f1 ②" in run_gate(p, make_home(tmp_path))


def test_publish_files_with_no_readable_index_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_files", "tool_input": {"files": [{"as": "index.html", "uri": "x"}]}}
    assert run_gate(p, make_home(tmp_path)) is None


NOTE_ROW = ("| 2026-12-06 | flow รายงานสายค้าง | process | half | หายไปหนึ่งเดือน | x | cited | "
            "https://claude.ai/artifact/XbyQ " + SLUG + " |\n")


def note_with_row(home):
    path = os.path.join(home, ".claude", "learn-the-business", "example-overdue-callbacks.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    text = text.replace("|---|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|---|\n" + NOTE_ROW)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def test_page_slugs_reads_only_the_page_column():
    text = ("| date | part | page |\n|---|---|---|\n| d | a 11111111-2222-3333-4444-555555555555 | " + SLUG + " |\n"
            "\nfree text 99999999-2222-3333-4444-555555555555\n")
    assert gate_mod.page_slugs(text) == {SLUG}


def test_edit_version_on_a_sitting_page_is_denied(tmp_path):
    home = make_home(tmp_path)
    note_with_row(home)
    p = {"tool_name": TOOL + "edit_version", "tool_input": {"slug": SLUG.upper(), "edits": []}}
    reason = run_gate(p, home)
    assert reason and "whole page" in reason


def test_edit_version_on_another_artifact_passes(tmp_path):
    home = make_home(tmp_path)
    note_with_row(home)
    p = {"tool_name": TOOL + "edit_version", "tool_input": {"slug": "00000000-0000-0000-0000-000000000000", "edits": []}}
    assert run_gate(p, home) is None


def test_a_missing_check_script_denies(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    reason = gate_mod.gate(p, make_home(tmp_path), here=str(tmp_path))
    assert reason and "install-sitting-page-gate.ps1" in reason


def hook(stdin_bytes, home):
    env = dict(os.environ, USERPROFILE=home, HOME=home, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-I", HOOK], input=stdin_bytes, capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8")


def test_the_hook_denies_on_stdout_and_exits_0(tmp_path):
    home = make_home(tmp_path)
    payload = {"tool_name": TOOL + "publish_version", "tool_input": {"content": broken()}, "cwd": str(tmp_path)}
    code, out = hook(json.dumps(payload).encode("utf-8"), home)
    assert code == 0
    d = json.loads(out)["hookSpecificOutput"]
    assert d["hookEventName"] == "PreToolUse" and d["permissionDecision"] == "deny" and "f1 ②" in d["permissionDecisionReason"]


def test_the_hook_is_silent_on_a_good_page(tmp_path):
    home = make_home(tmp_path)
    payload = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    assert hook(json.dumps(payload).encode("utf-8"), home) == (0, "")


def test_the_hook_fails_closed_on_no_payload(tmp_path):
    code, out = hook(b"", make_home(tmp_path))
    assert code == 0 and json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"
