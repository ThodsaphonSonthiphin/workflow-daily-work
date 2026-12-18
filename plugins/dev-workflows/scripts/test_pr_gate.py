"""Tests for the PR gate hook (ADRs 0481, 0482; D-028 to D-041).

Unit tests load hooks/pr-gate.py as a module. The branch tests build a real bare remote and
a clone in a temp folder, so the behind-base check runs real git with no network. The
subprocess tests drive the hook as the harness does: the payload as UTF-8 bytes on stdin.
"""

import importlib.util
import json
import os
import subprocess
import sys

import pytest

HOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks")
HOOK = os.path.join(HOOKS, "pr-gate.py")

_spec = importlib.util.spec_from_file_location("pr_gate", HOOK)
pg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pg)

BODY = """## One C# type for the call log message

**Work item:** [AB#607](https://dev.azure.com/Contoso/Shop/_workitems/edit/607), Task under Story AB#159.
Depends on: none

> Done when: "A unit test reads a sample message."

The queue had no type. This adds one.

### Check against AB#607

| #607 asks | Where / evidence |
|---|---|
| round trip | `ReadThenWrite_GivesTheSameJson` |

### Tests

`dotnet test`: 67 passed, 0 failed.
Already failing on base: none
Not tested: the queue reader (not built yet)

### What needs your approval

- No migration, no package, no CI, no auth, no secrets, no breaking change.
"""


# ---- the command ---------------------------------------------------------------

def cmds(command, shell="bash"):
    return pg.pr_commands(command, shell)


def test_plain_commands_are_not_pr_commands():
    assert cmds("git status") == []
    assert cmds("gh pr view 12 --json body") == []
    assert cmds("gh pr list --state open") == []


def test_create_flags_are_read():
    (verb, got, pos, unknown), = cmds(
        'gh pr create -R contoso/shop --base develop --head 607-x --title "feat: a (AB#607)" '
        '--body-file "C:/t/body.md" --draft')
    assert verb == "create" and pos == [] and unknown == []
    assert got == {"repo": "contoso/shop", "base": "develop", "head": "607-x",
                   "title": "feat: a (AB#607)", "body_file": "C:/t/body.md", "draft": True}


def test_equals_form_and_short_flags():
    (_, got, _, _), = cmds("gh pr create -B develop -t 'a b' -F=body.md -d")
    assert got == {"base": "develop", "title": "a b", "body_file": "body.md", "draft": True}


def test_a_create_named_in_quotes_or_a_comment_is_not_one():
    assert cmds('echo "then run gh pr create --fill"') == []
    assert cmds("# gh pr create --fill\ngit status") == []
    assert cmds("cat <<'EOF'\ngh pr create --fill\nEOF") == []


def test_create_after_a_separator_is_one():
    assert [c[0] for c in cmds("git push -u origin x && gh pr create --fill")] == ["create"]
    assert [c[0] for c in cmds("cd /c/r; gh.exe pr new --fill")] == ["create"]


def test_powershell_backtick_continuation():
    (_, got, _, _), = cmds('gh pr create `\n  --base develop `\n  --title "a" `\n  --body-file b.md',
                           "powershell")
    assert got == {"base": "develop", "title": "a", "body_file": "b.md"}


def test_a_shell_variable_value_is_unknown():
    (_, _, _, unknown), = cmds('gh pr create --title "$T" --body-file b.md --base develop')
    assert unknown == ["--title"]
    (_, _, _, unknown), = cmds("gh pr create --title '$5 fix' --body-file b.md --base develop")
    assert unknown == []


def test_edit_reads_its_target():
    (verb, got, pos, _), = cmds("gh pr edit 125 -R contoso/shop --body-file b.md")
    assert verb == "edit" and pos == ["125"] and got["body_file"] == "b.md"


FOOT = "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)"


@pytest.mark.parametrize("command,shell,key", [
    # a bash line continuation, with the heredoc body models write
    (f"gh pr edit 123 \\\n  --title \"feat: x\" \\\n  --body \"$(cat <<'EOF'\n## Summary\n\n{FOOT}\nEOF\n)\"",
     "bash", "body"),
    (f'gh pr edit 125 --body="{FOOT}"', "bash", "body"),
    (f'gh pr edit 125 "--body" "{FOOT}"', "bash", "body"),
    (f'gh pr -R contoso/shop edit 125 --body "{FOOT}"', "bash", "body"),
    ('gh pr --repo "contoso/shop" create --fill', "bash", "fill"),
    ("command gh pr create --fill", "bash", "fill"),
    ("env GH_TOKEN=x gh pr create --fill", "bash", "fill"),
    ("time gh pr create --fill", "bash", "fill"),
    ('bash -lc "gh pr create --fill"', "bash", "fill"),
    ("x=`gh pr create --fill`", "bash", "fill"),
    ('& "C:\\Program Files\\GitHub CLI\\gh.exe" pr create --fill', "powershell", "fill"),
    ('powershell -NoProfile -Command "gh pr edit 12 --body x"', "bash", "body"),
])
def test_every_shape_of_a_pr_command_is_read(command, shell, key):
    # read: the flag is seen, or the command is seen and refused as unreadable (fail closed)
    found = cmds(command, shell)
    assert len(found) == 1 and (key in found[0][1] or found[0][3]), found


def test_a_flag_before_the_verb_gives_the_repo():
    (_, got, _, _), = cmds('gh pr -R contoso/shop create --title t --body-file b.md --base d')
    assert got["repo"] == "contoso/shop"


@pytest.mark.parametrize("command,shell", [
    ("gh pr edit 12 @a", "powershell"),
    ("gh pr edit 12 $EXTRA", "bash"),
])
def test_an_argument_held_in_a_variable_is_unknown(command, shell):
    (_, _, _, unknown), = cmds(command, shell)
    assert unknown


def test_powershell_doubled_apostrophe_is_one():
    (_, got, _, unknown), = cmds("gh pr create --base d --title 'don''t drop' --body-file b.md", "powershell")
    assert got["title"] == "don't drop" and unknown == []


def test_an_escaped_backtick_in_a_bash_title_is_text():
    (_, got, _, unknown), = cmds('gh pr create --base d --title "feat: \\`ips_raw\\` keeps" --body-file b.md')
    assert got["title"] == "feat: `ips_raw` keeps" and unknown == []
    (_, _, _, unknown), = cmds('gh pr create --base d --title "feat: `date`" --body-file b.md')
    assert unknown == ["--title"]


def test_equals_quoted_values_are_read():
    (_, got, _, _), = cmds('gh pr create --base develop --title="feat: a (AB#607)" --body-file="C:/t/body.md"')
    assert got["title"] == "feat: a (AB#607)" and got["body_file"] == "C:/t/body.md"


@pytest.mark.parametrize("command,expected", [
    ("gh api repos/contoso/shop/pulls -f title=a -f head=x -f base=develop", True),
    ("gh api repos/contoso/shop/pulls --method POST --input p.json", True),
    ("gh api repos/contoso/shop/pulls/12 -X PATCH -f body=hello", True),
    ("gh api repos/contoso/shop/pulls/12 -X PATCH -f base=develop", False),
    ("gh api repos/contoso/shop/pulls", False),
    ("gh api repos/contoso/shop/pulls/12/reviews --method POST --input r.json", False),
    ("gh api repos/contoso/shop/pulls/12/comments/9/replies --method POST -F body=@f", False),
    ('echo "gh api repos/contoso/shop/pulls -f title=a"', False),
])
def test_direct_api(command, expected):
    assert pg.direct_api(command, "bash") is expected


# ---- the text --------------------------------------------------------------------

def test_the_sample_body_is_clean():
    assert pg.text_problems("feat: a (AB#607)", BODY) == []


@pytest.mark.parametrize("text", [
    "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)",
    "Generated with Claude Code",
    "Generated by Copilot",
    "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>",
    "This change was written by AI.",
    "Implemented with Claude.",
    "AI-assisted change.",
    "AI-generated.",
    "Assisted-by: Claude",
    "Made using Claude Code.",
    "- Drafted with help from ChatGPT.",
    "The description was generated with an LLM.",
])
def test_attribution_is_found(text):
    assert pg.attribution_in(text)
    assert any("ADR 0481" in p for p in pg.text_problems("t", BODY + "\n" + text))


@pytest.mark.parametrize("text", [
    "The AI Creditor Enquiry Agent logs one message per call.",
    "Gemini extracts the PPSR fields; this PR changes the retry.",
    "Co-authored-by: Dana Smith <dana@contoso.example>",
    "The report is generated with the new template.",
    # what an AI product does is product text, not attribution (the Creditor Enquiry Agent)
    "The reply is generated by AI Creditor Enquiry Agent.",
    "The PPSR fields are produced by Gemini.",
    "Answers are generated by GPT-4o from the knowledge base.",
    "The summary is created with Claude Sonnet.",
    "The embedding is generated by an LLM call.",
    "Built with Copilot Studio, the agent answers creditors.",
    "AI-generated summaries are stored per case.",
    "The plugin adds a Claude Code hook.",
])
def test_product_text_is_not_attribution(text):
    assert pg.attribution_in(text) == []


@pytest.mark.parametrize("line", ["Fixes AB#607", "closes #12", "Resolved [AB#607](http://x)",
                                  "Fixed contoso/shop#12", "Done AB#607",
                                  "Closes https://github.com/contoso/shop/issues/12"])
def test_a_state_keyword_is_refused(line):
    assert any("D-029" in p for p in pg.text_problems("t", BODY + "\n" + line))


@pytest.mark.parametrize("line", [
    "See AB#608 and #12, which this does not fix yet.",
    "Not done: AB#608 (the queue reader).",
    "Step 2 is done #3 follows.",
    "Won't fix #12 here.",
])
def test_a_plain_ticket_link_is_fine(line):
    assert pg.text_problems("t", BODY + "\n" + line) == []


def test_the_skills_own_example_passes_the_text_checks():
    ref = os.path.join(os.path.dirname(HOOKS), "skills", "open-pr", "references", "pr-body.md")
    text = open(ref, encoding="utf-8").read()
    example = text.split("## A filled example")[1].split("```markdown\n")[1].split("\n```")[0]
    assert pg.text_problems("feat(ips-sync): ips_raw keeps only the fields the sync reads (AB#394)", example) == []


def test_the_record_entry_script_writes_the_record(work):
    entry = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pr_check_record.py")
    p = subprocess.run([sys.executable, "-I", entry, "--repo", "contoso/shop", "--head", "607-x",
                        "--base", "develop", "--title-file", str(work.title), "--body-file", str(work.body),
                        "--cwd", str(work.clone)], capture_output=True, text=True,
                       env={**os.environ, "OPEN_PR_HOME": str(work.tmp / "records")})
    assert p.returncode == 0, p.stderr
    assert "record: " in p.stdout and "the gate will refuse" not in p.stdout
    assert pg.load_record("contoso/shop", "607-x")["title"] == "feat: b (AB#607)"


@pytest.mark.parametrize("part", ["Depends on:", "Not tested:", "### What needs your approval",
                                  "### Tests"])
def test_each_required_part_is_asked_for(part):
    body = "\n".join(line for line in BODY.splitlines() if not line.startswith(part))
    problems = pg.text_problems("t", body)
    assert len(problems) == 1 and "D-028" in problems[0]


def test_an_edit_of_the_title_alone_checks_only_the_title():
    assert pg.text_problems("a title", None) == []
    assert pg.text_problems("\U0001F916 a title", None)


# ---- a real branch -----------------------------------------------------------------

def git(cwd, *args):
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


@pytest.fixture
def work(tmp_path, monkeypatch):
    """A clone on branch 607-x, one commit ahead of origin/develop, with a clean record."""
    remote = tmp_path / "remote" / "contoso" / "shop.git"
    remote.mkdir(parents=True)
    git(remote, "init", "--bare", "-b", "develop")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", str(remote), "clone")
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(clone, "config", k, v)
    git(clone, "checkout", "-b", "develop")
    (clone / "a.txt").write_text("a\n")
    git(clone, "add", "."); git(clone, "commit", "-m", "base (AB#600)")
    git(clone, "push", "-u", "origin", "develop")
    git(clone, "checkout", "-b", "607-x")
    (clone / "b.txt").write_text("b\n")
    git(clone, "add", "."); git(clone, "commit", "-m", "feat: b (AB#607)")
    git(clone, "push", "-u", "origin", "607-x")
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    monkeypatch.setenv("OPEN_PR_HOME", str(tmp_path / "records"))
    w = type("W", (), {})()
    w.tmp, w.clone, w.remote, w.home = tmp_path, clone, remote, home
    w.body = tmp_path / "body.md"
    w.title = tmp_path / "title.txt"
    w.body.write_text(BODY, encoding="utf-8")
    w.title.write_text("feat: b (AB#607)\n", encoding="utf-8")
    return w


def record(w, findings=None, body=None, title=None):
    args = ["--repo", "contoso/shop", "--head", "607-x", "--base", "develop",
            "--title-file", str(title or w.title), "--body-file", str(body or w.body),
            "--cwd", str(w.clone)]
    if findings is not None:
        f = w.tmp / "findings.json"
        f.write_text(json.dumps(findings), encoding="utf-8")
        args += ["--findings", str(f)]
    assert pg.record_main(args) == 0
    return pg.record_dir("contoso/shop", "607-x")


CREATE = 'gh pr create --base develop --title "feat: b (AB#607)" --body-file "{body}"'


def run_gate(w, command, tool="Bash", session="s1"):
    return pg.gate({"tool_name": tool, "tool_input": {"command": command},
                    "cwd": str(w.clone), "session_id": session}, str(w.home))


def test_a_checked_branch_is_asked_not_allowed(work):
    d = record(work)
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "ask"
    assert "607-x" in reason and "develop" in reason and "contoso/shop" in reason and "a ready" in reason


def test_a_draft_is_named_in_the_question(work):
    d = record(work)
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")) + " --draft")
    assert verdict == "ask" and "a draft" in reason


def test_no_record_is_denied_and_names_the_skill(work):
    verdict, reason = run_gate(work, CREATE.format(body=work.body))
    assert verdict == "deny" and "no PR check record" in reason and "open-pr" in reason


def test_a_branch_behind_its_base_is_denied(work):
    d = record(work)
    other = work.tmp / "other"
    git(work.tmp, "clone", str(work.remote), "other")
    for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git(other, "config", k, v)
    (other / "c.txt").write_text("c\n")
    git(other, "add", "."); git(other, "commit", "-m", "another (AB#601)"); git(other, "push")
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "is behind origin/develop" in reason and "D-030" in reason
    assert "pending" not in pg.load_record("contoso/shop", "607-x")


def test_a_rebased_branch_needs_a_new_record(work):
    d = record(work)
    (work.clone / "d.txt").write_text("d\n")
    git(work.clone, "add", "."); git(work.clone, "commit", "-m", "more (AB#607)")
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "check the branch again" in reason
    d = record(work)
    git(work.clone, "push")
    assert run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))[0] == "ask"


def test_a_branch_whose_remote_copy_is_older_is_denied(work):
    (work.clone / "e.txt").write_text("e\n")
    git(work.clone, "add", "."); git(work.clone, "commit", "-m", "local only (AB#607)")
    d = record(work)                     # the record is for the local head
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "Push first" in reason and "origin's copy" in reason


def test_a_branch_not_on_the_remote_is_denied(work):
    git(work.clone, "checkout", "-b", "608-y")
    (work.clone / "f.txt").write_text("f\n")
    git(work.clone, "add", "."); git(work.clone, "commit", "-m", "feat: f (AB#608)")
    args = ["--repo", "contoso/shop", "--head", "608-y", "--base", "develop",
            "--title-file", str(work.title), "--body-file", str(work.body), "--cwd", str(work.clone)]
    assert pg.record_main(args) == 0
    d = pg.record_dir("contoso/shop", "608-y")
    verdict, reason = run_gate(work, f'gh pr create --base develop --head 608-y --title "feat: b (AB#607)" '
                                     f'--body-file "{os.path.join(d, "body.md")}"')
    assert verdict == "deny" and "608-y is not on origin" in reason


def test_a_base_other_than_the_drafts_is_denied(work):
    d = record(work)
    git(work.clone, "push", "origin", "develop:release")
    command = CREATE.replace("--base develop", "--base release").format(body=os.path.join(d, "body.md"))
    verdict, reason = run_gate(work, command)
    assert verdict == "deny" and "not the draft's base develop" in reason


def test_a_blocker_in_the_record_is_denied(work):
    d = record(work, findings=[{"weight": "blocker", "text": "a secret in config.json"},
                               {"weight": "major", "text": "one commit has no ticket tag"}])
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "a secret in config.json" in reason and "no ticket tag" not in reason


def test_majors_and_nits_do_not_close_the_offer(work):
    d = record(work, findings=[{"weight": "major", "text": "m"}, {"weight": "nit", "text": "n"}])
    assert run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))[0] == "ask"


def test_another_description_than_the_draft_is_denied(work):
    record(work)
    changed = work.tmp / "changed.md"
    changed.write_text(BODY + "\nOne more line.\n", encoding="utf-8")
    verdict, reason = run_gate(work, CREATE.format(body=changed))
    assert verdict == "deny" and "not the draft the person was shown" in reason


def test_another_title_than_the_draft_is_denied(work):
    d = record(work)
    command = f'gh pr create --base develop --title "feat: other" --body-file "{os.path.join(d, "body.md")}"'
    verdict, reason = run_gate(work, command)
    assert verdict == "deny" and "the title is not the one of the draft" in reason


@pytest.mark.parametrize("command,needle", [
    ("gh pr create --fill", "--fill"),
    ("gh pr create --base develop --title t --body 'x'", "--body puts"),
    ("gh pr create --base develop --title t --web", "--web"),
    ("gh pr create --base develop --title t", "no --body-file"),
    ("gh pr create --base develop --title t --body-file -", "stdin"),
    ("gh pr create --base develop --title t --body-file missing.md", "cannot be read"),
])
def test_a_description_the_gate_cannot_read_is_denied(work, command, needle):
    record(work)
    verdict, reason = run_gate(work, command)
    assert verdict == "deny" and needle in reason


def test_attribution_in_the_record_is_denied(work):
    body = work.tmp / "ai.md"
    body.write_text(BODY + "\n\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)\n",
                    encoding="utf-8")
    d = record(work, body=body)
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "ADR 0481" in reason


def test_a_variable_value_is_denied(work):
    record(work)
    verdict, reason = run_gate(work, 'gh pr create --base develop --title "$T" --body-file "$B"')
    assert verdict == "deny" and "shell variable" in reason


def test_a_repo_with_no_matching_remote_is_denied(work):
    d = record(work)
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")) + " -R fabrikam/other")
    assert verdict == "deny" and "no git remote" in reason


def test_a_multiline_edit_with_a_footer_is_denied(work):
    command = f"gh pr edit 123 \\\n  --title \"feat: x\" \\\n  --body \"$(cat <<'EOF'\n## Summary\n\n{FOOT}\nEOF\n)\""
    verdict, reason = run_gate(work, command)
    assert verdict == "deny" and "--body" in reason


def test_an_edit_with_a_splatted_argument_is_denied(work):
    verdict, reason = run_gate(work, "gh pr edit 12 @a", tool="PowerShell")
    assert verdict == "deny" and "splat" in reason


def test_other_gh_commands_pass(work):
    assert run_gate(work, "gh pr view 12 --json title,body") is None
    assert run_gate(work, "gh pr edit 12 --add-reviewer dana") is None
    assert run_gate(work, "git push -u origin 607-x") is None
    assert pg.gate({"tool_name": "Read", "tool_input": {"file_path": "x"}}, str(work.home)) is None


def test_gh_api_create_is_denied(work):
    verdict, reason = run_gate(work, "gh api repos/contoso/shop/pulls -f title=a -f head=x -f base=develop")
    assert verdict == "deny" and "gh api" in reason


def test_mcp_create_is_denied_and_a_plain_update_passes(work):
    p = {"tool_name": "mcp__github__create_pull_request", "tool_input": {"title": "a"}, "cwd": str(work.clone)}
    assert pg.gate(p, str(work.home))[0] == "deny"
    p = {"tool_name": "mcp__github__update_pull_request", "tool_input": {"state": "closed"}, "cwd": str(work.clone)}
    assert pg.gate(p, str(work.home)) is None
    p = {"tool_name": "mcp__github__update_pull_request", "tool_input": {"body": "x"}, "cwd": str(work.clone)}
    assert pg.gate(p, str(work.home))[0] == "deny"


def test_an_edit_sends_the_draft_and_does_not_measure_the_base(work, monkeypatch):
    d = record(work)
    monkeypatch.setattr(pg, "behind_problem", lambda *a: "must not be called")
    command = f'gh pr edit 607-x --title "feat: b (AB#607)" --body-file "{os.path.join(d, "body.md")}"'
    verdict, reason = run_gate(work, command)
    assert verdict == "ask" and "change the title or description" in reason


def test_an_edit_by_number_asks_gh_for_the_branch(work, monkeypatch):
    d = record(work)
    seen = []

    def fake_gh(args, cwd, timeout=20):
        seen.append(args)
        return 0, "607-x", ""
    monkeypatch.setattr(pg, "run_gh", fake_gh)
    verdict, _ = run_gate(work, f'gh pr edit 125 --body-file "{os.path.join(d, "body.md")}"')
    assert verdict == "ask" and seen[0][:3] == ["pr", "view", "125"]


# ---- the tracker project (D-041) ---------------------------------------------------

NO_TICKET_BODY = BODY.replace("[AB#607](https://dev.azure.com/Contoso/Shop/_workitems/edit/607), "
                              "Task under Story AB#159.", "none").replace("AB#607", "the ticket"
                                                                          ).replace("#607", "It")


def test_the_no_ticket_body_names_no_ticket():
    assert not pg.work_item_ticket(NO_TICKET_BODY, "ado-contoso-shop")
    assert not pg.work_item_ticket(NO_TICKET_BODY, "gh-contoso-shop")
    assert pg.text_problems("t", NO_TICKET_BODY) == []


@pytest.mark.parametrize("extra", ["Depends on: #124 (merge first)", "The badge is #123456.",
                                   "This follows #118 and AB#600."])
def test_a_number_outside_the_work_item_line_is_not_the_ticket(extra):
    body = NO_TICKET_BODY + "\n" + extra
    assert not pg.work_item_ticket(body, "ado-contoso-shop")
    assert not pg.work_item_ticket(body, "gh-contoso-shop")


def test_the_ticket_kind_follows_the_tracker():
    assert pg.work_item_ticket(BODY, "ado-contoso-shop")
    assert not pg.work_item_ticket(BODY, "gh-contoso-shop")     # AB#607 is not a GitHub issue
    gh_body = BODY.replace("**Work item:** [AB#607](https://dev.azure.com/Contoso/Shop/_workitems/edit/607)",
                           "**Work item:** #12")
    assert pg.work_item_ticket(gh_body, "gh-contoso-shop")


def runbooks(w, *folders):
    home = w.tmp / "runbook"
    for f in folders:
        (home / f).mkdir(parents=True)
    home.mkdir(exist_ok=True)
    (w.home / ".claude" / "CLAUDE.md").write_text(f"Runbooks: {home}\n", encoding="utf-8")


def no_ticket_record(w):
    body = w.tmp / "noticket.md"
    body.write_text(NO_TICKET_BODY, encoding="utf-8")
    title = w.tmp / "t2.txt"
    title.write_text("chore: tidy\n", encoding="utf-8")
    d = record(w, body=body, title=title)
    return f'gh pr create --base develop --title "chore: tidy" --body-file "{os.path.join(d, "body.md")}"'


def test_no_ticket_is_fine_outside_a_tracker_project(work):
    runbooks(work, "gh-fabrikam-other")
    git(work.clone, "fetch", "origin")
    # the base's commits carry AB#, but the runbook home has no ado-* folder
    assert run_gate(work, no_ticket_record(work))[0] == "ask"


def test_no_ticket_is_denied_in_a_github_tracker_project(work):
    runbooks(work, "gh-contoso-shop")
    verdict, reason = run_gate(work, no_ticket_record(work))
    assert verdict == "deny" and "gh-contoso-shop" in reason and "D-041" in reason


def test_no_ticket_is_denied_when_a_rule_file_links_the_ado_project(work):
    runbooks(work, "ado-contoso-shop")
    (work.clone / "CLAUDE.md").write_text("Tickets: https://dev.azure.com/Contoso/Shop/_boards\n")
    git(work.clone, "add", "."); git(work.clone, "commit", "-m", "rules (AB#607)")
    verdict, reason = run_gate(work, no_ticket_record(work))
    assert verdict == "deny" and "ado-contoso-shop" in reason


def test_no_ticket_is_denied_when_the_base_carries_ab_tags(work):
    runbooks(work, "ado-contoso-shop")
    verdict, reason = run_gate(work, no_ticket_record(work))
    assert verdict == "deny" and "ado-contoso-shop" in reason


def test_another_owners_ado_folder_does_not_make_a_tracker_project(work):
    runbooks(work, "ado-fabrikam-other")
    assert run_gate(work, no_ticket_record(work))[0] == "ask"


def test_a_stacked_pr_with_no_ticket_is_denied(work):
    runbooks(work, "ado-contoso-shop")
    body = work.tmp / "stacked.md"
    body.write_text(NO_TICKET_BODY.replace("Depends on: none", "Depends on: #124 (merge first)"),
                    encoding="utf-8")
    d = record(work, body=body)
    verdict, reason = run_gate(work, CREATE.format(body=os.path.join(d, "body.md")))
    assert verdict == "deny" and "Work item line names no ticket" in reason


# ---- as the harness runs it --------------------------------------------------------

def hook(payload, env=None):
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    p = subprocess.run([sys.executable, "-I", HOOK], input=raw, capture_output=True,
                       env={**os.environ, **(env or {})})
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_an_unrelated_command_prints_nothing():
    assert hook({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                 "tool_input": {"command": "git status"}}) is None


def test_no_payload_fails_closed():
    out = hook(b"")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_a_shell_payload_with_no_command_fails_closed():
    out = hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {}})
    d = out["hookSpecificOutput"]
    assert d["permissionDecision"] == "deny" and "fail closed" in d["permissionDecisionReason"]


def test_a_create_with_no_record_is_denied_end_to_end(work):
    out = hook({"hook_event_name": "PreToolUse", "tool_name": "PowerShell", "session_id": "s1",
                "cwd": str(work.clone),
                "tool_input": {"command": CREATE.format(body=work.body)}},
               env={"OPEN_PR_HOME": str(work.tmp / "records"),
                    "USERPROFILE": str(work.home), "HOME": str(work.home)})
    d = out["hookSpecificOutput"]
    assert d["hookEventName"] == "PreToolUse" and d["permissionDecision"] == "deny"
    assert "no PR check record" in d["permissionDecisionReason"]


@pytest.mark.parametrize("payload", [
    {"hook_event_name": "Stop", "session_id": "s1", "stop_hook_active": False},
    {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "gh pr create --fill"},
     "tool_response": {"stdout": ""}},
])
def test_an_older_installs_read_back_events_print_nothing(payload, tmp_path):
    # D-045: no hook runs after the command; a registration left by an older install is inert
    assert hook(payload, env={"OPEN_PR_HOME": str(tmp_path)}) is None


def test_record_mode_prints_the_files_and_what_the_gate_will_refuse(work, capsys):
    body = work.tmp / "kw.md"
    body.write_text(BODY + "\nFixes AB#607\n", encoding="utf-8")
    d = record(work, body=body, findings=[{"weight": "blocker", "text": "behind develop by 2"}])
    out = capsys.readouterr().out
    assert os.path.join(d, "body.md") in out and "head: " in out
    assert "the gate will refuse" in out and "D-029" in out and "behind develop by 2" in out
    assert open(os.path.join(d, "title.txt"), encoding="utf-8").read() == "feat: b (AB#607)\n"


# ---- install -----------------------------------------------------------------------

def test_install_registers_once_and_keeps_other_hooks(tmp_path):
    home = tmp_path
    (home / ".claude").mkdir()
    other = {"matcher": "Bash", "hooks": [{"type": "command", "command": "python other.py"}]}
    (home / ".claude" / "settings.json").write_text(json.dumps(
        {"permissions": {"defaultMode": "auto"}, "hooks": {"PreToolUse": [other]}}), encoding="utf-8")
    assert pg.install(str(home)) == 0
    assert pg.install(str(home)) == 0
    s = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert s["permissions"] == {"defaultMode": "auto"}
    assert s["hooks"]["PreToolUse"][0] == other
    assert len([e for e in s["hooks"]["PreToolUse"] if pg.is_gate_entry(e)]) == 1
    assert "Stop" not in s["hooks"] and "PostToolUse" not in s["hooks"]
    pre = [e for e in s["hooks"]["PreToolUse"] if pg.is_gate_entry(e)][0]
    assert pre["matcher"] == pg.MATCHER and pre["hooks"][0]["onFailure"] == "block"
    assert (home / ".claude" / "hooks" / "pr-gate.py").exists()
    assert (home / ".claude" / "settings.json.bak-pr-gate").exists()


def test_plugin_hooks_json_registers_the_pr_gate():
    with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as fh:
        hooks = json.load(fh)["hooks"]
    pre = [e for e in hooks["PreToolUse"] if "pr-gate.py" in json.dumps(e)]
    stop = [e for e in hooks.get("Stop", []) if "pr-gate.py" in json.dumps(e)]
    post = [e for e in hooks.get("PostToolUse", []) if "pr-gate.py" in json.dumps(e)]
    assert len(pre) == 1 and pre[0]["matcher"] == pg.MATCHER
    assert pre[0]["hooks"][0]["onFailure"] == "block"
    assert stop == [] and post == []     # D-045: no read-back hook


def test_install_removes_an_older_installs_read_back_hooks(tmp_path):
    home = tmp_path
    (home / ".claude").mkdir()
    gate = {"type": "command", "command": 'python -I "x/pr-gate.py"'}
    other = {"type": "command", "command": 'python -I "x/my-work-gate.py"'}
    (home / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "Stop": [{"hooks": [other]}, {"hooks": [gate]}],
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [gate]}]}}), encoding="utf-8")
    assert pg.install(str(home)) == 0
    s = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert s["hooks"]["Stop"] == [{"hooks": [other]}]       # the my-work gate stays
    assert "PostToolUse" not in s["hooks"]
    assert len([e for e in s["hooks"]["PreToolUse"] if pg.is_gate_entry(e)]) == 1
