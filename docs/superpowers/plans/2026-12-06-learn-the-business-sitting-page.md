# learn-the-business Sitting page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use sp-subagent-driven-development (recommended) or sp-executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** learn-the-business shows each sitting on one private Sitting page (UML pictures, every fact numbered and marked), and a bundled check plus a Claude Code publish hook stop a page whose sources do not check out.

**Architecture:** The skill ships a page template (`references/sitting-page.html`) whose inline script draws every picture from its Mermaid text and one JSON block (`id="sitting"`): mark styles, "you are here", the card highlight and the numbered source list all come from the block, so the agent writes text, never styles. `scripts/check-sitting-page.py` checks the block against the Mermaid text, the cited files and the Business note. `hooks/sitting-page-gate.py`, a PreToolUse hook installed the way the tracker gate is (ADR 0459), runs the same check on every publish and denies a failing page.

**Tech Stack:** Python 3 standard library (check, hook, install), pytest, HTML + Mermaid 11.4.1 + svg-pan-zoom 3.6.1 from cdn.jsdelivr.net, PowerShell 5.1 (install script), Playwright (browser check).

**Spec:** `docs/superpowers/specs/2026-12-06-learn-the-business-sitting-page-design.md` (ADRs 0463-0473). Mockup: https://claude.ai/artifact/XbyQXmLVYbCQyAR53Gz45F

## Global Constraints

- Work only in the worktree `C:/Repo/workflow-daily-work/.claude/worktrees/learn-the-business-sitting-page`, branch `learn-the-business-sitting-page`, made from `main`. Never edit the main checkout (`my-work-board`) except Task 0 Step 5.
- Commit messages: no `Co-Authored-By` or any other Claude attribution line. No issue tag: this is a change to Pon's own skills, and Pon ruled on 2026-12-06 that it needs no ticket.
- Never rebase or rewrite history. Pon rebases before the PR.
- Edit skills only under `plugins/dev-workflows/skills/`. The root `skills/` tree is generated: `python scripts/generate_skills_tree.py`, never by hand.
- `SKILL.md` refers to its own files by skill-relative paths (`scripts/...`, `references/...`); never `${CLAUDE_PLUGIN_ROOT}` in it.
- Python scripts: standard library only, run as `python -I`; they print UTF-8.
- The four mark words exactly: `cited`, `told`, `general knowledge`, `assumed`.
- Mermaid `https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js`, svg-pan-zoom `https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js`.
- The template's example is made up (the overdue-callback example of SKILL.md), never the client's #197 data (as ADR 0409).
- Writes outside the repo (`~/.claude/...`, deploying the skill, installing the hook) happen only in Task 9, on Pon's yes.

## Three choices this plan makes inside the spec

Accepted by Pon with the plan (2026-12-06, "use sdd"):

1. **The page draws every style from the block.** The agent writes no `classDef`, `class`, `style`, `linkStyle` or `rect`; the check fails such a line. A wrong style then cannot be written, and the check keeps the numbering, the quotes and the questions honest. ADR 0473's "line style is the weakest mark" holds by construction.
2. **Sequence diagrams show a mark as a coloured band** (`rect`) behind the message, because Mermaid cannot style one message's line. Amends ADR 0469.
3. **The note's `page` cell holds the link and then the slug** (`https://claude.ai/artifact/<id> <slug>`), because `edit_version` takes the slug, and the hook knows a Sitting page by it. Amends ADR 0466.

## File structure

| File | Role |
|---|---|
| `plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py` (create) | the check: `check_text(page, home=None) -> (errors, warnings)` and a CLI |
| `plugins/dev-workflows/skills/learn-the-business/references/sitting-page.html` (create) | the template, with the made-up example sitting |
| `plugins/dev-workflows/hooks/sitting-page-gate.py` (create) | the PreToolUse hook and its `--install` |
| `plugins/dev-workflows/hooks/hooks.json` (modify) | a second PreToolUse entry |
| `scripts/install-sitting-page-gate.ps1` (create) | install for copied skills |
| `scripts/sync-personal-skills.ps1` (modify) | step 6 runs the install |
| `plugins/dev-workflows/scripts/test_sitting_page.py` (create) | tests of the check, the template and the skill text |
| `plugins/dev-workflows/scripts/test_sitting_page_gate.py` (create) | tests of the hook and its install |
| `plugins/dev-workflows/skills/learn-the-business/SKILL.md` (modify) | the procedure |
| `docs/adr/…0376…`, `…0390…`, `…0410…`, `…0466…`, `…0469…` (modify) | amendment notes |
| `docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md` (add, banner) | settled |
| `CONTEXT.md`, `PLAYBOOK.md`, `.claude-plugin/marketplace.json`, `plugins/dev-workflows/.claude-plugin/plugin.json` (modify) | glossary, map, descriptions, version |
| `skills/learn-the-business/**` (generated) | regenerated tree |

---

### Task 0: Worktree and the design documents

**Files:**
- Add (from the main checkout, untracked there): `docs/adr/workflow-daily-work-0410-*.md`, `docs/adr/workflow-daily-work-0463-*.md` … `0473-*.md`, `docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md`, `docs/superpowers/specs/2026-12-06-learn-the-business-sitting-page-design.md`, `docs/superpowers/plans/2026-12-06-learn-the-business-sitting-page.md`
- Modify: `CONTEXT.md` (the worktree's, from `main`)

- [ ] **Step 1: Make the worktree from `main`**

```bash
cd /c/Repo/workflow-daily-work
git fetch origin
git worktree add -b learn-the-business-sitting-page .claude/worktrees/learn-the-business-sitting-page main
```
Expected: `Preparing worktree (new branch 'learn-the-business-sitting-page')`.

- [ ] **Step 2: Re-check the ADR numbers are still free**

Run the numbering script of grill-then-plan's ADR-FORMAT.md from the worktree root. Expected: `next: workflow-daily-work-0474`. Any other answer means a parallel session minted 0463-0473: stop and tell Pon.

- [ ] **Step 3: Copy the documents in**

```bash
M=/c/Repo/workflow-daily-work; W=$M/.claude/worktrees/learn-the-business-sitting-page
cp $M/docs/adr/workflow-daily-work-0410-*.md $M/docs/adr/workflow-daily-work-046[3-9]-*.md $M/docs/adr/workflow-daily-work-047[0-3]-*.md $W/docs/adr/
cp $M/docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md $M/docs/superpowers/specs/2026-12-06-learn-the-business-sitting-page-design.md $W/docs/superpowers/specs/
cp $M/docs/superpowers/plans/2026-12-06-learn-the-business-sitting-page.md $W/docs/superpowers/plans/
ls $W/docs/adr | grep -cE 'workflow-daily-work-(0410|046[3-9]|047[0-3])-'
```
Expected: `12`.

- [ ] **Step 4: The glossary hunks, in the worktree's CONTEXT.md**

Replace the *Business note* entry:

```
**Business note**:
`~/.claude/learn-the-business/<project>.md` - one row per Business part asked, plus the
branches not yet asked and the questions for the client. Never in a repo (ADRs 0375, 0376).
_Avoid_: profile (the **Mistake profile**), log, memory.
```
with:
```
**Business note**:
`~/.claude/learn-the-business/<project>.md` - one row per Business part asked, with the link
to its Sitting page, plus the branches not yet asked and the questions for the client. Never in
a repo (ADRs 0375, 0376, 0466).
_Avoid_: profile (the **Mistake profile**), log, memory.

**Sitting page**:
The one published page of one `learn-the-business` sitting: its Business flow, then each
question and Reveal card in order, republished to the same link as the sitting goes on. The
person answers in the chat, which carries the link, the question and a one-line verdict. Where
the harness cannot publish a page, there is none and the chat carries everything (ADRs
0463-0465).
_Avoid_: quiz page (the person does not answer on it), artifact (the harness's word for any
page), board.
```

- [ ] **Step 5: Take the copies out of the main checkout**

The originals are untracked in the main checkout, and CONTEXT.md there has Pon's other uncommitted changes. Delete only the 12 ADRs, the 2 specs and this plan there (`rm` the paths of Step 3), and in the main checkout's CONTEXT.md undo only the two hunks of Step 4 (Edit tool: the new text back to the old). Run `git -C /c/Repo/workflow-daily-work status --short CONTEXT.md docs/adr docs/superpowers` and check that only Pon's earlier changes remain.

- [ ] **Step 6: Commit**

```bash
cd $W
git add docs/adr/workflow-daily-work-0410-*.md docs/adr/workflow-daily-work-046[3-9]-*.md docs/adr/workflow-daily-work-047[0-3]-*.md docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md docs/superpowers/specs/2026-12-06-learn-the-business-sitting-page-design.md docs/superpowers/plans/2026-12-06-learn-the-business-sitting-page.md CONTEXT.md
git commit -m "docs(learn-the-business): the Sitting page - ADRs 0463-0473, spec, plan and glossary"
```

---

### Task 1: The check - block, Mermaid lines and numbers

**Files:**
- Create: `plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py`
- Test: `plugins/dev-workflows/scripts/test_sitting_page.py`

**Interfaces:**
- Produces: `check_text(page: str, home: str | None = None) -> tuple[list[str], list[str]]` (errors, warnings); `circled(n: int) -> str`; `number_of(label: str) -> int | None`; `BLOCK` (compiled regex, group 1 = the JSON text); CLI `python check-sitting-page.py <page.html>` → exit 0 / 1 / 2.
- Message shapes later tasks and the hook rely on: every message starts with the picture id; a number is written circled (`f1 ⑤: ...`).

- [ ] **Step 1: Write the failing tests**

Create `plugins/dev-workflows/scripts/test_sitting_page.py`:

```python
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
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q`
Expected: errors at import - `check-sitting-page.py` does not exist.

- [ ] **Step 3: Write the check (all of it - Tasks 2's checks are in the same file and are tested there)**

Create `plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py`:

```python
#!/usr/bin/env python3
"""check-sitting-page.py - checks a learn-the-business Sitting page before it is
published (ADR 0473).

The page carries one JSON block (<script type="application/json" id="sitting">) and
one Mermaid source per picture. The template draws the mark styles, "you are here",
the card's highlight and the numbered source list from the block, so this script
checks what the agent writes: the block, the Mermaid lines, the numbers that tie
them together, each cited quote against its file, and each assumed mark against the
Business note's client questions.

It cannot check that a quote means what the shape says, that a verdict is right, or
that a general-knowledge line is true.

Standard library only.

Usage:  python check-sitting-page.py <page.html>
Exit:   0 no failure (warnings may print), 1 a failure, 2 the page cannot be read
"""
import json
import os
import re
import sys

MARKS = ("cited", "told", "general knowledge", "assumed")
QUESTIONS = "## Questions for the client or BA"
REASON = re.compile(r"เพราะ|เพื่อ|\bbecause\b|\bso that\b|\bin order to\b", re.I)

BLOCK = re.compile(r'<script\s+type="application/json"\s+id="sitting"\s*>(.*?)</script>', re.S | re.I)
SOURCE = r'<script\s+type="text/plain"\s+id="%s"\s*>(.*?)</script>'
LEGEND = r'<div\s+class="legend"\s+id="%s"\s*>(.*?)</div>'
TAG = re.compile(r"<[^>]+>")

NODE = re.compile(r'^\s*([A-Za-z]\w*)\s*[(\[{>]+\s*"(.*?)"\s*[)\]}]+\s*(?::::(start|stop))?\s*$')
EDGE = re.compile(r'^\s*([A-Za-z]\w*)\s+(?:-->|--\s+"([^"]*)"\s+-->)\s+([A-Za-z]\w*)\s*$')
MSG = re.compile(r'^\s*(\w+)\s*(?:->>|-->>|-\)|--\)|-x|--x)\s*[+-]?(\w+)\s*:\s*(.*)$')
FLOW_OK = re.compile(r'^\s*(?:$|%%|(?:flowchart|graph)\s+(?:LR|RL|TD|TB|BT)\s*$|subgraph\b|end\s*$|direction\s+\w+\s*$)')
SEQ_OK = re.compile(r'^\s*(?:$|%%|sequenceDiagram\s*$|(?:participant|actor)\s+\w+'
                    r'|(?:loop|alt|else|opt|par|and|critical|break)\b|end\s*$'
                    r'|Note\s+(?:left of|right of|over)\b|(?:activate|deactivate)\s+\w+\s*$)')
STYLED = re.compile(r'^\s*(?:classDef|class|style|linkStyle|rect|autonumber)\b')
LINES = re.compile(r"^(\d+)(?:-(\d+))?$")


def circled(n):
    """1-50 as a circled number: ①-⑳, ㉑-㉟, ㊱-㊿."""
    if 1 <= n <= 20:
        return chr(0x2460 + n - 1)
    if 21 <= n <= 35:
        return chr(0x3251 + n - 21)
    if 36 <= n <= 50:
        return chr(0x32B1 + n - 36)
    raise ValueError(f"no circled number for {n}")


NUMBER = {circled(n): n for n in range(1, 51)}


def number_of(label):
    s = (label or "").strip()
    return NUMBER.get(s[:1]) if s else None


def c(n):
    try:
        return circled(n)
    except (ValueError, TypeError):
        return f"#{n}"


def plain(label):
    return " ".join(TAG.sub(" ", label or "").split())


def collapse(s):
    return " ".join(str(s).split())


def resolve(path, base, home):
    p = str(path)
    if p.startswith(("~/", "~\\")):
        p = os.path.join(home, p[2:])
    elif not os.path.isabs(p):
        p = os.path.join(base or "", p)
    return os.path.normpath(p)


def parse_flow(src, pid):
    nodes, edges, errors = {}, [], []
    for i, line in enumerate(src.splitlines(), 1):
        if STYLED.match(line):
            errors.append(f"{pid} line {i}: '{line.strip()}' - the page draws styles from the marks; remove the line")
            continue
        m = EDGE.match(line)
        if m:
            edges.append((m.group(1), m.group(3), m.group(2), i))
            continue
        m = NODE.match(line)
        if m:
            if m.group(1) in nodes:
                errors.append(f"{pid} line {i}: node {m.group(1)} is defined twice")
            nodes[m.group(1)] = (m.group(2), m.group(3), i)
            continue
        if not FLOW_OK.match(line):
            errors.append(f"{pid} line {i}: not read - write one node (s1(\"① action\")) or one edge "
                          f"(a --> b, a -- \"⑧ thing\" --> b) per line")
    for a, b, _, i in edges:
        for name in (a, b):
            if name not in nodes:
                errors.append(f"{pid} line {i}: edge end {name} is not a defined node")
    return nodes, edges, errors


def parse_seq(src, pid):
    msgs, errors = [], []
    for i, line in enumerate(src.splitlines(), 1):
        if STYLED.match(line):
            errors.append(f"{pid} line {i}: '{line.strip()}' - the page draws styles from the marks; remove the line")
            continue
        m = MSG.match(line)
        if m:
            msgs.append((m.group(1), m.group(2), m.group(3), i))
            continue
        if not SEQ_OK.match(line):
            errors.append(f"{pid} line {i}: not read - write one participant or one message (A->>B: ① message) per line")
    return msgs, errors


def drawn_numbers(src, pid, errors, warnings):
    """number -> (kind, ref, label); None when the picture is not a flowchart or a sequence."""
    first = next((l.strip() for l in src.splitlines() if l.strip() and not l.strip().startswith("%%")), "")
    drawn = {}

    def add(n, entry, i):
        if n in drawn:
            errors.append(f"{pid} {c(n)}: drawn twice (line {i})")
        drawn[n] = entry

    if first.startswith(("flowchart", "graph")):
        nodes, edges, errs = parse_flow(src, pid)
        errors += errs
        for nid, (label, special, i) in nodes.items():
            n = number_of(label)
            if special:
                if n:
                    errors.append(f"{pid} line {i}: a {special} node carries no number")
                continue
            if not n:
                errors.append(f"{pid} line {i}: node {nid} has no number - every shape carries one (ADR 0469)")
                continue
            add(n, ("node", nid, label), i)
        for a, b, label, i in edges:
            n = number_of(label) if label else None
            if n:
                add(n, ("edge", f"{a}->{b}", label), i)
        return drawn
    if first == "sequenceDiagram":
        msgs, errs = parse_seq(src, pid)
        errors += errs
        for a, b, text, i in msgs:
            n = number_of(text)
            if not n:
                errors.append(f"{pid} line {i}: message {a}->{b} has no number - every message carries one")
                continue
            add(n, ("message", f"{a}->{b}", text), i)
        return drawn
    warnings.append(f"{pid}: a '{first}' picture is not checked shape by shape - only activity "
                    f"(flowchart) and sequence pictures are; say on the page why it is needed (ADR 0467)")
    return None


class Note:
    def __init__(self, path):
        self.path, self._text = path, None

    def questions(self):
        if self._text is None:
            try:
                with open(self.path, encoding="utf-8-sig") as fh:
                    self._text = fh.read()
            except OSError:
                self._text = ""
        i = self._text.find(QUESTIONS)
        if i < 0:
            return None
        rest = self._text[i + len(QUESTIONS):]
        j = rest.find("\n## ")
        return collapse(rest if j < 0 else rest[:j])


def check_evidence(pid, n, mark, base, home, errors):
    ev = mark["evidence"]
    if not isinstance(ev, dict) or not ev.get("path") or not ev.get("lines") or not ev.get("quote"):
        errors.append(f"{pid} {c(n)}: cited evidence needs path, lines and quote")
        return
    m = LINES.match(str(ev["lines"]))
    if not m:
        errors.append(f"{pid} {c(n)}: cited lines '{ev['lines']}' - write one line (12) or a range (12-18)")
        return
    lo = int(m.group(1))
    hi = int(m.group(2) or lo)
    path = resolve(ev["path"], base, home)
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        errors.append(f"{pid} {c(n)}: cited file {ev['path']} does not exist ({path}) - read the source again")
        return
    if lo < 1 or hi < lo or hi > len(lines):
        errors.append(f"{pid} {c(n)}: cited lines {ev['lines']} are past the end of {ev['path']} ({len(lines)} lines)")
        return
    if collapse(ev["quote"]) not in collapse(" ".join(lines[lo - 1:hi])):
        errors.append(f"{pid} {c(n)}: the quote \"{ev['quote']}\" is not in {ev['path']} lines {ev['lines']} - "
                      f"read the source again, or lower the mark to assumed")


def check_marks(pid, it, base, home, note, errors, warnings):
    n = it.get("n")
    marks = it.get("marks")
    if not marks:
        errors.append(f"{pid} {c(n)}: no mark - every fact carries one (ADR 0373)")
        return
    for mark in marks:
        kind = mark.get("mark")
        if kind not in MARKS:
            errors.append(f"{pid} {c(n)}: mark '{kind}' is not one of cited, told, general knowledge, assumed")
        elif kind == "cited":
            if not mark.get("place"):
                errors.append(f"{pid} {c(n)}: cited with no place")
            if "evidence" not in mark:
                warnings.append(f"{pid} {c(n)}: cited '{mark.get('place')}' has no evidence, so its quote was not checked")
            else:
                check_evidence(pid, n, mark, base, home, errors)
        elif kind == "told":
            if not (mark.get("who") and mark.get("date")):
                errors.append(f"{pid} {c(n)}: told needs who and date")
        elif kind == "general knowledge":
            if not mark.get("text"):
                errors.append(f"{pid} {c(n)}: general knowledge needs its text")
        else:
            q = mark.get("client_question")
            if not q:
                errors.append(f"{pid} {c(n)}: assumed with no client_question - every guess becomes a question for the client")
                continue
            found = note.questions() if note else None
            if found is None:
                errors.append(f"{pid} {c(n)}: the note has no '{QUESTIONS}' section"
                              + (f" ({note.path})" if note else " (the block names no note)"))
            elif collapse(q) not in found:
                errors.append(f"{pid} {c(n)}: client question \"{q}\" is not under '{QUESTIONS}' in {note.path} - write it there first")


def check_picture(pic, items, page, errors, warnings):
    pid = pic.get("id") or "?"
    if pic.get("role") not in ("flow", "card"):
        errors.append(f"{pid}: role must be flow or card")
    src_m = re.search(SOURCE % re.escape(str(pic.get("mermaid", ""))), page, re.S | re.I)
    if not src_m:
        errors.append(f"{pid}: no Mermaid source <script type=\"text/plain\" id=\"{pic.get('mermaid')}\">")
        return
    leg = re.search(LEGEND % re.escape(str(pic.get("legend", ""))), page, re.S | re.I)
    if not leg or not plain(leg.group(1)):
        errors.append(f"{pid}: no legend - <div class=\"legend\" id=\"{pic.get('legend')}\"> with its entries (ADRs 0363, 0386)")
    drawn = drawn_numbers(src_m.group(1), pid, errors, warnings)
    byn = {}
    for it in items:
        n = it.get("n")
        if not isinstance(n, int):
            errors.append(f"{pid}: an item has no number n")
            continue
        if n in byn:
            errors.append(f"{pid} {c(n)}: two items have this number")
        byn[n] = it
    for key in ("here", "hl"):
        for n in pic.get(key) or []:
            if n not in byn:
                errors.append(f"{pid}: '{key}' names {c(n)}, which has no item")
    if drawn is None:
        return
    for n, (kind, ref, label) in sorted(drawn.items()):
        it = byn.get(n)
        if not it:
            errors.append(f"{pid} {c(n)}: drawn on {kind} {ref} but has no item in the block")
            continue
        if it.get(kind) != ref:
            said = next((f"{k} {it[k]}" for k in ("node", "edge", "message") if k in it), "nothing")
            errors.append(f"{pid} {c(n)}: the block says {said}, the picture draws it on {kind} {ref}")
        kinds = [m.get("mark") for m in it.get("marks") or []]
        if kinds and all(k == "assumed" for k in kinds) and "?" not in label:
            errors.append(f"{pid} {c(n)}: every mark is assumed, so the shape keeps a '?' (ADRs 0390, 0469)")
        if pic.get("role") == "flow" and REASON.search(plain(label)):
            warnings.append(f"{pid} {c(n)}: '{plain(label)}' reads like a reason - the flow says what happens, the card says why")
    for n in sorted(set(byn) - set(drawn)):
        errors.append(f"{pid} {c(n)}: an item in the block is not drawn")
    if pic.get("role") == "flow" and drawn:
        missing = [n for n in range(1, max(drawn) + 1) if n not in drawn]
        if missing:
            errors.append(f"{pid}: numbers skip {', '.join(c(n) for n in missing)} - number them 1, 2, 3 without gaps")


def check_text(page, home=None):
    """(errors, warnings) for one Sitting page's HTML text."""
    home = home or os.path.expanduser("~")
    errors, warnings = [], []
    m = BLOCK.search(page or "")
    if not m:
        return ['no sitting block: <script type="application/json" id="sitting">'], []
    try:
        block = json.loads(m.group(1))
    except ValueError as e:
        return [f"the sitting block is not JSON: {e}"], []
    if not isinstance(block, dict) or block.get("schema") != 1:
        return ["the sitting block's schema must be 1"], []
    pictures = block.get("pictures") or []
    if not pictures:
        return ["the sitting block has no pictures"], []
    base = resolve(block["repo"], "", home) if block.get("repo") else None
    note = Note(resolve(block["note"], "", home)) if block.get("note") else None
    by_id = {p.get("id"): p for p in pictures if isinstance(p, dict)}
    for pic in pictures:
        own = "items_from" not in pic
        if own:
            items = pic.get("items") or []
        else:
            origin = by_id.get(pic["items_from"])
            if not origin:
                errors.append(f"{pic.get('id')}: items_from '{pic['items_from']}' names no picture")
                continue
            items = origin.get("items") or []
        check_picture(pic, items, page, errors, warnings)
        if own:
            for it in items:
                check_marks(pic.get("id") or "?", it, base, home, note, errors, warnings)
    return errors, warnings


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as fh:
            page = fh.read()
    except OSError as e:
        print(f"cannot read {argv[0]}: {e}")
        return 2
    errors, warnings = check_text(page)
    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("FAIL  " + e)
    print("no issues" if not (errors or warnings) else f"{len(errors)} failure(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
```

Note: a relative `evidence.path` with no `repo` in the block resolves against the current folder and then fails as "does not exist" - the message names the resolved path.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py plugins/dev-workflows/scripts/test_sitting_page.py
git commit -m "feat(learn-the-business): check-sitting-page.py checks the block, the Mermaid lines and the numbers (ADR 0473)"
```

---

### Task 2: The check - marks, quotes, questions, legend, warnings, sequence

**Files:**
- Test: `plugins/dev-workflows/scripts/test_sitting_page.py` (append)
- Modify (only if a test fails): `plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py`

**Interfaces:**
- Consumes: `check_text`, `page()`, `make_home()`, `with_block()`, `has()` from Task 1.

- [ ] **Step 1: Append the tests**

```python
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
    p = p.replace("</body>", '<div class="legend" id="legend-c1"><span>thick red = the reason</span></div>'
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
```

- [ ] **Step 2: Run them**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q`
Expected: all pass. A failure is a fault in Task 1's code: fix the check, not the test, unless the test contradicts the spec's check table (then stop and tell Pon).

- [ ] **Step 3: Commit**

```bash
git add plugins/dev-workflows/scripts/test_sitting_page.py plugins/dev-workflows/skills/learn-the-business/scripts/check-sitting-page.py
git commit -m "test(learn-the-business): the Sitting page check - marks, quotes, client questions, legend, warnings, sequence"
```

---

### Task 3: The page template

**Files:**
- Create: `plugins/dev-workflows/skills/learn-the-business/references/sitting-page.html`
- Test: `plugins/dev-workflows/scripts/test_sitting_page.py` (append)

**Interfaces:**
- Consumes: `check_text`, `make_home`, `TEMPLATE` path.
- Produces: the page structure the skill and the hook rely on: `.fig#<picture id>[data-src]`, `<script type="text/plain" id="m-<id>">`, `<div class="legend" id="legend-<id>">`, `<ol class="src" data-for="<id>">`, `<section class="q" id="q<k>">`, `<section class="card" id="card<k>">`, `<script type="application/json" id="sitting">`.

- [ ] **Step 1: Append the failing tests**

```python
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
```

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q -k template`
Expected: FAIL - the template does not exist.

- [ ] **Step 2: Write the template**

Create `plugins/dev-workflows/skills/learn-the-business/references/sitting-page.html`:

```html
<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>รอบเรียนธุรกิจ: flow รายงานสายค้าง</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;600;700&family=Red+Hat+Display:wght@800&family=Red+Hat+Text:wght@400;600&display=swap" rel="stylesheet">
<!--
  learn-the-business Sitting page (ADRs 0463-0473). The look is the mockup confirmed on
  2026-12-06 (ADR 0472). Replace the example: the header, each picture's Mermaid source, the
  sitting block, the questions and the cards. Write each Mermaid node, edge or message on its
  own line, numbered. Never write classDef, class, style, linkStyle or rect: the script at the
  end draws the mark styles, "you are here", the card's highlight and the source list from the
  block. Run scripts/check-sitting-page.py on the file before every publish.
-->
<style>
:root{color-scheme:light dark;--bg:#0b1433;--band:#111c45;--paper:light-dark(#ffffff,#f3f5fa);--ink:#0b1433;--on:#eef1fb;--mute:#aab3d1;
--red:#e8452c;--yel:#f7e463;--teal:#4fc1c6;--grey:#8a93a6;--line:#2a3666}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--on);font:16px/1.6 "Red Hat Text","IBM Plex Sans Thai",system-ui,sans-serif;overflow-x:clip}
.band{padding:clamp(24px,4vw,56px) max(5vw,16px);max-width:1240px;margin:0 auto}
h1{font:800 clamp(30px,4.4vw,48px)/1.08 "Red Hat Display","IBM Plex Sans Thai",sans-serif;margin:0 0 10px;text-wrap:balance}
h2{font:700 24px/1.2 "IBM Plex Sans Thai",sans-serif;margin:0 0 14px}
.meta{color:var(--mute);font-size:15px}.meta b{color:var(--on);font-weight:600}
.fig{position:relative;height:clamp(360px,58vh,560px);background:var(--paper);border-radius:14px;overflow:hidden;color:var(--ink)}
.fig .stage{position:absolute;inset:0}.fig svg{width:100%;height:100%;display:block}
.fig pre{margin:0;padding:16px;white-space:pre-wrap;font-size:13px;height:100%;overflow:auto}
.tools{position:absolute;top:10px;right:10px;display:flex;gap:6px;z-index:2}
.tools button{min-width:44px;height:44px;border:1px solid #c5cbe0;border-radius:10px;background:#fff;color:var(--ink);font:600 18px/1 "Red Hat Text",sans-serif;cursor:pointer}
.tools button:focus-visible{outline:3px solid var(--teal);outline-offset:2px}
.hint{position:absolute;left:12px;bottom:10px;font-size:13px;color:#4a5372;background:#ffffffd9;padding:2px 8px;border-radius:6px}
.fig.full{position:fixed;inset:0;height:auto;z-index:50;border-radius:0}
.cols{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:28px;margin-top:22px}
@media(max-width:860px){.cols{grid-template-columns:minmax(0,1fr)}}
ol.src{margin:0;padding:0;list-style:none}ol.src li{display:grid;grid-template-columns:2.2em minmax(0,1fr);gap:4px 8px;padding:9px 0;border-top:1px solid var(--line)}
.n{font-weight:700;color:var(--yel)}.tag{display:inline-block;font-size:13px;font-weight:600;padding:0 8px;border-radius:6px;margin-right:6px;white-space:nowrap}
.t-c{background:#e6eaf7;color:var(--ink)}.t-t{background:#e6eaf7;color:var(--ink);outline:2px dotted var(--ink);outline-offset:-2px}.t-g{background:#c9cfdc;color:#2c3448}.t-a{background:#ffe2dc;color:#9b2410;outline:2px dashed var(--red);outline-offset:-2px}
code{font-size:14px;color:var(--teal);overflow-wrap:anywhere}
details{border-top:1px solid var(--line);padding-top:10px;margin-top:6px}summary{cursor:pointer;font-weight:600}
.legend{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 12px;align-items:center;font-size:15px;margin-top:10px}
.card .legend{color:var(--ink)}
.sw{width:46px;height:22px;border-radius:6px;background:#fff;border:2px solid var(--ink)}.sw.d{border-style:dotted}.sw.g{background:#e9ecf2;border-color:var(--grey)}.sw.a{border:2px dashed var(--red)}.sw.h{background:var(--yel)}
.sw.hl{background:#fff3b0;border:3px solid var(--red)}.sw.f{border-color:#c5cbe0}
.sw.bt{border:0;background:rgba(11,20,51,0.07)}.sw.bg{border:0;background:rgba(138,147,166,0.22)}.sw.ba{border:0;background:rgba(232,69,44,0.14)}
.q{margin-top:26px;background:var(--band);border-left:6px solid var(--yel);border-radius:12px;padding:20px 22px}
.q p{margin:0;font:700 clamp(19px,2.4vw,23px)/1.45 "IBM Plex Sans Thai",sans-serif}
.card{background:var(--paper);color:var(--ink);border-radius:14px;padding:20px 22px;margin-top:18px}
.card h3{margin:0 0 6px;font:700 19px/1.3 "IBM Plex Sans Thai",sans-serif}
.row{display:grid;grid-template-columns:5.5em minmax(0,1fr);gap:4px 14px;padding:12px 0;border-top:1px solid #dde2ee}
.row>b{color:#3a4256}.row .tag{margin-top:4px}.card .fig{height:clamp(320px,48vh,480px);border:1px solid #dde2ee;margin:8px 0}
.verdict{font-weight:700;color:#3a4256;margin:0 0 6px}
@media(max-width:600px){.row{grid-template-columns:minmax(0,1fr)}.tools button{min-width:40px;height:40px}}
</style>
</head>
<body>
<header class="band">
  <h1>รอบเรียนธุรกิจ: flow รายงานสายค้าง</h1>
  <div class="meta"><b>6 ธ.ค. 2026</b> · โปรแกรม example-overdue-callbacks · Business part: flow รายงานสายค้าง (process) - จากไฟล์ที่แก้ค้างอยู่ · ตอบในแชท</div>
</header>

<main class="band" style="padding-top:0">
  <h2>flow ธุรกิจตอนนี้ - เจ้าหนี้ (คนที่บริษัทติดเงิน) โทรมาถามเรื่องคดี</h2>
  <div class="fig" id="f1" data-src="m-f1"><div class="tools"><button data-z="in" aria-label="ซูมเข้า">＋</button><button data-z="out" aria-label="ซูมออก">−</button><button data-z="fit" aria-label="พอดีจอ">⤢</button><button data-z="full" aria-label="เต็มจอ">⛶</button></div><div class="stage"></div><div class="hint">ลากเพื่อเลื่อน · Ctrl + ล้อเมาส์ หรือถ่างสองนิ้ว เพื่อซูม</div></div>

  <div class="cols">
    <div>
      <h2>ที่มาของแต่ละเลข</h2>
      <ol class="src" data-for="f1"></ol>
    </div>
    <div>
      <h2>อ่านภาพนี้อย่างไร</h2>
      <!-- activity diagram legend; for a sequence diagram use the band legend at the end of this file -->
      <div class="legend" id="legend-f1"><span class="sw"></span><span>cited - มีเอกสารหรือโค้ดบอก</span><span class="sw d"></span><span>told - มีคนบอก (ชื่อ, วันที่)</span><span class="sw g"></span><span>general knowledge - ธรรมเนียมของวงการ ไม่ใช่ข้อเท็จจริงของโปรเจกต์</span><span class="sw a"></span><span>assumed - เดา มี ? กลายเป็นคำถามสำหรับลูกค้า</span><span class="sw h"></span><span>▶ คุณอยู่ตรงนี้ - ส่วนที่กำลังถาม</span></div>
      <details><summary>UML ในภาพนี้</summary><p>Activity diagram: ● เริ่ม, ◉ จบ, กล่องมุมมน = การกระทำ, ลูกศร = งานไหลไปขั้นถัดไป, กรอบหนึ่งกรอบ = partition ของหนึ่งคน <b>ต่างจาก UML:</b> partition วาดเป็นกรอบ ไม่ใช่เลนเต็มความกว้าง; ลูกศรที่ไม่มีเลข ข้อเท็จจริงอยู่ในเลขของกล่องต้นทาง</p></details>
    </div>
  </div>

  <section class="q" id="q1"><p>คำถามข้อ 1: ถ้าขั้น ④ หยุดทำงานหนึ่งเดือน ขั้นไหนใน flow นี้พังก่อน (บอกเลข) และคนในขั้นนั้นเสียอะไร?</p></section>

  <!-- one card per answered question, added after the answer (ADR 0468) -->
  <section class="card" id="card1">
    <h3>การ์ดข้อ 1 - flow รายงานสายค้าง</h3>
    <p class="verdict">ถูกครึ่งหนึ่ง: คนที่เดือดร้อนคือผู้รับผิดชอบคดี ที่ขาดคือสิ่งที่เขาเสีย</p>
    <div class="row"><b>① ธุรกิจ</b><div>เจ้าหนี้โทรมาถาม แล้วไม่มีใครโทรกลับ ผู้รับผิดชอบคดีต้องรู้ก่อนที่เจ้าหนี้จะร้องเรียน<br><span class="tag t-c">cited</span>#151 description
      <div class="fig" id="c1" data-src="m-c1"><div class="tools"><button data-z="in" aria-label="ซูมเข้า">＋</button><button data-z="out" aria-label="ซูมออก">−</button><button data-z="fit" aria-label="พอดีจอ">⤢</button><button data-z="full" aria-label="เต็มจอ">⛶</button></div><div class="stage"></div><div class="hint">เส้นแดงหนา = เส้นทางของเหตุผล</div></div>
      <div class="legend" id="legend-c1"><span class="sw hl"></span><span>ส่วนของเหตุผล - เส้นแดงหนาคือทางที่เหตุผลเดิน</span><span class="sw f"></span><span>จาง - ไม่อยู่ในเหตุผลนี้</span><span class="sw a"></span><span>เส้นประ จุด และสีเทา ยังบอกที่มาเหมือนภาพแรก</span></div></div></div>
    <div class="row"><b>② เทคนิค</b><div>flow จึงรันทุกเช้าวันทำงาน และส่งถึงผู้รับผิดชอบคดี ไม่ใช่ admin <code>flows/overduereport.json:3</code> <span class="tag t-c">cited</span><br>เลข 7 วัน: ไม่มีเอกสารบอกว่าใครกำหนด <span class="tag t-a">assumed</span></div></div>
    <div class="row"><b>③ ADR</b><div>ไม่มี ADR พูดถึงส่วนนี้</div></div>
    <div class="row"><b>④ วิธีคิด</b><div>💡 ทริก "หายไปหนึ่งเดือน" - 1. ลบขั้น ④ ออกจาก flow ในหัว 2. ใครรู้ตัวก่อน: ผู้รับผิดชอบคดีที่ ⑤ 3. เขาเสียอะไร: เจ้าหนี้ที่ ① ร้องเรียนก่อนที่เขาจะรู้<br>👉 คำตอบของคุณถึงขั้น 2 ยังไม่ถึงขั้น 3<br>📌 ใช้อีกเมื่อ: เจอรายงานหรืออีเมลอัตโนมัติที่ไม่รู้ว่ามีไว้ให้ใคร</div></div>
    <div class="row"><b>📝</b><div>จดแล้ว: flow รายงานสายค้าง → <code>~/.claude/learn-the-business/example-overdue-callbacks.md</code></div></div>
  </section>
</main>

<!-- the band legend for a sequence diagram (copy into the picture's legend div when it is one):
<span class="sw bt"></span><span>told - แถบน้ำเงินจาง</span><span class="sw bg"></span><span>general knowledge - แถบเทา</span><span class="sw ba"></span><span>assumed - แถบแดงจาง มี ?</span><span class="sw h"></span><span>▶ คุณอยู่ตรงนี้</span>
-->

<script type="text/plain" id="m-f1">
flowchart LR
  st((" ")):::start
  subgraph P1["เจ้าหนี้"]
    s1("① โทรเข้าสำนักงาน<br/>ถามเรื่องคดี")
  end
  subgraph P2["พนักงานรับสาย"]
    s2("② จดสายลงระบบ")
  end
  subgraph P3["ระบบ"]
    s4("④ ส่งรายการสายที่ยังไม่โทรกลับเกิน 7 วัน<br/>ทุกเช้าวันทำงาน<br/>▶ คุณอยู่ตรงนี้")
  end
  subgraph P4["ผู้รับผิดชอบคดี"]
    s3("③ โทรกลับ<br/>แล้วติ๊ก โทรกลับแล้ว")
    s5("⑤ ? ทำอะไรกับรายการนี้")
  end
  en(((" "))):::stop
  st --> s1
  s1 --> s2
  s2 -- "⑥ สายที่จดไว้" --> s3
  s2 --> s4
  s4 -- "⑦ ? ส่งถึงทางไหน" --> s5
  s3 --> en
  s5 --> en
</script>

<script type="text/plain" id="m-c1">
flowchart LR
  st((" ")):::start
  subgraph P1["เจ้าหนี้"]
    s1("① โทรเข้าสำนักงาน<br/>ถามเรื่องคดี")
  end
  subgraph P2["พนักงานรับสาย"]
    s2("② จดสายลงระบบ")
  end
  subgraph P3["ระบบ"]
    s4("④ ส่งรายการสายที่ยังไม่โทรกลับเกิน 7 วัน<br/>ทุกเช้าวันทำงาน")
  end
  subgraph P4["ผู้รับผิดชอบคดี"]
    s3("③ โทรกลับ<br/>แล้วติ๊ก โทรกลับแล้ว")
    s5("⑤ ? ทำอะไรกับรายการนี้")
  end
  en(((" "))):::stop
  st --> s1
  s1 --> s2
  s2 -- "⑥ สายที่จดไว้" --> s3
  s2 --> s4
  s4 -- "⑦ ? ส่งถึงทางไหน" --> s5
  s3 --> en
  s5 --> en
</script>

<script type="application/json" id="sitting">
{
 "schema": 1,
 "project": "example-overdue-callbacks",
 "repo": "~/.claude/learn-the-business/example-repo",
 "note": "~/.claude/learn-the-business/example-overdue-callbacks.md",
 "pictures": [
  {"id": "f1", "role": "flow", "kind": "activity", "mermaid": "m-f1", "legend": "legend-f1", "here": [4],
   "items": [
    {"n": 1, "node": "s1", "marks": [{"mark": "cited", "place": "#151 description",
      "evidence": {"path": "~/.claude/learn-the-business/sources/example-overdue-callbacks/151-description.txt", "lines": "1", "quote": "Creditors phone the office"}}]},
    {"n": 2, "node": "s2", "marks": [{"mark": "cited", "place": "flows/intake.json:8",
      "evidence": {"path": "flows/intake.json", "lines": "8", "quote": "assignTo: caseOwner"}}]},
    {"n": 3, "node": "s3", "marks": [{"mark": "told", "who": "Pat (case owner)", "date": "2026-11-20", "text": "ticks Called back after each call"}]},
    {"n": 4, "node": "s4", "marks": [{"mark": "cited", "place": "flows/overduereport.json:3-4",
      "evidence": {"path": "flows/overduereport.json", "lines": "3-4", "quote": "\"olderThanDays\": 7"}}]},
    {"n": 5, "node": "s5", "marks": [{"mark": "assumed", "text": "the case owner calls each creditor back the same day",
      "client_question": "what does the case owner do with the overdue list"}]},
    {"n": 6, "edge": "s2->s3", "marks": [{"mark": "general knowledge", "text": "a logged call goes to the person who owns the case"}]},
    {"n": 7, "edge": "s4->s5", "marks": [{"mark": "assumed", "text": "the list arrives by email",
      "client_question": "how does the overdue list reach the case owner - email or Teams"}]}
   ]},
  {"id": "c1", "role": "card", "kind": "activity", "mermaid": "m-c1", "legend": "legend-c1", "items_from": "f1", "hl": [1, 2, 4, 5]}
 ]
}
</script>

<script>
{
const NUM = {};
for (let n = 1; n <= 50; n++) NUM[String.fromCodePoint(n <= 20 ? 0x2460 + n - 1 : n <= 35 ? 0x3251 + n - 21 : 0x32B1 + n - 36)] = n;
const circ = n => Object.keys(NUM).find(k => NUM[k] === n) || '#' + n;
const numOf = s => NUM[[...(s || '').trim()][0]];
const RANK = { 'cited': 0, 'told': 1, 'general knowledge': 2, 'assumed': 3 };
const CLS = { 'cited': 'cited', 'told': 'told', 'general knowledge': 'gk', 'assumed': 'assumed' };
const TAGC = { 'cited': 't-c', 'told': 't-t', 'general knowledge': 't-g', 'assumed': 't-a' };
const weakest = it => (it.marks || []).map(m => m.mark).reduce((a, b) => RANK[b] > RANK[a] ? b : a, 'cited');
const NODE = /^\s*([A-Za-z]\w*)\s*[(\[{>]+\s*"(.*?)"\s*[)\]}]+\s*(?::::(start|stop))?\s*$/;
const EDGE = /^\s*([A-Za-z]\w*)\s+(?:-->|--\s+"([^"]*)"\s+-->)\s+([A-Za-z]\w*)\s*$/;
const MSG = /^\s*(\w+)\s*(?:->>|-->>|-\)|--\)|-x|--x)\s*[+-]?(\w+)\s*:\s*(.*)$/;
const DASH = { told: ',stroke-dasharray:2 4', assumed: ',stroke-dasharray:7 5' };
const BAND = { told: 'rgba(11,20,51,0.07)', gk: 'rgba(138,147,166,0.22)', assumed: 'rgba(232,69,44,0.14)' };
const HL_BAND = 'rgba(247,228,99,0.45)';
const cap = s => s[0].toUpperCase() + s.slice(1);
// one class per state and mark (ADR 0469: the line style says the mark; ADR 0468: the card's highlight)
const CLASSDEFS = [
  'classDef cited fill:#ffffff,stroke:#0b1433,stroke-width:2px,color:#0b1433',
  'classDef told fill:#ffffff,stroke:#0b1433,stroke-width:2px,stroke-dasharray:2 4,color:#0b1433',
  'classDef gk fill:#e9ecf2,stroke:#8a93a6,stroke-width:2px,color:#2c3448',
  'classDef assumed fill:#ffffff,stroke:#e8452c,stroke-width:2px,stroke-dasharray:7 5,color:#0b1433',
  'classDef hereCited fill:#f7e463,stroke:#0b1433,stroke-width:3px,color:#0b1433',
  'classDef hereTold fill:#f7e463,stroke:#0b1433,stroke-width:3px,stroke-dasharray:2 4,color:#0b1433',
  'classDef hereGk fill:#f7e463,stroke:#8a93a6,stroke-width:3px,color:#2c3448',
  'classDef hereAssumed fill:#f7e463,stroke:#e8452c,stroke-width:3px,stroke-dasharray:7 5,color:#0b1433',
  'classDef hlCited fill:#fff3b0,stroke:#e8452c,stroke-width:3px,color:#0b1433',
  'classDef hlTold fill:#fff3b0,stroke:#e8452c,stroke-width:3px,stroke-dasharray:2 4,color:#0b1433',
  'classDef hlGk fill:#e9ecf2,stroke:#e8452c,stroke-width:3px,color:#2c3448',
  'classDef hlAssumed fill:#fff3b0,stroke:#e8452c,stroke-width:3px,stroke-dasharray:7 5,color:#0b1433',
  'classDef fadeCited fill:#ffffff,stroke:#c5cbe0,color:#9aa2b8',
  'classDef fadeTold fill:#ffffff,stroke:#c5cbe0,stroke-dasharray:2 4,color:#9aa2b8',
  'classDef fadeGk fill:#f4f6fb,stroke:#c5cbe0,color:#9aa2b8',
  'classDef fadeAssumed fill:#ffffff,stroke:#e8a99c,stroke-dasharray:7 5,color:#9aa2b8',
  'classDef start fill:#0b1433,stroke:#0b1433',
  'classDef stop fill:#0b1433,stroke:#0b1433'
];

const block = JSON.parse(document.getElementById('sitting').textContent);
const pics = Object.fromEntries(block.pictures.map(p => [p.id, p]));
const itemsOf = p => (p.items_from ? pics[p.items_from].items : p.items) || [];
const marksBy = p => Object.fromEntries(itemsOf(p).map(it => [it.n, weakest(it)]));

function styleFlow(src, pic) {
  const mark = marksBy(pic), card = pic.role === 'card';
  const hl = new Set(pic.hl || []), here = new Set(pic.here || []);
  const lines = src.split('\n'), lit = new Set(), out = [...CLASSDEFS];
  for (const line of lines) {
    const m = NODE.exec(line);
    if (!m || m[3]) continue;
    const n = numOf(m[2]);
    if (!n || !mark[n]) continue;
    const state = card ? (hl.has(n) ? 'hl' : 'fade') : (here.has(n) ? 'here' : '');
    if (state !== 'fade') lit.add(m[1]);
    out.push(`class ${m[1]} ${state ? state + cap(CLS[mark[n]]) : CLS[mark[n]]}`);
  }
  let i = 0;
  for (const line of lines) {
    const m = EDGE.exec(line);
    if (!m) continue;
    const n = m[2] ? numOf(m[2]) : undefined, k = n && mark[n] ? CLS[mark[n]] : 'cited', d = DASH[k] || '';
    let st = null;
    if (card) st = (lit.has(m[1]) && lit.has(m[3]) ? 'stroke:#e8452c,stroke-width:4px' : 'stroke:#c5cbe0,stroke-width:1.5px') + d;
    else if (k === 'gk') st = 'stroke:#8a93a6,stroke-width:2px';
    else if (k === 'assumed') st = 'stroke:#e8452c,stroke-width:2px' + d;
    else if (k === 'told') st = 'stroke:#0b1433,stroke-width:2px' + d;
    if (st) out.push(`linkStyle ${i} ${st}`);
    i++;
  }
  return src.trimEnd() + '\n  ' + out.join('\n  ');
}

function styleSeq(src, pic) {
  const mark = marksBy(pic), hl = new Set(pic.role === 'card' ? pic.hl || [] : pic.here || []), out = [];
  for (const line of src.split('\n')) {
    const m = MSG.exec(line), n = m ? numOf(m[3]) : undefined;
    if (!n || !mark[n]) { out.push(line); continue; }
    const wraps = [];
    if (hl.has(n)) wraps.push(HL_BAND);
    if (BAND[CLS[mark[n]]]) wraps.push(BAND[CLS[mark[n]]]);
    wraps.forEach(c => out.push('  rect ' + c));
    out.push(line);
    wraps.forEach(() => out.push('  end'));
  }
  return out.join('\n');
}

function sources(ol, pic) {
  for (const it of [...itemsOf(pic)].sort((a, b) => a.n - b.n)) {
    const li = document.createElement('li'), n = document.createElement('span'), body = document.createElement('span');
    n.className = 'n'; n.textContent = circ(it.n);
    for (const m of it.marks || []) {
      const t = document.createElement('span');
      t.className = 'tag ' + (TAGC[m.mark] || ''); t.textContent = m.mark;
      const where = m.mark === 'cited' ? m.place : m.mark === 'told' ? `${m.who}, ${m.date}` + (m.text ? ' - ' + m.text : '') : m.text;
      body.append(t, document.createTextNode((where || '') + ' '));
      if (m.mark === 'assumed') body.append(document.createTextNode('→ คำถามสำหรับลูกค้า '));
    }
    li.append(n, body); ol.append(li);
  }
}

const plain = (fig, src) => { const pre = document.createElement('pre'); pre.textContent = src; fig.querySelector('.stage').replaceChildren(pre); };
const load = url => new Promise((ok, no) => { const s = document.createElement('script'); s.src = url; s.onload = ok; s.onerror = no; document.body.appendChild(s); });

function zoomable(fig, svg) {
  svg.removeAttribute('style'); svg.setAttribute('width', '100%'); svg.setAttribute('height', '100%');
  const pz = svgPanZoom(svg, { zoomEnabled: true, mouseWheelZoomEnabled: false, dblClickZoomEnabled: true, controlIconsEnabled: false, fit: true, center: true, minZoom: 0.3, maxZoom: 8 });
  const start = () => {
    pz.resize(); pz.fit(); pz.center();
    const s = pz.getSizes();
    if (16 * s.realZoom < 14) {                       // Mermaid draws 16px text; never start below 14px (ADR 0471)
      const left = (s.width - s.viewBox.width * s.realZoom) / 2;
      pz.zoomAtPoint(14 / 16 / s.realZoom * pz.getZoom(), { x: left, y: s.height / 2 });
      pz.panBy({ x: 12 - left, y: 0 });
    }
  };
  start();
  fig.addEventListener('wheel', e => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    const r = svg.getBoundingClientRect();
    pz.zoomAtPointBy(e.deltaY < 0 ? 1.15 : 1 / 1.15, { x: e.clientX - r.left, y: e.clientY - r.top });
  }, { passive: false });
  let pinch = 0;
  fig.addEventListener('touchmove', e => {
    if (e.touches.length !== 2) { pinch = 0; return; }
    e.preventDefault();
    const [a, b] = e.touches, d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
    const r = svg.getBoundingClientRect();
    if (pinch) pz.zoomAtPointBy(d / pinch, { x: (a.clientX + b.clientX) / 2 - r.left, y: (a.clientY + b.clientY) / 2 - r.top });
    pinch = d;
  }, { passive: false });
  fig.addEventListener('touchend', () => { pinch = 0; });
  fig.querySelector('.tools').addEventListener('click', e => {
    const z = e.target.closest('button')?.dataset.z;
    if (z === 'in') pz.zoomBy(1.25);
    if (z === 'out') pz.zoomBy(0.8);
    if (z === 'fit') { pz.resize(); pz.fit(); pz.center(); }
    if (z === 'full') {
      const after = () => setTimeout(start, 60);
      if (document.fullscreenElement) { document.exitFullscreen().then(after, after); return; }
      const req = fig.requestFullscreen ? fig.requestFullscreen() : Promise.reject();
      req.then(after, () => { fig.classList.toggle('full'); after(); });
    }
  });
  document.addEventListener('fullscreenchange', () => setTimeout(start, 60));
  new ResizeObserver(() => { pz.resize(); }).observe(fig);
}

async function draw(fig, src, id) {
  try {
    const { svg } = await mermaid.render(id, src);
    const stage = fig.querySelector('.stage');
    stage.innerHTML = svg;
    zoomable(fig, stage.querySelector('svg'));
  } catch (err) { plain(fig, src); }
}

const figs = [...document.querySelectorAll('.fig[data-src]')];
const srcOf = fig => document.getElementById(fig.dataset.src).textContent.trim();
const styled = fig => {
  const pic = pics[fig.id], s = srcOf(fig);
  if (!pic) return s;
  return /^sequenceDiagram/.test(s) ? styleSeq(s, pic) : /^(flowchart|graph)\b/.test(s) ? styleFlow(s, pic) : s;
};
document.querySelectorAll('ol.src[data-for]').forEach(ol => pics[ol.dataset.for] && sources(ol, pics[ol.dataset.for]));
const allPlain = () => figs.forEach(f => plain(f, srcOf(f)));
const timer = setTimeout(() => { if (!window.mermaid) allPlain(); }, 10000);
Promise.all([
  load('https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js'),
  load('https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js')
]).then(async () => {
  clearTimeout(timer);
  try { await document.fonts.load('16px "IBM Plex Sans Thai"', 'ก'); await document.fonts.ready; } catch (e) {}
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'base',
    themeVariables: { fontFamily: '"IBM Plex Sans Thai","Red Hat Text",sans-serif', fontSize: '16px', lineColor: '#0b1433', clusterBkg: '#f4f6fb', clusterBorder: '#c5cbe0', primaryTextColor: '#0b1433', edgeLabelBackground: '#ffffff' },
    flowchart: { useMaxWidth: false, htmlLabels: true, curve: 'basis', nodeSpacing: 40, rankSpacing: 56 } });
  let k = 0;
  for (const f of figs) await draw(f, styled(f), 'pic' + (k++));
}).catch(() => { clearTimeout(timer); allPlain(); });
}
</script>
</body>
</html>
```

- [ ] **Step 3: Run the tests**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q`
Expected: all pass.

- [ ] **Step 4: See it in a browser**

Make a test home and serve the template (Playwright blocks `file:`):

```bash
T=$(mktemp -d); cp plugins/dev-workflows/skills/learn-the-business/references/sitting-page.html "$T/index.html"
python -m http.server 8765 --bind 127.0.0.1 --directory "$T"   # run in the background
```

With Playwright: open `http://127.0.0.1:8765/index.html` at 1280×800, then at 390×844. Check and screenshot each:
1. Both pictures draw; no Thai label is cut (compare with the mockup).
2. f1: box ④ is yellow; ⑤ and the ⑦ arrow are red dashed; the ⑥ arrow is grey; box ③ is dotted.
3. c1: ①, ②, ④, ⑤ are highlighted, ③ is faded; the arrows ①→②, ②→④, ④→⑤ are thick red (⑦ thick red dashed); the others are pale.
4. The source list shows ①-⑦ with their tags; ⑤ and ⑦ end with "→ คำถามสำหรับลูกค้า".
5. At 390 wide the first view starts at ① with text ≥ 14px; + / − / fit / full screen work; a plain wheel scrolls the page, Ctrl+wheel zooms.
6. Block `cdn.jsdelivr.net` (Playwright route abort) and reload: after 10 s both pictures show their Mermaid text.
7. The browser console has no errors.

If Mermaid 11.4.1 refuses the `class <id> <name>` lines or a camelCase class name, fix the template's script (not the check) and run Steps 3-4 again. Stop the server.

- [ ] **Step 5: Commit**

```bash
git add plugins/dev-workflows/skills/learn-the-business/references/sitting-page.html plugins/dev-workflows/scripts/test_sitting_page.py
git commit -m "feat(learn-the-business): the Sitting page template draws marks, highlight and sources from the block (ADRs 0468-0472)"
```

---

### Task 4: The publish hook

**Files:**
- Create: `plugins/dev-workflows/hooks/sitting-page-gate.py`
- Test: `plugins/dev-workflows/scripts/test_sitting_page_gate.py`

**Interfaces:**
- Consumes: `check_text(page, home)` from `check-sitting-page.py`, found by path.
- Produces: `gate(payload: dict, home: str, here: str | None = None) -> str | None` (deny reason or None); `page_slugs(note_text: str) -> set[str]`; `find_check(here: str | None = None) -> str | None`; `deny(reason)`; `main(argv) -> int`; constants `HOOK_NAME = "sitting-page-gate.py"`, `CHECK_NAME = "check-sitting-page.py"`, `MATCHER = "mcp__.*__(publish_version|publish_files|edit_version)"`.

- [ ] **Step 1: Write the failing tests**

Create `plugins/dev-workflows/scripts/test_sitting_page_gate.py`:

```python
"""Tests for the Sitting page gate PreToolUse hook (ADR 0473).

Unit tests load hooks/sitting-page-gate.py as a module; the subprocess tests drive it as
the harness does: the payload as UTF-8 bytes on stdin.
"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.normpath(os.path.join(HERE, "..", "hooks"))
HOOK = os.path.join(HOOKS, "sitting-page-gate.py")
TEMPLATE = os.path.normpath(os.path.join(HERE, "..", "skills", "learn-the-business", "references", "sitting-page.html"))

_spec = importlib.util.spec_from_file_location("sitting_page_gate", HOOK)
gate_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate_mod)

sys.path.insert(0, HERE)
from test_sitting_page import make_home  # noqa: E402  the same made-up home as the check's tests

SLUG = "f7d4358f-cd1e-457e-aa6b-aefcf990cc7a"
TOOL = "mcp__claude-artifacts__"


def template():
    with open(TEMPLATE, encoding="utf-8") as fh:
        return fh.read()


def broken():
    return template().replace('"quote": "assignTo: caseOwner"', '"quote": "assignTo: admin"')


def run_gate(payload, home):
    return gate_mod.gate(payload, home, here=HOOKS)


def test_another_tool_passes(tmp_path):
    assert run_gate({"tool_name": "Bash", "tool_input": {"command": "ls"}}, make_home(tmp_path)) is None


def test_a_page_with_no_sitting_block_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": "<!DOCTYPE html><p>hi</p>"}}
    assert run_gate(p, make_home(tmp_path)) is None


def test_a_good_sitting_page_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    assert run_gate(p, make_home(tmp_path)) is None


def test_a_failing_publish_version_is_denied_with_the_reasons(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": broken()}}
    reason = run_gate(p, make_home(tmp_path))
    assert reason and "ADR 0473" in reason and "f1 ②" in reason and "assignTo: admin" in reason


def test_a_failing_publish_files_is_denied(tmp_path):
    f = tmp_path / "page.html"
    f.write_text(broken(), encoding="utf-8")
    p = {"tool_name": TOOL + "publish_files", "tool_input": {"files": [{"as": "index.html", "path": str(f)}]}}
    assert "f1 ②" in run_gate(p, make_home(tmp_path))


def test_publish_files_with_no_readable_index_passes(tmp_path):
    p = {"tool_name": TOOL + "publish_files", "tool_input": {"files": [{"as": "index.html", "uri": "x"}]}}
    assert run_gate(p, make_home(tmp_path)) is None


NOTE_ROW = ("| 2026-12-06 | flow รายงานสายค้าง | process | half | หายไปหนึ่งเดือน | x | cited | "
            "https://claude.ai/artifact/XbyQ " + SLUG + " |\n")


def note_with_row(home):
    path = os.path.join(home, ".claude", "learn-the-business", "example-overdue-callbacks.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    text = text.replace("|---|---|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|---|---|\n" + NOTE_ROW)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def test_page_slugs_reads_only_the_page_column():
    text = ("| date | part | page |\n|---|---|---|\n| d | a 11111111-2222-3333-4444-555555555555 | " + SLUG + " |\n"
            "\nfree text 99999999-2222-3333-4444-555555555555\n")
    assert gate_mod.page_slugs(text) == {SLUG}


def test_edit_version_on_a_sitting_page_is_denied(tmp_path):
    home = make_home(tmp_path)
    note_with_row(home)
    p = {"tool_name": TOOL + "edit_version", "tool_input": {"slug": SLUG.upper(), "edits": []}}
    reason = run_gate(p, home)
    assert reason and "whole page" in reason


def test_edit_version_on_another_artifact_passes(tmp_path):
    home = make_home(tmp_path)
    note_with_row(home)
    p = {"tool_name": TOOL + "edit_version", "tool_input": {"slug": "00000000-0000-0000-0000-000000000000", "edits": []}}
    assert run_gate(p, home) is None


def test_a_missing_check_script_denies(tmp_path):
    p = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    reason = gate_mod.gate(p, make_home(tmp_path), here=str(tmp_path))
    assert reason and "install-sitting-page-gate.ps1" in reason


def hook(stdin_bytes, home):
    env = dict(os.environ, USERPROFILE=home, HOME=home, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-I", HOOK], input=stdin_bytes, capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8")


def test_the_hook_denies_on_stdout_and_exits_0(tmp_path):
    home = make_home(tmp_path)
    payload = {"tool_name": TOOL + "publish_version", "tool_input": {"content": broken()}, "cwd": str(tmp_path)}
    code, out = hook(json.dumps(payload).encode("utf-8"), home)
    assert code == 0
    d = json.loads(out)["hookSpecificOutput"]
    assert d["hookEventName"] == "PreToolUse" and d["permissionDecision"] == "deny" and "f1 ②" in d["permissionDecisionReason"]


def test_the_hook_is_silent_on_a_good_page(tmp_path):
    home = make_home(tmp_path)
    payload = {"tool_name": TOOL + "publish_version", "tool_input": {"content": template()}}
    assert hook(json.dumps(payload).encode("utf-8"), home) == (0, "")


def test_the_hook_fails_closed_on_no_payload(tmp_path):
    code, out = hook(b"", make_home(tmp_path))
    assert code == 0 and json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"
```

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page_gate.py -q`
Expected: errors at import - the hook does not exist.

- [ ] **Step 2: Write the hook**

Create `plugins/dev-workflows/hooks/sitting-page-gate.py`:

```python
#!/usr/bin/env python
"""
sitting-page-gate.py - dev-workflows PreToolUse hook (ADR 0473).

Stops a learn-the-business Sitting page whose sources do not check out:
  - publish_version / publish_files: a page that carries the sitting block
    (<script type="application/json" id="sitting">) is checked with
    check-sitting-page.py; a failure denies, with the check's list;
  - edit_version on an artifact a Business note's `page` column names is denied:
    the hook cannot see the whole page a partial edit would make.
A page without the block, and every other tool, exits 0 with no output, so the
normal permission flow runs. Any error denies (fail closed, as ADR 0458).

Standard library only: it runs as `python -I`.

Modes:
  (no argument)  the hook: reads the PreToolUse payload on stdin
  --install      copies this file and check-sitting-page.py to ~/.claude/hooks/
                 and registers the hook once in ~/.claude/settings.json (ADR 0459's way)
"""

import glob
import importlib.util
import json
import os
import re
import shutil
import sys

HOOK_NAME = "sitting-page-gate.py"
CHECK_NAME = "check-sitting-page.py"
MATCHER = "mcp__.*__(publish_version|publish_files|edit_version)"
SITTING = re.compile(r'<script\s+type="application/json"\s+id="sitting"', re.I)
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
INSTALL = "run scripts/install-sitting-page-gate.ps1 from the workflow-daily-work repository, then restart Claude Code"


def find_check(here=None):
    """The check beside this file (an --install copy), else in the plugin's skill."""
    here = here or os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, CHECK_NAME),
              os.path.join(here, "..", "skills", "learn-the-business", "scripts", CHECK_NAME)):
        if os.path.isfile(p):
            return os.path.normpath(p)
    return None


def load_check(path):
    spec = importlib.util.spec_from_file_location("check_sitting_page", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def page_of(tool, tool_input):
    if tool.endswith("__publish_version"):
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    for f in tool_input.get("files") or []:
        if isinstance(f, dict) and f.get("as") == "index.html" and f.get("path"):
            try:
                with open(f["path"], encoding="utf-8") as fh:
                    return fh.read()
            except OSError:
                return None
    return None


def page_slugs(note_text):
    """The slugs in the `page` column of every table in one Business note."""
    slugs, col = set(), None
    for line in note_text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            col = None
            continue
        cells = [x.strip() for x in s.strip("|").split("|")]
        if col is None:
            if "page" in cells:
                col = cells.index("page")
            continue
        if col < len(cells):
            slugs |= {u.lower() for u in UUID.findall(cells[col])}
    return slugs


def sitting_slugs(home):
    slugs = set()
    for path in glob.glob(os.path.join(home, ".claude", "learn-the-business", "*.md")):
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            slugs |= page_slugs(fh.read())
    return slugs


def gate(payload, home, here=None):
    """The deny reason for one PreToolUse payload, or None to let it go on."""
    tool = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if tool.endswith("__edit_version"):
        slug = str(tool_input.get("slug") or "").lower()
        if slug and slug in sitting_slugs(home):
            return ("Sitting page gate (ADR 0473): this artifact is a learn-the-business Sitting page, and a "
                    "partial edit cannot be checked. Change the page file, run scripts/check-sitting-page.py, "
                    "and republish the whole page with publish_version.")
        return None
    if not (tool.endswith("__publish_version") or tool.endswith("__publish_files")):
        return None
    page = page_of(tool, tool_input)
    if not page or not SITTING.search(page):
        return None
    path = find_check(here)
    if not path:
        return f"Sitting page gate (ADR 0473): {CHECK_NAME} was not found, so nothing was published - {INSTALL}."
    errors, _ = load_check(path).check_text(page, home=home)
    if not errors:
        return None
    return ("Sitting page gate (ADR 0473): the page was not published - " + "; ".join(errors)
            + ". Fix each one (read the source again, or lower the mark to assumed), run "
              "scripts/check-sitting-page.py on the page file, then publish again. Never work around this.")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}, ensure_ascii=False))


def user_entry():
    """The PreToolUse entry --install writes to ~/.claude/settings.json."""
    return {"matcher": MATCHER, "hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\sitting-page-gate.py"',
        "timeout": 30,
        "onFailure": "block",
    }]}


def _is_gate_hook(hook):
    return HOOK_NAME in str(hook.get("command", ""))


def is_gate_entry(entry):
    return any(_is_gate_hook(h) for h in entry.get("hooks") or [])


def install(home):
    """Copy this file and the check to ~/.claude/hooks/; register the hook once in settings.json."""
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    check = find_check(here)
    if not check:
        print(f"cannot install: {CHECK_NAME} not found beside {here} or in its skill", file=sys.stderr)
        return 1
    for src, name in ((os.path.abspath(__file__), HOOK_NAME), (check, CHECK_NAME)):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)

    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-sitting-page-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    pre = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
    found = [i for i, e in enumerate(pre) if is_gate_entry(e)]
    if found:
        first = pre[found[0]]
        if all(_is_gate_hook(h) for h in first["hooks"]):
            pre[found[0]] = user_entry()
        else:
            gate_hook, hooks = user_entry()["hooks"][0], []
            for h in first["hooks"]:
                if not _is_gate_hook(h):
                    hooks.append(h)
                elif gate_hook not in hooks:
                    hooks.append(gate_hook)
            first["hooks"] = hooks
        for i in reversed(found[1:]):
            rest = [h for h in pre[i]["hooks"] if not _is_gate_hook(h)]
            if rest:
                pre[i]["hooks"] = rest
            else:
                del pre[i]
    else:
        pre.append(user_entry())
    tmp = path + ".tmp-sitting-page-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"Sitting page gate installed: {hooks_dir}; one PreToolUse entry in {path}. "
          "Restart Claude Code (or review it in /hooks) for it to take effect.")
    return 0


def main(argv):
    home = os.path.expanduser("~")
    if "--install" in argv:
        return install(home)
    try:
        payload = json.loads(sys.stdin.buffer.read())  # 0 bytes raise: fail closed
        if not isinstance(payload, dict) or "tool_name" not in payload:
            raise ValueError("the hook got no PreToolUse payload")
        reason = gate(payload, home)
    except Exception as e:  # fail closed, as ADR 0458
        reason = (f"Sitting page gate: the gate script failed ({type(e).__name__}: {e}), so the call is "
                  f"stopped (fail closed, ADR 0473). {INSTALL[0].upper() + INSTALL[1:]} if the files are missing.")
    if reason:
        deny(reason)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 3: Run the tests**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page_gate.py -q`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add plugins/dev-workflows/hooks/sitting-page-gate.py plugins/dev-workflows/scripts/test_sitting_page_gate.py
git commit -m "feat(dev-workflows): sitting-page-gate denies a Sitting page that fails its check, and partial edits of one (ADR 0473)"
```

---

### Task 5: Install - hooks.json, the install script, the sync step

**Files:**
- Modify: `plugins/dev-workflows/hooks/hooks.json`
- Create: `scripts/install-sitting-page-gate.ps1`
- Modify: `scripts/sync-personal-skills.ps1` (after step 5)
- Test: `plugins/dev-workflows/scripts/test_sitting_page_gate.py` (append)

**Interfaces:**
- Consumes: `install(home)`, `user_entry()`, `is_gate_entry()` from Task 4.

- [ ] **Step 1: Append the failing tests**

```python
# ---- Task 5: install --------------------------------------------------------------

def _install(home):
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-I", HOOK, "--install"], capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))


def _entries(settings):
    return [e for e in settings["hooks"]["PreToolUse"] if gate_mod.is_gate_entry(e)]


def test_install_copies_the_hook_and_the_check_and_adds_one_entry(tmp_path):
    (tmp_path / ".claude").mkdir()
    s = _install(tmp_path)
    assert (tmp_path / ".claude" / "hooks" / "sitting-page-gate.py").exists()
    assert (tmp_path / ".claude" / "hooks" / "check-sitting-page.py").exists()
    assert _entries(s) == [gate_mod.user_entry()]
    hook = gate_mod.user_entry()["hooks"][0]
    assert gate_mod.user_entry()["matcher"] == "mcp__.*__(publish_version|publish_files|edit_version)"
    assert hook["command"] == 'python -I "$env:USERPROFILE\\.claude\\hooks\\sitting-page-gate.py"'
    assert hook["onFailure"] == "block" and hook["shell"] == "powershell" and hook["timeout"] == 30


def test_install_twice_keeps_one_entry_and_the_tracker_gate(tmp_path):
    (tmp_path / ".claude").mkdir()
    tracker = {"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": "python -I tracker-gate.py"}]}
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(
        {"permissions": {"defaultMode": "auto"}, "hooks": {"PreToolUse": [tracker]}}), encoding="utf-8")
    _install(tmp_path)
    s = _install(tmp_path)
    assert s["permissions"] == {"defaultMode": "auto"}
    assert s["hooks"]["PreToolUse"][0] == tracker
    assert len(_entries(s)) == 1
    assert (tmp_path / ".claude" / "settings.json.bak-sitting-page-gate").exists()


def test_the_installed_copy_finds_its_check(tmp_path):
    (tmp_path / ".claude").mkdir()
    _install(tmp_path)
    installed = tmp_path / ".claude" / "hooks"
    assert gate_mod.find_check(str(installed)) == os.path.normpath(str(installed / "check-sitting-page.py"))


def test_plugin_hooks_json_registers_both_gates():
    with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as fh:
        pre = json.load(fh)["hooks"]["PreToolUse"]
    assert pre[0]["matcher"] == "Bash|PowerShell"
    entry = next(e for e in pre if e["matcher"] == gate_mod.MATCHER)
    h = entry["hooks"][0]
    assert h["command"] == ('python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py" 2>/dev/null || '
                            'python -I "${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py"')
    assert h["onFailure"] == "block" and h["timeout"] == 30


def test_the_install_script_and_the_sync_step_exist():
    root = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
    with open(os.path.join(root, "scripts", "install-sitting-page-gate.ps1"), encoding="utf-8") as fh:
        ps1 = fh.read()
    assert "sitting-page-gate.py" in ps1 and "--install" in ps1
    with open(os.path.join(root, "scripts", "sync-personal-skills.ps1"), encoding="utf-8") as fh:
        sync = fh.read()
    assert "install-sitting-page-gate.ps1" in sync
```

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page_gate.py -q -k "install or hooks_json"`
Expected: the hooks.json and script tests FAIL; the `--install` tests pass (Task 4 wrote `install`).

- [ ] **Step 2: hooks.json - add the second PreToolUse entry after the tracker gate's**

In `plugins/dev-workflows/hooks/hooks.json`, replace:

```json
            "timeout": 30,
            "onFailure": "block"
          }
        ]
      }
    ]
  }
}
```
with:
```json
            "timeout": 30,
            "onFailure": "block"
          }
        ]
      },
      {
        "matcher": "mcp__.*__(publish_version|publish_files|edit_version)",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -I \"${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py\" 2>/dev/null || python -I \"${CLAUDE_PLUGIN_ROOT}/hooks/sitting-page-gate.py\"",
            "timeout": 30,
            "onFailure": "block"
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 3: The install script**

Create `scripts/install-sitting-page-gate.ps1`:

```powershell
<#
.SYNOPSIS
  Install the Sitting page gate: copy plugins/dev-workflows/hooks/sitting-page-gate.py and
  learn-the-business's check-sitting-page.py to ~/.claude/hooks/ and register the hook once
  in ~/.claude/settings.json (ADR 0473, installed the way ADR 0459 installs the tracker gate).

.DESCRIPTION
  The gate is a PreToolUse hook on the artifact publish tools: it denies a learn-the-business
  Sitting page whose check fails, and a partial edit of one. Plugin installs get it from the
  plugin's hooks.json; this script is for skills used as copies in ~/.claude/skills. Running
  it twice leaves one entry. Restart Claude Code after.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-sitting-page-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\dev-workflows\hooks\sitting-page-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "Sitting page gate install failed (exit $LASTEXITCODE)" }
```

- [ ] **Step 4: The sync step**

In `scripts/sync-personal-skills.ps1`, after the last line of step 5 (the tracker gate's closing `}`), append:

```powershell

# 6. The Sitting page gate travels with learn-the-business (ADR 0473), installed the same way.
if ($PersonalSkills -ne $defaultPersonal) {
  Write-Host "${tag}skipped the Sitting page gate (custom -PersonalSkills: $PersonalSkills)"
} elseif ($DryRun) {
  Write-Host "${tag}would install the Sitting page gate (scripts/install-sitting-page-gate.ps1)"
} else {
  try {
    & (Join-Path $PSScriptRoot 'install-sitting-page-gate.ps1')
  } catch {
    Write-Host "WARNING: the Sitting page gate was not installed: $($_.Exception.Message). Run scripts/install-sitting-page-gate.ps1." -ForegroundColor Yellow
  }
}
```

Check the step-5 text first: `grep -n "tracker gate" scripts/sync-personal-skills.ps1` must show the block quoted in this plan's research (lines 141-153 on `main`); if it moved, append after its end.

- [ ] **Step 5: Run every hook test, the tracker gate's included**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page_gate.py plugins/dev-workflows/scripts/test_tracker_gate.py -q`
Expected: all pass (the tracker gate's tests read `PreToolUse[0]`, which is still its entry).

Run: `powershell -ExecutionPolicy Bypass -File scripts/sync-personal-skills.ps1 -DryRun`
Expected: the last lines include `would install the tracker gate` and `would install the Sitting page gate`; nothing is written.

- [ ] **Step 6: Commit**

```bash
git add plugins/dev-workflows/hooks/hooks.json scripts/install-sitting-page-gate.ps1 scripts/sync-personal-skills.ps1 plugins/dev-workflows/scripts/test_sitting_page_gate.py
git commit -m "feat(dev-workflows): install the Sitting page gate with the plugin and with copied skills (ADRs 0459, 0473)"
```

---

### Task 6: SKILL.md

**Files:**
- Modify: `plugins/dev-workflows/skills/learn-the-business/SKILL.md`
- Test: `plugins/dev-workflows/scripts/test_sitting_page.py` (append)

- [ ] **Step 1: Append the failing tests**

```python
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
```

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q -k skill`
Expected: FAIL.

- [ ] **Step 2: Edit SKILL.md - each replacement below is exact (Edit tool, one at a time)**

(a) Frontmatter `description`: replace `Keeps a note of what was asked outside git. Use when` with
`Keeps a note of what was asked outside git. Where the harness can publish a page, the sitting is shown on a private Sitting page - UML pictures with every fact numbered and marked, checked by a bundled script before each publish - and the person still answers in the chat. Use when`

(b) Replace `Design decisions are ADRs 0368-0377 and 0389-0391 at the marketplace repo root. This file is
the procedure.` with
`Design decisions are ADRs 0368-0377, 0389-0391, 0410 and 0463-0473 at the marketplace repo root.
This file is the procedure.`

(c) Replace
```
- **Never** write to the project's repo, a tracker or a live system. The only file this
  skill writes is the Business note.
```
with
```
- **Never** write to the project's repo, a tracker or a live system. The only files this
  skill writes are under `~/.claude/learn-the-business/`: the Business note, the Sitting page
  file and the saved sources.
- **Never** publish a Sitting page that `scripts/check-sitting-page.py` has not passed, and
  never work around a failed check or a denied publish.
- **Never** change a published Sitting page with a partial edit (`edit_version` in Claude
  Code): change the page file and republish the whole page.
- **Never** share a Sitting page. It stays private to the person.
```

(d) In the session block, replace
```
  ② SHOW      the Business flow as it is now, the part marked "you are here"
  ③ ASK       one question the flow gives the facts for, then stop
```
with
```
  ② SHOW      the Business flow as it is now, the part marked "you are here" -
              on the Sitting page where there is one: build, check, publish
  ③ ASK       one question the flow gives the facts for, then stop
```
and replace
```
  ⑤ REVEAL    the card: business, technical, ADR, thinking trick - every line marked
```
with
```
  ⑤ REVEAL    the card: business, technical, ADR, thinking trick - every line marked;
              with a page, the card goes on it and the chat gets one verdict line
```

(e) In ② Show, replace the bullet
```
- **Plain text lines**, as above - not a diagram language. The flow is read in the chat, and
  it must look the same in every harness.
```
with
```
- **With no page, plain text lines**, as above - not a diagram language. The flow is read in
  the chat, and it must look the same in every harness. **With a page**, the flow is a UML
  picture on it instead (*The Sitting page*, below), and every other rule of this list still
  holds: a person per partition, what happens and never why, a mark on every fact, `?` for a
  step no source states (ADR 0390 as amended, ADR 0467).
```

(f) Insert this whole section between the end of `## ② Show - the Business flow` (after the bullet `- Fewer than three lines have a source: ...`) and `## ③ Ask - one business question`:

````markdown
## The Sitting page

Where your harness can publish a page (in Claude Code: the `claude-artifacts` server's
`publish_version`), the sitting is shown on one **Sitting page**: its Business flow, then each
question and card in order, republished to the same page as the sitting goes on. The person
answers in the chat. Where your harness cannot publish, skip this section: the chat carries
everything, as the steps describe (ADRs 0463-0465).

### Before the first publish of a sitting - the gate must be installed (Claude Code)

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('sitting-page-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: say "The Sitting page gate is not installed: run
`scripts/install-sitting-page-gate.ps1` from the workflow-daily-work repository, then restart
Claude Code. This sitting runs in the chat." - and run the sitting with no page.

### Build it

1. Copy `references/sitting-page.html` to
   `~/.claude/learn-the-business/pages/<project>-<yyyy-mm-dd>-<part>.html`. "continue" opens
   the same file.
2. Replace the example: the header; the flow's Mermaid source (`m-f1`); the `sitting` block;
   the question (`q1`). Delete the example card until the first answer.
3. The picture (ADR 0467): an activity diagram - `flowchart LR`, one `subgraph` per person - or
   a sequence diagram - `sequenceDiagram`, one participant per person. Another UML diagram only
   when neither carries the fact, with one line on the page saying why. At most seven
   partitions or participants; three to seven steps, as the plain flow.
4. Write the Mermaid in the template's forms, one per line: a node `s1("① action")`, the start
   `st((" ")):::start`, the end `en(((" "))):::stop`, an edge `a --> b` or
   `a -- "⑧ thing handed over" --> b`; in a sequence, `A->>B: ① message`. Every node and every
   message starts with its number; an arrow gets a number when it carries a fact of its own
   (ADR 0469). Never write `classDef`, `class`, `style`, `linkStyle` or `rect`: the page draws
   the mark styles, "you are here" and the card's highlight from the block.
5. The block: one item per number - `node`, `edge` (`"a->b"`) or `message` (`"A->B"`) - and its
   marks:
   - *cited*: `place`, and `evidence`: `path` (relative to the block's `repo`, or `~/...`),
     `lines` (`12` or `12-18`) and `quote` - a few words copied exactly from those lines;
   - *told*: `who`, `date`, `text`;
   - *general knowledge*: `text`;
   - *assumed*: `text` and `client_question` - the same words as its line under *Questions for
     the client or BA* in the note. Write that line first.
   `here` lists the number of the part asked about. The page draws the source list from the
   block.
6. A source not on disk - a ticket read through an API, a comment, what a person said - is
   saved first as text under `~/.claude/learn-the-business/sources/<project>/`, and the cited
   mark's `evidence` points at the saved copy; `place` keeps its own name (`#151 comment 3`).

### Check, then publish

```
python scripts/check-sitting-page.py <page file>
```

`scripts/` is this skill's folder. Fix every `FAIL`: read the source again, or lower the mark
to *assumed*. Read every `WARN`, and fix it or leave it for a reason you can say. Run it again
until there is no `FAIL`. Then publish the page file's whole text: the first publish makes the
page, and every later one republishes the same page, with the version you got back last as its
base. Never a partial edit.

In Claude Code a hook runs the same check on the publish call and denies a page that fails,
with no override. A denial is fixed like a `FAIL`, never worked around.

A publish that fails for any other reason: say so in one line. The sitting goes on in the chat,
and that row's `page` is `-`.

### After each answer

Add the card (`card<k>`, the template's example card) with its picture `c<k>`: the flow's
Mermaid source again, and in the block `"role": "card"`, `"items_from": "f1"` and `"hl"`: the
numbers on the reason's path (ADR 0468). Then the next question (`q<k+1>`). Check, publish,
then write the note row with the page.

### In the chat, with a page (ADR 0464)

```
<the page's link>

**คำถาม: <the question>**
```

After the answer, one verdict line (and the push, when the answer describes the system), then
the next question the same way. The flow, the card and the source list are on the page only.
````

(g) In ④ Receive, after the sentence `When the card's business line is *assumed*, the answer gets **no verdict**: write the result
as `not judged`.` append a new paragraph:
```

With a page, the chat carries the verdict in one line; the card goes on the page.
```

(h) In ⑥ Note, replace the table header lines
```
| date | part | kind | result | trick | answer (one line) | mark |
|---|---|---|---|---|---|---|
```
with
```
| date | part | kind | result | trick | answer (one line) | mark | page |
|---|---|---|---|---|---|---|---|
```
and after the line ``result` is one of `right`, `half`, `system`, `wrong`, `did not know`, `not judged`.`` add:
```

`page` is the Sitting page's link and then its slug (`https://claude.ai/artifact/<id> <slug>`),
or `-` when there was no page. An older note gets the column, and `-` on its old rows, when its
next row is written (ADR 0466).
```

(i) In *Red flags*, after `- A question about a part the platform made` add:
```
- A Sitting page published without a passing check, or a denied publish worked around
- A cited mark with no evidence where the source could be saved
- A style line (`classDef`, `linkStyle`, `rect`) written into a picture
- A Sitting page shared, or changed with a partial edit
```

(j) In the worked example, after the line
`**คำถาม: ถ้าขั้น 4 หยุดทำงานหนึ่งเดือน ขั้นไหนใน flow นี้พังก่อน และคนในขั้นนั้นเสียอะไร?**`
and its closing fence, add:
````

With a page, the chat shows only this, and the flow above is the picture on the page:

```
https://claude.ai/artifact/<id>

**คำถาม: ถ้าขั้น ④ หยุดทำงานหนึ่งเดือน ขั้นไหนใน flow นี้พังก่อน (บอกเลข) และคนในขั้นนั้นเสียอะไร?**
```
````

- [ ] **Step 3: Run the tests**

Run: `python -m pytest plugins/dev-workflows/scripts/test_sitting_page.py -q`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add plugins/dev-workflows/skills/learn-the-business/SKILL.md plugins/dev-workflows/scripts/test_sitting_page.py
git commit -m "feat(learn-the-business): the sitting is shown on a checked Sitting page; the chat carries the link, the question and the verdict (ADRs 0463-0473)"
```

---

### Task 7: Amendments, map, descriptions, version, generated tree

**Files:**
- Modify: `docs/adr/workflow-daily-work-0376-*.md`, `…0390-*.md`, `…0410-*.md`, `…0466-*.md`, `…0469-*.md`, `docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md`, `PLAYBOOK.md`, `.claude-plugin/marketplace.json`, `plugins/dev-workflows/.claude-plugin/plugin.json`
- Generated: `skills/`

- [ ] **Step 1: ADR amendment notes (append each at the end of its file)**

0376:
```

**Amended 2026-12-06 by [ADR 0466](workflow-daily-work-0466-the-business-note-asked-table-gets-a-page-column.md).**
The *Asked* table gains a last column, `page`: the Sitting page's link and slug, or `-`.
```
0390:
```

**Amended 2026-12-06 by ADRs [0463](workflow-daily-work-0463-learn-the-business-shows-the-sitting-on-a-page-and-the-person-answers-in-the-chat.md)
and [0467](workflow-daily-work-0467-the-sitting-page-draws-uml-activity-and-sequence-diagrams-others-only-when-needed.md).**
Plain lines read in the chat hold only where no Sitting page is published. With a page, the flow
is a UML picture on it; the rules on content - a person, an action and a handoff, three to seven
steps, a mark on every fact, `?` for a step no source states, no reason - hold on the picture.
```
0410: replace its line `Ruled 2026-11-30 by the user ("เลือก A ตามที่แนะนำ"), on Claude's recommendation.` with
```
Ruled 2026-11-30 by the user ("เลือก A ตามที่แนะนำ"), on Claude's recommendation. Status:
accepted; carried out by ADRs 0467-0473 (2026-12-06), on the Sitting page.
```
0466:
```

**Amended 2026-12-06 (the implementation plan of ADR 0473).** The cell holds the link and then
the slug (`https://claude.ai/artifact/<id> <slug>`): a partial edit names the slug, and the
publish hook knows a Sitting page by it.
```
0469:
```

**Amended 2026-12-06 (the implementation plan of ADR 0473).** The page draws every mark style from
the sitting's JSON block; the agent writes no style, so a wrong one cannot be written. A sequence
diagram cannot style one message's line, so there a message's mark is a band behind it - light
navy for *told*, grey for *general knowledge*, light red for *assumed* - and the legend says so.
```

- [ ] **Step 2: The brief's banner**

In `docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md`, insert after the title line:
```

> **Settled 2026-12-06** by ADRs 0467-0473 and
> [the Sitting page spec](2026-12-06-learn-the-business-sitting-page-design.md). Kept as the
> input it was.
```

- [ ] **Step 3: PLAYBOOK and the two descriptions**

`PLAYBOOK.md` (learn-the-business row): replace `(ADRs 0368-0377, 0389-0391) |` with
`Where the harness can publish a page, the sitting is shown on a private Sitting page - UML pictures, every fact numbered and marked - checked by a bundled script and, in Claude Code, by a publish hook; you still answer in the chat (ADRs 0368-0377, 0389-0391, 0410, 0463-0473) |`

`.claude-plugin/marketplace.json` and `plugins/dev-workflows/.claude-plugin/plugin.json`: in each, replace `outside git. ADRs 0368-0377, 0389-0391)` with
`outside git; where a page can be published the sitting is also shown on a private Sitting page of UML pictures, checked by a bundled script and a publish hook. ADRs 0368-0377, 0389-0391, 0410, 0463-0473)`

Run: `grep -c "0463-0473" PLAYBOOK.md .claude-plugin/marketplace.json plugins/dev-workflows/.claude-plugin/plugin.json`
Expected: `1` for each.

- [ ] **Step 4: Version - from the highest across every ref**

```bash
for r in $(git for-each-ref --format='%(refname:short)' refs/heads refs/remotes); do git show "$r:plugins/dev-workflows/.claude-plugin/plugin.json" 2>/dev/null | grep -m1 '"version"'; done | sort -t. -k2,2n -k3,3n | tail -1
```
Set dev-workflows' `version` to that value's minor + 1, patch 0 (on 2026-12-06 `main` had `0.81.0`, so `0.82.0` unless a ref is higher), in both `plugins/dev-workflows/.claude-plugin/plugin.json` and its entry in `.claude-plugin/marketplace.json`. Then:

Run: `python -c "import json;a=json.load(open('.claude-plugin/marketplace.json',encoding='utf-8'));b=json.load(open('plugins/dev-workflows/.claude-plugin/plugin.json',encoding='utf-8'));d=[p for p in a['plugins'] if p['name']=='dev-workflows'][0];print(d['version'],b['version'])"`
Expected: the same version twice.

- [ ] **Step 5: Regenerate the skills tree and run every check**

```bash
python scripts/generate_skills_tree.py
python scripts/check_skills_tree.py
python plugins/dev-workflows/scripts/check_vendored_superpowers.py --strict
python -m pytest plugins/dev-workflows/scripts scripts -q
```
Expected: the tree check passes; the vendored check passes; every test passes. A test that fails also fails on `main` (run the same command in a checkout of `main`) is not this branch's: list it for Pon, do not fix it here. `skills/learn-the-business/` now has `scripts/check-sitting-page.py` and `references/sitting-page.html`.

- [ ] **Step 6: Commit (two commits: the tree apart, as the repo does)**

```bash
git add docs/adr PLAYBOOK.md .claude-plugin/marketplace.json plugins/dev-workflows/.claude-plugin/plugin.json docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md
git commit -m "docs(learn-the-business): amend ADRs 0376, 0390, 0410, 0466, 0469; PLAYBOOK, descriptions and dev-workflows version for the Sitting page"
git add skills
git commit -m "chore(skills): regenerate the skills tree"
```

---

### Task 8: Whole-branch review

- [ ] **Step 1:** Dispatch the whole-branch review as sp-subagent-driven-development says (scrutinize-dispatch), with the spec and this plan. Fix what it finds in new commits.
- [ ] **Step 2:** Re-run the ADR numbering script: `next` must still be `workflow-daily-work-0474` (a parallel session's 0463-0473 would collide on merge).
- [ ] **Step 3:** Tell Pon the branch is ready to rebase onto `main`, with the commands:

```bash
cd /c/Repo/workflow-daily-work/.claude/worktrees/learn-the-business-sitting-page
git fetch origin
git rebase origin/main
python scripts/generate_skills_tree.py && python scripts/check_skills_tree.py
python -m pytest plugins/dev-workflows/scripts scripts -q
```
and what to fix in the same rebase: a version clash in `plugin.json` / `marketplace.json` if `main` moved (take the higher + 1 in both), and the generated tree (regenerate, never merge it by hand).

---

### Task 9: Deploy and the live check - only on Pon's yes

Writes outside the repo: `~/.claude/skills/learn-the-business`, `~/.claude/hooks/`, `~/.claude/settings.json`, and a made-up note under `~/.claude/learn-the-business/`.

- [ ] **Step 1:** Show Pon the dry run: `powershell -ExecutionPolicy Bypass -File scripts/sync-personal-skills.ps1 -DryRun`. On yes, run it without `-DryRun`. Expected: learn-the-business synced; `Sitting page gate installed: …`. Ask Pon to restart Claude Code.
- [ ] **Step 2:** In the restarted session, with the made-up example: create `~/.claude/learn-the-business/example-overdue-callbacks.md`, `…/sources/example-overdue-callbacks/151-description.txt` and `…/example-repo/flows/*.json` with the texts of `make_home` (test_sitting_page.py).
- [ ] **Step 3:** Publish the template with one quote broken (`assignTo: admin`) through `publish_version`. Expected: denied, the reason names `f1 ②`.
- [ ] **Step 4:** Publish the unbroken template. Expected: published; open the link and check the pictures as in Task 3 Step 4 (items 1-5).
- [ ] **Step 5:** Add a row with that page's link and slug to the example note's *Asked* table, then call `edit_version` on the slug. Expected: denied, "republish the whole page".
- [ ] **Step 6:** Delete the test artifact (Pon confirms the delete) and the made-up example files under `~/.claude/learn-the-business/`. Report each result to Pon.

---

## Self-review

- **Spec coverage:** §1 decisions → Tasks 0-7; §2 flow → Task 6 (f); §3 page and block → Task 3; non-disk sources → Task 6 (f) step 6 and the `~/` resolve in Task 1; §4 check table → Tasks 1-2 (each row has a test); §5 hook → Task 4, install → Task 5, self-check → Task 6 (f); §6 note → Task 6 (h) and ADR amendments Task 7; §7 SKILL.md → Task 6; §8 the rest → Tasks 0 and 7; §9 tests → Tasks 1-5, browser → Task 3 Step 4, live → Task 9; §10 worktree → Task 0.
- **Placeholders:** none.
- **Names:** `check_text`, `circled`, `number_of`, `BLOCK`, `STYLED`, `gate`, `page_slugs`, `find_check`, `user_entry`, `is_gate_entry`, `MATCHER`, `make_home` are defined where first used and used with the same signatures later.
- **Values read from their source:** the tracker gate's install shape, deny output, hooks.json and self-check command (from `main`); `main`'s dev-workflows version 0.81.0; the exact `PLAYBOOK.md` and description strings (`git grep` on `main`); the CDN URLs and the zoom code (the confirmed mockup). Not verified: that Mermaid 11.4.1 accepts the `class` lines and camelCase class names the template appends - Task 3 Step 4 checks it in a browser.
- **Recovery round-trip:** the gate's "not installed" message names `scripts/install-sitting-page-gate.ps1`, which Task 5 creates and which installs the hook the self-check looks for (`sitting-page-gate.py` in settings hooks).
