"""Tests of the my-work gate Stop hook (ADR 0475)."""
import datetime, json, os, pathlib, subprocess, sys, time
import pytest

HOOKS = pathlib.Path(__file__).resolve().parent.parent / "hooks"
GATE = HOOKS / "my-work-gate.py"


def transcript(tmp_path, day=None, run_board=True, name="t.jsonl", timestamp=None):
    """A turn: the typed prompt, then (run_board) the --full run whose result prints `day folder: <day>`;
    with day=None the result has no `day folder:` line at all."""
    lines = [{"type": "user", "uuid": "u1", "message": {"role": "user", "content": "what do I work on?"}}]
    if timestamp:
        lines[0]["timestamp"] = timestamp
    if run_board:
        text = "... table ...\n" + (f"  day folder: {day}\n" if day is not None else "")
        lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "PowerShell",
                      "input": {"command": "$env:UseAppHost='false'; dotnet run my-work.cs -- --full"}}]}})
        lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
                      "content": [{"type": "text", "text": text}]}]}})
    p = tmp_path / name
    p.write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
    return p


def append(t, entry):
    t.write_text(t.read_text(encoding="utf-8") + "\n" + json.dumps(entry), encoding="utf-8")


def run_gate(tmp_path, t, temp=None):
    # the state file is named explicitly: TMPDIR / TEMP differences cannot share it between runs
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    # the temp folder my-work.cs writes day folders under (the gate's fallback looks there)
    temp = str(temp or tmp_path / "empty-temp")
    env.update(TMPDIR=temp, TEMP=temp, TMP=temp)
    payload = {"session_id": "s1", "transcript_path": str(t), "hook_event_name": "Stop", "stop_hook_active": False}
    p = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(payload).encode(), capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_a_turn_without_the_full_board_is_not_checked(tmp_path):
    assert run_gate(tmp_path, transcript(tmp_path, run_board=False)) is None


def test_an_incomplete_record_blocks_the_turn(tmp_path):
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text(json.dumps({"projects": [], "tickets": []}), encoding="utf-8")
    out = run_gate(tmp_path, transcript(tmp_path, day))
    assert out["decision"] == "block" and "no findings.json" in out["reason"]


NO_DAY_LINE = ("my-work gate: the --full run printed no day folder line (the board run failed or its output "
               "was cut); the turn was not checked.")


def test_a_missing_day_folder_line_warns_and_does_not_block(tmp_path):
    # the --full run's result has no `day folder:` line at all, and no board was written in this turn
    out = run_gate(tmp_path, transcript(tmp_path, day=None))
    assert out == {"systemMessage": NO_DAY_LINE}


def _iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def test_a_missing_day_folder_line_falls_back_to_todays_board_written_in_this_turn(tmp_path):
    temp = tmp_path / "temp"
    today = datetime.date.today().isoformat()
    day = temp / "my-work" / "fixture-org" / today
    (day / "raw").mkdir(parents=True)
    bj = day / "raw" / "board.json"
    bj.write_text(json.dumps({"projects": [], "tickets": []}), encoding="utf-8")
    now = time.time()
    t = transcript(tmp_path, day=None, timestamp=_iso(now - 60))
    os.utime(bj, (now - 120, now - 120))         # written before the turn: not this turn's board
    assert run_gate(tmp_path, t, temp) == {"systemMessage": NO_DAY_LINE}
    os.utime(bj, (now, now))                     # written in this turn: its day folder is checked
    out = run_gate(tmp_path, t, temp)
    assert out["decision"] == "block" and "no findings.json" in out["reason"]


def test_a_transcript_without_my_work_cs_is_not_read(tmp_path):
    # fast path: no `my-work.cs` bytes in the transcript, so the checker is not even loaded
    import shutil
    hd = tmp_path / "lonely" / "hooks"
    hd.mkdir(parents=True)
    shutil.copyfile(GATE, hd / "my-work-gate.py")
    t = transcript(tmp_path, run_board=False)
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    p = subprocess.run([sys.executable, "-I", str(hd / "my-work-gate.py")],
                       input=json.dumps({"transcript_path": str(t)}).encode(), capture_output=True, env=env)
    assert p.returncode == 0 and p.stdout.strip() == b""


def test_a_complete_record_lets_the_turn_end(tmp_path):
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from test_check_my_work import make_day
    day = make_day(tmp_path)
    kb = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"]
    tr = transcript(tmp_path, day)
    append(tr, {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r1", "name": "Read",
                "input": {"file_path": kb + "/wiki/a.md"}}]}})
    assert run_gate(tmp_path, tr) is None


def test_after_three_blocks_the_turn_may_end_with_a_warning(tmp_path):
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text("{}", encoding="utf-8")
    t = transcript(tmp_path, day)
    assert [run_gate(tmp_path, t)["decision"] for _ in range(3)] == ["block"] * 3
    out = run_gate(tmp_path, t)
    assert "decision" not in out and "my-work gate" in out["systemMessage"]


def test_stop_hook_feedback_does_not_start_a_new_turn(tmp_path):
    # Task 1 probe: each block comes back as a user entry with string content and isMeta true.
    # Read as a typed prompt, it would hide the --full run and reset the three-block count.
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text("{}", encoding="utf-8")
    t = transcript(tmp_path, day)
    for i in range(3):
        out = run_gate(tmp_path, t)
        assert out["decision"] == "block"
        append(t, {"type": "user", "isMeta": True, "hookText": True, "uuid": f"f{i}",
                   "message": {"role": "user", "content": "Stop hook feedback:\n" + out["reason"]}})
    out = run_gate(tmp_path, t)
    assert "decision" not in out and "my-work gate" in out["systemMessage"]


def test_a_crashing_checker_blocks_with_the_exception_named(tmp_path):
    # a copy of the gate with a stub checker beside it (the folder beside the hook wins): check() raises
    import shutil
    hd = tmp_path / "hooks"
    hd.mkdir()
    shutil.copyfile(GATE, hd / "my-work-gate.py")
    real = (pathlib.Path(__file__).parent / "check_my_work.py").read_text(encoding="utf-8")
    stub = "\n\ndef check(day, transcript=None):\n    raise KeyError('boom')\n"
    (hd / "check_my_work.py").write_text(real + stub, encoding="utf-8")
    t = transcript(tmp_path, tmp_path / "day")
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    payload = {"session_id": "s1", "transcript_path": str(t)}
    p = subprocess.run([sys.executable, "-I", str(hd / "my-work-gate.py")], input=json.dumps(payload).encode(),
                       capture_output=True, env=env)
    out = json.loads(p.stdout)
    assert out["decision"] == "block" and "KeyError" in out["reason"] and "boom" in out["reason"]


def test_a_gate_without_its_checker_warns_and_does_not_block(tmp_path):
    import shutil
    hd = tmp_path / "lonely" / "hooks"
    hd.mkdir(parents=True)
    shutil.copyfile(GATE, hd / "my-work-gate.py")
    t = transcript(tmp_path, tmp_path / "day")
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    p = subprocess.run([sys.executable, "-I", str(hd / "my-work-gate.py")],
                       input=json.dumps({"transcript_path": str(t)}).encode(), capture_output=True, env=env)
    out = json.loads(p.stdout)
    assert "decision" not in out and "my-work gate failed" in out["systemMessage"]


def test_install_adds_one_stop_entry_and_copies_both_files(tmp_path):
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    for _ in range(2):
        subprocess.run([sys.executable, "-I", str(GATE), "--install"], check=True, capture_output=True, env=env)
    s = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    entries = [e for e in s["hooks"]["Stop"] if any("my-work-gate.py" in h["command"] for h in e["hooks"])]
    assert len(entries) == 1
    assert (tmp_path / ".claude" / "hooks" / "my-work-gate.py").exists()
    assert (tmp_path / ".claude" / "hooks" / "check_my_work.py").exists()


def test_plugin_hooks_json_registers_the_gate_on_stop():
    hooks = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert "my-work-gate.py" in hooks["Stop"][0]["hooks"][0]["command"]


def bad_day(tmp_path, name="day"):
    day = tmp_path / name
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text("{}", encoding="utf-8")
    return day


def run_gate_for(tmp_path, t, session):
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    payload = {"session_id": session, "transcript_path": str(t)}
    p = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(payload).encode(), capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_two_sessions_failing_together_are_each_released_after_their_own_three_blocks(tmp_path):
    day = bad_day(tmp_path)
    ta = transcript(tmp_path, day, name="a.jsonl")
    tb = transcript(tmp_path, day, name="b.jsonl")
    for _ in range(3):
        assert run_gate_for(tmp_path, ta, "A")["decision"] == "block"
        assert run_gate_for(tmp_path, tb, "B")["decision"] == "block"
    assert "decision" not in run_gate_for(tmp_path, ta, "A")
    assert "decision" not in run_gate_for(tmp_path, tb, "B")


def test_a_new_typed_prompt_after_a_release_is_blocked_again(tmp_path):
    day = bad_day(tmp_path)
    t = transcript(tmp_path, day)
    for _ in range(3):
        assert run_gate(tmp_path, t)["decision"] == "block"
    assert "decision" not in run_gate(tmp_path, t)
    append(t, {"type": "user", "uuid": "u2", "message": {"role": "user", "content": "again"}})
    append(t, {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b2", "name": "PowerShell",
              "input": {"command": "dotnet run my-work.cs -- --full"}}]}})
    append(t, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b2",
              "content": [{"type": "text", "text": f"day folder: {day}\n"}]}]}})
    assert run_gate(tmp_path, t)["decision"] == "block"


@pytest.mark.parametrize("cmd", [
    "grep -n -- '--full' plugins/ado-backlog/scripts/my-work.cs",
    "git log --oneline --full-history -- plugins/ado-backlog/scripts/my-work.cs",
])
def test_a_command_that_only_names_the_script_is_not_a_board_run(tmp_path, cmd):
    t = transcript(tmp_path, run_board=False)
    append(t, {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "g1", "name": "Bash",
              "input": {"command": cmd}}]}})
    assert run_gate(tmp_path, t) is None


def test_install_keeps_other_hooks_and_is_idempotent(tmp_path):
    (tmp_path / ".claude").mkdir()
    other = {"type": "command", "command": "other-stop-hook"}
    pre = {"matcher": "Bash", "hooks": [{"type": "command", "command": "pre-hook"}]}
    old_gate = {"type": "command", "command": "python old/my-work-gate.py"}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"hooks": {"Stop": [{"hooks": [other, old_gate]}], "PreToolUse": [pre]}}), encoding="utf-8")
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    outs = []
    for _ in range(2):
        subprocess.run([sys.executable, "-I", str(GATE), "--install"], check=True, capture_output=True, env=env)
        outs.append((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert outs[0] == outs[1]
    s = json.loads(outs[1])
    assert s["hooks"]["PreToolUse"] == [pre]
    stop_hooks = [h for e in s["hooks"]["Stop"] for h in e["hooks"]]
    assert other in stop_hooks and old_gate not in stop_hooks
    assert sum("my-work-gate.py" in h["command"] for h in stop_hooks) == 1
