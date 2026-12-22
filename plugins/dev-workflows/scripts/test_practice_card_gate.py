"""Tests of the Practice card gate Stop hook and its record writer (ADR 0483)."""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "practice-card-gate.py"
RECORD = ROOT / "scripts" / "practice_card_record.py"

LEARN = "https://learn.microsoft.com/en-us/azure/container-apps/containers"
BOOK = "https://continuousdelivery.com/foundations/deployment-pipelines/"


def card(**changes):
    """A complete card record for a two-option question on a Microsoft platform."""
    c = {
        "question": "Build the image on every branch, or once?",
        "options": [{"key": "a", "text": "build on every branch"}, {"key": "p", "text": "build once, promote"}],
        "shortAnswer": "People build once and promote the same image.",
        "rows": [
            {"option": "a", "says": "not advised", "source": BOOK, "kind": "accepted-practice", "read": "page"},
            {"option": "p", "says": "the usual practice", "source": BOOK, "kind": "accepted-practice", "read": "page"},
            {"option": "p", "says": "a digest can be deployed", "source": LEARN, "kind": "platform-doc", "read": "excerpt"},
        ],
        "recommendation": {"state": "changes", "from": "a", "to": "p"},
        "notFit": "none found",
        "platform": {"owner": "Microsoft", "docsHost": "learn.microsoft.com"},
        "searched": ["platform-doc", "accepted-practice"],
        "skipped": [{"kind": "formal-standard", "reason": "not a security question"},
                    {"kind": "named-pattern", "reason": "not about code structure"}],
    }
    c.update(changes)
    return c


def use(i, name, inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}


def result(i, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i,
                                                     "content": [{"type": "text", "text": text}]}]}}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


SKILL = use("s1", "Skill", {"skill": "usual-practice"})
FETCH_BOOK = [use("f1", "WebFetch", {"url": BOOK, "prompt": "what does it say"}), result("f1", "build once")]
SEARCH_LEARN = [use("m1", "mcp__claude_ai_Microsoft_Learn__microsoft_docs_search", {"query": "container apps digest"}),
                result("m1", f"Containers in Azure Container Apps {LEARN} ... image digest ...")]


def write_record(tmp_path, record=None, no_card=None):
    env = dict(os.environ, TMPDIR=str(tmp_path), TEMP=str(tmp_path), TMP=str(tmp_path))
    if no_card is not None:
        args = ["--no-card", no_card]
    else:
        src = tmp_path / "card-input.json"
        src.write_text(json.dumps(record), encoding="utf-8")
        args = ["--input", str(src)]
    p = subprocess.run([sys.executable, "-I", str(RECORD), *args], capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return p.stdout.decode("utf-8")


def record_run(tmp_path, record=None, no_card=None, i="r1"):
    out = write_record(tmp_path, record, no_card)
    return [use(i, "Bash", {"command": 'python -I "x/scripts/practice_card_record.py" --input card-input.json'}),
            result(i, out)]


def run_gate(tmp_path, entries, prompt="ปกติเขาทำยังไง"):
    lines = [{"type": "user", "uuid": "u1", "message": {"role": "user", "content": prompt}}] + entries
    t = tmp_path / "t.jsonl"
    t.write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
    env = dict(os.environ, PRACTICE_CARD_GATE_STATE=str(tmp_path / "gate-state.json"))
    payload = {"session_id": "s1", "transcript_path": str(t), "hook_event_name": "Stop"}
    p = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(payload).encode(), capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def good_turn(tmp_path, record=None):
    return [SKILL, *FETCH_BOOK, *SEARCH_LEARN, *record_run(tmp_path, record or card())]


def test_a_turn_without_the_skill_is_not_checked(tmp_path):
    assert run_gate(tmp_path, [say("usual-practice is a skill of this repo")]) is None


def test_a_complete_card_lets_the_turn_end(tmp_path):
    assert run_gate(tmp_path, good_turn(tmp_path) + [say(f"card ... {BOOK} ... {LEARN}")]) is None


def test_the_skill_ran_and_no_record_was_written_blocks(tmp_path):
    out = run_gate(tmp_path, [SKILL, *FETCH_BOOK, say("here is the card")])
    assert out["decision"] == "block" and "no card record" in out["reason"]


def test_the_slash_command_starts_the_check(tmp_path):
    out = run_gate(tmp_path, [say("card")], prompt="<command-message>std</command-message>\n<command-name>/std</command-name>")
    assert out["decision"] == "block" and "no card record" in out["reason"]


def test_a_no_card_record_with_a_reason_lets_the_turn_end(tmp_path):
    assert run_gate(tmp_path, [SKILL, *record_run(tmp_path, no_card="the question has no options yet; asked the person")]) is None


def test_a_link_that_was_never_opened_blocks(tmp_path):
    out = run_gate(tmp_path, [SKILL, *SEARCH_LEARN, *record_run(tmp_path, card())])   # BOOK was not fetched
    assert out["decision"] == "block" and BOOK in out["reason"] and "not opened" in out["reason"]


def test_a_page_row_needs_a_page_read_not_a_search_result(tmp_path):
    rows = card()["rows"]
    rows[2]["read"] = "page"                                 # LEARN was only seen in a search result
    out = run_gate(tmp_path, good_turn(tmp_path, card(rows=rows)))
    assert out["decision"] == "block" and LEARN in out["reason"]


def test_the_locale_part_of_a_learn_link_does_not_matter(tmp_path):
    rows = card()["rows"]
    rows[2]["source"] = LEARN.replace("/en-us", "")
    assert run_gate(tmp_path, good_turn(tmp_path, card(rows=rows))) is None


def test_a_row_from_memory_needs_no_opened_page(tmp_path):
    rows = card()["rows"]
    rows[0] = {"option": "a", "says": "not advised", "kind": "accepted-practice", "read": "memory"}
    rows[1]["read"] = "memory"
    assert run_gate(tmp_path, [SKILL, *SEARCH_LEARN, *record_run(tmp_path, card(rows=rows))]) is None


def test_writing_the_record_file_does_not_count_as_opening_a_page(tmp_path):
    write = [use("w1", "Write", {"file_path": "card-input.json", "content": json.dumps(card())}), result("w1", "ok")]
    out = run_gate(tmp_path, [SKILL, *write, *SEARCH_LEARN, *record_run(tmp_path, card())])
    assert out["decision"] == "block" and BOOK in out["reason"]


def test_an_option_with_no_row_blocks(tmp_path):
    out = run_gate(tmp_path, good_turn(tmp_path, card(rows=card()["rows"][1:])))
    assert out["decision"] == "block" and "option a has no row" in out["reason"]


def test_a_not_found_row_covers_its_option(tmp_path):
    rows = card()["rows"]
    rows[0] = {"option": "a", "says": "not found in 6 pages", "read": "not-found"}
    assert run_gate(tmp_path, good_turn(tmp_path, card(rows=rows))) is None


def test_platform_documentation_not_searched_blocks(tmp_path):
    rows = card()["rows"][:2]
    out = run_gate(tmp_path, [SKILL, *FETCH_BOOK, *record_run(tmp_path, card(rows=rows))])
    assert out["decision"] == "block" and "learn.microsoft.com" in out["reason"]


def test_platform_documentation_skipped_with_a_reason_passes(tmp_path):
    c = card(rows=card()["rows"][:2], platform={"owner": None, "skipReason": "the question names no platform"},
             searched=["accepted-practice"],
             skipped=card()["skipped"] + [{"kind": "platform-doc", "reason": "the question names no platform"}])
    assert run_gate(tmp_path, [SKILL, *FETCH_BOOK, *record_run(tmp_path, c)]) is None


def test_a_card_with_a_missing_part_blocks(tmp_path):
    c = card(skipped=card()["skipped"][:1])
    del c["recommendation"]
    out = run_gate(tmp_path, good_turn(tmp_path, c))
    assert out["decision"] == "block"
    assert "earlier recommendation" in out["reason"] and "named-pattern" in out["reason"]


def test_a_link_in_the_reply_that_was_never_seen_blocks(tmp_path):
    out = run_gate(tmp_path, good_turn(tmp_path) + [say("see also https://example.com/made-up-page")])
    assert out["decision"] == "block" and "example.com/made-up-page" in out["reason"]


def test_after_three_blocks_the_turn_ends_with_a_warning(tmp_path):
    turn = [SKILL, say("card")]
    for _ in range(3):
        assert run_gate(tmp_path, turn)["decision"] == "block"
    out = run_gate(tmp_path, turn)
    assert "decision" not in out and "three blocks" in out["systemMessage"]


def test_the_record_writer_says_what_the_gate_will_refuse(tmp_path):
    c = card()
    del c["shortAnswer"]
    assert "the gate will refuse" in write_record(tmp_path, c) and "card record:" in write_record(tmp_path, card())


def test_install_registers_one_stop_entry_and_the_std_command(tmp_path):
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    for _ in range(2):
        p = subprocess.run([sys.executable, "-I", str(GATE), "--install"], capture_output=True, env=env)
        assert p.returncode == 0, p.stderr
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    stop = settings["hooks"]["Stop"]
    assert len(stop) == 1 and "practice-card-gate.py" in stop[0]["hooks"][0]["command"]
    assert (tmp_path / ".claude" / "hooks" / "practice-card-gate.py").exists()
    assert (tmp_path / ".claude" / "hooks" / "practice_card_record.py").exists()
    assert "usual-practice" in (tmp_path / ".claude" / "commands" / "std.md").read_text(encoding="utf-8")
