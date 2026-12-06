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
COMMENT_OR_SCRIPT = re.compile(r"(<script\b.*?</script\s*>)|<!--.*?-->", re.S | re.I)
SCRIPT_BODY = re.compile(r"(<script\b[^>]*>).*?(</script\s*>)", re.S | re.I)
OPEN_TAG = re.compile(r"<([A-Za-z][\w-]*)(\s[^>]*)?>")
ATTR = re.compile(r'([\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s"\'>]+))')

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


def strip_comments(page):
    """The page with each HTML comment outside a script made blank, so a commented-out copy
    never shadows the real element. A comment keeps its newlines, so line numbers stay right."""
    return COMMENT_OR_SCRIPT.sub(lambda m: m.group(1) or "\n" * m.group(0).count("\n"), page)


def tags(page):
    """(name, {attribute: value}) for each opening tag outside a script's text."""
    for m in OPEN_TAG.finditer(SCRIPT_BODY.sub(r"\1\2", page)):
        attrs = {}
        for a in ATTR.finditer(m.group(2) or ""):
            attrs[a.group(1).lower()] = next(v for v in a.group(2, 3, 4) if v is not None)
        yield m.group(1).lower(), attrs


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
        self.path, self._text, self.undecodable = path, None, False

    def questions(self):
        if self._text is None:
            try:
                with open(self.path, encoding="utf-8-sig") as fh:
                    self._text = fh.read()
            except OSError:
                self._text = ""
            except UnicodeDecodeError:
                self._text, self.undecodable = "", True
        i = self._text.find(QUESTIONS)
        if i < 0:
            return None
        rest = self._text[i + len(QUESTIONS):]
        j = rest.find("\n## ")
        return collapse(rest if j < 0 else rest[:j])


def check_evidence(pid, n, mark, base, home, errors):
    ev = mark["evidence"]
    if not isinstance(ev, dict) or not ev.get("path") or not ev.get("lines") or not collapse(ev.get("quote") or ""):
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
            if not collapse(q or ""):
                errors.append(f"{pid} {c(n)}: assumed with no client_question - every guess becomes a question for the client")
                continue
            found = note.questions() if note else None
            if note and note.undecodable:
                errors.append(f"{pid} {c(n)}: the note {note.path} is not UTF-8 - save it as UTF-8")
            elif found is None:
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


def check_figs(page, pictures, errors, warnings):
    """The page draws the pictures the block names, each into the fig with the picture's id
    from the source its 'mermaid' names; a fig or a source the block does not name is not
    checked, so the page must not carry it."""
    by_id = {p.get("id"): p for p in pictures}
    figs, sources = {}, []
    for name, attrs in tags(page):
        if "fig" in attrs.get("class", "").split():
            fid = attrs.get("id")
            if fid not in by_id:
                errors.append(f"fig {fid or '(no id)'}: drawn on the page but not in the sitting block - "
                              f"add its picture to the block, or remove the fig")
            elif fid in figs:
                errors.append(f"{fid}: two figs have this id - keep one")
            else:
                figs[fid] = attrs
        if name == "script" and attrs.get("type", "").lower() == "text/plain":
            sources.append(attrs.get("id") or "(no id)")
    for pid, pic in by_id.items():
        fig = figs.get(pid)
        if fig is None:
            errors.append(f"{pid}: no fig <div class=\"fig\" id=\"{pid}\" data-src=\"{pic.get('mermaid')}\"> - "
                          f"the page has nowhere to draw it")
        elif fig.get("data-src") != pic.get("mermaid"):
            errors.append(f"{pid}: the fig's data-src is \"{fig.get('data-src') or ''}\" but the block's mermaid is "
                          f"\"{pic.get('mermaid')}\" - make them the same")
    named = {pic.get("mermaid") for pic in pictures}
    for sid in sources:
        if sid not in named:
            warnings.append(f"source {sid}: not in the sitting block - no picture names it, so it is not drawn "
                            f"or checked; remove it")


def shape_errors(pictures):
    """Wrong types in the block, as FAIL lines - so the checks below never crash on them."""
    errors = []
    for k, pic in enumerate(pictures, 1):
        if not isinstance(pic, dict):
            errors.append(f"picture {k} of the block must be an object - copy the template's form")
            continue
        pid = pic.get("id")
        if not isinstance(pid, str) or not pid:
            errors.append(f"picture {k} of the block needs an id (a string) - copy the template's form")
            pid = f"picture {k}"
        if "items_from" in pic and not isinstance(pic["items_from"], str):
            errors.append(f"{pid}: 'items_from' must be a picture id - copy the template's form")
        for key in ("here", "hl"):
            v = pic.get(key)
            if v is not None and not (isinstance(v, list) and all(isinstance(x, int) and not isinstance(x, bool) for x in v)):
                errors.append(f"{pid}: '{key}' must be a list of numbers - copy the template's form")
        items = pic.get("items")
        if items is None:
            continue
        if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
            errors.append(f"{pid}: 'items' must be a list of objects - copy the template's form")
            continue
        for it in items:
            marks = it.get("marks")
            if marks is None:
                continue
            if not isinstance(marks, list) or not all(isinstance(m, dict) for m in marks):
                errors.append(f"{pid} {c(it.get('n'))}: 'marks' must be a list of objects - copy the template's form")
                continue
            for m in marks:
                if "evidence" in m and not isinstance(m["evidence"], dict):
                    errors.append(f"{pid} {c(it.get('n'))}: 'evidence' must be an object with path, lines and quote")
    return errors


def check_text(page, home=None):
    """(errors, warnings) for one Sitting page's HTML text."""
    home = home or os.path.expanduser("~")
    errors, warnings = [], []
    page = strip_comments(page or "")
    m = BLOCK.search(page)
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
    if not isinstance(pictures, list):
        return ["the sitting block's 'pictures' must be a list - copy the template's form"], []
    bad = shape_errors(pictures)
    if bad:
        return bad, []
    base = resolve(block["repo"], "", home) if block.get("repo") else None
    note = Note(resolve(block["note"], "", home)) if block.get("note") else None
    by_id = {p.get("id"): p for p in pictures if isinstance(p, dict)}
    check_figs(page, pictures, errors, warnings)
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
    except (OSError, UnicodeDecodeError) as e:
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
