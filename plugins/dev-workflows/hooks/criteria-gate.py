#!/usr/bin/env python
"""
criteria-gate.py - dev-workflows hook on Stop, SubagentStop, SubagentHandback and AskUserQuestion
(ADRs 0491, 0492, D-065 to D-090).

A run of the review-pr skill ends only when the Criteria table checks out: every line of the
ticket that the pull request fixes has a result.

  1  pr_tickets.py read the tickets in this review; every ticket in the title or the first line of
     a commit counts, and each one named elsewhere is sorted as fixed or only mentioned
  2  every criterion that a fixed ticket lists has a row, and every row has a result
  3  every file, command and page that a row names was really opened or run, by this conversation
     or one of its subagents
  4  the report shows the table with the lines under it: the tickets that were not read or are only
     mentioned, a criterion that was split, and what the script does not count

A row that does not pass does not hold the review. The gate starts to check when a verdict is
given: a question, a wait for subagents and the person's next subject are not held. The closing
question of a question tool is checked before the person sees it, because the answer is carried out
in the same turn. After three holds in one turn it lets go of that review with a warning.

The gate proves that no line was left out. It does not prove that a result is right, and it cannot
count criteria that are written as a paragraph, or logic rules.

Standard library only: it runs as `python -I`.
  (no argument)    the hook: reads the payload on stdin
  --record ...     check the rows and print the table (see record_main); criteria_table.py calls it
  --install        copies this file and criteria_table.py to ~/.claude/hooks/ and registers the
                   three entries in ~/.claude/settings.json
Environment: CRITERIA_GATE_STATE names the folder of the hold counts.
"""
import argparse
import functools
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = "criteria-gate.py"
RECORDER = "criteria_table.py"
MAX_HOLDS = 3
KEEP = 7 * 24 * 3600
TAG = "criteria gate (ADR 0491)"
# result -> its words in the table; the order is the order of the rows
RESULTS = {"does-not-pass": "does not pass", "not-checked": "not checked", "not-in-this-pr": "not in this PR", "passes": "passes"}
EVIDENCE = ("file", "command", "page")
UNCOUNTED = "the script does not count"
SPLIT, PARENTS, NO_LIST = "split by the reviewer", "it has no criteria of its own", "the ticket has no list of criteria"
# "Related: #184", "Figma: Badge": it names other work or a picture. The agent is told, the person is not (D-089)
# unless it asks for something: "Links: every link opens in a new tab"
REFERS = re.compile(r"(?i)(?:related|figma|links?|references?)\s*:(?!.*\b(?:must|should|shall|needs?|every|each|all|never|cannot|only|opens?|shows?|works?)\b)\s*\S")
ROW_ID = re.compile(r"(?:AC|L)-\d+(?:\.\d+)*[a-z]?")

LOADED = re.compile(rb'"skill"\s*:\s*"(?:[\w.-]+:)?review-pr"|/(?:[\w.-]+:)?review-pr</command-name>')
COMMAND = re.compile(r"<command-name>/(?:[\w.-]+:)?review-pr</command-name>")
TICKETS_RUN = re.compile(r"(?i)(?<![\w.-])py(?:thon)?[\d.]*(?:\.exe)?[\"']?\s[^\n;&|]*(?<![\w-])pr_tickets\.py[\"']?\s+([^\n;&|]+)")
TICKET_FILE = re.compile(r"(?m)^ticket file: .*[\\/]tickets-([^\\/\r\n]+)-(\d+)-\d{8}-\d{6}-\d+\.json")
NO_SUCH_PR = re.compile(r"(?m)^ticket file: [^\r\n]*\r?\nthe pull request could not be read:[^\r\n]*Could not resolve to a")
PR_NAME = re.compile(r"(?i)([\w.-]+/[\w.-]+)(?:/pull/|#)(\d+)")
RECORD_LINE = re.compile(r"(?m)^(?: *\d+\t)?\ufeff?criteria record: ([^\r\n]+)")
# this skill's own output is not evidence: what the two scripts print, their files read back, and
# the run that writes the table. It names every file that the rows cite, so the table would prove
# itself. The run that read the tickets counts: a row can be about a ticket ("#815 is still New").
OWN_RUN = re.compile(r"(?i)(?<![\w.-])py(?:thon)?[\d.]*(?:\.exe)?[\"']?\s[^\n;&|]*(?<![\w-])"
                     r"(?:criteria_table|criteria-gate)\.py[^\n;&|]*")
OWN_TEXT = re.compile(r"(?ms)^(?: *\d+\t)?(?:criteria record|ticket file): .*?(?:^(?: *\d+\t)?--- end ---[^\n]*|\Z)")
OWN_FILE = re.compile(r'\s*(?:1\t)?\{(?=[\s\S]*"tickets"\s*:)(?=[\s\S]*"(?:rows|named)"\s*:)')
WRITES_ROWS = re.compile(r"""["']evidence["'](?=[\s\S]*["']result["'])|["']result["'](?=[\s\S]*["']evidence["'])""")
STATED = re.compile(r"(?i)\bverdict\b|\bfix[\s,-]*then[\s-]+ship\b")
# the closing question names both ends; it lists its options, or it is one line with a question mark
BOTH_ENDS = r"(?=.*\b(?:send(?:\s+it)?\s+back|approve)\b)(?=.*\bchat[\s-]+only\b)"
CLOSING = re.compile(f"(?is){BOTH_ENDS}")
ASKED = re.compile(rf"\(a\)[\s\S]{{1,2500}}\(b\)|(?im:^{BOTH_ENDS}.*\?[\W_]*$)")
# what agents write behind the file or the command that they name
REMARK = re.compile(r"(?i)\s+(?:\(|[@-]\s|lines?\b|and\b)|::|[:#]L?\d|[;,`]")
OUTCOME = re.compile(r"\s*(?:\([^()]*\)|(?:->|=>|\u2192|:)\s.*)$")
ECHO = re.compile(r"(?im)(^|[;&|(])\s*(?:echo|printf|write-host|write-output)\b[^\n;&|]*")
ECHOES = re.compile(r"(?i)\b(?:echo|printf|write-host|write-output)\b")
URL = re.compile(r"https?://[^\s<>\"'`|)\]}\\]+")
SHELL = re.compile(r"(?i)^(bash|powershell)$")
LINES = re.compile(r"(?::|#L)[\dL][\dL,:\s–-]*$")
# tools whose input or result names a file without showing it
NAMES_ONLY = {"Glob", "Agent", "Task", "Skill", "SendMessage", "SubagentHandback", "TodoWrite",
              "TaskCreate", "TaskUpdate", "AskUserQuestion", "SendUserFile"}
WRITES = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
RUNS_NOTHING = {"Read", "Grep", "WebFetch", "WebSearch", "ToolSearch"}
LISTS = re.compile(r"(?i)^(cd|pushd|popd|ls|dir|find|tree|pwd|wc|echo|printf|true|test|get-childitem|gci|"
                   r"git(\s+-C\s+\S+)?\s+(status|ls-files|ls-tree|fetch|branch|rev-parse|worktree|remote))\b|"
                   r"--(stat|shortstat|numstat|name-only|name-status)\b")
FILTERS = re.compile(r"(?i)^(head|tail|sort|uniq|cut|grep|select-object|sort-object)(\s+-\S+|\s+\d+|\s+['\"][^'\"]*['\"])*\s*$")
READS = re.compile(r"(?i)^(cat|sed|awk|head|tail|less|grep|rg|get-content|gc|select-string|"
                   r"git(\s+-C\s+\S+)?\s+(show|diff|log|blame|grep)|gh\s+(pr|issue)\s+(view|diff|list))\b")
RUNNER = re.compile(r"(?i)(?<![\w./-])(python\S*|py|pytest|node|npm|npx|pnpm|yarn|vitest|jest|playwright|dotnet|go|cargo|mvn|gradlew?|make|invoke-pester)\s|\bstatusCheckRollup\b")


# ---- the transcript (the same reading as scrutinize-gate.py; kept as a copy, so each gate is
# ---- one file that runs alone) ------------------------------------------------------------------

def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return [v for v in x if isinstance(v, dict)] if isinstance(x, list) else []


def _s(x):
    return str(x or "").strip()


def flat(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(x.get("text", x.get("content", ""))) if isinstance(x, dict) else str(x)
                         for x in content)
    return ""


def strings(x):
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for v in x.values() for s in strings(v)]
    if isinstance(x, list):
        return [s for v in x for s in strings(v)]
    return []


def parse(raw):
    out = []
    for line in raw.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def read_file(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return b""


def content_of(entry):
    return _d(entry.get("message")).get("content")


def blocks_of(entry):
    return _l(content_of(entry))


def is_typed(entry):
    """A prompt the person typed: not a tool result, not a hook's feedback, not a summary."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    if entry.get("isCompactSummary") or entry.get("isVisibleInTranscriptOnly"):
        return False
    if _d(entry.get("origin")).get("kind") == "task-notification" or entry.get("promptSource") == "system":
        return False
    if isinstance(content_of(entry), str):
        return True
    bl = blocks_of(entry)
    return bool(bl) and not any(b.get("type") == "tool_result" for b in bl)


def said(entries):
    """The assistant's own text."""
    return "\n".join(b.get("text", "") for e in entries if e.get("type") == "assistant"
                     for b in blocks_of(e) if b.get("type") == "text")


def calls(entries):
    """(id, tool, input, result text) of every tool call that really ran. A shell command that
    failed did run; a call that was refused, or a read that found no file, did not."""
    results = {}
    for e in entries:
        for b in blocks_of(e):
            if b.get("type") == "tool_result":
                results[b.get("tool_use_id")] = (text_of(b.get("content")), bool(b.get("is_error")))
    out = []
    for e in entries:
        for b in blocks_of(e):
            if b.get("type") != "tool_use" or b.get("id") not in results:
                continue
            text, bad = results[b["id"]]
            if not bad or "exit code" in text.lower():
                out.append((b["id"], str(b.get("name") or ""), _d(b.get("input")), text))
    return out


# ---- the evidence -------------------------------------------------------------------------------

def only(command, reads=False):
    """All parts of a shell command list names, or read files. `head "x.py"` is a filter behind a pipe only."""
    cut = re.split(r"(\|\||&&|[;|\n])", command)
    parts = [(p.strip(), before == "|") for p, before in zip(cut[::2], ["", *cut[1::2]]) if p.strip()]
    return bool(parts) and all(LISTS.search(p) or piped and FILTERS.match(p) or reads and READS.match(p) for p, piped in parts)


def only_lists(command):
    """It names files without showing what is in them."""
    return only(command)


def runs_no_test(command):
    """It only lists or reads. A test file that was read is not a test that passes; the state of CI is a run."""
    return only(command, reads=True) and not RUNNER.search(command + " ")


def norm_link(url):
    u = str(url).split("#", 1)[0].rstrip(".,;:!?*_/")
    return re.sub(r"(?i)^https?://(www\.)?", "", u).lower()


class Seen:
    """What the tool calls of one or more transcripts opened and ran."""

    def __init__(self, entries):
        self.opened, self.ran, self.whole, self.links = [], [], [], set()
        for _, name, inp, text in calls(entries):
            if name in NAMES_ONLY:
                continue
            values, text = strings(inp), "" if OWN_FILE.match(text) else OWN_TEXT.sub("", text)
            if SHELL.match(name):       # not its description: that names what it did not do
                values = [OWN_RUN.sub("", _s(inp.get("command")))]
            self.links |= {norm_link(u) for v in values + [text] for u in URL.findall(v)}
            if name in WRITES:
                self.opened.append(_s(inp.get("file_path") or inp.get("notebook_path")).lower())
                continue
            if any(WRITES_ROWS.search(v) for v in values):      # the rows, written by a shell
                continue
            if name not in RUNS_NOTHING:        # a command inside an echo did not run
                self.ran += [flat(ECHO.sub(r"\1", v)) for v in values]
                self.whole += [flat(v) for v in values]
            if SHELL.match(name) and only_lists(str(inp.get("command", ""))):
                continue
            if name == "Grep" and inp.get("output_mode") in (None, "files_with_matches", "count"):
                self.opened.append(_s(inp.get("path")).lower())
                continue
            self.opened += [v.lower() for v in values] + [text.lower()]

    def file(self, spec):
        """As it is written, or without the remark behind it: `orders.py:14 (in_range)`."""
        spec = _s(spec).strip("`'\" ")
        for s in dict.fromkeys((spec, REMARK.split(spec)[0])):
            name = re.split(r"[\\/]", LINES.sub("", s))[-1].lower()
            pat = re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])")
            if len(name) > 2 and any(name in t and pat.search(t) for t in self.opened):
                return True
        return False

    def command(self, spec):
        spec = _s(spec).strip("`").lstrip("$> ")
        runs = self.whole if ECHOES.search(spec) else self.ran
        return any(len(want) >= 5 and any(want in r for r in runs) for want in (flat(spec), flat(OUTCOME.sub("", spec))))

    def page(self, spec):
        """A link that was opened, or a link to the code of a file that was."""
        return norm_link(spec) in self.links or "/blob/" in spec and self.file(spec)


# ---- the rows -----------------------------------------------------------------------------------

def find_key(spec, keys):
    """The ticket that a row names: AB#812, ab#812, #812 or 812."""
    want = _s(spec).lower()
    for k in keys:
        if k.lower() == want:
            return k
    number = re.search(r"(\d+)$", want)
    same = [k for k in keys if number and re.search(r"(\d+)$", k)[1] == number[1]]
    return same[0] if len(same) == 1 and re.fullmatch(r"#?\d+", want) else None


def sort_tickets(record, kept):
    """(the named tickets that the PR fixes, {key: why} of the ones it only mentions, problems)."""
    keys, said_of, problems = [n["key"] for n in kept["named"]], {}, []
    for s in _l(record.get("sorted")):
        key = find_key(s.get("ticket"), keys)
        if key:
            said_of[key] = s
    fixes, mentioned = [], {}
    for n in kept["named"]:
        s = said_of.get(n["key"])
        if "title" in n["places"] or "commit" in n["places"]:
            fixes.append(n)
            if s and s.get("fixes") is False:
                problems.append(f"{n['key']} is named in the {n['places'][0]}, so this PR fixes it: it cannot be sorted as only mentioned")
        elif not s or not isinstance(s.get("fixes"), bool):
            problems.append(f"{n['key']} is named only in the {' and the '.join(n['places'])}: say in `sorted` whether the PR fixes it or only mentions it, and why")
        elif s["fixes"]:
            fixes.append(n)
        elif not _s(s.get("why")):
            problems.append(f"{n['key']} is sorted as only mentioned with no why")
        else:
            mentioned[n["key"]] = _s(s["why"])
    return fixes, mentioned, problems


def row_name(row):
    return f"{row['ticket']} {row['id']}"


def fill(record, kept):
    """The rows with the ticket's key and text, and the problems of naming them."""
    out, problems, known = [], [], set()
    for r in _l(record.get("rows")):
        key, rid = find_key(r.get("ticket"), kept["tickets"]), _s(r.get("id"))
        if not key or not ROW_ID.fullmatch(rid):
            problems.append(f"the row `{_s(r.get('ticket'))} {rid}` needs a ticket of the ticket file and an id such as AC-1, AC-1a or L-1")
            continue
        row = {**r, "ticket": key, "id": rid, "result": r.get("result") if isinstance(r.get("result"), str) else None}
        if row_name(row) in known:
            problems.append(f"{row_name(row)} has two rows")
            continue
        known.add(row_name(row))
        texts = {}
        for x in kept["tickets"][key]["criteria"]["items"]:
            texts[x["id"]] = whole(x)       # one row may answer for all of them
            texts.update({c["id"]: c["text"] for c in x["children"]})
        row["text"] = texts.get(rid) or _s(r.get("text"))       # what the ticket lists is quoted from it
        if not row["text"]:
            problems.append(f"{row_name(row)} needs its text, quoted from the ticket")
        out.append(row)
    return out, problems


def check_row(row):
    name, problems = row_name(row), []
    proof = [k for ev in _l(row.get("evidence")) for k in EVIDENCE if _s(ev.get(k))]
    result = row.get("result")
    if not _s(row.get("does")) and result != "not-checked":
        problems.append(f"{name} does not say what the PR does")
    if result not in RESULTS:
        problems.append(f"{name} has no result (one of {', '.join(RESULTS)})")
    elif result == "passes":
        if not proof:
            problems.append(f"{name} passes with no evidence")
        if row.get("how") not in ("read", "test"):
            problems.append(f"{name} needs `how`: read (the code was traced) or test (a test was run and passes)")
        elif row["how"] == "test" and all(runs_no_test(c) for c in [_s(ev.get("command")) for ev in _l(row.get("evidence"))] if c):
            problems.append(f"{name} passes by a test, but its evidence has no command that runs a test (`how` is read when you only read it)")
        if not _s(row.get("test")):
            problems.append(f"{name} needs `test`: the test that covers it, or none")
    elif result == "not-in-this-pr":
        if not _s(row.get("written")) or not _s(row.get("rest")):
            problems.append(f"{name} is not in this PR: say where that is written (`written`) and where the rest of the work is (`rest`); "
                            "when nobody wrote it down, the row does not pass")
    elif not _s(row.get("why")):
        problems.append(f"{name} is {result} with no why")
    return problems


def check_rows(record, kept):
    """What can be checked from the record and the ticket file alone."""
    fixes, _, problems = sort_tickets(record, kept)
    rows, more = fill(record, kept)
    problems += more
    for r in rows:
        problems += check_row(r)
    have = {row_name(r) for r in rows}

    def parts(key, item):
        return sorted(h for h in have if re.fullmatch(re.escape(f"{key} {item['id']}") + "[a-z]", h))

    def covered(key, item):
        return f"{key} {item['id']}" in have or len(parts(key, item)) > 1

    excused = {find_key(x.get("ticket"), kept["tickets"]) for x in _l(record.get("noRows")) if _s(x.get("why"))}
    for n in fixes:
        source = n["source"] or n["key"]
        if not n["read"] or n.get("missing"):
            continue
        items = kept["tickets"][source]["criteria"]["items"]
        for it in items:
            if covered(source, it) or it["children"] and all(covered(source, c) for c in it["children"]):
                continue
            half = parts(source, it)
            problems.append(f"{half[0]} is one part of {it['id']}: the other part needs a row too" if half else
                            f"{source} {it['id']} has no row (\"{it['text'][:90]}\")")
        if not items and not any(r["ticket"] in (source, n["key"]) for r in rows) and not (n["source"] is None and n["key"] in excused):
            problems.append(f"{n['key']} has no row: split its text into rows yourself"
                            + (", or say in `noRows` why there is nothing to check" if n["source"] is None else ""))
    return list(dict.fromkeys(problems))        # two tickets can have the criteria of one parent


# ---- the table ----------------------------------------------------------------------------------

def cell(text, most=110):
    text = " ".join(_s(text).split())
    return (text if len(text) <= most else text[:most - 1].rstrip() + "\u2026").replace("|", "\\|")


def place(spec, most=80):
    """A file with its line. A long path loses its first folders, never the name and the line."""
    text = cell(spec, 999)
    return text if len(text) <= most else "\u2026" + re.sub(r"^[^\\/]*(?=[\\/])", "", text[-most:])


def result_words(row):
    words = RESULTS.get(row.get("result"), "no result")
    if row.get("result") == "passes":
        test = _s(row.get("test"))
        none = test.lower() in ("", "none", "no", "no test")
        if row.get("how") == "test":
            return f"{words} (test)" + ("" if none else f" - {cell(test)}")
        return f"{words} (read) - " + ("no test" if none else f"test {cell(test)}, not run")
    if row.get("result") == "not-in-this-pr":
        return f"{words} - written in {cell(row.get('written'))}; the rest: {cell(row.get('rest'))}"
    return f"{words} - {cell(row.get('why'), 160)}"


def beside(kept, key):
    """What the script left out of its count (D-079). The person is told: no hook can see a row that is missing there."""
    c = _d(_d(kept["tickets"].get(key)).get("criteria"))
    parts = [f"\u201c{cell(x, 80)}\u201d" for x in [*(c.get("left") or []), c.get("rest")] if _s(x) and not REFERS.match(x)]
    if also := c.get("also"):
        parts.append(f"{len(also)} more criteria in its description (" + "; ".join(f"\u201c{cell(x, 80)}\u201d" for x in also) + ")")
    return f"{key}: {UNCOUNTED} {', '.join(parts)}; a criterion there has a row only when the reviewer added it" if parts else ""


def whole(item):
    """A criterion with the parts that stand below it."""
    parts = "; ".join(c["text"] for c in item.get("children") or [])
    return item["text"] + (f"{'' if item['text'].endswith(':') else ':'} {parts}" if parts else "")


def split(rows, kept):
    """(name, the ticket's words) of each criterion that has rows for its parts (AC-1a, AC-1b). The text of
    those is the reviewer's, so a part with no row is seen only beside the words of the ticket."""
    have = {row_name(r) for r in rows}
    for key in dict.fromkeys(r["ticket"] for r in rows):
        for x in [y for i in kept["tickets"][key]["criteria"]["items"] for y in (i, *i["children"])]:
            if any(re.fullmatch(re.escape(f"{key} {x['id']}") + "[a-z]", h) for h in have):
                yield f"{key} {x['id']}", whole(x)


def show(record, kept):
    """What the report shows: the count, the table, and a line for each ticket without one."""
    if kept.get("error"):
        return f"criteria not read: {kept['error']}"
    unknown = [x for x in kept.get("ignored") or [] if "knows no issue" in x]       # it can be a ticket of another tracker
    if not kept["named"]:
        return "no ticket named" + (f" ({'; '.join(unknown)})" if unknown else "")
    fixes, mentioned, _ = sort_tickets(record, kept)
    rows, _ = fill(record, kept)
    out = []
    if rows:
        order = list(RESULTS)
        rows.sort(key=lambda r: order.index(r["result"]) if r.get("result") in order else -1)
        good = sum(r.get("result") == "passes" for r in rows)
        out += [f"**Criteria: {good} of {len(rows)} pass**", "", "| Row | The ticket says | What the PR does | Result |", "|---|---|---|---|"]
        for r in rows:
            files = [f"`{place(ev['file'])}`" for ev in _l(r.get("evidence")) if _s(ev.get("file"))][:1]
            out.append(f"| {row_name(r)} | {cell(r['text'], 200)} | {cell(r.get('does'), 160)}{' (' + files[0] + ')' if files else ''} | {result_words(r)} |")
        out.append("")
    for n in fixes:
        if not n["read"] or n.get("missing"):
            out.append(f"criteria not read: {n['key']} - {n['why'] or n['missing']}")
            continue
        if n["source"] and n["source"] != n["key"]:
            out.append(f"{n['key']}: {PARENTS}; those of its parent {n['source']} are used")
        if not kept["tickets"][n["source"] or n["key"]]["criteria"]["items"]:
            why = next((_s(x.get("why")) for x in _l(record.get("noRows")) if find_key(x.get("ticket"), kept["tickets"]) == n["key"]), "")
            out.append(f"{n['key']}: no rows - {why}" if why and not n["source"] else
                       f"{n['key']}: {NO_LIST}; the reviewer split its text into rows")
    out += [f"{key}: {SPLIT}; the ticket says \u201c{cell(text, 400)}\u201d" for key, text in split(rows, kept)]
    out += [x for k in dict.fromkeys(k for n in fixes if n["read"] for k in (n["key"], n["source"])) if (x := beside(kept, k))]
    out += [f"{k}: only mentioned - {why}" for k, why in mentioned.items()] + unknown
    return "\n".join(out).strip()


def left(record, kept):
    """For each ticket the PR says it closes: its own rows that are not done. A Task that uses the
    criteria of its Story does not close the Story."""
    fixes, _, _ = sort_tickets(record, kept)
    rows, _ = fill(record, kept)
    for n in fixes:
        ids = [r["id"] for r in rows if r["ticket"] == n["key"] and r.get("result") in ("does-not-pass", "not-in-this-pr")]
        if n["closes"] and ids:
            yield f"the PR says it closes {n['key']}, but {', '.join(ids)} " + ("is" if len(ids) == 1 else "are") + " not done in it"


# ---- the checks ---------------------------------------------------------------------------------

def check(record, kept, entries, load, report, others):
    """Every problem of a criteria record against its conversation; empty when it checks out.
    report: None when it is not known yet."""
    since = _s(entries[load].get("timestamp"))[:19]
    if since and _s(kept.get("readAt"))[:19] < since:
        return ["the ticket file is older than this review: read the tickets again with pr_tickets.py"]
    # D-069: after a finished review in the same conversation, the code is opened again
    again = bool(find_load(entries[:load]) and records(entries[:load]))
    problems, seen, more = check_rows(record, kept), Seen(entries[load:] if again else entries), None
    seen.links |= {norm_link(_s(t.get("url"))) for t in kept["tickets"].values()}      # pr_tickets.py opened them
    rows, _ = fill(record, kept)
    where = "since this review began" if again else "in this conversation"
    missing = {"file": f"was never opened {where}", "page": f"was never opened {where}",
               "command": f"was never run {where} (write the command only, copied as it was run)"}
    for kind, spec in dict.fromkeys((k, _s(ev[k])) for r in rows for ev in _l(r.get("evidence")) for k in EVIDENCE if _s(ev.get(k))):
        if getattr(seen, kind)(spec):
            continue
        if more is None:
            more = Seen([e for e in others() if not again or _s(e.get("timestamp"))[:19] >= since])
        if not getattr(more, kind)(spec):
            problems.append(f"{kind} `{spec[:120]}` {missing[kind]}")
    if report is None:
        return problems
    lines = [x for x in report.splitlines() if x.count("|") >= 3]
    lost = []
    for r in rows:
        if r.get("result") in RESULTS:
            head = re.compile(r"(?i)^\W*" + re.escape(row_name(r)) + r"(?![\w.])")
            words = re.compile(r"(?i)\|[^\w|]*" + RESULTS[r["result"]])
            if not any(head.match(x) and words.search(x) for x in lines):
                lost.append(row_name(r))
    if lost:
        problems.append(f"the report does not show the row of {', '.join(lost)} with its result: paste the table as criteria_table.py printed it")
    unread = [x for x in report.splitlines() if "criteria not read" in x.lower()]
    fixes, mentioned, _ = sort_tickets(record, kept)
    if kept.get("error") and not unread:
        problems.append("the report has no line `criteria not read: <why>`")
    for n in fixes:
        if (not n["read"] or n.get("missing")) and not any(re.search(re.escape(n["key"]) + r"(?!\d)", x) for x in unread):
            problems.append(f"the report has no line `criteria not read: {n['key']} - <why>`")
    if not kept.get("error") and not kept["named"] and "no ticket named" not in report.lower():
        problems.append("the report does not say `no ticket named`")
    for key, words in re.findall(rf"(?m)^(\S+(?: AC-\S+)?): ({UNCOUNTED}|{SPLIT}|{PARENTS}|{NO_LIST}|no rows)", show(record, kept)):
        if not re.search(rf"(?i){re.escape(key)}(?:\]\([^)\s]*\))?\W{{1,6}}{words}", report):
            problems.append(f"the report has no line `{key}: {words} ...`: paste the lines under the table too")
    for key in mentioned:
        if not re.search(re.escape(key) + r"(?!\d)", report):
            problems.append(f"the report does not say that {key} is only mentioned")
    return problems


# ---- the record ---------------------------------------------------------------------------------

def record_dir():
    """Not named review-pr: a review takes its own worktrees, review-pr-<n>, away before it ends."""
    return os.path.join(tempfile.gettempdir(), "criteria-table")


def installed(home=None):
    raw = read_file(os.path.join(home or os.path.expanduser("~"), ".claude", "settings.json"))
    try:
        s = json.loads(raw.decode("utf-8-sig") or "{}")
    except ValueError:
        return False
    if s.get("disableAllHooks"):
        return False
    plugin = any(v and k.split("@")[0] == "dev-workflows" for k, v in _d(s.get("enabledPlugins")).items())
    return plugin or HOOK_NAME in json.dumps(s.get("hooks", {}))


def load_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        got = json.load(fh)
    if not isinstance(got, dict):
        raise ValueError("it is not a JSON object")
    return got


def record_main(argv):
    """Check the rows, keep them, and print the table for the report.

      --input <file>   {"tickets": <ticket file>, "rows": [...], "sorted": [...], "noRows": [...]}
                       (the skill's references/criteria-table.md has the shape)
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog=RECORDER)
    ap.add_argument("--input", required=True)
    a = ap.parse_args(argv)
    try:
        record = load_json(a.input)
    except (OSError, ValueError) as e:
        print(f"{RECORDER}: the input could not be read ({e})", file=sys.stderr)
        return 2
    try:
        kept = load_json(_s(record.get("tickets")))
        assert isinstance(kept["named"], list) and isinstance(kept["tickets"], dict)
    except (OSError, ValueError, KeyError, AssertionError) as e:
        print(f"{RECORDER}: `tickets` must name the ticket file that pr_tickets.py printed ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    now = time.gmtime()
    # the ticket file is copied in: the record then stands on its own
    record = {**record, "kept": kept, "writtenAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", now), "table": show(record, kept)}
    os.makedirs(record_dir(), exist_ok=True)
    path = os.path.join(record_dir(), f"criteria-{time.strftime('%Y%m%d-%H%M%S', now)}-{os.getpid()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(record, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"criteria record: {path}")
    problems = check_rows(record, kept)
    for p in problems:
        print(f"the gate will refuse: {p}")
    for p in left(record, kept):
        print(f"add this finding: {p}")
    fixed = [n for n in sort_tickets(record, kept)[0] if n["read"]]
    if fixed and not any(_s(r.get("id")).startswith("L-") for r in _l(record.get("rows"))):
        print("there is no L- row: is there no filter, threshold, mapping or default in the ticket's text?")
    print("--- show this in the report ---")
    print(record["table"])
    print("--- end ---")
    if not installed():
        print("The gate is not installed: put the line `criteria not checked by the gate` under the table, and tell the person "
              "to run scripts/install-criteria-gate.ps1 from the workflow-daily-work repository.")
    return 0


# ---- the hold counts: one small file per review, so parallel subagents do not overwrite each other

def state_dir():
    return os.environ.get("CRITERIA_GATE_STATE") or os.path.join(record_dir(), "gate-state")


def state_file(session, agent, review):
    key = hashlib.sha1(f"{session}|{agent}|{review}".encode("utf-8")).hexdigest()
    return os.path.join(state_dir(), key + ".json")


def load_state(path):
    try:
        return _d(json.loads(read_file(path).decode("utf-8") or "{}"))
    except ValueError:
        return {}


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    for wait in (0.05, 0.2, 0.5, None):     # Windows refuses while another program looks at the file
        try:
            os.replace(tmp, path)
            break
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)
    for old in glob.glob(os.path.join(state_dir(), "*.json")):
        try:
            if time.time() - os.path.getmtime(old) > KEEP:
                os.remove(old)
        except OSError:
            pass


def released_subagents(session):
    """The warnings of this session's subagent reviews that were let go; each is given once."""
    out = []
    for path in sorted(glob.glob(os.path.join(state_dir(), "*.json"))):
        s = load_state(path)
        if s.get("session") == session and s.get("agent") and s.get("released") and not s.get("told"):
            s["told"] = True
            save_state(path, s)
            out.append(f"subagent {s['agent']}: " + "; ".join(s.get("problems") or []))
    return out


# ---- the hook -----------------------------------------------------------------------------------

def find_load(entries):
    """(index, id) of the last time review-pr was loaded, or None."""
    for i in range(len(entries) - 1, -1, -1):
        e = entries[i]
        for b in blocks_of(e):
            if b.get("type") == "tool_use" and b.get("name") == "Skill" and \
                    str(_d(b.get("input")).get("skill") or "").split(":")[-1] == "review-pr":
                return i, b.get("id") or str(i)
        if is_typed(e) and COMMAND.search(text_of(content_of(e))):
            return i, e.get("uuid") or str(i)
    return None


def knows_the_table(entries, load):
    """False when the text of the skill, as this review loaded it, does not name the table: the
    review began before the skill had one. When the text is not there, the review is checked."""
    for e in entries[load:load + 10]:
        text = text_of(content_of(e))
        if e.get("isMeta") and re.match(r"\s*Base directory for this skill:.*review-pr", text):
            return RECORDER in text
    return True


def is_another_skill(turn):
    """The person began this turn with a skill of its own, such as /scrutinize."""
    return "<command-name>/" in text_of(content_of(turn[0])) and any(
        e.get("isMeta") and text_of(content_of(e)).lstrip().startswith("Base directory for this skill:") for e in turn[1:10])


def records(entries):
    """The paths of the criteria records that were written, the oldest first."""
    return [p.strip() for _, name, _, text in calls(entries) if SHELL.match(name) or name == "Read" for p in RECORD_LINE.findall(text)]


def tickets_read(entries):
    """The pull requests that pr_tickets.py was run for, as pr_key() gives them, from the ticket files that
    it printed or else from its command; None when neither names one. A number that does not exist is none."""
    out = set()
    for _, name, inp, text in calls(entries):
        runs = TICKETS_RUN.findall(_s(inp.get("command"))) if SHELL.match(name) else []
        real = NO_SUCH_PR.sub("", text)
        names = TICKET_FILE.findall(real) or [m.groups() if (m := PR_NAME.search(x)) else None for x in runs if real == text]
        out |= {pr_key(*n) if n else None for n in names} if runs else set()
    return out


def pr_key(repo, number):
    """As the name of a ticket file has it: contoso-shop, 14."""
    return repo.replace("/", "-").lower(), int(number)


def tables(paths):
    """{pull request: its newest criteria record}; for a record that cannot be read {its path: why}."""
    out = {}
    for path in paths:
        try:
            got = load_json(path)
            out[pr_key(got["kept"]["pr"]["repo"], got["kept"]["pr"]["number"])] = got
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            out[path] = f"the criteria record could not be read ({type(e).__name__}: {e})"
    return out


def judge(entries, load, final, waiting, others, alone, asks=False, lags=False):
    """The problems of the review that started at entries[load]; None when it is not time to check.
    alone: the reader gets only the final words, not what was said on the way. asks: the closing
    question is about to be shown; lags: what was said before it is not in the transcript yet."""
    review = entries[load:]
    typed = [i for i, e in enumerate(review) if i and is_typed(e)]
    now = review[typed[-1]:] if typed else review
    words, wrote = said(now) + "\n" + final, records(now)
    closed = asks or bool(ASKED.search(words) and CLOSING.match(words)) or any(
        name == "AskUserQuestion" and CLOSING.match(" ".join(strings(inp))) for _, name, inp, _ in calls(now))
    stated = closed or bool(STATED.search(words))
    if waiting and not (closed or stated and wrote) or not stated and not wrote or typed and not wrote and is_another_skill(now):
        return None         # a question, a wait for work that still runs, or the person's next subject
    read, known, fresh, last = tickets_read(now), tickets_read(review), tables(wrote), tables(records(review))

    def theirs(part, prs):
        """The tables that its subagents wrote since then, of the pull requests whose tickets it read itself; all when it wrote none."""
        since = _s(part[0].get("timestamp"))[:19]
        found = tables(records([e for e in others() if _s(e.get("timestamp"))[:19] >= since]))
        return {pr: got for pr, got in found.items() if not last or pr in prs or None in prs}

    if not alone and not (last and known <= set(last) and read <= set(fresh)):
        fresh = {**theirs(now, read), **fresh}
        last = {**theirs(review, known), **last, **fresh}
    if not last:
        return ["there is no criteria record in this review: read the tickets with pr_tickets.py, check each criterion, "
                "and write the table with criteria_table.py (review-pr, references/criteria-table.md)"]
    gone = any(isinstance(got, str) for got in last.values())
    last = {pr: got for pr, got in last.items() if pr in fresh or not isinstance(got, str)}     # an old one may be gone: the temp folder is cleaned
    report, problems = None if lags else final if alone else said(review) + "\n" + final, []
    if stated:      # each pull request whose tickets were read has a table, and a second look has a new one
        lacks = {pr for pr in read if (pr not in fresh if pr else not fresh)}
        lacks |= set() if gone else {pr for pr in known if pr and pr not in last}
        problems += [f"the tickets of {f'{pr[0]}#{pr[1]}' if pr else 'the pull request'} were read, but there is no criteria record of it"
                     + (" since then" if pr in last else "") + ": write its table with criteria_table.py" for pr in sorted(lacks, key=str)]
    for got in last.values():
        problems += [got] if isinstance(got, str) else check(got, got["kept"], entries, load, report, others)
    return list(dict.fromkeys(problems))


def gate(payload):
    out = check_end(payload)
    if out or payload.get("agent_id"):
        return out
    # also when the person's own conversation never loaded the skill
    told = released_subagents(str(payload.get("session_id") or ""))
    return {"systemMessage": f"{TAG}: let go after three holds, not checked - " + " | ".join(told)} if told else None


def check_end(payload):
    main = str(payload.get("transcript_path") or "")
    session, agent = str(payload.get("session_id") or ""), str(payload.get("agent_id") or "")
    event = payload.get("hook_event_name")
    asks = event == "PreToolUse" and payload.get("tool_name") == "AskUserQuestion"
    if asks and not CLOSING.match(" ".join(strings(payload.get("tool_input")))):
        return None
    folder = os.path.join(os.path.dirname(main), session, "subagents")
    path = main
    if agent:
        path = payload.get("agent_transcript_path") or os.path.join(folder, f"agent-{agent}.jsonl")
    raw = read_file(path)
    if not LOADED.search(raw):
        return None
    entries = parse(raw)
    found = find_load(entries)
    if not found or not knows_the_table(entries, found[0]):
        return None
    load, review = found
    spath = state_file(session, agent, review)
    state = load_state(spath)
    if state.get("released"):
        return None
    handback = event == "PreToolUse" and not asks
    final = str(_d(payload.get("tool_input")).get("message") or "") if handback else str(payload.get("last_assistant_message") or "")
    if agent and not handback and not asks:      # a report that was handed back is in the call, not in the text
        back = [str(_d(b.get("input")).get("message") or "") for e in entries for b in blocks_of(e)
                if b.get("type") == "tool_use" and b.get("name") == "SubagentHandback"]
        final = "\n".join([final or next((t for e in reversed(entries) if (t := said([e]).strip())), ""), *back[-1:]])
    # the list is the whole session's: a subagent sees itself and its siblings in it, so it does not wait on it
    waiting = not agent and any(t.get("status") in (None, "running", "pending") for t in _l(payload.get("background_tasks")))

    @functools.lru_cache(maxsize=None)      # asked for more than once, and a long session has 70 MB of them
    def others():       # for a subagent too: its own agents write their transcripts in the same folder
        return [e for f in sorted(glob.glob(os.path.join(glob.escape(folder), "agent-*.jsonl")))
                if os.path.basename(f) != os.path.basename(path) for e in parse(read_file(f))]

    # the transcript may lag behind the call; what stands before the call is there when the call is.
    # The report of a subagent is its hand-back, which comes after the question
    lags = asks and (bool(agent) or not any(b.get("id") == payload.get("tool_use_id") for e in entries for b in blocks_of(e)))
    problems = judge(entries, load, final, waiting, others, bool(agent), asks, lags)
    if not problems:
        return None
    turn = sum(is_typed(e) for e in entries[load + 1:])         # the count begins again when the person types
    n = (int(state.get("n") or 0) if state.get("turn") == turn else 0) + 1
    state = {"session": session, "agent": agent, "turn": turn, "n": n, "released": n > MAX_HOLDS, "problems": problems}
    save_state(spath, state)
    if n > MAX_HOLDS:
        return {"systemMessage": f"{TAG}: let go after three holds; the criteria were not checked: " + "; ".join(problems)}
    show = ("show the whole table and the verdict in your reply, and ask again" if asks else
            "give your whole report again: your caller gets only the last one" if agent else
            "show the whole table again and the verdict as it is now, not the whole report (unless your instructions ask for all of it)")
    reason = (f"{TAG}: the Criteria table does not check out - " + "; ".join(problems) + ". Do the missing work (open the code, "
              "run the test), or give the row the result not-checked with its why; never write what you did not do. Then run "
              f"criteria_table.py again and {show}.")
    if handback or asks:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    return {"decision": "block", "reason": reason}


# ---- install ------------------------------------------------------------------------------------

EVENTS = {"Stop": None, "SubagentStop": None, "PreToolUse": "SubagentHandback|AskUserQuestion"}


def user_entry(matcher):
    entry = {"hooks": [{"type": "command", "shell": "powershell",
                        "command": f'python -I "$env:USERPROFILE\\.claude\\hooks\\{HOOK_NAME}"', "timeout": 30}]}
    return {"matcher": matcher, **entry} if matcher else entry


def recorder_path():
    for d in (HERE, os.path.normpath(os.path.join(HERE, "..", "scripts"))):
        if os.path.exists(os.path.join(d, RECORDER)):
            return os.path.join(d, RECORDER)
    raise FileNotFoundError(f"{RECORDER} is not beside the hook or in ../scripts")


def install(home):
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    for name, src in ((HOOK_NAME, os.path.abspath(__file__)), (RECORDER, recorder_path())):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)
    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-criteria-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    hooks = settings.setdefault("hooks", {})
    for event, matcher in EVENTS.items():
        kept = []
        for entry in hooks.get(event) or []:        # drop only this gate's own hooks, then add one entry
            rest = [h for h in entry.get("hooks") or [] if HOOK_NAME not in str(h.get("command", ""))]
            if rest or not entry.get("hooks"):
                kept.append({**entry, "hooks": rest} if entry.get("hooks") else entry)
        hooks[event] = kept + [user_entry(matcher)]
    tmp = path + ".tmp-criteria-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"criteria gate installed in {hooks_dir}; entries for {', '.join(EVENTS)} in {path}. Restart Claude Code.")
    return 0


def main(argv):
    if "--install" in argv:
        return install(os.path.expanduser("~"))
    if argv and argv[0] == "--record":
        return record_main(argv[1:])
    try:
        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        out = gate(payload if isinstance(payload, dict) else {})
    except Exception as e:  # never hold a session on a broken payload: warn only
        out = {"systemMessage": f"criteria gate failed ({type(e).__name__}: {e}); the criteria were not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
