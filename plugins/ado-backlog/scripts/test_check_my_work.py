"""Tests of check_my_work.py (ADR 0475, spec section 8)."""
import datetime, importlib.util, json, os, pathlib, shutil, subprocess, sys
import pytest

HERE = pathlib.Path(__file__).parent
_spec = importlib.util.spec_from_file_location("check_my_work", HERE / "check_my_work.py")
cmw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmw)

# The knowledge base of the fixture has no git: its state is the date of its newest file.
KB_TIME = datetime.datetime(2026, 12, 8, 9, 0).timestamp()


def board(kb_folder):
    return {
        "generatedAt": "2026-12-08T09:00:00+07:00",
        "tickets": [{"id": 394, "rev": 7}, {"id": 399, "rev": 12}, {"id": 400, "rev": 5}, {"id": 406, "rev": 9}],
        "projects": [{"pickUp": [{"id": 399}, {"id": 400}], "waitingForReview": [{"id": 394}],
                      "blocked": [{"id": 406}]}],
        "github": {"repos": [{"name": "acme/shop", "mine": [72], "waitingOnMe": [57]}]},
        "knowledgeBase": {"folder": str(kb_folder), "commit": None, "lastChange": "2026-12-08",
                          "workingDaysAgo": 0, "unavailable": None},
    }


def findings():
    return {
        "run": "2026-12-08T09:05:00+07:00", "board": "raw/board.json",
        "knowledgeBase": {"folder": "", "commit": None, "lastChange": "2026-12-08", "reused": False, "unavailable": None},
        "items": [
            {"kind": "work-deadline", "what": "export", "due": "2026-12-12", "ticket": 399,
             "source": "wiki/a.md", "sourceDate": "2026-12-07", "mark": "reported"},
            {"kind": "work-deadline", "what": "board pack", "due": "2026-12-12", "ticket": None,
             "draft": {"title": "Board pack export", "type": "User Story", "parent": 310, "sprint": "Sprint 4"},
             "source": "wiki/a.md", "sourceDate": "2026-12-07", "mark": "reported"},
            {"kind": "reminder", "what": "weekly update", "due": "Tue", "source": "wiki/a.md", "sourceDate": "2026-12-08", "mark": "reported"},
        ],
        "blocks": [{"ticket": 406, "rev": 9, "verdict": "still-blocked", "source": "wiki/a.md", "sourceDate": "2026-12-08"}],
        "pick": {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 2, "reason": "a teammate waits on you"},
        "drafts": [],
    }


def make_day(tmp_path):
    """A day folder whose findings.json passes, and its knowledge base (no git, newest file 2026-12-08).
    Task 10's gate tests import it."""
    kb = tmp_path / "kb"
    (kb / "wiki").mkdir(parents=True)
    page = kb / "wiki" / "a.md"
    page.write_text("x", encoding="utf-8")
    os.utime(page, (KB_TIME, KB_TIME))
    d = tmp_path / "day"
    (d / "raw").mkdir(parents=True)
    (d / "raw" / "board.json").write_text(json.dumps(board(kb)), encoding="utf-8")
    f = findings()
    f["knowledgeBase"]["folder"] = str(kb)
    (d / "findings.json").write_text(json.dumps(f), encoding="utf-8")
    return d


@pytest.fixture
def day(tmp_path):
    return make_day(tmp_path)


def kb_of(day):
    return pathlib.Path(json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"])


def edit(day, change):
    p = day / "findings.json"
    f = json.loads(p.read_text(encoding="utf-8"))
    change(f)
    p.write_text(json.dumps(f), encoding="utf-8")


def test_a_complete_record_passes(day):
    assert cmw.check(str(day)) == []


def test_no_board_fails_step_1(tmp_path):
    assert cmw.check(str(tmp_path))[0].startswith("step 1")


def test_no_findings_fails(day):
    (day / "findings.json").unlink()
    assert "no findings.json" in cmw.check(str(day))[0]


def test_findings_older_than_the_board_fail(day):
    edit(day, lambda f: f.update(run="2026-12-08T08:00:00+07:00"))
    assert any(p.startswith("step 1") for p in cmw.check(str(day)))


def test_another_knowledge_base_state_fails_step_2(day):
    edit(day, lambda f: f["knowledgeBase"].update(lastChange="2026-12-01"))
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))


def test_a_knowledge_base_that_changed_after_the_findings_fails_step_2(day):
    # spec section 8 step 2: compared with the folder's CURRENT state, not the board's
    newer = kb_of(day) / "wiki" / "b.md"
    newer.write_text("y", encoding="utf-8")
    t = datetime.datetime(2026, 12, 9, 8, 0).timestamp()
    os.utime(newer, (t, t))
    assert any(p.startswith("step 2") and "2026-12-09" in p for p in cmw.check(str(day)))


def _git(*args, cwd):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   cwd=cwd, check=True, capture_output=True)


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_a_git_knowledge_base_is_compared_with_its_current_commit(day):
    kb = kb_of(day)
    _git("init", "-q", cwd=kb)
    _git("add", "-A", cwd=kb)
    _git("commit", "-q", "-m", "one", cwd=kb)
    head = subprocess.run(["git", "-C", str(kb), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert cmw.kb_state(str(kb)) == head
    edit(day, lambda f: f["knowledgeBase"].update(commit=head[:7]))     # a short hash names the same commit
    assert cmw.check(str(day)) == []
    (kb / "wiki" / "b.md").write_text("y", encoding="utf-8")
    _git("add", "-A", cwd=kb)
    _git("commit", "-q", "-m", "two", cwd=kb)
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))


def test_a_deadline_with_neither_ticket_nor_draft_fails_step_3(day):
    edit(day, lambda f: f["items"][1].pop("draft"))
    assert any("step 3" in p and "draft" in p for p in cmw.check(str(day)))


def test_a_ticket_not_on_the_board_fails_step_3(day):
    edit(day, lambda f: f["items"][0].update(ticket=999))
    assert any("#999" in p for p in cmw.check(str(day)))


def test_a_missing_source_file_fails_step_3(day):
    edit(day, lambda f: f["items"][2].update(source="wiki/nope.md"))
    assert any("wiki/nope.md" in p for p in cmw.check(str(day)))


def test_a_blocked_ticket_with_no_verdict_fails_step_4(day):
    edit(day, lambda f: f.update(blocks=[]))
    assert any("#406" in p and "step 4" in p for p in cmw.check(str(day)))


def test_a_verdict_for_an_old_revision_fails_step_4(day):
    edit(day, lambda f: f["blocks"][0].update(rev=8))
    assert any("revision" in p for p in cmw.check(str(day)))


@pytest.mark.parametrize("pick", [
    {"kind": "ticket", "id": 399, "rule": 4, "reason": "Active work"},                      # Pick up next
    {"kind": "ticket", "id": 394, "rule": 4, "reason": "its review came back"},             # Waiting for review
    {"kind": "pr", "repo": "acme/shop", "number": 72, "rule": 3, "reason": "your PR, changes requested"},
    {"kind": "deadline", "item": 1, "rule": 1, "reason": "due tomorrow, no ticket yet"},    # spec section 6 rule 1
])
def test_every_kind_of_pick_the_rules_allow_passes(day, pick):
    edit(day, lambda f: f.update(pick=pick))
    assert cmw.check(str(day)) == []


@pytest.mark.parametrize("pick", [
    {"kind": "ticket", "id": 406, "rule": 4, "reason": "x"},        # blocked, not pick-up
    {"kind": "pr", "repo": "acme/shop", "number": 58, "rule": 2, "reason": "x"},
    {"kind": "pr", "repo": "acme/shop", "number": 72, "rule": 2, "reason": "x"},   # mine: rule 3, not a review
    {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 3, "reason": "x"},   # waiting on me: rule 2
    {"kind": "deadline", "item": 0, "rule": 1, "reason": "x"},     # that deadline has a ticket
    {"kind": "deadline", "item": 2, "rule": 1, "reason": "x"},     # a reminder
    {"kind": "deadline", "item": 7, "rule": 1, "reason": "x"},     # no such item
    {"kind": "deadline", "item": 1, "rule": 4, "reason": "x"},     # a deadline pick is rule 1
    {"kind": "ticket", "id": 399, "rule": 9, "reason": "x"},
    {"kind": "ticket", "id": 399, "rule": 4, "reason": " "},
    {"kind": "none", "reason": "nothing"},                            # there is work
    {"kind": "task", "id": 399, "rule": 4, "reason": "x"},
])
def test_a_wrong_pick_fails_step_4(day, pick):
    edit(day, lambda f: f.update(pick=pick))
    assert any(p.startswith("step 4") for p in cmw.check(str(day)))


def test_no_knowledge_base_passes_only_with_a_reason(day):
    b = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    b["knowledgeBase"] = {"folder": None, "commit": None, "lastChange": None, "workingDaysAgo": None,
                          "unavailable": "no Knowledge base: line in CLAUDE.md"}
    (day / "raw" / "board.json").write_text(json.dumps(b), encoding="utf-8")
    edit(day, lambda f: f.update(items=[], knowledgeBase={"unavailable": None}))
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))
    edit(day, lambda f: f.update(knowledgeBase={"unavailable": "no Knowledge base: line in CLAUDE.md"}))
    assert cmw.check(str(day)) == []


def _transcript(tmp_path, commands):
    lines = [{"type": "user", "message": {"role": "user", "content": "what do I work on?"}}]
    for i, c in enumerate(commands):
        lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{i}", "name": c[0], "input": c[1]}]}})
        lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": f"t{i}", "content": "ok"}]}})
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
    return str(p)


def test_the_transcript_must_show_a_knowledge_base_read_after_the_board(day, tmp_path):
    kb = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"]
    board_run = ("PowerShell", {"command": "dotnet run my-work.cs -- --full"})
    t = _transcript(tmp_path, [board_run])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))
    t = _transcript(tmp_path, [("Read", {"file_path": kb + "\\wiki\\a.md"}), board_run])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))     # read BEFORE the board does not count
    t = _transcript(tmp_path, [board_run, ("Grep", {"pattern": "#406", "path": kb.replace("\\", "/")})])
    assert cmw.check(str(day), t) == []


def test_reused_findings_pass_only_against_the_run_before(day, tmp_path):
    # ADR 0475 step 2: the evidence is findings.prev.json, which my-work.cs --full moved there (Task 5)
    edit(day, lambda f: f["knowledgeBase"].update(reused=True))
    t = _transcript(tmp_path, [("PowerShell", {"command": "dotnet run my-work.cs -- --full"})])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # no findings.prev.json
    (day / "readings.jsonl").write_text(json.dumps({"source": "kb", "key": "overview", "fingerprint": "2026-12-08"})
                                        + "\n", encoding="utf-8")
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # a line the agent wrote is not evidence
    prev = findings()
    prev["knowledgeBase"]["lastChange"] = "2026-12-01"
    (day / "findings.prev.json").write_text(json.dumps(prev), encoding="utf-8")
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # the run before read another state
    prev["knowledgeBase"]["lastChange"] = "2026-12-08"
    (day / "findings.prev.json").write_text(json.dumps(prev), encoding="utf-8")
    assert cmw.check(str(day), t) == []


FEEDBACK = {"type": "user", "isMeta": True, "hookText": True, "uuid": "f1",
            "message": {"role": "user", "content": "Stop hook feedback:\nmy-work gate (ADR 0475): ..."}}
TYPED = {"type": "user", "uuid": "u1", "message": {"role": "user", "content": "what do I work on?"}}


def test_stop_hook_feedback_is_not_a_typed_prompt():
    # measured in Task 1's probe: the feedback of a Stop block is a user entry with isMeta true
    assert cmw.is_typed(TYPED) and not cmw.is_typed(FEEDBACK)
    tool_result = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1", "content": "ok"}]}}
    assert not cmw.is_typed(tool_result)
    entries = [{"type": "user", "uuid": "u0", "message": {"content": "earlier"}}, TYPED,
               {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "PowerShell",
                                                               "input": {"command": "dotnet run my-work.cs -- --full"}}]}},
               tool_result, FEEDBACK]
    turn, first = cmw.this_turn(entries)
    assert first is TYPED and len(turn) == 4
    assert [(i, n) for i, n, _ in cmw.tool_uses(turn)] == [("b1", "PowerShell")]
    assert cmw.is_board_run(cmw.tool_uses(turn)[0][2])


def test_the_cli_exits_1_and_lists_the_problems(day):
    edit(day, lambda f: f.update(blocks=[]))
    r = subprocess.run([sys.executable, "-I", str(HERE / "check_my_work.py"), str(day)], capture_output=True, text=True)
    assert r.returncode == 1 and "#406" in r.stdout


def test_dotnet_seven_digit_times_are_read(day):
    b = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    b["generatedAt"] = "2026-12-08T09:00:00.2497181+07:00"
    (day / "raw" / "board.json").write_text(json.dumps(b), encoding="utf-8")
    edit(day, lambda f: f.update(run="2026-12-08T09:00:00.1000000+07:00"))
    assert any(p.startswith("step 1") and "older" in p for p in cmw.check(str(day)))
    edit(day, lambda f: f.update(run="2026-12-08T09:00:01.0000000+07:00"))
    assert cmw.check(str(day)) == []


# ---- fix round 1 ------------------------------------------------------------------------

BOARD_RUN = ("PowerShell", {"command": "dotnet run my-work.cs -- --full"})


def _kb_forms_pass(day, tmp_path, tool, inp):
    t = _transcript(tmp_path, [BOARD_RUN, (tool, inp)])
    return cmw.check(str(day), t) == []


def test_a_write_naming_the_folder_is_not_a_read(day, tmp_path):
    kb = str(kb_of(day))
    t = _transcript(tmp_path, [BOARD_RUN, ("Write", {"file_path": str(day / "findings.json"), "content": kb})])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))
    t = _transcript(tmp_path, [BOARD_RUN, ("Edit", {"file_path": kb + "/wiki/a.md", "new_string": "x"})])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))


def test_a_sibling_folder_with_the_same_start_is_not_a_read(day, tmp_path):
    kb = str(kb_of(day))
    for path in (kb + "-old/wiki/a.md", kb + "-old"):
        t = _transcript(tmp_path, [BOARD_RUN, ("Read", {"file_path": path})])
        assert any(p.startswith("step 2") for p in cmw.check(str(day), t))


@pytest.mark.parametrize("tool,field", [("Read", "file_path"), ("Grep", "path"), ("Glob", "pattern"),
                                        ("Bash", "command"), ("PowerShell", "command"), ("Agent", "prompt")])
def test_every_read_tool_and_its_field_counts(day, tmp_path, tool, field):
    kb = str(kb_of(day))
    assert _kb_forms_pass(day, tmp_path, tool, {field: "look in " + kb + "\\wiki\\a.md please"})


def test_the_long_form_counts(day, tmp_path):
    assert _kb_forms_pass(day, tmp_path, "Read", {"file_path": os.path.realpath(str(kb_of(day))) + "/wiki/a.md"})


def test_the_short_name_form_counts(day, tmp_path, monkeypatch):
    monkeypatch.setattr(cmw, "_win_names", lambda folder: ["C:/PROGRA~1/KBSHRT"])
    assert _kb_forms_pass(day, tmp_path, "Read", {"file_path": "C:\\PROGRA~1\\KBSHRT\\wiki\\a.md"})


def test_the_git_bash_form_counts(day, tmp_path, monkeypatch):
    monkeypatch.setattr(cmw, "_win_names", lambda folder: [])
    folder = "C:\\Users\\me\\Docs\\KB"
    forms = cmw.folder_forms(folder)
    assert cmw.names_folder("cat /c/Users/me/Docs/KB/wiki/a.md", forms)
    assert cmw.names_folder("cat /c/Users/me/Docs/KB", forms)


def test_the_tilde_form_counts(day, tmp_path, monkeypatch):
    monkeypatch.setattr(cmw, "_win_names", lambda folder: [])
    folder = os.path.join(os.path.expanduser("~"), "Documents", "KB")
    forms = cmw.folder_forms(folder)
    assert cmw.names_folder("ls ~/Documents/KB/wiki", forms)
    assert not cmw.names_folder("ls ~/Documents/KB-old/wiki", forms)


def test_a_non_ascii_folder_counts(tmp_path):
    folder = str(tmp_path / "ฐานความรู้ café")
    forms = cmw.folder_forms(folder)
    assert cmw.names_folder(folder + "\\wiki\\ก.md", forms)
    assert cmw.names_folder('grep x "' + folder.replace("\\", "/") + '"', forms)


def test_reused_with_a_stale_prev_still_passes_with_a_real_read(day, tmp_path):
    edit(day, lambda f: f["knowledgeBase"].update(reused=True))
    prev = findings()
    prev["knowledgeBase"]["lastChange"] = "2026-12-01"
    (day / "findings.prev.json").write_text(json.dumps(prev), encoding="utf-8")
    kb = str(kb_of(day))
    t = _transcript(tmp_path, [BOARD_RUN, ("Grep", {"pattern": "x", "path": kb})])
    assert cmw.check(str(day), t) == []
    t = _transcript(tmp_path, [BOARD_RUN])
    msg = [p for p in cmw.check(str(day), t) if p.startswith("step 2")][0]
    assert "findings.prev.json" in msg and "transcript" in msg


def test_invalid_json_is_a_problem_not_a_crash(day):
    (day / "findings.json").write_text("{not json", encoding="utf-8")
    assert "findings.json is not valid JSON" in cmw.check(str(day))[0]
    (day / "raw" / "board.json").write_text("", encoding="utf-8")
    assert cmw.check(str(day))[0].startswith("step 1") and "board.json" in cmw.check(str(day))[0]


def test_a_row_that_is_not_an_object_is_a_problem_not_a_crash(day):
    edit(day, lambda f: f["items"].append("oops"))
    assert any(p.startswith("step 3") and "items[3]" in p for p in cmw.check(str(day)))
    edit(day, lambda f: f["blocks"].append(5))
    assert any(p.startswith("step 4") and "blocks[1]" in p for p in cmw.check(str(day)))


def test_a_run_time_without_an_offset_is_a_problem_not_a_crash(day):
    edit(day, lambda f: f.update(run="2026-12-08T09:05:00"))
    assert any("step 1" in p and "no UTC offset" in p for p in cmw.check(str(day)))


def test_compaction_and_notification_entries_are_not_typed_prompts():
    base = {"type": "user", "message": {"role": "user", "content": "text"}}
    assert cmw.is_typed(base)
    for extra in ({"isCompactSummary": True}, {"isVisibleInTranscriptOnly": True},
                  {"origin": {"kind": "task-notification"}}, {"promptSource": "system"}):
        assert not cmw.is_typed({**base, **extra})
    entries = [TYPED, {**base, "isCompactSummary": True}, {**base, "origin": {"kind": "task-notification"}}]
    _, first = cmw.this_turn(entries)
    assert first is TYPED


def test_a_source_date_that_does_not_parse_fails_step_3(day):
    edit(day, lambda f: f["items"][2].update(sourceDate="yesterday"))
    assert any(p.startswith("step 3") and "sourceDate" in p for p in cmw.check(str(day)))


def test_an_item_kind_outside_the_kinds_fails_step_3(day):
    edit(day, lambda f: f["items"][2].update(kind="chore"))
    assert any(p.startswith("step 3") and "chore" in p for p in cmw.check(str(day)))


def test_a_verdict_outside_the_verdicts_fails_step_4(day):
    edit(day, lambda f: f["blocks"][0].update(verdict="maybe"))
    assert any(p.startswith("step 4") and "maybe" in p for p in cmw.check(str(day)))


def test_rule_2_on_a_ticket_pick_fails_step_4(day):
    edit(day, lambda f: f.update(pick={"kind": "ticket", "id": 399, "rule": 2, "reason": "x"}))
    assert any(p.startswith("step 4") and "rule 2" in p for p in cmw.check(str(day)))


def test_git_that_cannot_run_falls_back_to_the_boards_state(day, monkeypatch):
    kb = kb_of(day)
    (kb / ".git").mkdir()
    b = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    b["knowledgeBase"]["commit"] = "abc1234def"
    (day / "raw" / "board.json").write_text(json.dumps(b), encoding="utf-8")

    def no_git(*a, **k):
        raise FileNotFoundError("git")
    monkeypatch.setattr(cmw.subprocess, "run", no_git)
    assert cmw.kb_state(str(kb)) == cmw.CANNOT
    edit(day, lambda f: f["knowledgeBase"].update(commit="abc1234def"))
    assert cmw.check(str(day)) == []
    edit(day, lambda f: f["knowledgeBase"].update(commit="ffff999", lastChange=None))
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))


@pytest.mark.parametrize("cmd,expected", [
    ("dotnet run my-work.cs -- --full", True),
    ("$env:UseAppHost='false'; dotnet run --no-cache -p:UseAppHost=false plugins/x/scripts/my-work.cs --full", True),
    ('& "C:\\Program Files\\dotnet\\dotnet.exe" run "C:\\x\\my-work.cs" -- --full', True),
    ("dotnet C:/x/my-work.cs --full", True),
    ("dotnet run my-work.cs", False),
    ("dotnet run my-work.cs -- --full-history", False),
    ("grep -n -- '--full' plugins/ado-backlog/scripts/my-work.cs", False),
    ("git log --oneline --full-history -- plugins/ado-backlog/scripts/my-work.cs", False),
])
def test_is_board_run_needs_dotnet_on_the_script_and_a_whole_full_token(cmd, expected):
    assert cmw.is_board_run({"command": cmd}) is expected


# ---- final fix wave (F2, F3, F4, F6) ------------------------------------------------------

SKILL_STEP_1 = ('$env:UseAppHost = "false"; dotnet run --no-cache -p:UseAppHost=false '
                '"C:/Users/First Last/.claude/plugins/cache/wdw/ado-backlog/0.6.0/scripts/my-work.cs" -- --full')


@pytest.mark.parametrize("cmd,expected", [
    ('dotnet run -p:UseAppHost=false "C:/Users/First Last/x/my-work.cs" -- --full', True),
    (SKILL_STEP_1, True),
    ("dotnet run -p:UseAppHost=false 'C:/Users/First Last/x/my-work.cs' -- --full", True),
    ("dotnet run my-work.cs -- --fixture C:/f --full", False),
    ("dotnet run plugins/ado-backlog/scripts/my-work.cs -- --fixture examples/my-work-fixture "
     "--today 2026-12-04 --full --temp-root C:/t", False),
])
def test_is_board_run_reads_quoted_paths_colon_options_and_skips_fixture_runs(cmd, expected):
    assert cmw.is_board_run({"command": cmd}) is expected


@pytest.mark.parametrize("template", ["cd {kb}; ls", "git -C {kb}&& git log", "ls {kb}|head", "(ls {kb})",
                                      "ls {kb}, {kb}2", "ls {kb}>out.txt"])
def test_a_folder_followed_by_a_shell_separator_counts(day, tmp_path, template):
    kb = str(kb_of(day))
    assert _kb_forms_pass(day, tmp_path, "Bash", {"command": template.format(kb=kb)})


@pytest.mark.parametrize("tool,cmd", [
    ("Bash", "echo '{{\"source\": \"kb\", \"key\": \"{kb}/wiki/a.md\"}}' >> '{day}/readings.jsonl'"),
    ("PowerShell", r"Add-Content -Path '{day}\readings.jsonl' -Value 'read {kb}\wiki\a.md'"),
])
def test_a_command_that_writes_readings_jsonl_is_not_a_read(day, tmp_path, tool, cmd):
    kb = str(kb_of(day))
    t = _transcript(tmp_path, [BOARD_RUN, (tool, {"command": cmd.format(kb=kb, day=str(day))})])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))


@pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")
def test_a_record_built_from_a_real_full_board_passes(tmp_path):
    # contract: the fields the checker reads are the fields my-work.cs --full writes
    sys.path.insert(0, str(HERE))
    from test_my_work import run
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    (day,) = (root / "my-work" / "fixture-org").iterdir()
    b = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    revs = {t["id"]: t["rev"] for t in b["tickets"]}
    pick_up = [r["id"] for p in b["projects"] for r in p["pickUp"]]
    blocked = [r["id"] for p in b["projects"] for r in p["blocked"]]
    assert pick_up and blocked and b["knowledgeBase"]["unavailable"]
    f = {
        "run": datetime.datetime.now().astimezone().isoformat(), "board": "raw/board.json",
        "knowledgeBase": {"unavailable": b["knowledgeBase"]["unavailable"]},
        "items": [],
        "blocks": [{"ticket": i, "rev": revs[i], "verdict": "still-blocked"} for i in blocked],
        "pick": {"kind": "ticket", "id": pick_up[0], "rule": 4, "reason": "first in Pick up next"},
        "drafts": [],
    }
    (day / "findings.json").write_text(json.dumps(f), encoding="utf-8")
    assert cmw.check(str(day)) == []
