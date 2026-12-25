#!/usr/bin/env python
"""
criteria-gate.py - dev-workflows hook on Stop, SubagentStop and SubagentHandback
(ADRs 0491, 0492, D-065 to D-074).

A run of the review-pr skill ends only when the Criteria table checks out: every line of the
ticket that the pull request fixes has a result.

  1  pr_tickets.py read the tickets in this review; every ticket in the title or a commit counts,
     and each one named only in the body is sorted as fixed or only mentioned
  2  every criterion that a fixed ticket lists has a row, and every row has a result
  3  every file, command and page that a row names was really opened or run, by this conversation
     or one of its subagents
  4  the report shows the table, and names the tickets that were not read or are only mentioned

A row that does not pass does not hold the review. The gate starts to check when a verdict is
given: a question, a wait for subagents and the person's next subject are not held. After three
holds of one review it lets go with a warning.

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
ROW_ID = re.compile(r"(?:AC|L)-\d+(?:\.\d+)*[a-z]?")

LOADED = re.compile(rb'"skill"\s*:\s*"(?:[\w.-]+:)?review-pr"|/(?:[\w.-]+:)?review-pr</command-name>')
COMMAND = re.compile(r"<command-name>/(?:[\w.-]+:)?review-pr</command-name>")
RECORD_LINE = re.compile(r"(?m)^criteria record: ([^\r\n]+)")
# a run of this skill's own scripts and nothing else: what it prints is not evidence
OWN_RUN = re.compile(r"(?i)^[^\n;&]*(?:criteria_table\.py|criteria-gate\.py|pr_tickets\.py)[^\n;&]*$")
STATED = re.compile(r"(?i)\bverdict\b|\bfix[\s,-]*then[\s-]+ship\b")
ASKED = re.compile(r"\(a\)[\s\S]{1,2500}\(c\)")         # the closing question, with its options
URL = re.compile(r"https?://[^\s<>\"'`|)\]}\\]+")
SHELL = re.compile(r"(?i)^(bash|powershell)$")
LINES = re.compile(r"(?::|#L)[\dL][\dL,:\s–-]*$")
# tools whose input or result names a file without showing it
NAMES_ONLY = {"Glob", "Agent", "Task", "Skill", "SendMessage", "SubagentHandback", "TodoWrite",
              "TaskCreate", "TaskUpdate", "AskUserQuestion", "SendUserFile"}
WRITES = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
LISTS = re.compile(r"(?i)^(cd|pushd|popd|ls|dir|find|tree|pwd|wc|echo|printf|true|test|get-childitem|gci|"
                   r"git(\s+-C\s+\S+)?\s+(status|ls-files|ls-tree|fetch|branch|rev-parse|worktree|remote))\b|"
                   r"--(stat|shortstat|numstat|name-only|name-status)\b")
FILTERS = re.compile(r"(?i)^(head|tail|sort|uniq|cut|grep|select-object|sort-object)(\s+-\S+|\s+\d+|\s+['\"][^'\"]*['\"])*\s*$")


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

def only_lists(command):
    """A shell command that names files without showing what is in them."""
    parts = [p.strip() for p in re.split(r"\|\||&&|[;|\n]", command) if p.strip()]
    return bool(parts) and all(LISTS.search(p) or FILTERS.match(p) for p in parts)


def norm_link(url):
    u = str(url).split("#", 1)[0].rstrip(".,;:!?*_/")
    return re.sub(r"(?i)^https?://(www\.)?", "", u).lower()


class Seen:
    """What the tool calls of one or more transcripts opened and ran."""

    def __init__(self, entries):
        self.opened, self.ran, self.links = [], [], set()
        for _, name, inp, text in calls(entries):
            if SHELL.match(name) and OWN_RUN.search(str(inp.get("command", ""))):
                continue
            values = strings(inp)
            self.links |= {norm_link(u) for v in values + [text] for u in URL.findall(v)}
            if name in NAMES_ONLY:
                continue
            if name in WRITES:
                self.opened.append(_s(inp.get("file_path") or inp.get("notebook_path")).lower())
                continue
            if any('"evidence"' in v and '"result"' in v for v in values):   # the record, written by a shell
                continue
            self.ran += [flat(v) for v in values]
            if SHELL.match(name) and only_lists(str(inp.get("command", ""))):
                continue
            if name == "Grep" and inp.get("output_mode") in (None, "files_with_matches", "count"):
                self.opened.append(_s(inp.get("path")).lower())
                continue
            self.opened += [v.lower() for v in values] + [text.lower()]

    def file(self, spec):
        name = re.split(r"[\\/]", LINES.sub("", _s(spec)))[-1].lower()
        pat = re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])")
        return bool(name) and any(name in t and pat.search(t) for t in self.opened)

    def command(self, spec):
        want = flat(spec)
        return len(want) >= 5 and any(want in r for r in self.ran)

    def page(self, spec):
        return norm_link(spec) in self.links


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
        if n["places"] != ["body"]:
            fixes.append(n)
            if s and s.get("fixes") is False:
                problems.append(f"{n['key']} is named in the {n['places'][0]}, so this PR fixes it: it cannot be sorted as only mentioned")
        elif not s or not isinstance(s.get("fixes"), bool):
            problems.append(f"{n['key']} is named only in the body: say in `sorted` whether the PR fixes it or only mentions it, and why")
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
        row = {**r, "ticket": key, "id": rid}
        if row_name(row) in known:
            problems.append(f"{row_name(row)} has two rows")
            continue
        known.add(row_name(row))
        items = kept["tickets"][key]["criteria"]["items"]
        texts = {i["id"]: i["text"] for x in items for i in [x, *x["children"]]}
        row["text"] = _s(r.get("text")) or texts.get(rid) or ""
        if not row["text"]:
            problems.append(f"{row_name(row)} needs its text, quoted from the ticket")
        out.append(row)
    return out, problems


def check_row(row):
    name, problems = row_name(row), []
    proof = [k for ev in _l(row.get("evidence")) for k in EVIDENCE if _s(ev.get(k))]
    if not _s(row.get("does")):
        problems.append(f"{name} does not say what the PR does")
    result = row.get("result")
    if result not in RESULTS:
        problems.append(f"{name} has no result (one of {', '.join(RESULTS)})")
    elif result == "passes":
        if not proof:
            problems.append(f"{name} passes with no evidence")
        if row.get("how") not in ("read", "test"):
            problems.append(f"{name} needs `how`: read (the code was traced) or test (a test was run and passes)")
        elif row["how"] == "test" and "command" not in proof:
            problems.append(f"{name} passes by a test, but its evidence has no command")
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
    have, done = {row_name(r) for r in rows}, set()

    def covered(key, item):
        return any(re.fullmatch(re.escape(f"{key} {item['id']}") + "[a-z]?", h) for h in have)

    excused = {find_key(x.get("ticket"), kept["tickets"]) for x in _l(record.get("noRows")) if _s(x.get("why"))}
    for n in fixes:
        source = n["source"] or n["key"]
        if not n["read"] or source in done:
            continue
        done.add(source)
        items = kept["tickets"][source]["criteria"]["items"]
        for it in items:
            if not covered(source, it) and not (it["children"] and all(covered(source, c) for c in it["children"])):
                problems.append(f"{source} {it['id']} has no row (\"{it['text'][:90]}\")")
        if not items and not any(r["ticket"] in (source, n["key"]) for r in rows) and not (n["source"] is None and n["key"] in excused):
            problems.append(f"{n['key']} has no row: split its text into rows yourself"
                            + (", or say in `noRows` why there is nothing to check" if n["source"] is None else ""))
    return problems


# ---- the table ----------------------------------------------------------------------------------

def cell(text, most=110):
    text = " ".join(_s(text).split())
    return (text if len(text) <= most else text[:most - 1].rstrip() + "\u2026").replace("|", "\\|")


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


def show(record, kept):
    """What the report shows: the count, the table, and a line for each ticket without one."""
    if kept.get("error"):
        return f"criteria not read: {kept['error']}"
    if not kept["named"]:
        return "no ticket named"
    fixes, mentioned, _ = sort_tickets(record, kept)
    rows, _ = fill(record, kept)
    out = []
    if rows:
        order = list(RESULTS)
        rows.sort(key=lambda r: order.index(r["result"]) if r.get("result") in order else -1)
        good = sum(r.get("result") == "passes" for r in rows)
        out += [f"**Criteria: {good} of {len(rows)} pass**", "", "| Row | The ticket says | What the PR does | Result |", "|---|---|---|---|"]
        for r in rows:
            files = [f"`{cell(ev['file'], 80)}`" for ev in _l(r.get("evidence")) if _s(ev.get("file"))][:1]
            out.append(f"| {row_name(r)} | {cell(r['text'])} | {cell(r.get('does'), 160)}{' (' + files[0] + ')' if files else ''} | {result_words(r)} |")
        out.append("")
    for n in fixes:
        if not n["read"]:
            out.append(f"criteria not read: {n['key']} - {n['why']}")
        elif n["source"] and n["source"] != n["key"]:
            out.append(f"{n['key']}: it has no criteria of its own; those of its parent {n['source']} are used")
        if n["read"] and not kept["tickets"][n["source"] or n["key"]]["criteria"]["items"]:
            why = next((_s(x.get("why")) for x in _l(record.get("noRows")) if find_key(x.get("ticket"), kept["tickets"]) == n["key"]), "")
            out.append(f"{n['key']}: no rows - {why}" if why and not n["source"] else
                       f"{n['key']}: the ticket has no list of criteria; the reviewer split its text into rows")
    out += [f"{k}: only mentioned - {why}" for k, why in mentioned.items()]
    return "\n".join(out).strip()


def left(record, kept):
    """For each ticket the PR says it closes: the rows that are not done."""
    fixes, _, _ = sort_tickets(record, kept)
    rows, _ = fill(record, kept)
    for n in fixes:
        ids = [r["id"] for r in rows if r["ticket"] == (n["source"] or n["key"]) and r.get("result") in ("does-not-pass", "not-in-this-pr")]
        if n["closes"] and ids:
            yield f"the PR says it closes {n['key']}, but {', '.join(ids)} " + ("is" if len(ids) == 1 else "are") + " not done in it"


# ---- the checks ---------------------------------------------------------------------------------

def check(record, kept, entries, load, report, others):
    """Every problem of a criteria record against its conversation; empty when it checks out."""
    since = _s(entries[load].get("timestamp"))[:19]
    if since and _s(kept.get("readAt"))[:19] < since:
        return ["the ticket file is older than this review: read the tickets again with pr_tickets.py"]
    problems, seen, more = check_rows(record, kept), Seen(entries), None
    rows, _ = fill(record, kept)
    missing = {"file": "was never opened in this conversation", "page": "was never opened in this conversation",
               "command": "was never run in this conversation (write the command only, copied as it was run)"}
    for kind, spec in dict.fromkeys((k, _s(ev[k])) for r in rows for ev in _l(r.get("evidence")) for k in EVIDENCE if _s(ev.get(k))):
        if getattr(seen, kind)(spec):
            continue
        if more is None:
            more = Seen(others())
        if not getattr(more, kind)(spec):
            problems.append(f"{kind} `{spec[:120]}` {missing[kind]}")
    lines = [x for x in report.splitlines() if x.count("|") >= 3]
    lost = []
    for r in rows:
        if r.get("result") in RESULTS:
            head = re.compile(r"(?i)^\W*" + re.escape(row_name(r)) + r"(?![\w.])")
            words = re.compile(r"(?i)\|[\s*_`]*" + RESULTS[r["result"]])
            if not any(head.match(x) and words.search(x) for x in lines):
                lost.append(row_name(r))
    if lost:
        problems.append(f"the report does not show the row of {', '.join(lost)} with its result: paste the table as criteria_table.py printed it")
    if (kept.get("error") or any(not n["read"] for n in sort_tickets(record, kept)[0])) and "criteria not read" not in report.lower():
        problems.append("the report has no line `criteria not read: <ticket> - <why>`")
    if not kept.get("error") and not kept["named"] and "no ticket named" not in report.lower():
        problems.append("the report does not say `no ticket named`")
    for key in sort_tickets(record, kept)[1]:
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
    os.replace(tmp, path)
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


def records(entries):
    """The paths of the criteria records that were written, the oldest first."""
    return [p.strip() for _, name, _, text in calls(entries) if SHELL.match(name) for p in RECORD_LINE.findall(text)]


def judge(entries, load, final, waiting, others):
    """The problems of the review that started at entries[load]; None when it is not time to check."""
    review = entries[load:]
    typed = [i for i, e in enumerate(review) if i and is_typed(e)]
    now = review[typed[-1]:] if typed else review
    words, wrote = said(now) + "\n" + final, bool(records(now))
    stated = bool(STATED.search(words))
    if waiting and not (stated and (wrote or ASKED.search(words))) or not stated and not wrote:
        return None         # a question, a wait for work that still runs, or the person's next subject
    paths = records(review)
    if not paths:
        return ["there is no criteria record in this review: read the tickets with pr_tickets.py, check each criterion, "
                "and write the table with criteria_table.py (review-pr, references/criteria-table.md)"]
    last = {}
    for path in paths:
        try:
            got = load_json(path)
            last[(got["kept"]["pr"]["repo"], got["kept"]["pr"]["number"])] = got
        except (OSError, ValueError, KeyError, TypeError) as e:
            last[path] = f"the criteria record could not be read ({type(e).__name__}: {e})"
    report, problems = said(review) + "\n" + final, []
    for got in last.values():
        problems += [got] if isinstance(got, str) else check(got, got["kept"], entries, load, report, others)
    return list(dict.fromkeys(problems))


def gate(payload):
    main = str(payload.get("transcript_path") or "")
    session, agent = str(payload.get("session_id") or ""), str(payload.get("agent_id") or "")
    event = payload.get("hook_event_name")
    folder = os.path.join(os.path.dirname(main), session, "subagents")
    path = main
    if agent:
        path = payload.get("agent_transcript_path") or os.path.join(folder, f"agent-{agent}.jsonl")
    raw = read_file(path)
    if not LOADED.search(raw):
        return None
    entries = parse(raw)
    found = find_load(entries)
    if not found:
        return None
    load, review = found
    spath = state_file(session, agent, review)
    state = load_state(spath)
    if state.get("released"):
        return None
    handback = event == "PreToolUse"
    final = str(_d(payload.get("tool_input")).get("message") or "") if handback else str(payload.get("last_assistant_message") or "")
    if agent and not handback:      # a report that was handed back is in the call, not in the text
        final += "\n" + ([str(_d(b.get("input")).get("message") or "") for e in entries for b in blocks_of(e)
                          if b.get("type") == "tool_use" and b.get("name") == "SubagentHandback"] or [""])[-1]
    # the list is the whole session's: a subagent sees itself and its siblings in it, so it does not wait on it
    waiting = not agent and any(t.get("status") in (None, "running", "pending") for t in _l(payload.get("background_tasks")))

    def others():
        if agent:
            return []
        return [e for f in sorted(glob.glob(os.path.join(glob.escape(folder), "agent-*.jsonl"))) for e in parse(read_file(f))]

    problems = judge(entries, load, final, waiting, others)
    if problems is None:
        return None
    if not problems:
        told = [] if agent else released_subagents(session)
        return {"systemMessage": f"{TAG}: let go after three holds, not checked - " + " | ".join(told)} if told else None
    n = int(state.get("n") or 0) + 1
    state = {"session": session, "agent": agent, "n": n, "released": n > MAX_HOLDS, "problems": problems}
    save_state(spath, state)
    if n > MAX_HOLDS:
        return {"systemMessage": f"{TAG}: let go after three holds; the criteria were not checked: " + "; ".join(problems)}
    show = ("give your whole report again: your caller gets only the last one" if agent else
            "show the whole table again and the verdict as it is now, not the whole report (unless your instructions ask for all of it)")
    reason = (f"{TAG}: the Criteria table does not check out - " + "; ".join(problems) + ". Do the missing work (open the code, "
              "run the test), or give the row the result not-checked with its why; never write what you did not do. Then run "
              f"criteria_table.py again and {show}.")
    if handback:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    return {"decision": "block", "reason": reason}


# ---- install ------------------------------------------------------------------------------------

EVENTS = {"Stop": None, "SubagentStop": None, "PreToolUse": "SubagentHandback"}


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
