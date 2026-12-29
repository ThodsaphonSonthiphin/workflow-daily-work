"""Offline tests of update-ticket.cs (ADR 0476): --fixture reads item-<id>.json and records every request."""
import json, os, pathlib, shutil, subprocess
import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")
SCRIPT = pathlib.Path(__file__).with_name("update-ticket.cs")
ITEM = {"id": 430, "rev": 4, "fields": {"System.Tags": "Blocked; IPS", "System.TeamProject": "Acme", "System.State": "Active"},
        "relations": [{"rel": "System.LinkTypes.Dependency-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/460"},
                      {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/196"}]}


def run(tmp_path, ops, real=False, files=None):
    fx = tmp_path / "fx"
    fx.mkdir(exist_ok=True)
    (fx / "item-430.json").write_text(json.dumps(ITEM), encoding="utf-8")
    for name, text in (files or {}).items():
        (fx / name).write_text(text, encoding="utf-8")
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"operations": ops}), encoding="utf-8")
    env = dict(os.environ, UseAppHost="false", AZDO_ORG="fixture-org", AZDO_DRY_RUN="false" if real else "true")
    r = subprocess.run(["dotnet", "run", str(SCRIPT), "--", str(inp), "--fixture", str(fx), "--json"],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=900)
    return r.returncode, (json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else None), r.stdout + r.stderr


REMOVE = {"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked", "comment": "Unblocked: answer came (email, 2026-12-07)."}


def test_dry_run_writes_nothing(tmp_path):
    code, out, _ = run(tmp_path, [REMOVE])
    assert code == 0 and out["mode"] == "dry-run"
    assert out["changes"] == [{"ticket": 430, "op": "remove-tag", "before": "Blocked; IPS", "after": "IPS"}]
    assert [r["method"] for r in out["requests"]] == ["GET"]


def test_real_run_patches_with_a_revision_test_and_posts_the_comment(tmp_path):
    code, out, _ = run(tmp_path, [REMOVE], real=True)
    assert code == 0 and out["mode"] == "real"
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert patch["path"] == "/_apis/wit/workitems/430?api-version=7.1"
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4},
                                         {"op": "replace", "path": "/fields/System.Tags", "value": "IPS"}]
    post = next(r for r in out["requests"] if r["method"] == "POST")
    assert post["path"] == "/Acme/_apis/wit/workItems/430/comments?api-version=7.1-preview.4"
    assert json.loads(post["body"]) == {"text": "Unblocked: answer came (email, 2026-12-07)."}


def test_a_ticket_that_moved_stops_before_any_write(tmp_path):
    code, out, text = run(tmp_path, [dict(REMOVE, rev=3)], real=True)
    assert code == 2 and "#430 moved: revision 4, the draft was made at 3" in text
    assert "PATCH" not in text


def test_remove_predecessor_removes_that_relation_only(tmp_path):
    code, out, _ = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "remove-predecessor", "predecessor": 460}], real=True)
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4}, {"op": "remove", "path": "/relations/0"}]


def test_add_tag_and_set_state(tmp_path):
    code, out, _ = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-tag", "tag": "Waiting on Lead"},
                                  {"ticket": 430, "rev": 4, "op": "set-state", "state": "Closed"}], real=True)
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4},
                                         {"op": "replace", "path": "/fields/System.Tags", "value": "Blocked; IPS; Waiting on Lead"},
                                         {"op": "add", "path": "/fields/System.State", "value": "Closed"}]


def test_dry_run_prints_and_lists_the_planned_patch(tmp_path):
    ops = [{"ticket": 430, "rev": 4, "op": "add-tag", "tag": "Waiting on Lead"}]
    code, out, text = run(tmp_path, ops)
    assert code == 0 and out["mode"] == "dry-run"
    assert [r["method"] for r in out["requests"]] == ["GET"]
    patch = next(p for p in out["planned"] if p["method"] == "PATCH")
    assert patch["url"] == "https://dev.azure.com/fixture-org/_apis/wit/workitems/430?api-version=7.1"
    expected = [{"op": "test", "path": "/rev", "value": 4},
                {"op": "replace", "path": "/fields/System.Tags", "value": "Blocked; IPS; Waiting on Lead"}]
    assert json.loads(patch["body"]) == expected
    assert '"op":"test","path":"/rev"' in text and '"path":"/fields/System.Tags"' in text
    _, real_out, _ = run(tmp_path, ops, real=True)
    assert [json.loads(r["body"]) for r in real_out["requests"] if r["method"] == "PATCH"] == [expected]


ITEM2 = {"id": 431, "rev": 7, "fields": {"System.Tags": "", "System.TeamProject": "Acme", "System.State": "New"}, "relations": []}
ADD = {"ticket": 430, "rev": 4, "op": "add-tag", "tag": "Waiting on Lead"}


def test_tag_change_the_tracker_did_not_take_is_exit_3(tmp_path):
    answer = json.dumps({"id": 430, "rev": 5, "fields": {"System.Tags": "Blocked; IPS"}})
    code, out, text = run(tmp_path, [REMOVE], real=True, files={"patch-430.json": answer})
    assert code == 3 and "the tracker did not take the tag change on #430" in text
    assert len(out["done"]) == 1 and out["done"][0]["method"] == "PATCH"


def test_tag_change_the_tracker_took_is_checked_as_a_set(tmp_path):
    answer = json.dumps({"id": 430, "rev": 5, "fields": {"System.Tags": "IPS;Blocked;Waiting on Lead"}})
    code, out, _ = run(tmp_path, [ADD], real=True, files={"patch-430.json": answer})
    assert code == 0


def test_every_operations_revision_is_checked(tmp_path):
    code, out, text = run(tmp_path, [ADD, {"ticket": 430, "rev": 3, "op": "set-state", "state": "Closed"}], real=True)
    assert code == 2 and "#430 moved: revision 4, the draft was made at 3" in text and "PATCH" not in text


@pytest.mark.parametrize("op", [{"ticket": 430, "rev": 4, "op": "remove-predecessor", "predecessor": 460},
                                {"ticket": 430, "rev": 4, "op": "add-tag", "tag": "x"},
                                {"ticket": 430, "rev": 4, "op": "set-state", "state": "Closed"},
                                {"ticket": 430, "rev": 4, "op": "add-comment", "comment": "hi"}])
def test_a_duplicate_operation_is_refused_before_any_read(tmp_path, op):
    code, out, text = run(tmp_path, [op, dict(op)], real=True)
    assert code == 1 and "twice" in text and out is None


def test_comment_is_sent_as_html(tmp_path):
    comment = "Ask <Lead One> & Co\r\nsecond line"
    code, out, text = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-comment", "comment": comment}], real=True)
    post = next(r for r in out["requests"] if r["method"] == "POST")
    assert json.loads(post["body"]) == {"text": "Ask &lt;Lead One&gt; &amp; Co<br>second line"}
    _, dry, dry_text = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-comment", "comment": comment}])
    assert "comment text: Ask <Lead One> & Co" in dry_text and "&lt;Lead One&gt;" in dry_text


def test_a_failed_write_lists_what_landed(tmp_path):
    (tmp_path / "fx").mkdir()
    (tmp_path / "fx" / "item-431.json").write_text(json.dumps(ITEM2), encoding="utf-8")
    ops = [dict(ADD, comment="note"), {"ticket": 431, "rev": 7, "op": "add-tag", "tag": "y"}]
    code, out, text = run(tmp_path, ops, real=True, files={"fail-431.txt": "x"})
    assert code == 3 and "Written before the failure" in text
    assert [(d["method"], d["path"].split("/")[-1].split("?")[0] if d["method"] == "PATCH" else "c") for d in out["done"]] == [("PATCH", "430"), ("POST", "c")]


@pytest.mark.parametrize("op", [{"ticket": 430, "rev": 4, "op": "delete"}, {"ticket": 430, "op": "add-tag", "tag": "x"},
                                {"ticket": 430, "rev": 4, "op": "add-tag"}])
def test_bad_input_is_refused(tmp_path, op):
    code, _, _ = run(tmp_path, [op])
    assert code == 1


# set-description / set-acceptance-criteria: a ticket's requirement text, as HTML, inline or from a file
DESC_ITEM = dict(ITEM, fields=dict(ITEM["fields"], **{"System.Description": "<p>old</p>"}))


def test_set_description_replaces_the_field_after_a_revision_test(tmp_path):
    op = {"ticket": 430, "rev": 4, "op": "set-description", "html": "<p>new</p>"}
    code, out, _ = run(tmp_path, [op], real=True, files={"item-430.json": json.dumps(DESC_ITEM)})
    assert code == 0 and out["mode"] == "real"
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4},
                                         {"op": "add", "path": "/fields/System.Description", "value": "<p>new</p>"}]
    assert out["changes"] == [{"ticket": 430, "op": "set-description", "before": "<p>old</p>", "after": "<p>new</p>"}]


def test_set_acceptance_criteria_reads_the_html_file_beside_the_input(tmp_path):
    (tmp_path / "ac.html").write_text("<ul><li>one</li></ul>", encoding="utf-8")
    op = {"ticket": 430, "rev": 4, "op": "set-acceptance-criteria", "htmlFile": "ac.html"}
    code, out, _ = run(tmp_path, [op], real=True)
    assert code == 0
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"])[1] == {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
                                            "value": "<ul><li>one</li></ul>"}
    assert out["changes"][0]["before"] == ""


def test_dry_run_of_set_description_writes_nothing_and_prints_both_texts(tmp_path):
    op = {"ticket": 430, "rev": 4, "op": "set-description", "html": "<p>new</p>"}
    code, out, text = run(tmp_path, [op], files={"item-430.json": json.dumps(DESC_ITEM)})
    assert code == 0 and out["mode"] == "dry-run"
    assert [r["method"] for r in out["requests"]] == ["GET"]
    assert "<p>old</p>" in text and "<p>new</p>" in text


@pytest.mark.parametrize("extra", [{}, {"html": "  "}, {"html": "<p>a</p>", "htmlFile": "a.html"}, {"htmlFile": "missing.html"}])
def test_set_description_needs_exactly_one_html_source(tmp_path, extra):
    code, out, text = run(tmp_path, [dict({"ticket": 430, "rev": 4, "op": "set-description"}, **extra)], real=True)
    assert code == 1 and out is None and "PATCH" not in text


def test_set_description_twice_on_one_ticket_is_refused(tmp_path):
    op = {"ticket": 430, "rev": 4, "op": "set-description", "html": "<p>a</p>"}
    code, out, text = run(tmp_path, [op, dict(op, html="<p>b</p>")], real=True)
    assert code == 1 and "twice" in text and out is None


def test_add_related_and_add_predecessor_append_relations(tmp_path):
    ops = [{"ticket": 430, "rev": 4, "op": "add-related", "related": 394},
           {"ticket": 430, "rev": 4, "op": "add-predecessor", "predecessor": 492}]
    code, out, _ = run(tmp_path, ops, real=True)
    assert code == 0
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [
        {"op": "test", "path": "/rev", "value": 4},
        {"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Related",
                                                        "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/394"}},
        {"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Dependency-Reverse",
                                                        "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/492"}}]
    assert [c["after"] for c in out["changes"]] == ["Related #394", "Predecessor #492"]


def test_a_link_the_ticket_already_has_is_not_sent(tmp_path):
    code, out, text = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-predecessor", "predecessor": 460}], real=True)
    assert code == 0 and "PATCH" not in [r["method"] for r in out["requests"]]
    assert "already there, not sent" in out["changes"][0]["before"]


def test_a_predecessor_link_is_not_mistaken_for_a_related_one(tmp_path):
    code, out, _ = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-related", "related": 460}], real=True)
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"])[1]["value"]["rel"] == "System.LinkTypes.Related"


# "format": "markdown" on a comment: sent as written, with ?format=markdown (ADR 0480)
MD = "## Done in Dev\r\n\r\n| Item | Result |\n|---|---|\n| table | <created> & keyed |"
MD_SENT = "## Done in Dev\n\n| Item | Result |\n|---|---|\n| table | <created> & keyed |"


@pytest.mark.parametrize("op", [{"ticket": 430, "rev": 4, "op": "add-comment", "comment": MD, "format": "markdown"},
                                {"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked", "comment": MD, "format": "Markdown"}])
def test_a_markdown_comment_is_sent_as_written_with_format_markdown(tmp_path, op):
    code, out, _ = run(tmp_path, [op], real=True)
    assert code == 0
    post = next(r for r in out["requests"] if r["method"] == "POST")
    assert post["path"] == "/Acme/_apis/wit/workItems/430/comments?format=markdown&api-version=7.1-preview.4"
    assert json.loads(post["body"]) == {"text": MD_SENT}
    assert out["warnings"] == []
    _, _, dry_text = run(tmp_path, [op])
    assert "sent as Markdown, as written" in dry_text and "&lt;created&gt;" not in dry_text


def test_a_plain_comment_that_looks_like_markdown_is_warned_about(tmp_path):
    code, out, text = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-comment", "comment": MD}])
    assert code == 0 and len(out["warnings"]) == 1 and "#430" in out["warnings"][0]
    assert 'looks like Markdown' in text and '"format": "markdown"' in text
    _, plain, _ = run(tmp_path, [REMOVE])
    assert plain["warnings"] == []


def test_the_tracker_not_taking_the_markdown_format_is_exit_3(tmp_path):
    answer = json.dumps({"id": 9, "workItemId": 430, "version": 1, "text": MD_SENT, "format": "html"})
    op = {"ticket": 430, "rev": 4, "op": "add-comment", "comment": MD, "format": "markdown"}
    code, out, text = run(tmp_path, [op], real=True, files={"comment-answer-430.json": answer})
    assert code == 3 and "did not take the Markdown format" in text
    assert [d["method"] for d in out["done"]] == ["POST"]


# edit-comment: replace the text of a comment the ticket has (ADR 0480)
OLD_COMMENT = {"id": 5769480, "workItemId": 430, "version": 2, "text": "<div>## Done</div>", "format": "html", "isDeleted": False}
EDIT = {"ticket": 430, "rev": 4, "op": "edit-comment", "commentId": 5769480, "comment": MD, "format": "markdown"}


def test_edit_comment_patches_that_comment_after_reading_it(tmp_path):
    code, out, _ = run(tmp_path, [EDIT], real=True, files={"comment-430-5769480.json": json.dumps(OLD_COMMENT)})
    assert code == 0
    assert [(r["method"], r["path"]) for r in out["requests"]] == [
        ("GET", "/_apis/wit/workitems/430?$expand=relations&api-version=7.1"),
        ("GET", "/Acme/_apis/wit/workItems/430/comments/5769480?api-version=7.1-preview.4"),
        ("PATCH", "/Acme/_apis/wit/workItems/430/comments/5769480?format=markdown&api-version=7.1-preview.4")]
    assert json.loads(out["requests"][2]["body"]) == {"text": MD_SENT}
    assert out["changes"] == [{"ticket": 430, "op": "edit-comment", "before": "<div>## Done</div>", "after": MD}]


def test_edit_comment_without_format_is_sent_as_html(tmp_path):
    op = {"ticket": 430, "rev": 4, "op": "edit-comment", "commentId": 5769480, "comment": "a <b>\nc"}
    code, out, _ = run(tmp_path, [op], real=True, files={"comment-430-5769480.json": json.dumps(OLD_COMMENT)})
    assert code == 0
    patch = out["requests"][-1]
    assert patch["path"] == "/Acme/_apis/wit/workItems/430/comments/5769480?api-version=7.1-preview.4"
    assert json.loads(patch["body"]) == {"text": "a &lt;b&gt;<br>c"}


def test_edit_comment_dry_run_reads_the_comment_and_writes_nothing(tmp_path):
    code, out, text = run(tmp_path, [EDIT], files={"comment-430-5769480.json": json.dumps(OLD_COMMENT)})
    assert code == 0 and out["mode"] == "dry-run"
    assert [r["method"] for r in out["requests"]] == ["GET", "GET"]
    assert "<div>## Done</div>" in text and "sent as Markdown, as written" in text


@pytest.mark.parametrize("comment", [None, dict(OLD_COMMENT, isDeleted=True)])
def test_edit_comment_of_a_comment_the_ticket_does_not_have_is_refused(tmp_path, comment):
    files = {"comment-430-5769480.json": json.dumps(comment)} if comment else {}
    code, out, text = run(tmp_path, [EDIT], real=True, files=files)
    assert code == 1 and "#430 has no comment 5769480" in text and "PATCH" not in text


@pytest.mark.parametrize("ops", [[{"ticket": 430, "rev": 4, "op": "edit-comment", "comment": "x"}],
                                 [{"ticket": 430, "rev": 4, "op": "edit-comment", "commentId": 5769480}],
                                 [EDIT, dict(EDIT, comment="other")],
                                 [{"ticket": 430, "rev": 4, "op": "add-comment", "comment": "x", "format": "md"}],
                                 [{"ticket": 430, "rev": 4, "op": "add-tag", "tag": "x", "format": "markdown"}]])
def test_bad_comment_input_is_refused_before_any_read(tmp_path, ops):
    code, out, _ = run(tmp_path, ops, real=True)
    assert code == 1 and out is None


@pytest.mark.parametrize("ops", [[{"ticket": 430, "rev": 4, "op": "add-related"}],
                                 [{"ticket": 430, "rev": 4, "op": "add-predecessor"}],
                                 [{"ticket": 430, "rev": 4, "op": "add-related", "related": 430}],
                                 [{"ticket": 430, "rev": 4, "op": "add-related", "related": 394}] * 2,
                                 [{"ticket": 430, "rev": 4, "op": "add-predecessor", "predecessor": 460},
                                  {"ticket": 430, "rev": 4, "op": "remove-predecessor", "predecessor": 460}]])
def test_bad_link_input_is_refused_before_any_read(tmp_path, ops):
    code, out, _ = run(tmp_path, ops, real=True)
    assert code == 1 and out is None


# ---- a ticket is not started before its Predecessors are done (ADRs 0493, 0498) ----

STATES = json.dumps({"value": [{"name": "New", "category": "Proposed"}, {"name": "Active", "category": "InProgress"},
                               {"name": "Resolved", "category": "InProgress"}, {"name": "Closed", "category": "Completed"},
                               {"name": "Removed", "category": "Removed"}]})
START = {"ticket": 430, "rev": 4, "op": "set-state", "state": "Active"}


def start(tmp_path, pred_state, item_state="New", real=True, op=START, with_pred=True):
    """#430 (a Task in State New) has Predecessor #460 in State pred_state."""
    fx = tmp_path / "fx"
    fx.mkdir(exist_ok=True)
    item = json.loads(json.dumps(ITEM))
    item["fields"].update({"System.State": item_state, "System.WorkItemType": "Task"})
    files = {"states-Task.json": STATES}
    if with_pred:
        files["item-460.json"] = json.dumps({"id": 460, "rev": 9, "fields": {
            "System.State": pred_state, "System.WorkItemType": "Task", "System.TeamProject": "Acme"}})
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"operations": [op]}), encoding="utf-8")
    (fx / "item-430.json").write_text(json.dumps(item), encoding="utf-8")
    for name, text in files.items():
        (fx / name).write_text(text, encoding="utf-8")
    env = dict(os.environ, UseAppHost="false", AZDO_ORG="fixture-org", AZDO_DRY_RUN="false" if real else "true")
    r = subprocess.run(["dotnet", "run", str(SCRIPT), "--", str(inp), "--fixture", str(fx), "--json"],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=900)
    return r.returncode, (json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else None), r.stdout + r.stderr


@pytest.mark.parametrize("pred_state", ["New", "Active"])
def test_start_is_refused_while_a_predecessor_is_not_done(tmp_path, pred_state):
    code, out, text = start(tmp_path, pred_state)
    assert code == 4 and out is None
    assert f"#430 cannot be set to Active: its Predecessor #460 ({pred_state}) is not done. Nothing was written." in text
    assert "PATCH" not in text


def test_start_is_refused_in_a_dry_run_too(tmp_path):
    code, _, text = start(tmp_path, "New", real=False)
    assert code == 4 and "its Predecessor #460 (New) is not done" in text


@pytest.mark.parametrize("pred_state", ["Closed", "Resolved", "Removed"])
def test_start_goes_on_when_the_predecessor_is_done_or_removed(tmp_path, pred_state):
    code, out, _ = start(tmp_path, pred_state)
    assert code == 0
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"])[1] == {"op": "add", "path": "/fields/System.State", "value": "Active"}
    assert [r["path"] for r in out["requests"] if r["method"] == "GET"] == [
        "/_apis/wit/workitems/430?$expand=relations&api-version=7.1",
        "/Acme/_apis/wit/workitemtypes/Task/states?api-version=7.1",
        "/_apis/wit/workitems/460?fields=System.State,System.WorkItemType,System.TeamProject&api-version=7.1"]


def test_a_state_that_is_not_in_progress_is_not_a_start(tmp_path):
    code, out, _ = start(tmp_path, "New", item_state="Active", op=dict(START, state="Closed"))
    assert code == 0 and any(r["method"] == "PATCH" for r in out["requests"])
    code, out, _ = start(tmp_path, "New", item_state="Active", op=dict(START, state="Resolved"))
    assert code == 0  # the State named Resolved is done, whatever its category (ADR 0330)


def test_a_predecessor_that_no_longer_exists_holds_nothing(tmp_path):
    code, out, _ = start(tmp_path, "New", with_pred=False)
    assert code == 0 and any(r["method"] == "PATCH" for r in out["requests"])
