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


def run_cli(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-I", CHECK, *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env=env)


def gk_block(role_text="x"):
    """A block that needs no ~ path and no note: general-knowledge marks only."""
    b = json.loads(json.dumps(BLOCK))
    b.pop("repo")
    b.pop("note")
    b["pictures"][0]["items"] = [
        {"n": i, "node": f"s{i}", "marks": [{"mark": "general knowledge", "text": role_text}]} for i in (1, 2, 3)]
    b["pictures"][0]["items"].append(
        {"n": 4, "edge": "s2->s3", "marks": [{"mark": "general knowledge", "text": role_text}]})
    return b


def test_cli_exit_codes(tmp_path):
    no_block = tmp_path / "no_block.html"
    no_block.write_text("<html></html>", encoding="utf-8")
    r = run_cli(no_block)
    assert r.returncode == 1 and "FAIL" in r.stdout
    assert run_cli(tmp_path / "missing.html").returncode == 2
    assert run_cli().returncode == 2
    assert run_cli(no_block, no_block).returncode == 2


def test_cli_passing_page_exits_0(tmp_path):
    ok = tmp_path / "ok.html"
    ok.write_text(page(block=gk_block()), encoding="utf-8")
    r = run_cli(ok)
    assert r.returncode == 0 and "no issues" in r.stdout


def test_cli_warnings_only_exits_0(tmp_path):
    warn = tmp_path / "warn.html"
    warn.write_text(page(flow=FLOW.replace("② ส่งรายการสายค้าง", "② ส่งรายการสายค้าง เพื่อให้โทรกลับ"),
                         block=gk_block()), encoding="utf-8")
    r = run_cli(warn)
    assert r.returncode == 0 and "WARN" in r.stdout and "FAIL" not in r.stdout


def test_cli_page_not_utf8_exits_2(tmp_path):
    bad = tmp_path / "latin.html"
    bad.write_bytes(b"<html>\xff\xfe caf\xe9</html>")
    r = run_cli(bad)
    assert r.returncode == 2 and "cannot read" in r.stdout


def test_here_not_a_list_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0].update(here=2))
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "'here' must be a list of numbers")


def test_marks_a_string_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0]["items"][0].update(marks="assumed"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 \u2460", "'marks' must be a list")


def test_a_picture_that_is_a_string_fails(tmp_path):
    bad = with_block(page(), lambda b: b.update(pictures=["f1"]))
    assert has(errors_of(bad, make_home(tmp_path)), "must be an object")


def test_items_not_a_list_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0].update(items="none"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "'items' must be a list")


def test_evidence_not_an_object_fails(tmp_path):
    bad = with_block(page(), lambda b: b["pictures"][0]["items"][1]["marks"][0].update(evidence="x"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 \u2461", "'evidence' must be an object")


def test_a_note_that_is_not_utf8_fails_naming_the_note(tmp_path):
    home = make_home(tmp_path)
    note = tmp_path / ".claude" / "learn-the-business" / "example-overdue-callbacks.md"
    note.write_bytes(b"# Note \xff\xfe\n## Questions for the client or BA\n- caf\xe9\n")
    errs = errors_of(page(), home)
    assert has(errs, "f1", "example-overdue-callbacks.md", "is not UTF-8")


# ---- Task 2: marks, quotes, questions, legend, warnings, sequence ------------

def item(b, n):
    return next(i for i in b["pictures"][0]["items"] if i["n"] == n)


def test_a_wrong_quote_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 2)["marks"][0]["evidence"].update(quote="olderThanWeeks"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "is not in flows/overduereport.json lines 3-4")


def test_lines_past_the_end_fail(tmp_path):
    bad = with_block(page(), lambda b: item(b, 2)["marks"][0]["evidence"].update(lines="30-40"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "past the end")


def test_a_missing_cited_file_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 2)["marks"][0]["evidence"].update(path="flows/nope.json"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "does not exist")


def test_bad_lines_text_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 2)["marks"][0]["evidence"].update(lines="3 to 4"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "write one line")


def test_a_saved_source_under_home_is_read(tmp_path):
    bad = with_block(page(), lambda b: item(b, 1)["marks"][0]["evidence"].update(quote="Debtors phone"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ①", "is not in")


def test_cited_with_no_evidence_only_warns(tmp_path):
    p = with_block(page(), lambda b: item(b, 2)["marks"][0].pop("evidence"))
    errors, warnings = cs.check_text(p, home=make_home(tmp_path))
    assert errors == [] and has(warnings, "f1 ②", "has no evidence")


def test_an_assumed_question_not_in_the_note_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 3)["marks"][0].update(client_question="who reads the list"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ③", "is not under")


def test_assumed_with_no_client_question_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 3)["marks"][0].pop("client_question"))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ③", "no client_question")


def test_a_note_with_no_questions_section_fails(tmp_path):
    home = make_home(tmp_path)
    (tmp_path / ".claude" / "learn-the-business" / "example-overdue-callbacks.md").write_text("# Business note\n", encoding="utf-8")
    assert has(errors_of(page(), home), "has no '## Questions for the client or BA' section")


def test_all_assumed_without_a_question_mark_fails(tmp_path):
    bad = page(flow=FLOW.replace('s3("③ ? ทำอะไรกับรายการ")', 's3("③ ทำอะไรกับรายการ")'))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ③", "keeps a '?'")


def test_told_needs_who_and_date(tmp_path):
    bad = with_block(page(), lambda b: item(b, 1).update(marks=[{"mark": "told", "text": "x"}]))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ①", "told needs who and date")


def test_an_unknown_mark_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 1).update(marks=[{"mark": "guessed"}]))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ①", "is not one of")


def test_an_item_with_no_marks_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 1).update(marks=[]))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ①", "no mark")


def test_an_empty_legend_fails(tmp_path):
    assert has(errors_of(page(legend="  "), make_home(tmp_path)), "f1", "no legend")


def test_a_reason_word_on_the_flow_only_warns(tmp_path):
    p = page(flow=FLOW.replace("② ส่งรายการสายค้าง", "② ส่งรายการสายค้าง เพื่อให้โทรกลับ"))
    errors, warnings = cs.check_text(p, home=make_home(tmp_path))
    assert errors == [] and has(warnings, "f1 ②", "reads like a reason")


def test_a_card_reuses_the_flow_items(tmp_path):
    def add_card(b):
        b["pictures"].append({"id": "c1", "role": "card", "kind": "activity", "mermaid": "m-c1",
                              "legend": "legend-c1", "items_from": "f1", "hl": [1, 2, 3]})
    p = with_block(page(), add_card)
    p = p.replace("</body>", '<div class="fig" id="c1" data-src="m-c1"></div>'
                  '<div class="legend" id="legend-c1"><span>thick red = the reason</span></div>'
                  '<script type="text/plain" id="m-c1">\n' + FLOW + '</script></body>')
    assert errors_of(p, make_home(tmp_path)) == []


def test_a_card_with_a_bad_items_from_fails(tmp_path):
    def add_card(b):
        b["pictures"].append({"id": "c1", "role": "card", "mermaid": "m-c1", "legend": "legend-c1", "items_from": "f9"})
    assert has(errors_of(with_block(page(), add_card), make_home(tmp_path)), "c1", "names no picture")


SEQ = """sequenceDiagram
  participant C as เจ้าหนี้
  participant S as ระบบ
  participant O as ผู้รับผิดชอบคดี
  C->>S: ① โทรเข้า แล้วพนักงานจดสาย
  S->>O: ② ส่งรายการสายค้างทุกเช้า
  O-->>C: ③ ? โทรกลับ
"""


def seq_block():
    b = json.loads(json.dumps(BLOCK))
    pic = b["pictures"][0]
    pic["kind"] = "sequence"
    pic["items"] = [
        {"n": 1, "message": "C->S", "marks": [{"mark": "general knowledge", "text": "calls are logged"}]},
        {"n": 2, "message": "S->O", "marks": [{"mark": "cited", "place": "flows/overduereport.json:3-4",
            "evidence": {"path": "flows/overduereport.json", "lines": "3-4", "quote": "olderThanDays"}}]},
        {"n": 3, "message": "O->C", "marks": [{"mark": "assumed", "text": "same day",
            "client_question": "what does the case owner do with the overdue list"}]},
    ]
    pic["here"] = [2]
    return b


def test_a_sequence_page_passes(tmp_path):
    assert errors_of(page(flow=SEQ, block=seq_block()), make_home(tmp_path)) == []


def test_a_sequence_message_with_no_number_fails(tmp_path):
    bad = page(flow=SEQ.replace("① โทรเข้า", "โทรเข้า"), block=seq_block())
    assert has(errors_of(bad, make_home(tmp_path)), "message C->S has no number")


def test_a_rect_in_a_sequence_fails(tmp_path):
    bad = page(flow=SEQ + "  rect rgba(0,0,0,0.1)\n  end\n", block=seq_block())
    assert has(errors_of(bad, make_home(tmp_path)), "draws styles")


def test_another_uml_kind_only_warns(tmp_path):
    b = json.loads(json.dumps(BLOCK))
    b["pictures"][0]["items"] = [{"n": 1, "node": "x", "marks": [{"mark": "general knowledge", "text": "x"}]}]
    b["pictures"][0]["here"] = [1]
    errors, warnings = cs.check_text(page(flow="stateDiagram-v2\n  [*] --> A\n", block=b), home=make_home(tmp_path))
    assert errors == [] and has(warnings, "not checked shape by shape")


# ---- Task 3: the template ------------------------------------------------------

def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_the_template_passes_the_check_as_shipped(tmp_path):
    errors, warnings = cs.check_text(read(TEMPLATE), home=make_home(tmp_path))
    assert errors == [] and warnings == []


def test_the_template_pins_mermaid_and_svg_pan_zoom_on_jsdelivr():
    t = read(TEMPLATE)
    assert "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js" in t
    assert "https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js" in t


def test_the_template_waits_for_the_thai_font_and_starts_at_the_left_edge():
    t = read(TEMPLATE)
    assert "document.fonts.load('16px \"IBM Plex Sans Thai\"'" in t and "document.fonts.ready" in t
    assert "zoomAtPoint(14 / 16 / s.realZoom" in t and "panBy({ x: 12 - left" in t
    assert "mouseWheelZoomEnabled: false" in t and "e.ctrlKey" in t


def test_the_template_is_made_up_not_client_data():
    t = read(TEMPLATE).lower()
    for word in (r"mg-ai", r"\bips\b", r"\bliam\b", r"remuneration", r"#197", r"mackay"):
        assert not re.search(word, t), word


def test_the_template_writes_no_style_lines_in_its_pictures():
    sources = re.findall(r'<script type="text/plain" id="(m-[\w-]+)">(.*?)</script>', read(TEMPLATE), re.S)
    assert [name for name, _ in sources] == ["m-f1", "m-c1"]
    for name, src in sources:
        assert not any(cs.STYLED.match(line) for line in src.splitlines()), name


# ---- Final fix wave: the check and the page look at the same pictures ------------

SITTING_TAG = '<script type="application/json" id="sitting">'


def test_a_fig_not_in_the_block_fails_probe_a(tmp_path):
    extra = ('<div class="fig" id="c2" data-src="m-c2"></div>\n'
             '<script type="text/plain" id="m-c2">\nflowchart LR\n  a("a step because of a reason")\n'
             '  b("another step")\n  a --> b\n</script>\n')
    bad = swap(read(TEMPLATE), SITTING_TAG, extra + SITTING_TAG)
    errors, warnings = cs.check_text(bad, home=make_home(tmp_path))
    assert has(errors, "c2", "drawn", "not in the sitting block")
    assert has(warnings, "m-c2")


def test_a_fig_whose_data_src_is_not_its_pictures_source_fails_probe_b(tmp_path):
    t = swap(read(TEMPLATE), 'id="f1" data-src="m-f1"', 'id="f1" data-src="m-x"')
    bad = swap(t, SITTING_TAG, '<script type="text/plain" id="m-x">\nflowchart LR\n'
                               '  z("① anything at all")\n</script>\n' + SITTING_TAG)
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "m-x", "m-f1")


def test_a_card_left_on_the_page_but_not_in_the_block_fails_probe_c(tmp_path):
    bad = with_block(read(TEMPLATE), lambda b: b.update(pictures=b["pictures"][:1]))
    errors, warnings = cs.check_text(bad, home=make_home(tmp_path))
    assert has(errors, "c1", "drawn", "not in the sitting block")
    assert has(warnings, "m-c1")


def test_a_commented_out_old_source_does_not_shadow_the_real_one_probe_d(tmp_path):
    t = read(TEMPLATE)
    old = re.search(r'<script type="text/plain" id="m-f1">.*?</script>', t, re.S).group(0)
    new = swap(old, "⑤ ? ทำอะไรกับรายการนี้", "⑤ ทำอะไรกับรายการนี้")
    bad = swap(t, old, "<!--\n" + old + "\n-->\n" + new)
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ⑤", "keeps a '?'")


def test_a_commented_out_block_does_not_shadow_the_real_one(tmp_path):
    t = read(TEMPLATE)
    old = re.search(r'<script type="application/json" id="sitting">.*?</script>', t, re.S).group(0)
    bad = swap(t, old, "<!--\n" + old + "\n-->\n" + SITTING_TAG + '{"schema": 2}</script>')
    assert has(errors_of(bad, make_home(tmp_path)), "schema must be 1")


def test_a_block_picture_with_no_fig_fails(tmp_path):
    bad = swap(page(), '<div class="fig" id="f1" data-src="m-f1"></div>', "")
    assert has(errors_of(bad, make_home(tmp_path)), "f1", "no fig")


def test_a_source_no_picture_names_only_warns(tmp_path):
    p = page().replace("</body>", '<script type="text/plain" id="m-old">\nflowchart LR\n  a("x")\n</script></body>')
    errors, warnings = cs.check_text(p, home=make_home(tmp_path))
    assert errors == [] and has(warnings, "m-old", "not in the sitting block")


def test_a_cited_quote_of_only_spaces_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 2)["marks"][0]["evidence"].update(quote="  \n "))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ②", "needs path, lines and quote")


def test_an_assumed_client_question_of_only_spaces_fails(tmp_path):
    bad = with_block(page(), lambda b: item(b, 3)["marks"][0].update(client_question="   "))
    assert has(errors_of(bad, make_home(tmp_path)), "f1 ③", "no client_question")


# ---- Task 3 fix round: the style logic, run in Node -----------------------------

import shutil
import pytest

HARNESS = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const code = fs.readFileSync(process.argv[2], 'utf8');
const document = {
  getElementById: id => ({ textContent: id === 'sitting' ? JSON.stringify(input.block) : input.sources[id] }),
  querySelectorAll: () => [],
};
const api = new Function('document', code + '\\nreturn { styled };')(document);
const out = {};
for (const id of Object.keys(input.pictures)) {
  const pic = input.block.pictures.find(p => p.id === id);
  out[id] = api.styled(Object.assign({}, pic, { mermaid: input.pictures[id] }));
}
process.stdout.write(JSON.stringify(out));
"""

# The page's drawing step, with fake figs: which figs it draws from the block, and what
# the figs it does not reach show.
DRAW_HARNESS = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const code = fs.readFileSync(process.argv[2], 'utf8');
const figs = input.figs.map(f => ({ id: f.id, dataset: { src: f.src }, shown: null,
  querySelector() { const fig = this; return { replaceChildren: c => { fig.shown = c.textContent; } }; } }));
const document = {
  getElementById: id => id === 'sitting' ? { textContent: JSON.stringify(input.block) }
    : figs.find(f => f.id === id) || (id in input.sources ? { textContent: input.sources[id] } : null),
  querySelectorAll: sel => sel === '.fig[data-src]' ? figs : [],
  createElement: () => ({}),
};
const api = new Function('document', code + '\\nreturn { jobs, styled };')(document);
process.stdout.write(JSON.stringify({
  drawn: api.jobs.map(j => [j.fig.id, j.pic.mermaid]),
  shown: Object.fromEntries(figs.filter(f => f.shown !== null).map(f => [f.id, f.shown])),
}));
"""


def style_js(tmp_path):
    """The template's inline script up to the drawing step: the style functions, then from
    srcOf to the source lists (the browser-only helpers in between are left out)."""
    if not shutil.which("node"):
        pytest.skip("node is not on PATH")
    body = re.findall(r"<script>\n\{\n(.*?)\n\}\n</script>", read(TEMPLATE), re.S)[-1]
    head = body[: body.index("const plain")]
    figs = body[body.index("const srcOf"): body.index("document.querySelectorAll('ol.src")]
    path = tmp_path / "style.js"
    path.write_text(head + "\n" + figs, encoding="utf-8")
    return path


def run_node(tmp_path, harness, data):
    code = style_js(tmp_path)
    (tmp_path / "harness.js").write_text(harness, encoding="utf-8")
    (tmp_path / "input.json").write_text(json.dumps(data), encoding="utf-8")
    res = subprocess.run(["node", str(tmp_path / "harness.js"), str(code), str(tmp_path / "input.json")],
                         capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def run_style(tmp_path, block, sources, pictures):
    """Run the template's inline style functions in Node; return {picture id: styled Mermaid source}."""
    return run_node(tmp_path, HARNESS, {"block": block, "sources": sources, "pictures": pictures})


def template_parts():
    t = read(TEMPLATE)
    block = json.loads(re.search(r'<script type="application/json" id="sitting">(.*?)</script>', t, re.S).group(1))
    sources = dict(re.findall(r'<script type="text/plain" id="(m-[\w-]+)">(.*?)</script>', t, re.S))
    return block, {k: v.strip() for k, v in sources.items()}


def lines_of(styled):
    return [l.strip() for l in styled.splitlines()]


def test_style_logic_on_the_templates_own_flow_and_card(tmp_path):
    block, sources = template_parts()
    out = run_style(tmp_path, block, sources, {"f1": "m-f1", "c1": "m-c1"})
    f1 = lines_of(out["f1"])
    for want in ("class s4 hereCited", "class s3 told", "class s5 assumed", "class s1 cited", "class s2 cited"):
        assert want in f1, want
    # edges in order: st->s1, s1->s2, s2->s3 (6), s2->s4, s4->s5 (7), s3->en, s5->en
    assert any(l.startswith("linkStyle 2 stroke:#8a93a6") for l in f1)
    assert any(l.startswith("linkStyle 4 stroke:#e8452c") and "stroke-dasharray:7 5" in l for l in f1)
    c1 = lines_of(out["c1"])
    for want in ("class s1 hlCited", "class s2 hlCited", "class s4 hlCited", "class s5 hlAssumed", "class s3 fadeTold"):
        assert want in c1, want
    thick = {l.split()[1]: l for l in c1 if l.startswith("linkStyle")}
    for i in ("1", "3"):   # s1->s2, s2->s4 on the path
        assert "stroke:#e8452c,stroke-width:4px" in thick[i]
    assert "stroke:#e8452c,stroke-width:4px" in thick["4"] and "stroke-dasharray:7 5" in thick["4"]
    for i in ("0", "2", "5", "6"):   # off the path: pale
        assert "stroke:#c5cbe0" in thick[i], i


def test_a_general_knowledge_edge_on_a_cards_path_is_thick_grey(tmp_path):
    src = "flowchart LR\n  a(\"① x\")\n  b(\"② y\")\n  c(\"③ z\")\n  a -- \"④ gk\" --> b\n  b --> c"
    items = [
        {"n": 1, "node": "a", "marks": [{"mark": "cited"}]},
        {"n": 2, "node": "b", "marks": [{"mark": "cited"}]},
        {"n": 3, "node": "c", "marks": [{"mark": "cited"}]},
        {"n": 4, "edge": "a->b", "marks": [{"mark": "general knowledge"}]},
    ]
    block = {"pictures": [{"id": "x", "items": items},
                          {"id": "k", "role": "card", "items_from": "x", "hl": [1, 2]}]}
    out = lines_of(run_style(tmp_path, block, {"m-k": src}, {"k": "m-k"})["k"])
    assert "linkStyle 0 stroke:#8a93a6,stroke-width:4px" in out
    assert any(l.startswith("linkStyle 1 stroke:#c5cbe0") for l in out)   # b->c leaves the path
    # off the path, a gk edge stays pale
    block["pictures"][1]["hl"] = [1]
    out = lines_of(run_style(tmp_path, block, {"m-k": src}, {"k": "m-k"})["k"])
    assert any(l.startswith("linkStyle 0 stroke:#c5cbe0") for l in out)


def test_a_picture_that_starts_with_a_comment_line_is_still_styled(tmp_path):
    block, sources = template_parts()
    sources["m-f1"] = "%% a note before the keyword\n\n" + sources["m-f1"]
    out = lines_of(run_style(tmp_path, block, sources, {"f1": "m-f1"})["f1"])
    assert "class s4 hereCited" in out and any(l.startswith("linkStyle 4") for l in out)


def test_sequence_bands_cover_told_gk_assumed_and_here_hl(tmp_path):
    src = ("sequenceDiagram\n  A->>B: ① cited message\n  B->>A: ② told message\n"
           "  A->>B: ③ gk message\n  B->>A: ④ ? assumed message\n  A->>B: ⑤ here and told")
    items = [
        {"n": 1, "marks": [{"mark": "cited"}]}, {"n": 2, "marks": [{"mark": "told"}]},
        {"n": 3, "marks": [{"mark": "general knowledge"}]}, {"n": 4, "marks": [{"mark": "assumed"}]},
        {"n": 5, "marks": [{"mark": "told"}]},
    ]
    block = {"pictures": [{"id": "s", "role": "flow", "items": items, "here": [5]}]}
    out = lines_of(run_style(tmp_path, block, {"m-s": src}, {"s": "m-s"})["s"])
    assert sum(l.startswith("rect ") for l in out) == sum(l == "end" for l in out) == 5
    def around(msg):
        i = next(k for k, l in enumerate(out) if msg in l)
        before = []
        k = i - 1
        while k >= 0 and out[k].startswith("rect "):
            before.append(out[k]); k -= 1
        return before
    assert around("① cited") == []
    assert around("② told") == ["rect rgba(79,120,220,0.18)"]
    assert around("③ gk") == ["rect rgba(138,147,166,0.38)"]
    assert around("④ ? assumed") == ["rect rgba(232,69,44,0.18)"]
    assert around("⑤ here") == ["rect rgba(79,120,220,0.18)", "rect rgba(247,228,99,0.45)"]


def test_an_unnumbered_edge_takes_the_mark_of_the_node_it_leaves(tmp_path):
    # ADR 0469: an arrow with no number takes its fact from the number of the node it leaves
    block, sources = template_parts()
    f1 = lines_of(run_style(tmp_path, block, sources, {"f1": "m-f1"})["f1"])
    styles = {l.split()[1]: l for l in f1 if l.startswith("linkStyle")}
    # edges in order: st->s1, s1->s2, s2->s3 (6), s2->s4, s4->s5 (7), s3->en, s5->en
    assert "6" in styles and "stroke:#e8452c" in styles["6"] and "stroke-dasharray:7 5" in styles["6"]  # s5 --> en: assumed ⑤
    assert "5" in styles and "stroke:#0b1433" in styles["5"] and "stroke-dasharray:2 4" in styles["5"]  # s3 --> en: told ③
    for i in ("0", "1", "3"):   # leaving the start node or a cited node: the plain line
        assert i not in styles, styles.get(i)


def test_the_page_draws_from_the_block_and_marks_a_fig_it_does_not_reach(tmp_path):
    block, sources = template_parts()
    figs = [{"id": "f1", "src": "m-x"}, {"id": "c1", "src": "m-c1"}, {"id": "c2", "src": "m-c2"}]
    sources["m-c2"] = "flowchart LR\n  a(\"x\")"
    out = run_node(tmp_path, DRAW_HARNESS, {"block": block, "sources": sources, "figs": figs})
    assert out["drawn"] == [["f1", "m-f1"], ["c1", "m-c1"]]   # the source the block names, not data-src
    assert out["shown"] == {"c2": "not in the sitting block - not checked"}


# ---- Task 6: the skill text ----------------------------------------------------

def skill_text():
    return read(os.path.join(SKILL, "SKILL.md"))


def test_skill_names_the_page_the_check_and_the_gate():
    s = " ".join(skill_text().split())
    assert "## The Sitting page" in skill_text()
    assert "python scripts/check-sitting-page.py <page file>" in s
    assert "references/sitting-page.html" in s
    assert "'sitting-page-gate.py' in h" in s and "install-sitting-page-gate.ps1" in s
    assert "Never** publish a Sitting page that `scripts/check-sitting-page.py` has not passed" in s
    assert "Never** change a published Sitting page with a partial edit" in s
    assert "| date | part | kind | result | trick | answer (one line) | mark | page |" in s


def test_skill_keeps_its_frontmatter_and_skill_relative_paths():
    text = skill_text()
    lines = text.splitlines()
    assert lines[0] == "---" and lines[1] == "name: learn-the-business"
    assert "Sitting page" in lines[2]
    assert "${CLAUDE_PLUGIN_ROOT}" not in text


def test_skill_ask_template_names_the_page_link_and_once_per_sitting_is_without_a_page():
    s = " ".join(skill_text().split())
    assert "with a page: the page's link" in s
    assert "**Once per sitting (no page).**" in s
    assert "every other content rule of this list still holds" in s


def test_skill_says_a_chain_off_the_flow_adds_a_new_flow_picture():
    s = " ".join(skill_text().split())
    assert '"items_from": "f2"' in s
    assert "Never add an item to `f1` after a card was built from it" in s


def test_skill_says_where_to_run_the_check_and_what_a_gate_denial_means():
    s = " ".join(skill_text().split())
    assert "Run it from this skill's folder (`scripts/` is inside it)." in s
    assert "`scripts/` is this skill's folder" not in s
    assert "is not a page problem" in s
    for field in ("`project`", "`repo`", "`note`"):
        assert field in s, field
