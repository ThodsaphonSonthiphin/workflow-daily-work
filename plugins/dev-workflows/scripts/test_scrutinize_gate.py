"""Tests of the scrutinize gate and its record writer (ADRs 0488 to 0490, D-059, D-062 to D-064)."""
import copy, json, os, pathlib, subprocess, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "scrutinize-gate.py"
RECORD = ROOT / "scripts" / "review_record.py"
CMD = "<command-message>scrutinize</command-message>\n<command-name>/scrutinize</command-name>"
REPORT = "Simpler way: reuse the existing filter; not better, it drops the last day.\nVerdict: fix-then-ship"

GOOD = {
    "target": "the date filter",
    "goal": "list orders between two days",
    "simpler": [{"way": "reuse the existing filter", "better": False, "why": "it drops the last day"}],
    "trace": [{"path": "list_orders -> in_range", "evidence": [{"file": "shop/orders.py:12"}]}],
    "claims": [{"claim": "both days are included", "result": "does-not-hold",
                "evidence": [{"command": "python -m pytest tests/test_filter.py"}]}],
    "findings": [{"weight": "major", "finding": "the last day is dropped", "evidence": [{"file": "shop/orders.py:14"}]}],
    "verdict": "fix-then-ship",
    "reason": "the last day is dropped",
}


def record(**changes):
    r = copy.deepcopy(GOOD)
    r.update(changes)
    return r


def typed(text, uuid="u"):
    return {"type": "user", "uuid": uuid, "message": {"role": "user", "content": text}}


def notification(text="<task-notification>done</task-notification>"):
    return {"type": "user", "uuid": "n", "origin": {"kind": "task-notification"}, "message": {"content": text}}


def use(i, name, inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}


def result(i, text, error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": error,
                                                     "content": [{"type": "text", "text": text}]}]}}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


LOAD = use("s1", "Skill", {"skill": "dev-workflows:scrutinize"})
READ = [use("f1", "Read", {"file_path": "C:\\x\\shop\\orders.py"}), result("f1", "12 def list_orders")]
TEST = [use("t1", "Bash", {"command": "cd x &&  python -m pytest tests/test_filter.py -q"}), result("t1", "Exit code 1\n1 failed", True)]


def write(tmp_path, rec=None, args=None):
    env = dict(os.environ, TMPDIR=str(tmp_path), TEMP=str(tmp_path), TMP=str(tmp_path), USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    if args is None:
        src = tmp_path / "input.json"
        src.write_text(json.dumps(rec), encoding="utf-8")
        args = ["--input", str(src)]
    p = subprocess.run([sys.executable, "-I", str(RECORD), *args], capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return p.stdout.decode("utf-8")


def rec_run(tmp_path, rec=None, args=None, i="r1"):
    return [use(i, "Bash", {"command": 'python -I "x/scripts/review_record.py" --input input.json'}),
            result(i, write(tmp_path, rec or GOOD, args))]


def run(tmp_path, entries, event="Stop", agent=None, background=(), **payload):
    main = tmp_path / "sess.jsonl"
    target = main
    if agent:
        target = tmp_path / "sess" / "subagents" / f"agent-{agent}.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not main.exists():
            main.write_text("", encoding="utf-8")
    target.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
    p = {"session_id": "sess", "transcript_path": str(main), "hook_event_name": event, "background_tasks": list(background), **payload}
    if agent:
        p["agent_id"] = agent
        if event == "SubagentStop":
            p["agent_transcript_path"] = str(target)
    env = dict(os.environ, SCRUTINIZE_GATE_STATE=str(tmp_path / "state"))
    r = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(p).encode(), capture_output=True, env=env)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def good(tmp_path, rec=None, report=REPORT, start=CMD):
    return [typed(start), *READ, *TEST, *rec_run(tmp_path, rec), say(report)]


def held(out, *words):
    assert out and out.get("decision") == "block", out
    for w in words:
        assert w in out["reason"], out["reason"]


# ---- when the gate acts

def test_a_turn_without_scrutinize_is_not_checked(tmp_path):
    assert run(tmp_path, [typed("hello"), say("scrutinize is a skill; verdict: ship")]) is None


def test_scrutinize_dispatch_is_not_checked(tmp_path):
    assert run(tmp_path, [typed("go"), use("s", "Skill", {"skill": "scrutinize-dispatch"}), say("Ready to merge")]) is None


def test_a_complete_review_ends(tmp_path):
    assert run(tmp_path, good(tmp_path)) is None


def test_no_record_is_held_for_the_command_and_for_the_skill_tool(tmp_path):
    held(run(tmp_path, [typed(CMD), say(REPORT)]), "no review record")
    held(run(tmp_path, [typed("review it"), LOAD, say(REPORT)]), "no review record")


def test_a_turn_that_waits_for_background_work_ends(tmp_path):
    turn = [typed(CMD), *READ, say("the tests still run; the report comes after them")]
    bg = [{"id": "b1", "type": "shell", "status": "running"}]
    assert run(tmp_path, turn, background=bg) is None
    held(run(tmp_path, turn + [notification(), say(REPORT)]), "no review record")


def test_background_work_does_not_hide_a_finished_report(tmp_path):
    held(run(tmp_path, [typed(CMD), say(REPORT)], background=[{"id": "b1", "type": "shell", "status": "running"}]), "no review record")


def test_the_persons_next_subject_is_not_held(tmp_path):
    turn = [typed(CMD), *READ, typed("[Request interrupted by user]"), typed("leave it, rename the file"), say("renamed")]
    assert run(tmp_path, turn) is None


def test_a_report_given_in_a_later_turn_is_checked(tmp_path):
    turn = [typed(CMD), *READ, typed("continue"), say(REPORT)]
    held(run(tmp_path, turn), "no review record")


def test_a_second_scrutinize_needs_its_own_record(tmp_path):
    held(run(tmp_path, good(tmp_path) + [typed("fix all"), say("fixed"), typed(CMD), say(REPORT)]), "no review record")


def test_a_no_review_record_with_a_reason_ends(tmp_path):
    out = rec_run(tmp_path, args=["--no-review", "the goal of the plan is not stated; asked the person"])
    assert run(tmp_path, [typed(CMD), *out, say("What is the goal?")]) is None


def test_a_command_that_only_names_the_writer_is_not_a_record_run(tmp_path):
    look = [use("g", "Bash", {"command": "cat x/a.py x/scripts/review_record.py"}), result("g", "def main(argv):")]
    assert run(tmp_path, [typed(CMD), *READ, *TEST, *rec_run(tmp_path), *look, say(REPORT)]) is None
    held(run(tmp_path, [typed(CMD), *look, say(REPORT)]), "no review record")


def test_a_record_run_that_failed_is_held(tmp_path):
    bad = [use("r", "Bash", {"command": 'python -I "x/review_record.py" --input input.json'}), result("r", "Exit code 1\nTraceback", True)]
    held(run(tmp_path, [typed(CMD), *bad, say(REPORT)]), "it failed")


# ---- the record

@pytest.mark.parametrize("change, word", [
    ({"goal": ""}, "goal"),
    ({"simpler": []}, "simpler way"),
    ({"simpler": [{"way": "do nothing", "better": False, "why": ""}]}, "why"),
    ({"trace": []}, "trace"),
    ({"trace": [{"path": "a -> b", "evidence": []}]}, "evidence"),
    ({"claims": []}, "claim"),
    ({"claims": [{"claim": "c", "result": "maybe", "evidence": [{"file": "shop/orders.py:1"}]}]}, "result"),
    ({"claims": [{"claim": "c", "result": "holds", "evidence": []}]}, "evidence"),
    ({"claims": [{"claim": "c", "result": "not-checked"}]}, "reason"),
    ({"findings": [{"weight": "big", "finding": "x"}]}, "weight"),
    ({"findings": None}, "findings"),
    ({"verdict": "lgtm"}, "verdict"),
])
def test_a_missing_part_is_held_and_named_by_the_writer(tmp_path, change, word):
    held(run(tmp_path, good(tmp_path, record(**change))), word)
    out = write(tmp_path, record(**change))
    assert "the gate will refuse" in out and word in out


def test_the_writer_accepts_a_good_record_and_says_the_gate_is_not_installed(tmp_path):
    out = write(tmp_path, GOOD)
    assert "review record:" in out and "the gate will refuse" not in out and "not checked by the gate" in out


# ---- the evidence

def test_a_file_that_was_never_opened_is_held(tmp_path):
    turn = [typed(CMD), *TEST, *rec_run(tmp_path), say(REPORT)]
    held(run(tmp_path, turn), "orders.py")


def test_a_file_only_listed_is_not_opened(tmp_path):
    for cmd in ("git diff --stat main", "cd x && ls shop | head"):
        turn = [typed(CMD), use("l", "Bash", {"command": cmd}), result("l", "shop/orders.py | 4 +-"), *TEST, *rec_run(tmp_path), say(REPORT)]
        held(run(tmp_path, turn), "orders.py")


def test_a_file_shown_by_a_diff_or_in_an_earlier_turn_counts(tmp_path):
    diff = [use("d", "Bash", {"command": "git diff main"}), result("d", "+++ b/shop/orders.py\n+x")]
    assert run(tmp_path, [typed("show it"), *diff, *TEST, typed(CMD), *rec_run(tmp_path), say(REPORT)]) is None


def test_a_read_that_failed_or_only_the_record_file_does_not_count(tmp_path):
    bad = [use("f", "Read", {"file_path": "shop/orders.py"}), result("f", "File does not exist.", True)]
    w = [use("w", "Write", {"file_path": "input.json", "content": json.dumps(GOOD)}), result("w", "ok")]
    held(run(tmp_path, [typed(CMD), *bad, *w, *TEST, *rec_run(tmp_path), say(REPORT)]), "orders.py")


def test_a_command_that_was_never_run_is_held(tmp_path):
    held(run(tmp_path, [typed(CMD), *READ, *rec_run(tmp_path), say(REPORT)]), "pytest")


def test_a_command_with_its_result_added_is_held_and_told_how_to_write_it(tmp_path):
    claim = {"claim": "both days are included", "result": "does-not-hold",
             "evidence": [{"command": "python -m pytest tests/test_filter.py -q -> 1 failed"}]}
    held(run(tmp_path, good(tmp_path, record(claims=[claim]))), "was never run", "the command only, copied as it was run")


def test_a_quote_must_be_in_the_conversation(tmp_path):
    def rec(q):
        return record(trace=[{"path": "step 2 of the plan", "evidence": [{"quote": q}]}])
    plan = [typed("The plan: we copy every order into the new table first"), say("ok")]
    assert run(tmp_path, plan + good(tmp_path, rec("copy every order  into the new table"))) is None
    held(run(tmp_path, plan + good(tmp_path, rec("delete the old table afterwards"))), "delete the old table")


def test_a_page_must_have_been_opened_or_shown(tmp_path):
    r = record(trace=[{"path": "docs", "evidence": [{"page": "https://example.com/doc"}]}])
    held(run(tmp_path, good(tmp_path, r)), "example.com/doc")
    f = [use("p", "WebFetch", {"url": "https://example.com/doc/"}), result("p", "text")]
    assert run(tmp_path, [typed(CMD), *f, *READ, *TEST, *rec_run(tmp_path, r), say(REPORT)]) is None


def test_a_file_opened_by_a_subagent_counts_for_the_main_review(tmp_path):
    d = tmp_path / "sess" / "subagents"
    d.mkdir(parents=True)
    (d / "agent-a1.jsonl").write_text("\n".join(json.dumps(e) for e in [typed("area"), *READ, *TEST]), encoding="utf-8")
    assert run(tmp_path, [typed(CMD), *rec_run(tmp_path), say(REPORT)]) is None


def test_step_one_may_be_waived_only_in_the_persons_words(tmp_path):
    r = record(simpler=[], scopeWaived="don't question scope")
    rep = "Verdict: fix-then-ship"
    held(run(tmp_path, good(tmp_path, r, rep)), "don't question scope")
    assert run(tmp_path, good(tmp_path, r, rep, start=CMD + "\n<command-args>don't question scope</command-args>")) is None


# ---- the report

def test_the_report_shows_the_simpler_way_and_the_verdict(tmp_path):
    held(run(tmp_path, good(tmp_path, report="Verdict: fix-then-ship")), "Simpler way:")
    held(run(tmp_path, good(tmp_path, report="Simpler way: none better")), "verdict")
    held(run(tmp_path, good(tmp_path, report="Simpler way: none better\nVerdict: ship")), "fix-then-ship")


def test_a_claim_not_checked_is_shown_in_the_report(tmp_path):
    r = record(claims=[{"claim": "faster in Production", "result": "not-checked", "reason": "no access"}])
    held(run(tmp_path, good(tmp_path, r)), "Not checked:")
    assert run(tmp_path, good(tmp_path, r, "**Simpler way:** x\n- **Not checked:** speed in Production\nVerdict: fix, then ship")) is None


def test_ship_may_be_said_as_approve(tmp_path):
    r = record(verdict="ship", findings=[])
    assert run(tmp_path, good(tmp_path, r, "Simpler way: none better\nVerdict: approve")) is None


def test_after_a_hold_only_the_change_is_shown_again(tmp_path):
    turn = [typed(CMD), *READ, *TEST, say(REPORT), *rec_run(tmp_path), say("Added step 1. Verdict unchanged.")]
    assert run(tmp_path, turn) is None


# ---- holds, releases, subagents

def test_after_three_holds_it_lets_go_once_with_a_warning(tmp_path):
    turn = [typed(CMD), say(REPORT)]
    for _ in range(3):
        held(run(tmp_path, turn))
    out = run(tmp_path, turn)
    assert "decision" not in out and "three" in out["systemMessage"]
    assert run(tmp_path, turn + [typed("fix all"), say("verdict: ship")]) is None


def test_a_subagents_report_is_stopped_before_it_is_delivered(tmp_path):
    turn = [typed("review one area"), LOAD, *READ, *TEST]
    out = run(tmp_path, turn, event="PreToolUse", agent="a1", tool_name="SubagentHandback", tool_input={"message": REPORT})
    h = out["hookSpecificOutput"]
    assert h["permissionDecision"] == "deny" and "no review record" in h["permissionDecisionReason"] and "whole report" in h["permissionDecisionReason"]
    ok = turn + rec_run(tmp_path)
    assert run(tmp_path, ok, event="PreToolUse", agent="a1", tool_name="SubagentHandback", tool_input={"message": REPORT}) is None
    assert run(tmp_path, ok + [use("h", "SubagentHandback", {"message": REPORT})], event="SubagentStop", agent="a1") is None


def test_a_subagent_that_stops_without_a_handback_is_held_too(tmp_path):
    bg = [{"id": "a1", "type": "subagent", "status": "running"}]
    held(run(tmp_path, [typed("review"), LOAD, say(REPORT)], event="SubagentStop", agent="a1", background=bg), "no review record")


def test_a_released_subagent_is_named_when_the_main_review_ends(tmp_path):
    for _ in range(4):
        run(tmp_path, [typed("review"), LOAD, say(REPORT)], event="SubagentStop", agent="a1")
    out = run(tmp_path, good(tmp_path))
    assert "decision" not in out and "a1" in out["systemMessage"]
    assert run(tmp_path, good(tmp_path)) is None


def test_a_broken_payload_never_holds_a_session(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(GATE)], input=b"not json", capture_output=True)
    assert r.returncode == 0 and "decision" not in json.loads(r.stdout)


def test_install_registers_each_event_once_and_keeps_other_hooks(tmp_path):
    home = tmp_path / ".claude"
    home.mkdir()
    other = {"hooks": [{"type": "command", "command": "python my-work-gate.py"}]}
    (home / "settings.json").write_text(json.dumps({"theme": "dark", "hooks": {"Stop": [other]}}), encoding="utf-8")
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    for _ in range(2):
        p = subprocess.run([sys.executable, "-I", str(GATE), "--install"], capture_output=True, env=env)
        assert p.returncode == 0, p.stderr
    s = json.loads((home / "settings.json").read_text(encoding="utf-8"))
    assert s["theme"] == "dark" and s["hooks"]["Stop"][0] == other
    for ev, n in (("Stop", 2), ("SubagentStop", 1), ("PreToolUse", 1)):
        assert len(s["hooks"][ev]) == n and "scrutinize-gate.py" in json.dumps(s["hooks"][ev][-1])
    assert s["hooks"]["PreToolUse"][0]["matcher"] == "SubagentHandback"
    assert (home / "hooks" / "scrutinize-gate.py").exists() and (home / "hooks" / "review_record.py").exists()
    assert "not checked by the gate" not in write(tmp_path, GOOD)
