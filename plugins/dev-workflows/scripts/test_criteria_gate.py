"""Tests of the criteria gate and its table writer (ADRs 0491, 0492, D-065 to D-090)."""
import copy, importlib.util, json, os, pathlib, shutil, subprocess, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "hooks" / "criteria-gate.py"
TABLE = ROOT / "scripts" / "criteria_table.py"
CMD = "<command-message>review-pr</command-message>\n<command-name>/review-pr</command-name>\n<command-args>14</command-args>"
END = "\n\nVerdict: fix-then-ship\n(a) send back, (b) fix it, or (c) chat only?"


def crit(*texts, prose=False, also=()):
    return {"items": [{"id": f"AC-{i}", "text": t, "children": []} for i, t in enumerate(texts, 1)], "prose": prose, "also": list(also)}


def ticket(key, criteria, parent=None):
    return {"key": key, "title": "t", "type": "Task", "state": "Active", "url": "u", "text": "x", "criteria": criteria,
            "parent": parent, "children": [], "comments": []}


def name(key, *places, source="", read=True, why="", closes=False, missing=""):
    return {"key": key, "places": list(places or ["title"]), "closes": closes, "read": read, "why": why,
            "source": (source or key) if read and source is not None else None, "missing": missing}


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


def made(out, i="r1", before="cd x && "):       # agents nearly always run it after another command
    return [use(i, "Bash", {"command": before + 'python -I "x/scripts/criteria_table.py" --input criteria.json'}), result(i, out)]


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
    most = ("word " * 38).strip()       # as long as most criteria of a real ticket
    t = kept(tickets=[ticket("AB#812", crit("a|b " + "word " * 80, most))])
    row, whole = [next(x for x in shown(table(tmp_path, tickets=t)).splitlines() if i in x) for i in ("AC-1", "AC-2")]
    assert len(row) < 400 and row.replace("\\|", "").count("|") == 5
    assert f"| {most} |" in whole


def test_a_long_path_keeps_its_file_name_and_its_line(tmp_path):
    path = "Application/shop-server.IntegrationTests/Tests/Messages/Orders/OrderMessageReadingTests.cs:291"
    out = shown(table(tmp_path, {"rows": rows((1, {"evidence": [{"file": path}]}))}))
    assert "(`\u2026/Tests/Messages/Orders/OrderMessageReadingTests.cs:291`)" in out
    name = "a" * 90 + ".cs:7"       # one name that is longer than the cell
    assert "a.cs:7`)" in shown(table(tmp_path, {"rows": rows((1, {"evidence": [{"file": name}]}))}))


def test_a_criterion_with_parts_shows_them_in_its_row(tmp_path):
    """One row may answer for all parts; the reader must see what it answers for."""
    c = crit("the export", "an empty range is refused")
    c["items"][0]["children"] = [{"id": "AC-1.1", "text": "has a header row"}, {"id": "AC-1.2", "text": "is in UTC"}]
    assert "| the export: has a header row; is in UTC |" in shown(table(tmp_path, tickets=kept(tickets=[ticket("AB#812", c)])))


def test_the_table_quotes_the_ticket_and_not_the_reviewer(tmp_path):
    out = table(tmp_path, {"rows": rows((0, {"text": "one of the days counts"}))})
    assert "| AB#812 AC-1 | both days count |" in out and "one of the days" not in out


def test_a_task_that_is_closed_does_not_answer_for_its_whole_story(tmp_path):
    k = kept([name("AB#813", source="AB#800", closes=True)], [ticket("AB#813", crit(), "AB#800"), ticket("AB#800", crit("a", "b"))])
    left = [{**ROWS[1], "ticket": "AB#800"}, {**ROWS[1], "ticket": "AB#800", "id": "AC-1"}]
    assert "add this finding" not in table(tmp_path, {"rows": left}, k)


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


ASK = "What do you want done with these findings - (a) send back, (b) fix it, or (c) chat only?"
BY_TOOL = [use("q", "AskUserQuestion", {"questions": [{"question": "What now?", "options": [{"label": "Send back"}, {"label": "Chat only"}]}]}),
           result("q", "Chat only")]


def test_the_closing_question_is_the_end_also_without_the_word_verdict(tmp_path):
    held(run(tmp_path, [typed(CMD), *READ, say("Two findings. " + ASK)]), "no criteria record")
    lines = "What now?\n- (a) **Send back**: one review on the PR\n- (b) **Fix it**\n- (c) **Chat only**"
    held(run(tmp_path, [typed(CMD, "u1"), *READ, say(lines)]), "no criteria record")
    held(run(tmp_path, [typed(CMD, "u2"), *READ, *BY_TOOL, say("Nothing leaves this chat.")]), "no criteria record")
    held(run(tmp_path, [typed(CMD, "u3"), *READ, say("Verdict: ship"), *BY_TOOL, say("Done.")], background=BG), "no criteria record")
    for i, early in enumerate(("Which organization is it: (a) contoso, (b) fabrikam or (c) another one?",
                               "Where do the comments go later: (a) on the PR, (b) chat only or (c) both?",
                               "Shall I approve the waiting CI run first: (a) yes or (b) no?")):
        assert run(tmp_path, [typed(CMD, f"q{i}"), say(early)]) is None
    first = [use("q", "AskUserQuestion", {"questions": [{"question": "Post it, or chat only?"}]}), result("q", "chat only")]
    assert run(tmp_path, [typed(CMD, "u5"), *first, say("Three areas are under review.")], background=BG) is None


def ask(tmp_path, turn, question="What now?", *labels, call="q9"):
    asked = {"questions": [{"question": question, "options": [{"label": x} for x in labels or ("Send back", "Chat only")]}]}
    return asked, lambda entries=turn: run(tmp_path, entries, event="PreToolUse", tool_name="AskUserQuestion", tool_use_id=call, tool_input=asked)


def refused(out, *words):
    assert out and out["hookSpecificOutput"]["permissionDecision"] == "deny", out
    for w in words:
        assert w in out["hookSpecificOutput"]["permissionDecisionReason"], out


def test_the_question_tool_is_checked_before_the_person_answers(tmp_path):
    """The answer is carried out in the same turn: the review would be on GitHub before the turn ends."""
    turn = [typed(CMD), *READ, say("Verdict: ship")]
    refused(ask(tmp_path, turn)[1](), "no criteria record", "ask again")
    refused(ask(tmp_path, [typed(CMD, "u1"), *READ, say("Two findings.")])[1](), "no criteria record")      # the question itself is the end
    assert ask(tmp_path, turn, "Which organization is AB#812 in?", "contoso", "fabrikam")[1]() is None
    assert ask(tmp_path, [typed("hello")])[1]() is None
    problem = review(tmp_path, record={"rows": [ROWS[0]]})
    refused(ask(tmp_path, [typed(CMD, "u2"), *problem[1:]])[1](), "AB#812 AC-2")


def test_the_report_before_a_question_is_checked_when_it_is_in_the_transcript(tmp_path):
    """The transcript may lag; what stands before the call is there when the call is."""
    turn = [*review(tmp_path)[:-1], say("Two findings.")]
    asked, hook = ask(tmp_path, turn)
    assert hook() is None
    refused(hook([*turn, use("q9", "AskUserQuestion", asked)]), "does not show the row")
    good = review(tmp_path)
    assert hook([typed(CMD, "u2"), *good[1:], use("q9", "AskUserQuestion", asked)]) is None
    held(run(tmp_path, [typed(CMD, "u3"), *turn[1:], use("q9", "AskUserQuestion", asked), result("q9", "Chat only"), say("Done.")]), "does not show the row")


def test_a_subagent_that_asks_with_the_question_tool_is_not_asked_for_its_report(tmp_path):
    """Its report is its hand-back, which comes after the question."""
    def hook(turn, uuid):
        return run(tmp_path, [typed(CMD, uuid), *turn], event="PreToolUse", agent="a9", tool_name="AskUserQuestion", tool_use_id="q9",
                   tool_input={"questions": [{"question": ASK}]})
    good = [*review(tmp_path)[1:], use("q9", "AskUserQuestion", {"questions": [{"question": ASK}]})]
    assert hook(good, "u1") is None
    refused(hook([*READ, say("Verdict: ship")], "u2"), "no criteria record")


def look(n, i="p1", repo="contoso/shop", out="ticket file: t.json\n--- end ---", url=None):
    """The run of pr_tickets.py for a pull request."""
    url = url or f"https://github.com/{repo}/pull/{n}"
    return [use(i, "Bash", {"command": f'cd x && python -I "y/scripts/pr_tickets.py" {url} > t.txt'}), result(i, out)]


def test_a_second_look_in_the_same_conversation_needs_its_own_table(tmp_path):
    first = review(tmp_path, before=(*READ, *TEST, *look(14)))
    assert run(tmp_path, first) is None
    later = [*first, typed("he pushed a fix, look again", "u2")]
    held(run(tmp_path, [*later, *look(14, "p2"), say(END)]), "contoso-shop#14", "no criteria record")
    held(run(tmp_path, [*later, *look(15, "p2"), say(END)]), "contoso-shop#15")
    held(run(tmp_path, [*later, *look(15, "p2", url='"$URL"'), say(END)]), "no criteria record")
    out = table(tmp_path)
    assert run(tmp_path, [*later, *look(14, "p2"), *made(out, "r2"), say(shown(out) + END)]) is None
    assert run(tmp_path, [*later, *look(15, "p2"), say("The ticket says so.")]) is None       # no verdict: an answer
    assert run(tmp_path, [*later, say("Posted, with the verdict.")]) is None


def test_two_pull_requests_in_one_review_need_two_tables(tmp_path):
    turn = review(tmp_path, before=(*READ, *TEST, *look(14), *look(15, "p2")))
    held(run(tmp_path, turn), "contoso-shop#15")
    files = "".join(f"ticket file: C:\\T\\criteria-table\\tickets-contoso-shop-{n}-20261225-100500-7.json\n--- end ---\n" for n in (14, 15))
    loop = look(14, out=files, url='"https://github.com/contoso/shop/pull/$n"')       # the files say which ones were read
    held(run(tmp_path, [typed(CMD, "u5"), *loop, *turn[1:5], *turn[9:]]), "contoso-shop#15")
    wait = [typed(CMD, "u2"), *look(15, "p2"), say("Which organization is AB#812 in?"), typed("contoso", "u3")]
    held(run(tmp_path, [*wait, *turn[1:7], *turn[9:]]), "contoso-shop#15")
    out = table(tmp_path)
    assert run(tmp_path, [typed(CMD, "u6"), *turn[1:9], *made(out), say(shown(out) + "\n\nShall I go on with 15?")]) is None      # no verdict yet
    gone = files.replace("-15-", "-99-").replace("--- end", "the pull request could not be read: gh: GraphQL: Could not resolve to a PullRequest\n--- end", 2)
    gone = gone.replace("the pull request could not be read: gh: GraphQL: Could not resolve to a PullRequest\n", "", 1)
    for i, text in enumerate((gone, gone.split("--- end ---\n", 1)[1])):       # a number that does not exist: no table can be written
        assert run(tmp_path, [typed(CMD, f"g{i}"), *look(99, "p7", out=text), *turn[1:7], *turn[9:]]) is None
    held(run(tmp_path, [typed(CMD, "g9"), *look(99, "p7", out=gone.replace("Could not resolve to a PullRequest", "HTTP 503")), *turn[1:7], *turn[9:]]), "contoso-shop#99")
    test = [use("p3", "Bash", {"command": "python -m pytest scripts/test_pr_tickets.py contoso/shop#16"}), result("p3", "ok")]
    assert run(tmp_path, [typed(CMD, "u4"), *test, *review(tmp_path)[1:]]) is None


def test_the_name_of_a_repository_may_hold_the_word_tickets(tmp_path):
    for i, repo in enumerate(("contoso/my-tickets-app", "contoso/tickets-service", "contoso/support-tickets")):
        out = table(tmp_path, tickets=kept(pr={**kept()["pr"], "repo": repo}))
        for j, slash in enumerate("\\/"):
            file = f"ticket file: C:/T/criteria-table/tickets-{repo.replace('/', '-')}-14-20261225-100500-7.json\n--- end ---".replace("/", slash)
            turn = [typed(CMD, f"r{i}{j}"), *look(14, repo=repo, out=file), *READ, *TEST, *made(out), say(shown(out) + END)]
            assert run(tmp_path, turn) is None, repo
            loop = look(14, out=file.replace("-14-", "-15-"), url='"$URL"')       # only the name of the file says which one it was
            held(run(tmp_path, [typed(CMD, f"s{i}{j}"), *loop, *turn[3:]]), f"{repo.replace('/', '-')}#15")


def test_a_table_whose_output_went_to_a_file_is_found(tmp_path):
    out = table(tmp_path)
    read = [*made("ok"), use("o", "Read", {"file_path": "C:\\T\\out.txt"}), result("o", "".join(f"{i:6}\t{x}\n" for i, x in enumerate(out.splitlines(), 1)))]
    assert run(tmp_path, [typed(CMD), *READ, *TEST, *read, say(shown(out) + END)]) is None
    for i, text in enumerate(("\ufeff" + out, "     1\t\ufeff" + out)):         # as Windows PowerShell writes a file
        mark = [*made("ok"), use("o", "Bash", {"command": "cat out.txt"}), result("o", text)]
        assert run(tmp_path, [typed(CMD, f"m{i}"), *READ, *TEST, *mark, say(shown(out) + END)]) is None


def by_subagent(tmp_path, *outs, at="2026-12-25T10:10:00.000Z"):
    """The transcript of a subagent that wrote these tables."""
    sub = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True, exist_ok=True)
    sub.write_text("\n".join(json.dumps({**e, "timestamp": at}) for i, out in enumerate(outs) for e in made(out, f"s{i}")), encoding="utf-8")


def later(text, uuid="u2"):
    return {**typed(text, uuid), "timestamp": "2026-12-25T10:09:00.000Z"}


def another(tmp_path, n):
    """The table of another pull request, whose ticket is AB#8<n>."""
    k = kept([name(f"AB#8{n}")], [ticket(f"AB#8{n}", crit("the export"))], pr={**kept()["pr"], "number": n})
    return table(tmp_path, {"rows": [{**ROWS[0], "ticket": f"AB#8{n}"}]}, k)


def test_a_table_that_a_subagent_wrote_is_found(tmp_path):
    out = table(tmp_path)
    turn = [typed(CMD), *look(14), *READ, *TEST, say(shown(out) + END)]
    for at, ok in (("2026-12-25T09:59:00.000Z", False), ("2026-12-25T10:03:00.000Z", True)):      # before and after the review began
        by_subagent(tmp_path, out, at=at)
        assert (run(tmp_path, turn) is None) == ok
    assert run(tmp_path, [typed(CMD, "u5"), *turn[3:]]) is None       # the subagent read the tickets too
    held(run(tmp_path, [*turn, later("he pushed a fix, look again"), *look(14, "p2"), say(END)]), "contoso-shop#14", "since then")
    assert run(tmp_path, [*turn, later("post it"), say("Posted, with the verdict.")]) is None
    mine = another(tmp_path, 15)        # its own table of another one does not hide the table of the subagent
    assert run(tmp_path, [*turn, later("and 15"), *look(15, "p2"), *made(mine, "r2"), say(shown(mine) + END)]) is None


def test_a_second_look_whose_table_a_subagent_wrote(tmp_path):
    first = review(tmp_path, before=(*READ, *TEST, *look(14)))
    new = table(tmp_path, {"rows": rows((1, {"result": "passes", "how": "read", "test": "none", "why": None}))})
    by_subagent(tmp_path, new)
    held(run(tmp_path, [*first, later("look again"), *look(14, "p2"), say(END)]), "does not show the row of AB#812 AC-2")      # the first table shows it as it was
    for url in (None, '"$URL"'):
        assert run(tmp_path, [*first, later("look again"), *look(14, "p2", url=url), say(shown(new) + END)]) is None


def test_the_review_of_another_pull_request_by_a_subagent_is_its_own(tmp_path):
    """Its own end is checked. The person's conversation answers for what it read itself."""
    old = table(tmp_path, {"rows": rows((0, {"result": "not-checked", "why": "no access"}))})
    out = another(tmp_path, 15)
    by_subagent(tmp_path, old, out, another(tmp_path, 16))
    turn = review(tmp_path, before=(*READ, *TEST, *look(14)))
    assert run(tmp_path, turn) is None
    turn.append(later("and 15, in a subagent"))
    assert run(tmp_path, [*turn, say("Verdict on 15: ship.")]) is None
    held(run(tmp_path, [*turn, *look(15, "p2"), say(END)]), "does not show the row of AB#815 AC-1")       # read here: shown here
    assert run(tmp_path, [*turn, *look(15, "p2"), say(shown(out) + END)]) is None


def test_the_newest_table_counts(tmp_path):
    """The usual way: the script names what is missing, and the agent runs it again."""
    turn = review(tmp_path)
    first = made(table(tmp_path, {"rows": [ROWS[0]]}), "r0")
    assert run(tmp_path, [turn[0], *first, *turn[1:]]) is None
    held(run(tmp_path, [*turn[:-1], *first, turn[-1]]), "AB#812 AC-2")


def test_the_end_of_a_review_with_no_findings(tmp_path):
    clean = say("I traced the filter and found nothing. Verdict: ship. Shall I (a) approve it, or (b) is it chat only?")
    held(run(tmp_path, [typed(CMD), *READ, clean], background=BG), "no criteria record")     # a server of the review still runs
    short = say("I traced the filter and found nothing.\n\nVerdict: ship\n\n**Approve it on GitHub, or chat only?**")
    held(run(tmp_path, [typed(CMD, "u2"), *READ, short], background=BG), "no criteria record")
    later = say("Two areas are open. After the verdict the choice is: approve, or chat only.\nShall I go on?")
    assert run(tmp_path, [typed(CMD, "u3"), *READ, later], background=BG) is None


def test_a_report_with_a_table_is_checked_while_something_runs(tmp_path):
    turn = [typed(CMD), *READ, *TEST, *made(table(tmp_path)), say("Verdict: ship. Shall I post it?")]
    held(run(tmp_path, turn, background=BG), "does not show the row")
    held(run(tmp_path, [typed(CMD, "u2"), *turn[1:-1], say("All is checked.")]), "does not show the row")      # a table alone is an end too
    assert run(tmp_path, [typed(CMD, "u3"), *turn[1:-1], say("The last check still runs.")], background=BG) is None


def test_the_verdict_alone_is_an_end(tmp_path):
    held(run(tmp_path, [typed(CMD), *READ, say("Two problems, so: fix-then-ship.")]), "no criteria record")


def test_a_subagent_does_not_wait_for_the_tasks_of_the_session(tmp_path):
    """The list holds itself and its siblings."""
    held(run(tmp_path, [typed(CMD), *READ, say("Verdict: ship")], event="SubagentStop", agent="a9", background=BG), "no criteria record")


def test_a_notification_is_not_the_persons_next_message(tmp_path):
    note = {**notification(), "message": {"content": [{"type": "text", "text": "<task-notification>done</task-notification>"}]}}
    turn = review(tmp_path)
    held(run(tmp_path, [typed(CMD), say("Verdict: ship"), note, say("The server has stopped.")]), "no criteria record")
    assert run(tmp_path, [*turn[:-1], note, turn[-1]]) is None


def test_the_letters_of_a_list_are_not_the_closing_question(tmp_path):
    wait = say("Under review: (a) the server, (b) the client, (c) the scripts. The verdict comes when they report.")
    assert run(tmp_path, [typed(CMD), *READ, wait], background=BG) is None


def test_another_skill_after_a_review_that_was_left(tmp_path):
    def command(name, uuid):
        return [typed(f"<command-message>{name}</command-message>\n<command-name>/{name}</command-name>", uuid),
                {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": f"Base directory for this skill: C:\\x\\{name}"}]}}]
    left = [typed(CMD), *READ, say("Which organization is AB#812 in?")]
    assert run(tmp_path, [*left, *command("scrutinize", "u2"), say("Verdict: rework")]) is None
    held(run(tmp_path, [*left, typed("contoso", "u3"), say(END)]), "no criteria record")
    model = typed("<command-name>/model</command-name>", "u4")       # not a skill: the review goes on
    held(run(tmp_path, [*left, model, say(END)]), "no criteria record")


def test_only_the_last_review_counts(tmp_path):
    held(run(tmp_path, [*review(tmp_path), typed(CMD, "u2"), say(END)]), "no criteria record")


def test_a_second_review_opens_the_code_again(tmp_path):
    """D-069: every row is checked again, against the newest code."""
    first, out = review(tmp_path), table(tmp_path)
    end = [*made(out, "r2"), say(shown(out) + END)]
    held(run(tmp_path, [*first, typed(CMD, "u2"), *end]), "shop/orders.py:14", "since this review began")
    assert run(tmp_path, [*first, typed(CMD, "u3"), *READ, *TEST, *end]) is None
    sub = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True, exist_ok=True)
    for at, ok in (("2026-12-25T09:59:00.000Z", False), ("2026-12-25T10:03:00.000Z", True)):     # before and after u4 began
        sub.write_text("\n".join(json.dumps({**e, "timestamp": at}) for e in (*READ, *TEST)), encoding="utf-8")
        assert (run(tmp_path, [*first, typed(CMD, f"u4{ok}"), *end]) is None) == ok
    sub.unlink()
    # the skill loaded again in one review, before there was a table: what was opened still counts
    assert run(tmp_path, [typed(CMD), *READ, *TEST, use("s", "Skill", {"skill": "review-pr"}), result("s", "ok"), *end]) is None


# ---- what it holds

def problem(tmp_path, *words, **kw):
    shutil.rmtree(tmp_path / "state", ignore_errors=True)       # each one is a first hold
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


def test_half_of_a_split_criterion_does_not_cover_it(tmp_path):
    half = {**ROWS[0], "id": "AC-1a", "text": "the first day counts"}
    problem(tmp_path, "AB#812 AC-1a", "other part", record={"rows": [half, ROWS[1]]})


@pytest.mark.parametrize("change, words", [
    ({"result": None}, "result"), ({"result": "ok"}, "result"), ({"result": ["passes"]}, "result"), ({"does": None}, "what the PR does"),
    ({"evidence": []}, "no evidence"), ({"how": None}, "how"), ({"test": None}, "test"),
    ({"how": "test", "evidence": [{"file": "shop/orders.py"}]}, "command"),
    ({"how": "test", "evidence": [{"command": "git fetch -q; git show abc:tests/test_filter.py | head -40"}]}, "no command that runs a test"),
    ({"result": "does-not-pass"}, "why"), ({"result": "not-checked"}, "why"), ({"result": "not-in-this-pr", "written": "the PR body"}, "rest"),
    ({"evidence": [{"command": "python -m pytest tests/other.py"}]}, "never run"),
    ({"evidence": [{"file": "shop/other.py:3"}], "how": "read"}, "never opened"),
    ({"evidence": [{"file": "x"}], "how": "read"}, "never opened"),
])
def test_a_row_that_is_not_complete_or_not_proved(tmp_path, change, words):
    problem(tmp_path, "AC-1", words, record={"rows": rows((0, change))}) if "never" not in words else \
        problem(tmp_path, words, record={"rows": rows((0, change))})


def test_work_left_out_on_purpose_is_not_held(tmp_path):
    r = rows((1, {"result": "not-in-this-pr", "written": "the PR body", "rest": "AB#815", "evidence": None, "why": None}))
    out = review(tmp_path, record={"rows": r})
    assert run(tmp_path, out) is None and "not in this PR - written in the PR body; the rest: AB#815" in json.dumps(out)


def test_a_line_that_is_no_criterion_needs_only_its_why(tmp_path):
    r = rows((1, {"result": "not-checked", "why": "a list of screens, no criterion", "does": None, "evidence": None}))
    assert run(tmp_path, review(tmp_path, record={"rows": r})) is None


def test_what_the_script_does_not_count_is_told_to_the_person(tmp_path):
    c = {**crit("both days count", "an empty range is refused", also=["the file has a header", "it is in UTC"]),
         "left": ["Comments", "Links"], "rest": "It must work offline. " * 9}
    t = kept(tickets=[ticket("AB#812", c)])
    line = shown(table(tmp_path, tickets=t)).splitlines()[-1]
    assert line.startswith("AB#812: the script does not count \u201cComments\u201d, \u201cLinks\u201d, \u201cIt must work offline.")
    assert "2 more criteria in its description (\u201cthe file has a header\u201d; \u201cit is in UTC\u201d)" in line and len(line) < 380
    assert run(tmp_path, review(tmp_path, tickets=t)) is None
    problem(tmp_path, "the script does not count", tickets=t, report="\n".join(shown(table(tmp_path, tickets=t)).splitlines()[:-1]))
    assert "does not count" not in shown(table(tmp_path))
    own = {**crit(), "left": ["How to test"]}       # the ticket's own text, when its parent's criteria are used; the parent once
    two = kept([name("AB#812", source="AB#800"), name("AB#813", source="AB#800")],
               [ticket("AB#812", own, "AB#800"), ticket("AB#813", crit(), "AB#800"), ticket("AB#800", {**crit("a"), "left": ["Notes"]})])
    one = {"rows": [{**ROWS[0], "ticket": "AB#800"}]}
    out = shown(table(tmp_path, one, two))
    assert "AB#812: the script does not count \u201cHow to test\u201d" in out and out.count("AB#800: the script does not count \u201cNotes\u201d") == 1
    problem(tmp_path, "`AB#800: the script does not count", record=one, tickets=two, report="\n".join(out.splitlines()[:-1]))     # the line of each
    bold = out.replace("AB#800: the", "- **AB#800**: the")
    assert bold != out and run(tmp_path, review(tmp_path, one, two, report=bold)) is None


def test_a_line_that_only_names_other_work_is_not_told_to_the_person(tmp_path):
    """Four in ten real tickets have one; a line that is always there is not read."""
    refs = ["Related: #184, #309.", "Figma: Badge component"]
    t = kept(tickets=[ticket("AB#812", {**crit("a", "b"), "left": refs})])
    assert "does not count" not in shown(table(tmp_path, tickets=t))
    t = kept(tickets=[ticket("AB#812", {**crit("a", "b"), "left": [*refs, "Related", "Design: match the frame"]})])
    assert "does not count \u201cRelated\u201d, \u201cDesign: match the frame\u201d;" in shown(table(tmp_path, tickets=t))
    for asks in ("Links: every link opens in a new tab", "Related: #184. The export must also work offline."):
        assert asks in shown(table(tmp_path, tickets=kept(tickets=[ticket("AB#812", {**crit("a", "b"), "left": [asks]})])))


def test_a_split_criterion_is_shown_in_the_tickets_own_words(tmp_path):
    """A part that got no row is seen only there: the text of a part is the reviewer's."""
    c = crit("the export has a header, is in UTC, and refuses an empty range")
    c["items"].append({"id": "AC-2", "text": "the page", "children": [{"id": "AC-2.1", "text": "loads and sorts"}]})
    t = kept(tickets=[ticket("AB#812", c)])
    parts = {"rows": [{**ROWS[0], "id": i, "text": i} for i in ("AC-1a", "AC-1b", "AC-2.1a", "AC-2.1b")]}
    good = shown(table(tmp_path, parts, t))
    line = "AB#812 AC-1: split by the reviewer; the ticket says \u201cthe export has a header, is in UTC, and refuses an empty range\u201d"
    assert good.count(line) == 1 and "AB#812 AC-2.1: split by the reviewer; the ticket says \u201cloads and sorts\u201d" in good
    assert run(tmp_path, review(tmp_path, parts, t)) is None
    problem(tmp_path, "`AB#812 AC-1: split by the reviewer", record=parts, tickets=t, report=good.replace(line, ""))
    assert "split by" not in shown(table(tmp_path))
    c = crit("the export:")
    c["items"][0]["children"] = [{"id": f"AC-1.{i}", "text": x} for i, x in enumerate(("has a header", "is in UTC", "refuses an empty range"), 1)]
    out = shown(table(tmp_path, {"rows": parts["rows"][:2]}, kept(tickets=[ticket("AB#812", c)])))
    assert "the ticket says \u201cthe export: has a header; is in UTC; refuses an empty range\u201d" in out


def test_every_line_under_the_table_is_shown(tmp_path):
    def without(words, record, tickets):
        whole = shown(table(tmp_path, record, tickets))
        assert run(tmp_path, review(tmp_path, record, tickets)) is None
        problem(tmp_path, words, record=record, tickets=tickets, report="\n".join(x for x in whole.splitlines() if words not in x))
    without("the ticket has no list of criteria", {"rows": [{**ROWS[0], "text": "it loads"}]}, kept(tickets=[ticket("AB#812", crit(prose=True))]))
    without("it has no criteria of its own", {"rows": [{**ROWS[0], "ticket": "AB#800"}]},
            kept([name("AB#812", source="AB#800")], [ticket("AB#812", crit(), "AB#800"), ticket("AB#800", crit("wide"))]))
    k = kept([name("AB#812", source="AB#800")], [ticket("AB#812", crit(), "AB#800"), ticket("AB#800", crit("wide"))])
    one = {"rows": [{**ROWS[0], "ticket": "AB#800"}]}
    link = shown(table(tmp_path, one, k)).replace("AB#812: it", "[AB#812](https://dev.azure.com/contoso/Shop/_workitems/edit/812): it")
    assert "](https" in link and run(tmp_path, review(tmp_path, one, k, report=link)) is None
    without("no rows", {"rows": [], "noRows": [{"ticket": "AB#812", "why": "a title only"}]}, kept([name("AB#812", source=None)], [ticket("AB#812", crit())]))
    without("only mentioned", {"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": False, "why": "the follow-up"}]},
            kept([name("AB#812"), name("AB#815", "body")], [ticket("AB#812", crit("a", "b")), ticket("AB#815", crit("c"))]))


def test_each_unread_ticket_is_named(tmp_path):
    t = kept([name("AB#811", read=False, why="HTTP 404"), name("AB#812"), name("AB#813", read=False, why="HTTP 404")])
    good = shown(table(tmp_path, tickets=t))
    problem(tmp_path, "criteria not read: AB#813", tickets=t, report="For AB#813.\n" + good.replace("criteria not read: AB#813 - HTTP 404", ""))
    one = good.replace("criteria not read: AB#813 - HTTP 404", "").replace("criteria not read: AB#811 - ", "**Criteria not read**: AB#811, AB#813 - ")
    assert run(tmp_path, review(tmp_path, tickets=t, report=one)) is None


def test_the_state_of_ci_is_a_run_of_the_tests(tmp_path):
    for i, cmd in enumerate(("gh pr view 14 --json statusCheckRollup --jq .", "gh pr view 14 --json title,statusCheckRollup", "gh pr checks 14")):
        r = rows((0, {"evidence": [{"command": cmd}]}))
        turn = review(tmp_path, record={"rows": r}, before=(*READ, use("c", "Bash", {"command": cmd}), result("c", "SUCCESS")))
        assert run(tmp_path, [typed(CMD, f"c{i}"), *turn[1:]]) is None, cmd
    r = rows((0, {"evidence": [{"command": "gh pr view 14 --json title"}]}))
    problem(tmp_path, "no command that runs a test", record={"rows": r})


def test_a_file_that_is_read_with_its_name_in_quotes_was_opened(tmp_path):
    for i, cmd in enumerate(('head -80 "C:/x/shop/orders.py"', "grep -n 'def' \"shop/orders.py\"", 'cd x && tail -5 "shop/orders.py"')):
        turn = review(tmp_path, before=(*TEST, use("h", "Bash", {"command": cmd}), result("h", "def in_range")))
        assert run(tmp_path, [typed(CMD, f"h{i}"), *turn[1:]]) is None, cmd
    names = [use("h", "Bash", {"command": 'git ls-files | grep "orders" | head -5'}), result("h", "shop/orders.py")]
    problem(tmp_path, "never opened", before=(*TEST, *names))


def test_a_link_to_the_code_counts_when_the_file_was_opened(tmp_path):
    link = "https://github.com/contoso/shop/blob/abc/shop/{}.py#L14"
    assert run(tmp_path, review(tmp_path, record={"rows": rows((1, {"evidence": [{"page": link.format("orders")}]}))})) is None
    problem(tmp_path, "never opened", record={"rows": rows((1, {"evidence": [{"page": link.format("other")}]}))})


def test_a_table_that_is_not_in_the_report_is_held(tmp_path):
    problem(tmp_path, "AB#812 AC-1", "report", report="All good.")
    good = shown(table(tmp_path))
    problem(tmp_path, "AB#812 AC-2", report=good.replace("does not pass", "passes"))
    assert run(tmp_path, review(tmp_path, report=good.replace("| passes", "| \u2705 **passes**").replace("| does", "| \u274c does"))) is None


def test_a_ticket_named_only_in_the_body_must_be_sorted(tmp_path):
    t = kept(named=[name("AB#812"), name("AB#815", "body")],
             tickets=[ticket("AB#812", crit("both days count", "an empty range is refused")), ticket("AB#815", crit("export"))])
    problem(tmp_path, "AB#815", "fixes", tickets=t)
    only = {"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": False, "why": "the follow-up"}]}
    assert run(tmp_path, review(tmp_path, record=only, tickets=t)) is None
    assert "AB#815: only mentioned - the follow-up" in shown(table(tmp_path, only, t))
    problem(tmp_path, "AB#815", "why", record={"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": False}]}, tickets=t)
    problem(tmp_path, "AB#815 AC-1", record={"rows": ROWS, "sorted": [{"ticket": "AB#815", "fixes": True}]}, tickets=t)


def test_a_ticket_in_the_text_of_a_commit_is_sorted_too(tmp_path):
    k = kept([name("AB#812"), name("AB#607", "commit text")], [ticket("AB#812", crit("a", "b")), ticket("AB#607", crit("c"))])
    problem(tmp_path, "AB#607 is named only in", tickets=k)
    said = {"rows": ROWS, "sorted": [{"ticket": "AB#607", "fixes": False, "why": "its code is the pattern"}]}
    assert run(tmp_path, review(tmp_path, said, k)) is None


def test_a_ticket_in_the_title_cannot_be_dropped(tmp_path):
    problem(tmp_path, "AB#812", "title", record={"rows": ROWS, "sorted": [{"ticket": "AB#812", "fixes": False, "why": "x"}]})


def test_the_parents_criteria_and_two_tickets_with_one_parent(tmp_path):
    t = kept(named=[name("AB#812", source="AB#800"), name("AB#813", source="AB#800")],
             tickets=[ticket("AB#812", crit(), "AB#800"), ticket("AB#813", crit(), "AB#800"), ticket("AB#800", crit("wide"))])
    assert run(tmp_path, review(tmp_path, record={"rows": [{**ROWS[0], "ticket": "AB#800"}]}, tickets=t)) is None
    problem(tmp_path, "AB#800 AC-1", record={"rows": []}, tickets=t)
    assert table(tmp_path, {"rows": []}, t).count("AB#800 AC-1 has no row") == 1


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
    problem(tmp_path, "AB#812 has no row", record=why, tickets=kept(tickets=[ticket("AB#812", crit(prose=True))]))     # nor for a paragraph of them


def test_two_rows_with_one_name(tmp_path):
    problem(tmp_path, "AB#812 AC-1 has two rows", record={"rows": [*ROWS, ROWS[0]]})


def test_an_unread_ticket_ends_with_the_line(tmp_path):
    t = kept(named=[name("AB#812", read=False, why="HTTP 401")], tickets=[])
    good = shown(table(tmp_path, {"rows": []}, t))
    assert "criteria not read: AB#812 - HTTP 401" in good
    assert run(tmp_path, review(tmp_path, record={"rows": []}, tickets=t)) is None
    problem(tmp_path, "criteria not read", record={"rows": []}, tickets=t, report="nothing")


def test_an_unread_parent_ends_with_the_line_too(tmp_path):
    t = kept(named=[name("AB#812", source=None, missing="its parent AB#800 could not be read: HTTP 503")], tickets=[ticket("AB#812", crit())])
    good = shown(table(tmp_path, {"rows": []}, t))
    assert "criteria not read: AB#812 - its parent AB#800 could not be read: HTTP 503" in good and "no list" not in good
    assert run(tmp_path, review(tmp_path, record={"rows": []}, tickets=t)) is None
    problem(tmp_path, "criteria not read", record={"rows": []}, tickets=t, report="nothing")


def test_no_ticket_named_and_a_pull_request_not_read(tmp_path):
    t = kept(named=[], tickets=[])
    assert run(tmp_path, review(tmp_path, record={}, tickets=t)) is None
    problem(tmp_path, "no ticket named", record={}, tickets=t, report="nothing")
    odd = kept(named=[], tickets=[], ignored=["#812: GitHub knows no issue with this number", "#5: a pull request"])
    assert shown(table(tmp_path, {}, odd)) == "no ticket named (#812: GitHub knows no issue with this number)"
    out = shown(table(tmp_path, tickets=kept(ignored=["#813: GitHub knows no issue with this number", "#5: a pull request"])))
    assert out.endswith("\n#813: GitHub knows no issue with this number") and "a pull request" not in out
    t = kept(named=[], tickets=[], error="the pull request could not be read: HTTP 404")
    assert "criteria not read: the pull request" in shown(table(tmp_path, {}, t))
    problem(tmp_path, "`criteria not read: <why>`", record={}, tickets=t, report="nothing")
    assert run(tmp_path, review(tmp_path, record={}, tickets=t)) is None


def test_a_ticket_file_of_an_earlier_review_does_not_count(tmp_path):
    problem(tmp_path, "older than this review", tickets=kept(readAt="2026-12-25T09:59:00Z"))


def test_the_evidence_may_come_from_a_subagent_but_not_from_the_record_itself(tmp_path):
    turn = review(tmp_path, before=TEST)
    held(run(tmp_path, turn), "shop/orders.py:14")
    record = json.dumps({"tickets": "t.json", "rows": ROWS})
    for own in ([use("w", "Bash", {"command": f"cat > criteria.json <<E\n{record}\nE"}), result("w", "")],
                [use("w", "Bash", {"command": f"python - <<E\nrows = {ROWS}\nE"}), result("w", "")],
                [use("w", "Read", {"file_path": "criteria.json"}), result("w", "1\t" + record)],
                [use("w", "Read", {"file_path": "tool-results/a.txt"}), result("w", "     1\tticket file: t.json\n     2\tsee shop/orders.py")],
                [use("w", "Bash", {"command": "cd x; python -I y/pr_tickets.py contoso/shop#14"}),
                 result("w", "ticket file: t.json\nThe bug is in shop/orders.py\n--- end ---")]):
        shutil.rmtree(tmp_path / "state")       # each form is a first hold
        held(run(tmp_path, [turn[0], *own, *turn[1:]]), "shop/orders.py:14")
    sub = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True, exist_ok=True)
    sub.write_text("\n".join(json.dumps(e) for e in READ), encoding="utf-8")
    assert run(tmp_path, turn) is None


def test_the_run_that_read_the_tickets_proves_a_row_about_a_ticket(tmp_path):
    url = "https://dev.azure.com/contoso/shop/_workitems/edit/812"
    t = kept(tickets=[{**ticket("AB#812", crit("merged before #815 starts", "an empty range is refused")), "url": url}])
    ran = 'python -I "y/scripts/pr_tickets.py" https://github.com/contoso/shop/pull/14'
    look = [use("p", "Bash", {"command": f"cd x && {ran} > t.txt; cat t.txt"}), result("p", "ticket file: t.json\nAB#815 [Task, New]\n--- end ---")]
    for proof in ({"command": ran}, {"page": url}):
        one = {"rows": rows((0, {"how": "read", "test": "none", "evidence": [proof]}))}
        assert run(tmp_path, review(tmp_path, one, t, before=(*READ, *look))) is None
    own = {"rows": rows((0, {"evidence": [{"command": 'python -I "x/scripts/criteria_table.py" --input criteria.json'}]}))}
    problem(tmp_path, "never run", record=own, tickets=t)       # the table does not prove itself


@pytest.mark.parametrize("spec", [
    "shop/orders.py:14-20", "shop/orders.py#L14-L20", "shop/orders.py line 14", "shop/orders.py:14 (in_range)", "shop/orders.py (line 14)",
    "shop/orders.py::in_range", "`shop/orders.py:14`", "shop/orders.py:14, shop/orders.py:20", "shop/orders.py:14; :20",
    "shop/orders.py:14 and 20", "shop/orders.py @ abc123", "shop/orders.py:14 in_range", "shop/orders.py#L14 in_range", "shop/orders.py - in_range"])
def test_a_real_file_counts_however_its_line_is_written(tmp_path, spec):
    assert run(tmp_path, review(tmp_path, record={"rows": rows((1, {"evidence": [{"file": spec}]}))})) is None


@pytest.mark.parametrize("spec", ["`python -m pytest tests/test_filter.py`", "$ python -m pytest tests/test_filter.py",
                                  "python -m pytest tests/test_filter.py -q (2 passed)", "python -m pytest tests/test_filter.py -> 2 passed"])
def test_a_real_command_counts_also_with_a_remark(tmp_path, spec):
    assert run(tmp_path, review(tmp_path, record={"rows": rows((0, {"evidence": [{"command": spec}]}))})) is None


def test_a_command_with_an_echo_in_it_is_found_as_it_was_run(tmp_path):
    whole = 'cd shop\necho "== tests =="\npython -m pytest tests/test_range.py -q; echo done'
    ran = [use("m", "Bash", {"command": whole}), result("m", "3 passed")]
    for i, cited in enumerate((whole, whole.replace("\n", " "), "python -m pytest tests/test_range.py -q")):
        out = review(tmp_path, record={"rows": rows((0, {"evidence": [{"command": cited}]}))}, before=(*READ, *ran))
        assert run(tmp_path, [typed(CMD, f"e{i}"), *out[1:]]) is None, cited


def test_a_name_that_was_only_mentioned_is_no_evidence(tmp_path):
    cited = "dotnet test Shop.sln"
    for i, only in enumerate((use("m", "Bash", {"command": "ls tests", "description": f"See if {cited} can run"}),
                              use("m", "Grep", {"pattern": cited, "path": ".github"}), use("m", "Agent", {"prompt": f"run {cited}"}),
                              use("m", "Bash", {"command": f'echo "next: {cited}"; ls'}))):
        out = review(tmp_path, record={"rows": rows((0, {"evidence": [{"command": cited}]}))}, before=(*READ, only, result("m", "ok")))
        held(run(tmp_path, [typed(CMD, f"u{i}"), *out[1:]]), "never run")
    for i, only in enumerate((use("m", "Grep", {"pattern": "in_range", "path": "tests"}), use("m", "Glob", {"pattern": "**/orders.py"}))):
        out = review(tmp_path, before=(*TEST, only, result("m", "shop/orders.py")))       # a list of names shows no code
        held(run(tmp_path, [typed(CMD, f"n{i}"), *out[1:]]), "never opened")
    page = "https://docs.contoso.com/spec/filter"
    out = {"rows": rows((1, {"evidence": [{"page": page}]}))}
    asked = [use("m", "Agent", {"prompt": f"see {page}"}), result("m", "ok")]
    held(run(tmp_path, [typed(CMD, "p1"), *review(tmp_path, out, before=(*READ, *TEST, *asked))[1:]]), "never opened")
    opened = [use("m", "WebFetch", {"url": page, "prompt": "p"}), result("m", "both days count")]
    assert run(tmp_path, [typed(CMD, "p2"), *review(tmp_path, out, before=(*READ, *TEST, *opened))[1:]]) is None


def test_a_look_in_the_same_command_as_a_script_counts(tmp_path):
    out = table(tmp_path)
    before = made("12 def in_range\n" + out, before="cat shop/orders.py; ")
    assert run(tmp_path, [typed(CMD), *TEST, *before, say(shown(out) + END)]) is None
    after = [use("d", "Bash", {"command": "python -I y/pr_tickets.py contoso/shop#14; gh pr diff 14"}),
             result("d", "ticket file: t.json\nthe text\n--- end ---\n+++ b/shop/orders.py\n+x")]
    assert run(tmp_path, [typed(CMD), *TEST, *after, *made(out), say(shown(out) + END)]) is None


def test_the_scripts_of_this_skill_can_be_reviewed_themselves(tmp_path):
    own = [{"ticket": "AB#812", "id": f"AC-{i}", "does": "d", "result": "passes", "how": "test", "test": "t", "evidence": ev}
           for i, ev in ((1, [{"file": "scripts/pr_tickets.py:9"}, {"command": "python -m pytest scripts/test_pr_tickets.py"}]),
                         (2, [{"file": "hooks/criteria-gate.py:9"}, {"command": "python -m pytest scripts/test_criteria_table.py"}]))]
    looks = [use("g", "Bash", {"command": "git show abc:scripts/pr_tickets.py abc:hooks/criteria-gate.py"}), result("g", "9 import re"),
             use("t", "Bash", {"command": "python -m pytest scripts/test_pr_tickets.py -q; python -m pytest scripts/test_criteria_table.py -q"}), result("t", "32 passed")]
    assert run(tmp_path, review(tmp_path, record={"rows": own}, before=looks)) is None


# ---- the holds

def test_a_review_whose_skill_did_not_know_the_table_is_not_held(tmp_path):
    def loaded(text):
        return {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": f"Base directory for this skill: C:\\x\\skills\\review-pr\n\n{text}"}]}}
    end = [say("Verdict: ship"), typed("post it"), say("Posted, with the verdict.")]
    assert run(tmp_path, [typed(CMD), loaded("the text from before the table"), *end]) is None
    now = (ROOT / "skills" / "review-pr" / "SKILL.md").read_text(encoding="utf-8")
    held(run(tmp_path, [typed(CMD), loaded(now), *end]), "no criteria record")


def test_a_record_that_is_gone_holds_only_the_turn_that_wrote_it(tmp_path):
    turn = review(tmp_path, before=(*READ, *TEST, *look(14)))
    for f in (tmp_path / "criteria-table").glob("criteria-*.json"):     # the temp folder was cleaned
        f.unlink()
    held(run(tmp_path, turn), "could not be read")
    assert run(tmp_path, [*turn, typed("post it"), say("Posted, with the verdict.")]) is None


def test_three_holds_then_a_warning_that_names_what_is_missing(tmp_path):
    turn = review(tmp_path, record={"rows": [ROWS[0]]})
    for _ in range(3):
        held(run(tmp_path, turn), "AC-2")
    out = run(tmp_path, turn)
    assert "decision" not in out and "AC-2" in out["systemMessage"]
    assert run(tmp_path, turn) is None
    state = [json.loads(f.read_text()) for f in (tmp_path / "state").glob("*.json")]
    assert len(state) == 1 and state[0]["released"] and state[0]["problems"]


def test_the_count_begins_again_when_the_person_types(tmp_path):
    turn = [typed(CMD), *READ, say(END)]
    for _ in range(2):
        held(run(tmp_path, turn), "no criteria record")
    turn += [typed("go on", "u2"), say(END)]
    for _ in range(3):
        held(run(tmp_path, turn), "no criteria record")
    assert "let go" in run(tmp_path, turn)["systemMessage"]
    assert run(tmp_path, [*turn, typed("and now?", "u3"), say(END)]) is None        # let go: the whole review


def test_a_review_in_a_subagent_is_checked_before_it_is_handed_back(tmp_path):
    turn = [typed(CMD), *READ]
    out = run(tmp_path, turn, event="PreToolUse", agent="a9", tool_name="SubagentHandback", tool_input={"message": END})
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    held(run(tmp_path, [*turn, say(END)], event="SubagentStop", agent="a9"), "no criteria record")


def handback(tmp_path, turn, message, agent="a9"):
    return run(tmp_path, turn, event="PreToolUse", agent=agent, tool_name="SubagentHandback", tool_input={"message": message})


def test_the_caller_of_a_subagent_must_get_the_table(tmp_path):
    """Its caller reads only the hand-back: a table shown on the way is lost."""
    turn = review(tmp_path)
    out = handback(tmp_path, turn, "No findings. Verdict: ship. The Criteria table is above.")
    assert "does not show the row" in out["hookSpecificOutput"]["permissionDecisionReason"]
    good = turn[-1]["message"]["content"][0]["text"]
    assert handback(tmp_path, turn[:-1], good) is None
    after = [*turn[:-1], use("h", "SubagentHandback", {"message": good}), result("h", "ok")]
    assert run(tmp_path, after, event="SubagentStop", agent="a9") is None
    assert run(tmp_path, turn, event="SubagentStop", agent="a9") is None        # with no hand-back: its last text


def test_a_big_review_in_a_subagent_may_use_what_its_own_agents_opened(tmp_path):
    turn = review(tmp_path, before=TEST)
    good = turn[-1]["message"]["content"][0]["text"]
    assert "shop/orders.py" in handback(tmp_path, turn, good)["hookSpecificOutput"]["permissionDecisionReason"]
    (tmp_path / "sess" / "subagents" / "agent-b1.jsonl").write_text("\n".join(json.dumps(e) for e in READ), encoding="utf-8")
    assert handback(tmp_path, turn, good) is None


def test_the_person_hears_that_a_subagents_review_was_let_go(tmp_path):
    turn = [typed(CMD), *READ]
    for _ in range(4):
        handback(tmp_path, turn, "Verdict: ship")
    main = [typed("review PR 14 in a subagent"), use("g", "Agent", {"prompt": "/review-pr 14"}), result("g", "Verdict: ship"), say("Done.")]
    out = run(tmp_path, main)
    assert "decision" not in out and "not checked" in out["systemMessage"] and run(tmp_path, main) is None


def test_a_locked_count_file_is_tried_again(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("gate", GATE)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    monkeypatch.setenv("CRITERIA_GATE_STATE", str(tmp_path / "state"))
    real, tries = os.replace, []

    def replace(a, b):      # Windows refuses while another program looks at the file
        tries.append(a)
        if len(tries) < 3:
            raise PermissionError(5, "Access is denied")
        real(a, b)

    monkeypatch.setattr(gate.os, "replace", replace)
    gate.save_state(str(tmp_path / "state" / "x.json"), {"n": 1})
    assert gate.load_state(str(tmp_path / "state" / "x.json")) == {"n": 1} and len(tries) == 3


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
    assert len(s["hooks"]["SubagentStop"]) == 1 and s["hooks"]["PreToolUse"][0]["matcher"] == "SubagentHandback|AskUserQuestion"
    shipped = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert [e["matcher"] for e in shipped if "criteria-gate" in json.dumps(e)] == ["SubagentHandback|AskUserQuestion"]
    assert (tmp_path / ".claude" / "hooks" / "criteria-gate.py").exists() and (tmp_path / ".claude" / "hooks" / "criteria_table.py").exists()
