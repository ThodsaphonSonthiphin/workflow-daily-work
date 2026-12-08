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


# ---- Task 5: install --------------------------------------------------------------

def _install(home):
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-I", HOOK, "--install"], capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))


def _entries(settings):
    return [e for e in settings["hooks"]["PreToolUse"] if gate_mod.is_gate_entry(e)]


def test_install_copies_the_hook_and_the_check_and_adds_one_entry(tmp_path):
    (tmp_path / ".claude").mkdir()
    s = _install(tmp_path)
    assert (tmp_path / ".claude" / "hooks" / "sitting-page-gate.py").exists()
    assert (tmp_path / ".claude" / "hooks" / "check-sitting-page.py").exists()
    assert _entries(s) == [gate_mod.user_entry()]
    hook = gate_mod.user_entry()["hooks"][0]
    assert gate_mod.user_entry()["matcher"] == "mcp__.*__(publish_version|publish_files|edit_version)"
    assert hook["command"] == 'python -I "$env:USERPROFILE\\.claude\\hooks\\sitting-page-gate.py"'
    assert hook["onFailure"] == "block" and hook["shell"] == "powershell" and hook["timeout"] == 30


def test_install_twice_keeps_one_entry_and_the_tracker_gate(tmp_path):
    (tmp_path / ".claude").mkdir()
    tracker = {"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": "python -I tracker-gate.py"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"permissions": {"defaultMode": "auto"}, "hooks": {"PreToolUse": [tracker]}}), encoding="utf-8")
    _install(tmp_path)
    s = _install(tmp_path)
    assert s["permissions"] == {"defaultMode": "auto"}
    assert s["hooks"]["PreToolUse"][0] == tracker
    assert len(_entries(s)) == 1
    assert (tmp_path / ".claude" / "settings.json.bak-sitting-page-gate").exists()


def test_the_installed_copy_finds_its_check(tmp_path):
    (tmp_path / ".claude").mkdir()
    _install(tmp_path)
    installed = tmp_path / ".claude" / "hooks"
    assert gate_mod.find_check(str(installed)) == os.path.normpath(str(installed / "check-sitting-page.py"))


def test_plugin_hooks_json_registers_both_gates():
    with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as fh:
        pre = json.load(fh)["hooks"]["PreToolUse"]
    tspec = importlib.util.spec_from_file_location("tracker_gate", os.path.join(HOOKS, "tracker-gate.py"))
    tracker = importlib.util.module_from_spec(tspec)
    tspec.loader.exec_module(tracker)
    assert pre[0]["matcher"] == tracker.MATCHER  # the tracker gate's entry stays first (ADR 0462 widened it)
    entry = next(e for e in pre if e["matcher"] == gate_mod.MATCHER)
    h = entry["hooks"][0]
    assert h["command"] == ('python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py" 2>/dev/null || '
                            'python -I "${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py"')
    assert h["onFailure"] == "block" and h["timeout"] == 30


def test_the_install_script_and_the_sync_step_exist():
    root = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
    with open(os.path.join(root, "scripts", "install-sitting-page-gate.ps1"), encoding="utf-8") as fh:
        ps1 = fh.read()
    assert "sitting-page-gate.py" in ps1 and "--install" in ps1
    with open(os.path.join(root, "scripts", "sync-personal-skills.ps1"), encoding="utf-8") as fh:
        sync = fh.read()
    assert "install-sitting-page-gate.ps1" in sync


def test_a_sitting_id_in_any_attribute_order_or_quotes_reaches_the_check(tmp_path):
    home = make_home(tmp_path)
    for tag in ('<script id="sitting" type="application/json">{}</script>',
                "<script type='application/json' id='sitting'>{}</script>"):
        p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": "<!DOCTYPE html>" + tag}}
        reason = run_gate(p, home)
        assert reason and "no sitting block" in reason
