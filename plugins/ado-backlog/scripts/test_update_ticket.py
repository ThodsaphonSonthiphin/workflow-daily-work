"""Offline tests of update-ticket.cs (ADR 0476): --fixture reads item-<id>.json and records every request."""
import json, os, pathlib, shutil, subprocess
import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")
SCRIPT = pathlib.Path(__file__).with_name("update-ticket.cs")
ITEM = {"id": 430, "rev": 4, "fields": {"System.Tags": "Blocked; IPS", "System.TeamProject": "Acme", "System.State": "Active"},
        "relations": [{"rel": "System.LinkTypes.Dependency-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/460"},
                      {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/196"}]}


def run(tmp_path, ops, real=False):
    fx = tmp_path / "fx"
    fx.mkdir(exist_ok=True)
    (fx / "item-430.json").write_text(json.dumps(ITEM), encoding="utf-8")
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
                                         {"op": "add", "path": "/fields/System.Tags", "value": "IPS"}]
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
                                         {"op": "add", "path": "/fields/System.Tags", "value": "Blocked; IPS; Waiting on Lead"},
                                         {"op": "add", "path": "/fields/System.State", "value": "Closed"}]


def test_dry_run_prints_and_lists_the_planned_patch(tmp_path):
    ops = [{"ticket": 430, "rev": 4, "op": "add-tag", "tag": "Waiting on Lead"}]
    code, out, text = run(tmp_path, ops)
    assert code == 0 and out["mode"] == "dry-run"
    assert [r["method"] for r in out["requests"]] == ["GET"]
    patch = next(p for p in out["planned"] if p["method"] == "PATCH")
    assert patch["url"] == "https://dev.azure.com/fixture-org/_apis/wit/workitems/430?api-version=7.1"
    expected = [{"op": "test", "path": "/rev", "value": 4},
                {"op": "add", "path": "/fields/System.Tags", "value": "Blocked; IPS; Waiting on Lead"}]
    assert json.loads(patch["body"]) == expected
    assert '"op":"test","path":"/rev"' in text and '"path":"/fields/System.Tags"' in text
    _, real_out, _ = run(tmp_path, ops, real=True)
    assert [json.loads(r["body"]) for r in real_out["requests"] if r["method"] == "PATCH"] == [expected]


@pytest.mark.parametrize("op", [{"ticket": 430, "rev": 4, "op": "delete"}, {"ticket": 430, "op": "add-tag", "tag": "x"},
                                {"ticket": 430, "rev": 4, "op": "add-tag"}])
def test_bad_input_is_refused(tmp_path, op):
    code, _, _ = run(tmp_path, [op])
    assert code == 1
