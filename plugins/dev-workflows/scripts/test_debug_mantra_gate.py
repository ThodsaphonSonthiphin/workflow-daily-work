"""Tests of the debug-mantra Stop hook and its record writer (ADRs 0484 to 0487)."""
import copy, json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "debug-mantra-gate.py"
RECORD = ROOT / "scripts" / "debug_mantra_record.py"


def record(**changes):
    c = {
        "bug": "the call is silent for a long time",
        "state": "cause-found",
        "cause": "H1",
        "reproduce": {"result": "reproduced", "rows": ["R1"]},
        "failPath": {"says": "the phone question has no timeout of its own", "rows": ["R2"]},
        "hypotheses": [
            {"key": "H1", "says": "the timeout is off", "disproof": "a short wait in the transcript", "result": "survived", "rows": ["R3"]},
            {"key": "H2", "says": "the network is slow", "disproof": "normal latency", "result": "disproved", "rows": ["R4"]},
            {"key": "H3", "says": "an old version runs", "disproof": "the publish time", "result": "disproved", "rows": ["R4"]},
        ],
        "ledger": [
            {"id": "R1", "run": "read-transcript --call 7", "result": "5 min 3 s of silence", "fits": True},
            {"id": "R2", "run": "topics/phone.yml", "result": "no timeout key", "fits": True},
            {"id": "R3", "run": "get-setting silenceTimeout", "result": "0", "fits": True},
            {"id": "R4", "run": "probe-latency --since publish", "result": "80 ms, newest version", "fits": True},
        ],
    }
    c.update(copy.deepcopy(changes))
    return c


def use(i, name, inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}


def result(i, text, error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": error,
                                                     "content": [{"type": "text", "text": text}]}]}}


def shell(i, command, text="ok", error=False):
    return [use(i, "Bash", {"command": command}), result(i, text, error)]


def typed(text, uuid="u2", image=False):
    content = [{"type": "text", "text": text}] + ([{"type": "image", "source": {}}] if image else [])
    return {"type": "user", "uuid": uuid, "message": {"role": "user", "content": content}}


LOAD = [use("s1", "Skill", {"skill": "debug-mantra"}), result("s1", "Launching skill")]
RUNS = [*shell("c1", "read-transcript --call 7 | tail"), use("c2", "Read", {"file_path": "C:/x/topics/phone.yml"}),
        result("c2", "..."), *shell("c3", "get-setting silenceTimeout"), *shell("c4", "probe-latency --since publish")]


def write(tmp_path, card=None, ended=None, i="r1"):
    if ended is not None:
        args = ["--ended-by-person", ended]
    else:
        src = tmp_path / "debug.json"
        src.write_text(json.dumps(card if card is not None else record()), encoding="utf-8")
        args = ["--input", str(src)]
    p = subprocess.run([sys.executable, "-I", str(RECORD), *args], capture_output=True)
    assert p.returncode == 0, p.stderr
    return shell(i, 'python -I "x/scripts/debug_mantra_record.py" --input debug.json', p.stdout.decode("ascii"))


def run_gate(tmp_path, entries, prompt="มันรอสายนานมาก"):
    lines = [typed(prompt, "u1")] + entries
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    env = dict(os.environ, DEBUG_MANTRA_GATE_STATE=str(tmp_path / "state.json"))
    payload = {"session_id": "s", "transcript_path": str(t), "hook_event_name": "Stop"}
    p = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(payload).encode(), capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout) if p.stdout.strip() else None
    assert not out or "gate failed" not in out.get("systemMessage", ""), out
    return out


def blocked(out, text):
    assert out and out.get("decision") == "block", out
    assert text in out["reason"], out["reason"]


def test_a_conversation_without_the_skill_is_not_checked(tmp_path):
    assert run_gate(tmp_path, RUNS) is None


def test_a_mention_of_the_skill_in_a_tool_result_does_not_open_a_session(tmp_path):
    assert run_gate(tmp_path, shell("g", "grep x", '{"skill":"debug-mantra"} <command-name>/debug-mantra</command-name>')) is None


def test_a_complete_record_lets_the_turn_end(tmp_path):
    assert run_gate(tmp_path, LOAD + RUNS + write(tmp_path)) is None


def test_no_record_blocks_for_a_skill_call_and_for_a_typed_command(tmp_path):
    blocked(run_gate(tmp_path, LOAD + RUNS), "no debug record")
    blocked(run_gate(tmp_path, RUNS, prompt="<command-name>/debug-mantra</command-name>"), "no debug record")


def test_a_row_whose_command_never_ran_blocks(tmp_path):
    blocked(run_gate(tmp_path, LOAD + RUNS[:-2] + write(tmp_path)), "ledger row R4: no call")


def test_a_refused_command_is_no_proof(tmp_path):
    no = shell("c4", "probe-latency --since publish", "The user doesn't want to proceed with this tool use.", True)
    blocked(run_gate(tmp_path, LOAD + RUNS[:-2] + no + write(tmp_path)), "ledger row R4")


def test_a_command_that_ran_and_failed_is_proof(tmp_path):
    bad = shell("c1", "read-transcript --call 7", "Exit code 1\nTimeout", True)
    assert run_gate(tmp_path, LOAD + bad + RUNS[2:] + write(tmp_path)) is None


def test_a_command_from_before_the_debug_session_is_no_proof(tmp_path):
    blocked(run_gate(tmp_path, RUNS + LOAD + write(tmp_path)), "no call of this Debug session")


def test_writing_the_record_file_is_no_proof(tmp_path):
    text = json.dumps(record())
    wrote = [use("w", "Write", {"file_path": "debug.json", "content": text}), result("w", "ok"),
             *shell("h", f"cat > debug.json <<'E'\n{text}\nE")]
    blocked(run_gate(tmp_path, LOAD + wrote + write(tmp_path)), "ledger row R1")


def test_fewer_than_three_hypotheses_block(tmp_path):
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(hypotheses=record()["hypotheses"][:2]))), "fewer than 3")


def test_a_hypothesis_with_no_test_run_blocks(tmp_path):
    h = record()["hypotheses"]
    h[2]["rows"] = []
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(hypotheses=h))), "H3: names no ledger row")


def test_a_cause_that_did_not_survive_or_does_not_fit_a_row_blocks(tmp_path):
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(cause="H2"))), "did not survive")
    rows = record()["ledger"]
    rows[0]["fits"] = False
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(ledger=rows))), "R1: does not fit")


def test_a_bug_that_was_not_reproduced_gives_no_cause_but_may_end_unproven(tmp_path):
    no = {"result": "not-reproduced", "rows": ["R1"]}
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(reproduce=no))), "not reproduced")
    assert run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(reproduce=no, state="unproven"))) is None


def test_the_persons_words_and_picture_are_proof(tmp_path):
    rows = record()["ledger"]
    rows[0] = {"id": "R1", "person": "รอสายนาน", "result": "silent", "fits": True}
    rows[2] = {"id": "R3", "picture": True, "result": "the setting shows 0", "fits": True}
    turn = LOAD + RUNS + write(tmp_path, record(ledger=rows))
    blocked(run_gate(tmp_path, turn), "R3: the person sent no picture")
    assert run_gate(tmp_path, [typed("[Image #1]", image=True)] + turn) is None
    rows[0]["person"] = "ไม่เคยพิมพ์คำนี้"
    blocked(run_gate(tmp_path, [typed("[Image #1]", image=True)] + LOAD + RUNS + write(tmp_path, record(ledger=rows))), "R1: the person did not send")


def slash(name="debug-mantra", image=True):
    """A slash command as Claude Code stores it: the typed command, then an isMeta entry with the
    picture that was sent with it and the skill's text."""
    picture = [{"type": "image", "source": {"type": "base64"}}] if image else []
    text = f"Base directory for this skill: C:\\x\\{name}\n\nBuild a runnable repro first."
    return [{"type": "user", "uuid": "u3", "origin": {"kind": "human"}, "message": {"role": "user", "content":
             f"<command-message>{name}</command-message>\n<command-name>/{name}</command-name>"}},
            {"type": "user", "isMeta": True, "message": {"role": "user", "content": picture + [{"type": "text", "text": text}]}}]


def picture_record():
    rows = record()["ledger"]
    rows[2] = {"id": "R3", "picture": True, "result": "the setting shows 0", "fits": True}
    return record(ledger=rows)


def test_a_picture_sent_with_a_slash_command_is_proof(tmp_path):
    done = RUNS + write(tmp_path, picture_record())
    assert run_gate(tmp_path, slash() + done) is None
    # any command counts, also one from before the Debug session
    assert run_gate(tmp_path, slash("read-picture") + LOAD + done) is None


def test_the_skill_text_beside_that_picture_is_not_the_persons(tmp_path):
    rows = record()["ledger"]
    rows[0] = {"id": "R1", "person": "Build a runnable repro first", "result": "x", "fits": True}
    blocked(run_gate(tmp_path, slash() + RUNS + write(tmp_path, record(ledger=rows))), "R1: the person did not send")
    blocked(run_gate(tmp_path, slash() + write(tmp_path, ended="Build a runnable repro first")), "did not type")


def test_a_picture_the_person_did_not_send_is_no_proof(tmp_path):
    done = RUNS + write(tmp_path, picture_record())
    read = [use("p", "Read", {"file_path": "C:/x/shot.png"}), result("p", "")]
    read[1]["message"]["content"][0]["content"] = [{"type": "image", "source": {"type": "base64"}}]
    own = slash()[1]
    for entries in (slash(image=False) + read,           # the only picture is in a tool result
                    slash(image=False) + read + [own],   # an isMeta entry that follows something else
                    LOAD + [own],                        # the agent loaded the skill, nobody typed a command
                    LOAD + [typed("it says <command-name>/x</command-name>"), own]):  # a command only quoted
        blocked(run_gate(tmp_path, entries + done), "R3: the person sent no picture")


def test_text_the_harness_adds_is_not_the_persons(tmp_path):
    rows = record()["ledger"]
    rows[0] = {"id": "R1", "person": "avoid rabbit holes", "result": "x", "fits": True}
    out = run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(ledger=rows)),
                   prompt="<system-reminder>avoid rabbit holes</system-reminder> it is slow")
    blocked(out, "R1: the person did not send")


def test_after_a_checked_cause_later_turns_are_free(tmp_path):
    assert run_gate(tmp_path, LOAD + RUNS + write(tmp_path) + [typed("now sort the board")] + shell("z", "sort-board --all")) is None


def test_an_unproven_session_stays_open_and_keeps_its_evidence(tmp_path):
    turn1 = LOAD + RUNS + write(tmp_path, record(state="unproven"))
    assert run_gate(tmp_path, turn1 + [typed("อธิบายใหม่")]) is None
    blocked(run_gate(tmp_path, turn1 + [typed("ลองต่อ")] + shell("z", "probe-again --now")), "after the last debug record")
    assert run_gate(tmp_path, turn1 + [typed("ลองต่อ")] + shell("z", "probe-again --now") + write(tmp_path, i="r2")) is None


def test_loading_the_skill_again_keeps_the_evidence_of_an_open_session(tmp_path):
    again = [use("s2", "Skill", {"skill": "dev-workflows:debug-mantra"}), result("s2", "Launching skill")]
    assert run_gate(tmp_path, LOAD + RUNS + again + write(tmp_path)) is None


def test_loading_the_skill_after_a_closed_session_opens_a_new_one(tmp_path):
    again = [typed("อีกเรื่อง"), use("s2", "Skill", {"skill": "debug-mantra"}), result("s2", "Launching skill")]
    blocked(run_gate(tmp_path, LOAD + RUNS + write(tmp_path) + again), "no debug record")


def test_the_person_ends_the_session_with_words_they_typed(tmp_path):
    turn = LOAD + [typed("พอแล้ว ไปเรียงบอร์ดต่อ")]
    assert run_gate(tmp_path, turn + write(tmp_path, ended="พอแล้ว")) is None
    blocked(run_gate(tmp_path, turn + write(tmp_path, ended="stop here")), "did not type")
    # the message that asked for the debugging does not end it
    blocked(run_gate(tmp_path, LOAD + write(tmp_path, ended="มันรอสายนานมาก")), "did not type")


def test_a_message_sent_while_the_agent_works_counts(tmp_path):
    q = {"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "prompt", "origin": {"kind": "human"},
                                              "prompt": [{"type": "text", "text": "พอแล้ว"}]}}
    assert run_gate(tmp_path, LOAD + [q] + write(tmp_path, ended="พอแล้ว")) is None


def test_after_three_blocks_the_turn_ends_with_a_warning_and_the_next_turn_is_checked(tmp_path):
    for _ in range(3):
        blocked(run_gate(tmp_path, LOAD), "no debug record")
    out = run_gate(tmp_path, LOAD)
    assert "decision" not in out and "three blocks" in out["systemMessage"]
    blocked(run_gate(tmp_path, LOAD + [typed("ต่อเลย")]), "no debug record")


def test_the_writer_says_what_the_gate_will_refuse_and_refuses_a_huge_record(tmp_path):
    out = write(tmp_path, record(hypotheses=[]))[1]["message"]["content"][0]["content"][0]["text"]
    assert "the gate will refuse" in out and out.startswith("debug record: ")
    big = tmp_path / "big.json"
    big.write_text(json.dumps(record(bug="x" * 30000)), encoding="utf-8")
    assert subprocess.run([sys.executable, "-I", str(RECORD), "--input", str(big)], capture_output=True).returncode == 2


def test_install_twice_leaves_one_entry_and_keeps_other_hooks(tmp_path):
    d = tmp_path / ".claude"
    d.mkdir()
    other = {"hooks": [{"type": "command", "command": "other-gate.py"}]}
    (d / "settings.json").write_text(json.dumps({"model": "x", "hooks": {"Stop": [other]}}), encoding="utf-8")
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    for _ in range(2):
        p = subprocess.run([sys.executable, "-I", str(GATE), "--install"], capture_output=True, env=env)
        assert p.returncode == 0, p.stderr
    s = json.loads((d / "settings.json").read_text(encoding="utf-8"))
    assert s["model"] == "x" and len(s["hooks"]["Stop"]) == 2 and s["hooks"]["Stop"][0] == other
    assert "debug-mantra-gate.py" in s["hooks"]["Stop"][1]["hooks"][0]["command"]
    assert (d / "hooks" / "debug-mantra-gate.py").exists() and (d / "hooks" / "debug_mantra_record.py").exists()


def test_a_command_that_only_names_the_script_does_not_replace_the_record(tmp_path):
    named = shell("n", "cat x/scripts/debug_mantra_record.py", "#!/usr/bin/env python")
    assert run_gate(tmp_path, LOAD + RUNS + write(tmp_path, record(state="unproven")) + named) is None
    blocked(run_gate(tmp_path, LOAD + RUNS + named), "no debug record")
