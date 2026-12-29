"""Tests of task_order.py (ADRs 0493, 0499, 0500): the rank of the ready Tasks."""
import importlib.util
import json
import pathlib
import subprocess
import sys

import pytest

SCRIPT = pathlib.Path(__file__).with_name("task_order.py")
_spec = importlib.util.spec_from_file_location("task_order", SCRIPT)
to = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(to)


def T(tid, key, after=(), status="new", tags=(), **kw):
    return dict(id=tid, key=key, after=list(after), status=status, tags=list(tags), **kw)


def order(tasks):
    return [r["key"] for r in to.rank(tasks)["ready"]]


# The example of ADR 0499: t0 shared table; t1 load (after t0); t2 API (after t0);
# t3 screen (after t2); t4 a big report nothing waits for; t5 an access request.
WORLD = [T(479, "t0"), T(480, "t1", ["t0"]), T(481, "t2", ["t0"]), T(482, "t3", ["t2"]),
         T(483, "t4"), T(484, "t5", tags=["order:wait"])]


def test_the_task_that_blocks_comes_before_the_big_one_nobody_waits_for():
    assert order(WORLD) == ["t5", "t0", "t4"]


def test_only_tasks_whose_predecessors_are_done_are_ready():
    res = to.rank(WORLD)
    assert {w["task"] for w in res["waiting"]} == {"`t1` #480", "`t2` #481", "`t3` #482"}
    assert res["waiting"][0]["waits_on"] == ["`t0` #479"]


def test_the_longer_chain_wins_when_both_block_the_same_number():
    tasks = [T(1, "a"), T(2, "b"), T(3, "a1", ["a"]), T(4, "a2", ["a"]),
             T(5, "b1", ["b"]), T(6, "b2", ["b1"])]
    assert order(tasks) == ["b", "a"]
    assert "chain after it is longer" in to.rank(tasks)["ready"][0]["reason"]


def test_once_the_shared_table_is_done_the_api_comes_before_the_load():
    tasks = [dict(t) for t in WORLD]
    tasks[0]["status"] = "done"
    tasks[5]["status"] = "active"
    assert order(tasks) == ["t2", "t1", "t4"]  # t2 has t3 after it


def test_first_run_comes_after_wait_and_before_what_blocks():
    tasks = [T(1, "blocker"), T(2, "x", ["blocker"]), T(3, "y", ["blocker"]),
             T(4, "thin", tags=["order:first-run"]), T(5, "ask", tags=["order:wait"])]
    assert order(tasks) == ["ask", "thin", "blocker"]


def test_risk_decides_only_after_blocks_and_chain():
    tasks = [T(1, "plain"), T(2, "risky", tags=["order:risk"]), T(3, "blocker"), T(4, "z", ["blocker"])]
    assert order(tasks) == ["blocker", "risky", "plain"]


def test_the_lower_id_is_first_when_nothing_else_differs():
    assert order([T(9, "late"), T(3, "early")]) == ["early", "late"]


def test_done_and_removed_tasks_are_not_counted_as_blocked():
    tasks = [T(1, "a"), T(2, "gone", ["a"], status="removed"), T(3, "b"), T(4, "c", ["b"])]
    assert order(tasks) == ["b", "a"]


def test_an_active_task_is_not_proposed_again_and_still_blocks():
    tasks = [T(1, "a", status="active"), T(2, "b", ["a"]), T(3, "c")]
    res = to.rank(tasks)
    assert [r["key"] for r in res["ready"]] == ["c"]
    assert res["waiting"] == [{"task": "`b` #2", "waits_on": ["`a` #1"]}]


def test_an_outside_predecessor_holds_a_task_and_is_never_ranked():
    tasks = [T(272, None, status="new", outside=True), T(1, "a", [272])]
    res = to.rank(tasks)
    assert res["ready"] == [] and res["waiting"][0]["waits_on"] == ["#272"]


def test_predecessors_may_be_named_by_id():
    assert order([T(1, "a"), T(2, "b", [1])]) == ["a"]


def test_the_reason_names_what_comes_after():
    first = to.rank(WORLD)["ready"][1]
    assert first["key"] == "t0"
    assert first["reason"] == "3 Tasks come after it (`t1` #480, `t2` #481, `t3` #482)"


@pytest.mark.parametrize("tasks, text", [
    ([T(1, "a", ["b"]), T(2, "b", ["a"])], "cycle"),
    ([T(1, "a", ["nope"])], "not in the list"),
    ([T(1, "a", ["a"])], "after itself"),
    ([T(1, "a"), T(2, "a")], "names two Tasks"),
    ([], "no Tasks"),
    ([T(1, "a", status="doing")], "status must be"),
])
def test_bad_input_is_refused(tasks, text):
    with pytest.raises(to.BadInput, match=text):
        to.rank(tasks)


TABLE = """# Task table - ado-12

| Line | What the ticket asks | Task | Waits on |
|---|---|---|---|
| AC-1 | Codes loaded | `t1` | |
| En-1 | The shared table | `t0` | |

First run: `t0` `t2`

## Tasks

| Task | What it does | After |
|---|---|---|
| `t1` | Load the codes | `t0` |
| `t4` | The PDF report | - |
| `t2` | The API | `t0` |
| `t0` | Create the shared table | - |
"""


def test_the_plan_is_ranked_from_the_table_before_the_tasks_exist():
    tasks = to.read_table(TABLE)
    assert order(tasks) == ["t0", "t4"]
    assert "order:first-run" in tasks[3]["tags"] and "order:first-run" not in tasks[0]["tags"]


def test_an_empty_after_cell_is_refused():
    with pytest.raises(to.BadInput, match="no After cell"):
        to.read_table(TABLE.replace("| `t4` | The PDF report | - |", "| `t4` | The PDF report | |"))


def test_a_file_without_the_tasks_table_is_refused():
    with pytest.raises(to.BadInput, match="no `## Tasks` table"):
        to.read_table(TABLE.split("## Tasks")[0])


def test_cli_prints_the_order_and_exits_1_on_bad_input(tmp_path):
    f = tmp_path / "tasks.json"
    f.write_text(json.dumps({"tasks": WORLD}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), str(f)], capture_output=True, text=True)
    assert r.returncode == 0
    assert r.stdout.splitlines()[:2] == [
        "Ready, in order:",
        " 1. `t5` #484 - someone else must act (order:wait) - start it so the wait runs beside the work"]
    f.write_text(json.dumps({"tasks": [T(1, "a", ["zz"])]}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), str(f)], capture_output=True, text=True)
    assert r.returncode == 1 and "not in the list" in r.stderr
