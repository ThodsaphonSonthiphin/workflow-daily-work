"""Tests for learn-the-business's Sitting page (ADRs 0463-0473): the check script, the
template, and the skill text. Run: python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, "..", "skills", "learn-the-business"))
CHECK = os.path.join(SKILL, "scripts", "check-sitting-page.py")
TEMPLATE = os.path.join(SKILL, "references", "sitting-page.html")

_spec = importlib.util.spec_from_file_location("check_sitting_page", CHECK)
cs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cs)

INTAKE = """{
  "name": "Intake",
  "trigger": "phone call logged",
  "steps": [
    "create call row",
    "set callback due",
    "notify",
    "assignTo: caseOwner"
  ]
}
"""
OVERDUE = """{
  "name": "Overdue callbacks",
  "schedule": "0 7 * * 1-5",
  "olderThanDays": 7,
  "sendTo": "caseOwner"
}
"""
NOTE = """# Business note - example-overdue-callbacks

## Asked
| date | part | kind | result | trick | answer (one line) | mark | page |
|---|---|---|---|---|---|---|---|

## Not yet asked

## Questions for the client or BA
- flow step 5: what does the case owner do with the overdue list - assumed: they call each creditor back the same day, 2026-12-06
- flow step 7: how does the overdue list reach the case owner - email or Teams - assumed: email, 2026-12-06
"""

# A small page in the template's forms, used until the template exists (Task 3).
FLOW = """flowchart LR
  st((" ")):::start
  subgraph P1["เจ้าหนี้"]
    s1("① โทรเข้าสำนักงาน")
  end
  subgraph P2["ระบบ"]
    s2("② ส่งรายการสายค้าง")
  end
  subgraph P3["ผู้รับผิดชอบคดี"]
    s3("③ ? ทำอะไรกับรายการ")
  end
  en(((" "))):::stop
  st --> s1
  s1 --> s2
  s2 -- "④ ? ส่งถึงทางไหน" --> s3
  s3 --> en
"""
BLOCK = {
    "schema": 1, "project": "example-overdue-callbacks",
    "repo": "~/.claude/learn-the-business/example-repo",
    "note": "~/.claude/learn-the-business/example-overdue-callbacks.md",
    "pictures": [{
        "id": "f1", "role": "flow", "kind": "activity", "mermaid": "m-f1",
        "legend": "legend-f1", "here": [2],
        "items": [
            {"n": 1, "node": "s1", "marks": [{"mark": "cited", "place": "#151 description",
                "evidence": {"path": "~/.claude/learn-the-business/sources/example-overdue-callbacks/151-description.txt",
                             "lines": "1", "quote": "Creditors phone the office"}}]},
            {"n": 2, "node": "s2", "marks": [{"mark": "cited", "place": "flows/overduereport.json:3-4",
                "evidence": {"path": "flows/overduereport.json", "lines": "3-4", "quote": "\"olderThanDays\": 7"}}]},
            {"n": 3, "node": "s3", "marks": [{"mark": "assumed", "text": "they call each creditor back",
                "client_question": "what does the case owner do with the overdue list"}]},
            {"n": 4, "edge": "s2->s3", "marks": [{"mark": "assumed", "text": "by email",
                "client_question": "how does the overdue list reach the case owner - email or Teams"}]},
        ]}],
}


def page(flow=FLOW, block=BLOCK, legend='<span class="sw"></span><span>cited</span>'):
    return ('<!DOCTYPE html><html><body>'
            '<div class="fig" id="f1" data-src="m-f1"></div>'
            '<div class="legend" id="legend-f1">' + legend + '</div>'
            '<script type="text/plain" id="m-f1">\n' + flow + '</script>'
            '<script type="application/json" id="sitting">' + json.dumps(block, ensure_ascii=False) + '</script>'
            '</body></html>')


def make_home(tmp_path):
    lb = tmp_path / ".claude" / "learn-the-business"
    src = lb / "sources" / "example-overdue-callbacks"
    src.mkdir(parents=True)
    (src / "151-description.txt").write_text(
        "Creditors phone the office to ask about their case. Nobody calls them back.\n", encoding="utf-8")
    flows = lb / "example-repo" / "flows"
    flows.mkdir(parents=True)
    (flows / "intake.json").write_text(INTAKE, encoding="utf-8")
    (flows / "overduereport.json").write_text(OVERDUE, encoding="utf-8")
    (lb / "example-overdue-callbacks.md").write_text(NOTE, encoding="utf-8")
    return str(tmp_path)


def with_block(text, fn):
    """Parse the page's sitting block, let fn change it, put it back."""
    m = cs.BLOCK.search(text)
    block = json.loads(m.group(1))
    fn(block)
    return text[:m.start(1)] + json.dumps(block, ensure_ascii=False, indent=1) + text[m.end(1):]


def swap(text, old, new):
    assert text.count(old) == 1, f"{old!r} occurs {text.count(old)} times"
    return text.replace(old, new)


def errors_of(text, home):
    errors, _ = cs.check_text(text, home=home)
    return errors


def has(messages, *parts):
    return any(all(p in m for p in parts) for m in messages)


# ---- Task 1: block, lines, numbers -------------------------------------------

def test_circled_numbers_run_1_to_50():
    assert cs.circled(1) == "①" and cs.circled(20) == "⑳"
    assert cs.circled(21) == "㉑" and cs.circled(36) == "㊱" and cs.circled(50) == "㊿"
    assert cs.number_of("⑤ ? ทำอะไร") == 5 and cs.number_of(" ") is None


def test_a_good_page_has_no_errors(tmp_path):
    assert errors_of(page(), make_home(tmp_path)) == []


def test_no_block(tmp_path):
    assert has(errors_of("<html></html>", make_home(tmp_path)), "no sitting block")


def test_block_is_not_json(tmp_path):
    bad = page().replace('"schema": 1', '"schema": 1,,')
    assert has(errors_of(bad, make_home(tmp_path)), "not JSON")


def test_unknown_schema(tmp_path):
    bad = with_block(page(), lambda b: b.update(schema=2))
    assert has(errors_of(bad, make_home(tmp_path)), "schema")


def test_missing_mermaid_source(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0].update(mermaid="m-nope"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "no Mermaid source")


def test_a_style_line_fails(tmp_path):
    bad = page(flow=FLOW + "  classDef x fill:#fff\n")
    assert has(errors_of(bad, make_home(tmp_path)), "f1 line", "draws styles")


def test_a_line_the_check_cannot_read_fails(tmp_path):
    bad = page(flow=FLOW.replace("  s1 --> s2\n", "  s1 --> s2 --> s3\n"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 line", "not read")


def test_a_node_with_no_number_fails(tmp_path):
    bad = page(flow=FLOW.replace('s2("② ส่งรายการสายค้าง")', 's2("ส่งรายการสายค้าง")'))
    assert has(errors_of(bad, make_home(tmp_path)), "s2 has no number")


def test_a_start_node_with_a_number_fails(tmp_path):
    bad = page(flow=FLOW.replace('st((" ")):::start', 'st(("⑨")):::start'))
    assert has(errors_of(bad, make_home(tmp_path)), "start node carries no number")


def test_an_edge_to_an_undefined_node_fails(tmp_path):
    bad = page(flow=FLOW.replace("  s3 --> en\n", "  s3 --> s9\n"))
    assert has(errors_of(bad, make_home(tmp_path)), "s9 is not a defined node")


def test_a_drawn_number_with_no_item_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0]["items"].pop(3))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ④", "no item")


def test_an_item_not_drawn_fails(tmp_path):
    def add(b):
        b["pictures"][0]["items"].append({"n": 5, "node": "s5", "marks": [{"mark": "general knowledge", "text": "x"}]})
    assert has(errors_of(with_block(page(), add), make_home(tmp_path)), "f1 ⑤", "not drawn")


def test_an_item_on_the_wrong_shape_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0]["items"][1].update(node="s3"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "the picture draws it on node s2")


def test_numbers_with_a_gap_fail(tmp_path):
    flow = FLOW.replace('"④ ? ส่งถึงทางไหน"', '"⑥ ? ส่งถึงทางไหน"')
    bad = with_block(page(flow=flow), lambda b: b["pictures"][0]["items"][3].update(n=6))
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "numbers skip", "④", "⑤")


def test_a_number_drawn_twice_fails(tmp_path):
    bad = page(flow=FLOW.replace('"④ ? ส่งถึงทางไหน"', '"③ ? ส่งถึงทางไหน"'))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ③", "drawn twice")


def test_here_names_a_number_with_no_item(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0].update(here=[9]))
    assert has(errors_of(bad, make_home(tmp_path)), "'here' names ⑨")


def test_cli_exit_codes(tmp_path):
    good = tmp_path / "good.html"
    good.write_text("<html></html>", encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-I", CHECK, str(good)], capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 1 and "FAIL" in r.stdout
    r = subprocess.run([sys.executable, "-I", CHECK, str(tmp_path / "missing.html")], capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 2
