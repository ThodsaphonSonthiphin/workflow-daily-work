"""Offline tests of the JSON-Patch that create-backlog.cs would send.

AZDO_PRINT_PATCH=true makes the script print each patch and exit before any
auth or network call. AZDO_PAT is set to a dummy so that, if the mode is
missing, the script never asks az for a real token.
"""
import json
import os
import pathlib
import shutil
import subprocess

import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")

SCRIPT = pathlib.Path(__file__).with_name("create-backlog.cs")
ORG = "contoso-print-patch-test"


def run(tmp_path, data, expect_fail=False):
    path = tmp_path / "backlog_input.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    # UseAppHost=false (an MSBuild property read from the environment): no apphost .exe is
    # built, so a fresh Windows build is not blocked on writing one.
    env = dict(os.environ, AZDO_PRINT_PATCH="true", AZDO_PAT="dummy-not-a-real-pat", UseAppHost="false")
    for name in ("AZDO_ORG", "AZDO_PROJECT", "AZDO_AREA_PATH", "AZDO_ASSIGNED_TO", "AZDO_DRY_RUN"):
        env.pop(name, None)
    result = subprocess.run(
        ["dotnet", "run", str(SCRIPT), "--", str(path)],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=900,
    )
    if expect_fail:
        assert result.returncode != 0, result.stdout
        assert not any(l.startswith("PATCH ") for l in result.stdout.splitlines()), result.stdout
        return result.stdout + result.stderr
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PRINT PATCH done. No network call was made." in result.stdout, result.stdout
    return result.stdout


def patch(out, prefix):
    line = next(l for l in out.splitlines() if l.startswith(prefix + ": "))
    return json.loads(line[len(prefix) + 2:])


def base(parent, items):
    return {"org": ORG, "project": "Orders", "parent": parent, "items": items}


def test_old_style_input_is_unchanged(tmp_path):
    out = run(tmp_path, base(
        {"type": "Feature", "fields": {"System.Title": "Order export"}},
        [{"key": "1", "type": "Bug", "fields": {
            "System.Title": "Export misses rows",
            "System.Description": "<b>Current:</b> 9 rows"}}],
    ))
    parent_ops = patch(out, "PATCH parent Feature")
    item_ops = patch(out, "PATCH item 1 Bug")
    assert {"op": "add", "path": "/fields/System.Title", "value": "Order export"} in parent_ops
    assert all(not op["path"].startswith("/multilineFieldsFormat") for op in parent_ops + item_ops)
    relation = [op for op in item_ops if op["path"] == "/relations/-"]
    assert relation == [{"op": "add", "path": "/relations/-",
                         "value": {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "<parent-url>"}}]


def test_existing_parent_is_linked_not_created(tmp_path):
    out = run(tmp_path, base(
        {"id": 1207},
        [{"key": "512-production", "type": "Task", "fields": {"System.Title": "#512 in Production: set the report mailbox"}}],
    ))
    assert "PATCH parent existing #1207 -> link only" in out
    assert not any(l.startswith("PATCH parent Feature") for l in out.splitlines())
    item_ops = patch(out, "PATCH item 512-production Task")
    url = [op["value"]["url"] for op in item_ops if op["path"] == "/relations/-"]
    assert url == [f"https://dev.azure.com/{ORG}/_apis/wit/workItems/1207"]


def test_markdown_format_adds_one_op_per_multiline_field_it_sets(tmp_path):
    out = run(tmp_path, base(
        {"id": 1207},
        [{"key": "a", "type": "User Story", "format": "Markdown", "fields": {
            "System.Title": "Deploy the order app to Production",
            "System.Description": "### Why\nTest",
            "Microsoft.VSTS.Common.AcceptanceCriteria": "- [ ] done"}}],
    ))
    ops = patch(out, "PATCH item a User Story")
    fmt = sorted(op["path"] for op in ops if op["path"].startswith("/multilineFieldsFormat/"))
    assert fmt == ["/multilineFieldsFormat/Microsoft.VSTS.Common.AcceptanceCriteria",
                   "/multilineFieldsFormat/System.Description"]
    assert all(op["value"] == "Markdown" for op in ops if op["path"].startswith("/multilineFieldsFormat/"))


def test_stackrank_in_fields_is_written_as_a_number(tmp_path):
    out = run(tmp_path, base(
        {"id": 1207},
        [{"key": "b", "type": "Task", "fields": {
            "System.Title": "#514 in Production: import holidays.csv",
            "Microsoft.VSTS.Common.StackRank": 1000}}],
    ))
    ops = patch(out, "PATCH item b Task")
    assert {"op": "add", "path": "/fields/Microsoft.VSTS.Common.StackRank", "value": 1000} in ops


def test_bad_format_value_is_refused(tmp_path):
    err = run(tmp_path, base(
        {"id": 1207},
        [{"key": "a", "type": "Task", "format": "markdwon", "fields": {"System.Title": "x"}}],
    ), expect_fail=True)
    assert 'format must be "Markdown" or "HTML", got "markdwon"' in err


def test_string_parent_id_is_refused(tmp_path):
    err = run(tmp_path, base(
        {"id": "1207"},
        [{"key": "a", "type": "Task", "fields": {"System.Title": "x"}}],
    ), expect_fail=True)
    assert 'parent: give either an integer "id" (an existing item) or "type" and "fields" (a new one)' in err


def test_parent_with_both_id_and_fields_is_refused(tmp_path):
    err = run(tmp_path, base(
        {"id": 1207, "type": "Feature", "fields": {"System.Title": "Order export"}},
        [{"key": "a", "type": "Task", "fields": {"System.Title": "x"}}],
    ), expect_fail=True)
    assert ('parent: give either an integer "id" (an existing item) or "type" and "fields" '
            '(a new one), not both') in err


def test_print_mode_banner_and_readable_json(tmp_path):
    out = run(tmp_path, base(
        {"id": 1207},
        [{"key": "a", "type": "Task", "fields": {"System.Title": "R&D <b> it's a+b"}}],
    ))
    assert "mode=PRINT PATCH (offline)" in out
    assert "R&D <b> it's a+b" in out
