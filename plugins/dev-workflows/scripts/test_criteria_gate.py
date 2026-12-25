"""Tests of the criteria gate and its table writer (ADRs 0491, 0492, D-065 to D-074)."""
import copy, json, os, pathlib, subprocess, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "criteria-gate.py"
TABLE = ROOT / "scripts" / "criteria_table.py"
CMD = "<command-message>review-pr</command-message>\n<command-name>/review-pr</command-name>\n<command-args>14</command-args>"
END = "\n\nVerdict: fix-then-ship\n(a) send back, (b) fix it, or (c) chat only?"


def crit(*texts, prose=False, also=0):
    return {"items": [{"id": f"AC-{i}", "text": t, "children": []} for i, t in enumerate(texts, 1)], "prose": prose, "also": also}


def ticket(key, criteria, parent=None):
    return {"key": key, "title": "t", "type": "Task", "state": "Active", "url": "u", "text": "x", "criteria": criteria,
            "parent": parent, "children": [], "comments": []}


def name(key, *places, source="", read=True, why="", closes=False):
    return {"key": key, "places": list(places or ["title"]), "closes": closes, "read": read, "why": why,
            "source": (source or key) if read and source is not None else None}


def kept(named=None, tickets=None, **more):
    named = [name("AB#812")] if named is None else named
    tickets = [ticket("AB#812", crit("both days count", "an empty range is refused"))] if tickets is None else tickets
    return {"pr": {"repo": "contoso/shop", "number": 14, "url": "u", "title": "t", "head": "abc"}, "named": named,
            "tickets": {t["key"]: t for t in tickets}, "ignored": [], "readAt": "2026-12-25T10:05:00Z", **more}


ROWS = [
    {"ticket": "AB#812", "id": "AC-1", "does": "compares with <=", "result": "passes", "how": "test", "test": "test_last_day",
     "evidence": [{"command": "python -m pytest tests/test_filter.py"}]},
    {"ticket": "AB#812", "id": "AC-2", "does": "nothing refuses it", "result": "does-not-pass", "why": "an empty list comes back",
     "evidence": [{"file": "shop/orders.py:14"}]},
    {"ticket": "AB#812", "id": "L-1", "text": "days are in UTC", "does": "uses utcnow", "result": "passes", "how": "read", "test": "none",
     "evidence": [{"file": "shop/orders.py:12"}]},
]


def rows(*changes):
    r = copy.deepcopy(ROWS)
    for i, change in changes:
        r[i].update(change)
        r[i] = {k: v for k, v in r[i].items() if v is not None}
    return r


def typed(text, uuid="u"):
    return {"type": "user", "uuid": uuid, "timestamp": "2026-12-25T10:00:00.000Z", "message": {"role": "user", "content": text}}


def notification():
    return {"type": "user", "uuid": "n", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>done</task-notification>"}}


def use(i, tool, inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": tool, "input": inp}]}}


def result(i, text, error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "is_error": error,
                                                     "content": [{"type": "text", "text": text}]}]}}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


READ = [use("f1", "Read", {"file_path": "C:\\x\\shop\\orders.py"}), result("f1", "12 def in_range")]
TEST = [use("t1", "Bash", {"command": "cd x && python -m pytest tests/test_filter.py -q"}), result("t1", "2 passed")]


def env(tmp_path):
    return dict(os.environ, TMPDIR=str(tmp_path), TEMP=str(tmp_path), TMP=str(tmp_path), USERPROFILE=str(tmp_path),
                HOME=str(tmp_path), CRITERIA_GATE_STATE=str(tmp_path / "state"))


def table(tmp_path, record=None, tickets=None, code=0):
    """Run the table writer; its output."""
    (tmp_path / "tickets.json").write_text(json.dumps(tickets or kept()), encoding="utf-8")
    src = tmp_path / "criteria.json"
    src.write_text(json.dumps({"tickets": str(tmp_path / "tickets.json"), **({"rows": ROWS} if record is None else record)}), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(TABLE), "--input", str(src)], capture_output=True, env=env(tmp_path))
    assert p.returncode == code, p.stderr
    return p.stdout.decode("utf-8").replace("\r\n", "\n")


def shown(out):
    return out.split("--- show this in the report ---\n", 1)[1].split("\n--- end ---", 1)[0]


def made(out, i="r1"):
    return [use(i, "Bash", {"command": 'python -I "x/scripts/criteria_table.py" --input criteria.json'}), result(i, out)]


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
    r = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(p).encode(), capture_output=True, env=env(tmp_path))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def review(tmp_path, record=None, tickets=None, report=None, before=(*READ, *TEST)):
    out = table(tmp_path, record, tickets)
    return [typed(CMD), *before, *made(out), say((shown(out) if report is None else report) + END)]


def held(out, *words):
    assert out and out.get("decision") == "block", out
    for w in words:
        assert w in out["reason"], out["reason"]


BG = [{"id": "b1", "type": "shell", "status": "running"}]


# ---- the table

def test_the_table_has_the_count_and_the_problems_first(tmp_path):
    lines = shown(table(tmp_path)).splitlines()
    assert "2 of 3" in lines[0]
    body = [x for x in lines if x.startswith("| AB#812")]
    assert [x.split("|")[1].strip() for x in body] == ["AB#812 AC-2", "AB#812 AC-1", "AB#812 L-1"]
    assert "does not pass - an empty list comes back" in body[0] and "an empty range is refused" in body[0]
    assert "passes (test) - test_last_day" in body[1] and "passes (read) - no test" in body[2]


def test_a_long_line_of_the_ticket_is_cut_and_a_pipe_does_not_break_the_table(tmp_path):
    t = kept(tickets=[ticket("AB#812", crit("a|b " + "word " * 80, "two"))])
    row = next(x for x in shown(table(tmp_path, tickets=t)).splitlines() if "AC-1" in x)
    assert len(row) < 300 and row.replace("\\|", "").count("|") == 5


def test_the_closing_words_of_the_pr_make_a_finding(tmp_path):
    out = table(tmp_path, tickets=kept(named=[name("AB#812", closes=True)]))
    assert "add this finding" in out and "AC-2" in out.split("add this finding")[1]


def test_a_broken_input_is_refused(tmp_path):
    (tmp_path / "c.json").write_text(json.dumps({"tickets": str(tmp_path / "no.json")}), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(TABLE), "--input", str(tmp_path / "c.json")], capture_output=True, env=env(tmp_path))
    assert p.returncode == 2 and b"ticket file" in p.stderr


# ---- when the gate acts

def test_a_complete_review_ends_also_when_a_row_fails(tmp_path):
    assert run(tmp_path, review(tmp_path)) is None


def test_other_work_is_not_checked(tmp_path):
    assert run(tmp_path, [typed("hello"), say("review-pr gives a verdict")]) is None
    assert run(tmp_path, [typed("<command-name>/scrutinize</command-name>"), say("Verdict: ship")]) is None


def test_a_verdict_with_no_table_is_held(tmp_path):
    held(run(tmp_path, [typed(CMD), *READ, say("Findings: none" + END)]), "pr_tickets.py", "criteria_table.py")
    held(run(tmp_path, [typed("review it"), use("s", "Skill", {"skill": "dev-workflows:review-pr", "args": "14"}), say(END)]), "no criteria record")


def test_a_question_before_the_report_is_not_held(tmp_path):
    assert run(tmp_path, [typed(CMD), say("Which Azure DevOps organization is AB#812 in?")]) is None


def test_a_wait_for_subagents_is_not_held(tmp_path):
    turn = [typed(CMD), *READ, say("Three areas are under review; the verdict comes when they report.")]
    assert run(tmp_path, turn, background=BG) is None
    later = [typed(CMD), *READ, say("Then I give the verdict and ask: send back, fix it or chat only.")]
    assert run(tmp_path, later, background=BG) is None
    held(run(tmp_path, turn + [notification(), say(END)]), "no criteria record")
    held(run(tmp_path, [typed(CMD), say(END)], background=BG), "no criteria record")


def test_the_persons_next_words_are_not_held(tmp_path):
    turn = [*review(tmp_path), typed("a"), say("posted")]
    assert run(tmp_path, turn) is None
    assert run(tmp_path, [typed(CMD), *READ, typed("leave it"), say("ok")]) is None


def test_only_the_last_review_counts(tmp_path):
    held(run(tmp_path, [*review(tmp_path), typed(CMD, "u2"), say(END)]), "no criteria record")


# ---- what it holds

def problem(tmp_path, *words, **kw):
    held(run(tmp_path, review(tmp_path, **kw)), *words)


def test_a_criterion_with_no_row_is_named(tmp_path):
    problem(tmp_path, "AB#812 AC-2", "an empty range is refused", record={"rows": [ROWS[0]]})


def test_a_criterion_may_be_split_and_may_be_covered_by_its_parts(tmp_path):
    parts = [{**ROWS[0], "id": i, "text": i} for i in ("AC-1a", "AC-1b")]
    assert run(tmp_path, review(tmp_path, record={"rows": [*parts, ROWS[1]]})) is None
    c = crit("both days count")
    c["items"][0]["children"] = [{"id": "AC-1.1", "text": "first"}, {"id": "AC-1.2", "text": "last"}]
    t = kept(tickets=[ticket("AB#812", c)])
    kids = [{**ROWS[0], "id": i} for i in ("AC-1.1", "AC-1.2")]
    assert run(tmp_path, review(tmp_path, record={"rows": kids}, tickets=t)) is None
    problem(tmp_path, "AB#812 AC-1", record={"rows": kids[:1]}, tickets=t)


@pytest.mark.parametrize("change, words", [
    ({"result": None}, "result"), ({"result": "ok"}, "result"), ({"does": None}, "what the PR does"),
    ({"evidence": []}, "no evidence"), ({"how": None}, "how"), ({"test": None}, "test"),
    ({"how": "test", "evidence": [{"file": "shop/orders.py"}]}, "command"),
    ({"result": "does-not-pass"}, "why"), ({"result": "not-checked"}, "why"), ({"result": "not-in-this-pr", "written": "the PR body"}, "rest"),
    ({"evidence": [{"command": "python -m pytest tests/other.py"}]}, "never run"),
    ({"evidence": [{"file": "shop/other.py:3"}], "how": "read"}, "never opened"),
])
def test_a_row_that_is_not_complete_or_not_proved(tmp_path, change, words):
    problem(tmp_path, "AC-1", words, record={"rows": rows((0, change))}) if "never" not in words else \
        problem(tmp_path, words, record={"rows": rows((0, change))})


def test_work_left_out_on_purpose_is_not_held(tmp_path):
    r = rows((1, {"result": "not-in-this-pr", "written": "the PR body", "rest": "AB#815", "evidence": None, "why": None}))
    out = review(tmp_path, record={"rows": r})
    assert run(tmp_path, out) is None and "not in this PR - written in the PR body; the rest: AB#815" in json.dumps(out)


def test_a_table_that_is_not_in_the_report_is_held(tmp_path):
    problem(tmp_path, "AB#812 AC-1", "report", report="All good.")
    good = shown(table(tmp_path))
    problem(tmp_path, "AB#812 AC-2", report=good.replace("does not pass", "passes"))


def test_a_ticket_named_only_in_the_body_must_be_sorted(tmp_path):
    t = kept(named=[name("AB#812"), name("AB#815", "body")],
             tickets=[ticket("AB#812", crit("both days count", "an empty range is refused")), ticket("AB#815", crit("export"))])
    problem(tmp_path, "AB#815", "fixes", tickets=t)
    only = {"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": False, "why": "the follow-up"}]}
    assert run(tmp_path, review(tmp_path, record=only, tickets=t)) is None
    assert "AB#815: only mentioned - the follow-up" in shown(table(tmp_path, only, t))
    problem(tmp_path, "AB#815", "why", record={"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": False}]}, tickets=t)
    problem(tmp_path, "AB#815 AC-1", record={"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": True}]}, tickets=t)


def test_a_ticket_in_the_title_cannot_be_dropped(tmp_path):
    problem(tmp_path, "AB#812", "title", record={"rows": ROWS, "sorted": [{"ticket": "AB#812", "fixes": False, "why": "x"}]})


def test_the_parents_criteria_and_two_tickets_with_one_parent(tmp_path):
    t = kept(named=[name("AB#812", source="AB#800"), name("AB#813", source="AB#800")],
             tickets=[ticket("AB#812", crit(), "AB#800"), ticket("AB#813", crit(), "AB#800"), ticket("AB#800", crit("wide"))])
    assert run(tmp_path, review(tmp_path, record={"rows": [{**ROWS[0], "ticket": "AB#800"}]}, tickets=t)) is None
    problem(tmp_path, "AB#800 AC-1", record={"rows": []}, tickets=t)


def test_criteria_that_cannot_be_counted_need_a_row_and_say_so(tmp_path):
    t = kept(tickets=[ticket("AB#812", crit(prose=True))])
    own = {"rows": [{**ROWS[0], "text": "the page loads"}]}
    assert "split" in shown(table(tmp_path, own, t)) and run(tmp_path, review(tmp_path, record=own, tickets=t)) is None
    problem(tmp_path, "AB#812", "no row", record={"rows": []}, tickets=t)
    problem(tmp_path, "AC-1", "text", record={"rows": [ROWS[0]]}, tickets=t)


def test_a_ticket_with_nothing_to_check_says_why(tmp_path):
    t = kept(named=[name("AB#812", source=None)], tickets=[ticket("AB#812", crit())])
    why = {"rows": [], "noRows": [{"ticket": "AB#812", "why": "it holds a title only"}]}
    assert run(tmp_path, review(tmp_path, record=why, tickets=t)) is None
    problem(tmp_path, "AC-1", record=why)       # not for a ticket that lists criteria


def test_an_unread_ticket_ends_with_the_line(tmp_path):
    t = kept(named=[name("AB#812", read=False, why="HTTP 401")], tickets=[])
    good = shown(table(tmp_path, {"rows": []}, t))
    assert "criteria not read: AB#812 - HTTP 401" in good
    assert run(tmp_path, review(tmp_path, record={"rows": []}, tickets=t)) is None
    problem(tmp_path, "criteria not read", record={"rows": []}, tickets=t, report="nothing")


def test_no_ticket_named_and_a_pull_request_not_read(tmp_path):
    t = kept(named=[], tickets=[])
    assert run(tmp_path, review(tmp_path, record={}, tickets=t)) is None
    problem(tmp_path, "no ticket named", record={}, tickets=t, report="nothing")
    t = kept(named=[], tickets=[], error="the pull request could not be read: HTTP 404")
    assert "criteria not read: the pull request" in shown(table(tmp_path, {}, t))
    assert run(tmp_path, review(tmp_path, record={}, tickets=t)) is None


def test_a_ticket_file_of_an_earlier_review_does_not_count(tmp_path):
    problem(tmp_path, "older than this review", tickets=kept(readAt="2026-12-25T09:59:00Z"))


def test_the_evidence_may_come_from_a_subagent_but_not_from_the_record_itself(tmp_path):
    turn = review(tmp_path, before=TEST)
    held(run(tmp_path, turn), "shop/orders.py:14")
    shell = [use("w", "Bash", {"command": "cat > criteria.json <<E\n" + json.dumps({"rows": ROWS}) + "\nE"}), result("w", "")]
    held(run(tmp_path, [turn[0], *shell, *turn[1:]]), "shop/orders.py:14")
    sub = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True, exist_ok=True)
    sub.write_text("\n".join(json.dumps(e) for e in READ), encoding="utf-8")
    assert run(tmp_path, turn) is None


# ---- the holds

def test_three_holds_then_a_warning_that_names_what_is_missing(tmp_path):
    turn = review(tmp_path, record={"rows": [ROWS[0]]})
    for _ in range(3):
        held(run(tmp_path, turn), "AC-2")
    out = run(tmp_path, turn)
    assert "decision" not in out and "AC-2" in out["systemMessage"]
    assert run(tmp_path, turn) is None
    state = [json.loads(f.read_text()) for f in (tmp_path / "state").glob("*.json")]
    assert len(state) == 1 and state[0]["released"] and state[0]["problems"]


def test_a_review_in_a_subagent_is_checked_before_it_is_handed_back(tmp_path):
    turn = [typed(CMD), *READ]
    out = run(tmp_path, turn, event="PreToolUse", agent="a9", tool_name="SubagentHandback", tool_input={"message": END})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    held(run(tmp_path, [*turn, say(END)], event="SubagentStop", agent="a9"), "no criteria record")


def test_a_broken_payload_never_holds(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(GATE)], input=b"{", capture_output=True, env=env(tmp_path))
    assert r.returncode == 0 and "decision" not in json.loads(r.stdout)


def test_install_twice_leaves_one_entry_for_each_event(tmp_path):
    (tmp_path / ".claude").mkdir()
    other = {"hooks": [{"type": "command", "command": "other"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [other]}, "x": 1}), encoding="utf-8")
    for _ in range(2):
        subprocess.run([sys.executable, "-I", str(GATE), "--install"], check=True, capture_output=True, env=env(tmp_path))
    s = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert s["x"] == 1 and s["hooks"]["Stop"][0] == other and len(s["hooks"]["Stop"]) == 2
    assert len(s["hooks"]["SubagentStop"]) == 1 and s["hooks"]["PreToolUse"][0]["matcher"] == "SubagentHandback"
    assert (tmp_path / ".claude" / "hooks" / "criteria-gate.py").exists() and (tmp_path / ".claude" / "hooks" / "criteria_table.py").exists()
