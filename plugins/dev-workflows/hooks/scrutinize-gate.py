#!/usr/bin/env python
"""
scrutinize-gate.py - dev-workflows hook on Stop, SubagentStop and SubagentHandback
(ADRs 0488 to 0490, D-059, D-062 to D-064).

A run of the scrutinize skill ends only when the review record it wrote checks out:

  1  the record has the four steps: the goal and a simpler way that was weighed, the traced
     paths, each claim as holds / does-not-hold / not-checked, the findings and the verdict
  2  every file, command, page and quote it names as evidence is really in this conversation:
     opened, run or said, in any turn; for a main review also by one of its subagents
  3  the report shows `Simpler way:`, `Not checked:` (when a claim was not checked) and the verdict

A failed check holds the turn (Stop, SubagentStop) or stops the report before it is delivered
(PreToolUse on SubagentHandback); after three holds of one review it lets go with a warning.
A turn that waits for background work, and the person's next subject, are not held.

The gate proves that a file was opened and that no step was left out. It does not prove that
the analysis is right.

Standard library only: it runs as `python -I`.
  (no argument)    the hook: reads the payload on stdin
  --record ...     write a review record (see record_main); review_record.py calls it
  --install        copies this file and review_record.py to ~/.claude/hooks/ and registers the
                   three entries in ~/.claude/settings.json
Environment: SCRUTINIZE_GATE_STATE names the folder of the hold counts (tests).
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
HOOK_NAME = "scrutinize-gate.py"
RECORDER = "review_record.py"
MAX_HOLDS = 3
KEEP = 7 * 24 * 3600
TAG = "scrutinize gate (ADR 0488)"
VERDICTS = {
    "ship": r"(?<!then )(?<!then-)\bship\b|\bapprov",
    "fix-then-ship": r"\bfix\b[^.\n]{0,60}?\bthen[\s-]+ship\b|\bsend (it )?back\b|\brequest changes\b",
    "rework": r"\brework",
    "reject": r"\breject",
}
RESULTS = ("holds", "does-not-hold", "not-checked")
WEIGHTS = ("blocker", "major", "nit")
EVIDENCE = ("file", "command", "page", "quote")

LOADED = re.compile(rb'"skill"\s*:\s*"(?:[\w.-]+:)?scrutinize"|/(?:[\w.-]+:)?scrutinize</command-name>')
COMMAND = re.compile(r"<command-name>/(?:[\w.-]+:)?scrutinize</command-name>")
RECORD_LINE = re.compile(r"review record: ([^\r\n]+)")
RECORD_RUN = re.compile(r"(?i)(?<![\w.])py(?:thon)?[\d.]*(?:\.exe)?\b[^\n;|&]*(?:review_record\.py|scrutinize-gate\.py[\"']?\s+--record)")
STATED = re.compile(r"(?i)\bverdict\b|\bfix[\s,-]*then[\s-]+ship\b")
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


# ---- the transcript (the same reading as practice-card-gate.py; kept as a copy, so each gate is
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


def is_record_run(name, inp):
    return bool(SHELL.match(name) and RECORD_RUN.search(str(inp.get("command", ""))))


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
            if is_record_run(name, inp):
                continue
            values = strings(inp)
            self.links |= {norm_link(u) for v in values + [text] for u in URL.findall(v)}
            if name in NAMES_ONLY:
                continue
            if name in WRITES:
                self.opened.append(_s(inp.get("file_path") or inp.get("notebook_path")).lower())
                continue
            if any('"evidence"' in v and '"verdict"' in v for v in values):   # the record, written by a shell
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


def evidence_items(record):
    for part in ("trace", "claims", "findings"):
        for row in _l(record.get(part)):
            for ev in _l(row.get("evidence")):
                yield from ((k, _s(ev[k])) for k in EVIDENCE if _s(ev.get(k)))


# ---- the checks ---------------------------------------------------------------------------------

def check_shape(record):
    """What can be checked from the record alone (check 1)."""
    r, problems = _d(record), []
    if not _s(r.get("goal")):
        problems.append("step 1: the goal is not stated")
    ways = _l(r.get("simpler"))
    if not ways and not _s(r.get("scopeWaived")):
        problems.append("step 1: no simpler way was weighed (name at least one, also when it is not better)")
    for w in ways:
        if not _s(w.get("way")) or not _s(w.get("why")):
            problems.append("step 1: a simpler way needs its way and why it is or is not better")
    trace = _l(r.get("trace"))
    if not trace:
        problems.append("step 2: no trace (the path that was followed, with its evidence)")

    def proved(row):
        return any(_s(ev.get(k)) for ev in _l(row.get("evidence")) for k in EVIDENCE)

    for t in trace:
        if not _s(t.get("path")) or not proved(t):
            problems.append(f"step 2: the trace `{_s(t.get('path'))[:60]}` needs its path and its evidence")
    claims = _l(r.get("claims"))
    if not claims:
        problems.append("step 3: no claim was checked")
    for c in claims:
        name = _s(c.get("claim"))[:60]
        if c.get("result") not in RESULTS:
            problems.append(f"step 3: the result of `{name}` must be one of {', '.join(RESULTS)}")
        elif c["result"] == "not-checked":
            if not _s(c.get("reason")):
                problems.append(f"step 3: `{name}` is not-checked with no reason")
        elif not proved(c):
            problems.append(f"step 3: `{name}` is {c['result']} with no evidence")
    if not isinstance(r.get("findings"), list):
        problems.append("step 4: findings must be a list (empty when there is none)")
    for f in _l(r.get("findings")):
        if f.get("weight") not in WEIGHTS:
            problems.append(f"step 4: the weight of `{_s(f.get('finding'))[:60]}` must be one of {', '.join(WEIGHTS)}")
    if r.get("verdict") not in VERDICTS:
        problems.append(f"step 4: the verdict must be one of {', '.join(VERDICTS)}")
    return problems


def label(name, text):
    return re.search(r"(?im)^[^\w\n]*" + name + r"[^\w\n]*:", text)


def check(record, entries, load, report, person, others):
    """Every problem of a review record against its conversation; empty when it checks out.

    person: the texts the person typed; others(): the entries of this session's subagents."""
    record = _d(record)
    if record.get("noReview"):
        return [] if _s(record.get("reason")) else ["a no-review record needs its reason"]
    problems = check_shape(record)
    seen, more = Seen(entries), None
    talk = flat("\n".join([text_of(content_of(e)) for e in entries if is_typed(e)] + [said(entries[:load])]))
    missing = {"file": "was never opened in this conversation", "command": "was never run in this conversation (write the command only, copied as it was run, with no result)",
               "page": "was never opened in this conversation"}
    for kind, spec in dict.fromkeys(evidence_items(record)):
        if kind == "quote":
            if len(flat(spec)) < 8 or flat(spec) not in talk:
                problems.append(f"the quote `{spec[:80]}` is not in this conversation")
            continue
        if getattr(seen, kind)(spec):
            continue
        if more is None:
            more = Seen(others())
        if not getattr(more, kind)(spec):
            problems.append(f"{kind} `{spec[:120]}` {missing[kind]}")
    waived = _s(record.get("scopeWaived"))
    if waived and flat(waived) not in flat("\n".join(person)):
        problems.append(f"step 1 is left out, but the person never typed `{waived[:80]}`")
    if not waived and not label("simpler way", report):
        problems.append("the report has no line that starts with `Simpler way:`")
    if any(c.get("result") == "not-checked" for c in _l(record.get("claims"))) and not label("not checked", report):
        problems.append("the report has no line that starts with `Not checked:`, but the record has a claim not checked")
    v = record.get("verdict")
    if v in VERDICTS and not re.search("(?i)" + VERDICTS[v], report):
        problems.append(f"the report does not say the verdict of the record ({v})")
    return problems


# ---- the record ---------------------------------------------------------------------------------

def record_dir():
    return os.path.join(tempfile.gettempdir(), "scrutinize")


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


def record_main(argv):
    """Write a review record and print its path.

      --input <file>        the record as JSON (the skill's record step has the shape)
      --no-review <reason>  the run ends with no review (the goal is not stated, ...)
    """
    ap = argparse.ArgumentParser(prog=RECORDER)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input")
    g.add_argument("--no-review")
    a = ap.parse_args(argv)
    if a.no_review is not None:
        rec = {"noReview": True, "reason": a.no_review}
    else:
        with open(a.input, encoding="utf-8-sig") as fh:
            rec = json.load(fh)
        if not isinstance(rec, dict):
            print(f"{RECORDER}: the input is not a JSON object", file=sys.stderr)
            return 2
    rec["writtenAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    os.makedirs(record_dir(), exist_ok=True)
    path = os.path.join(record_dir(), f"review-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-{os.getpid()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rec, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"review record: {path}")
    if not rec.get("noReview"):
        for p in check_shape(rec):
            print(f"the gate will refuse: {p}")
    if not installed():
        print("The gate is not installed: put the line `not checked by the gate` under the report, and tell the person "
              "to run scripts/install-scrutinize-gate.ps1 from the workflow-daily-work repository.")
    return 0


# ---- the hold counts: one small file per review, so parallel subagents do not overwrite each other

def state_dir():
    return os.environ.get("SCRUTINIZE_GATE_STATE") or os.path.join(record_dir(), "gate-state")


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
    """(index, id) of the last time scrutinize was loaded, or None."""
    for i in range(len(entries) - 1, -1, -1):
        e = entries[i]
        for b in blocks_of(e):
            if b.get("type") == "tool_use" and b.get("name") == "Skill" and \
                    str(_d(b.get("input")).get("skill") or "").split(":")[-1] == "scrutinize":
                return i, b.get("id") or str(i)
        if is_typed(e) and COMMAND.search(text_of(content_of(e))):
            return i, e.get("uuid") or str(i)
    return None


def last_record(entries):
    """(a record was written, its path or None)."""
    runs = [(name, text) for _, name, inp, text in calls(entries) if is_record_run(name, inp)]
    if not runs:
        return False, None
    found = RECORD_LINE.findall(runs[-1][1])
    return True, (found[-1].strip() if found else None)


def judge(entries, load, final, waiting, person, others):
    """The problems of the review that started at entries[load]; None when it is not time to check."""
    review = entries[load:]
    typed = [i for i, e in enumerate(review) if i and is_typed(e)]
    now = review[typed[-1]:] if typed else review
    reported = last_record(now)[0] or bool(STATED.search(said(now) + "\n" + final))
    if not reported and (typed or waiting):
        return None         # the person's next subject, or a wait for work that still runs
    wrote, path = last_record(review)
    if not wrote:
        return ["no review record was written for this run of scrutinize"]
    if not path:
        return ["the record run printed no `review record:` line (it failed)"]
    try:
        with open(path, encoding="utf-8-sig") as fh:
            record = json.load(fh)
    except (OSError, ValueError) as e:
        return [f"the review record could not be read ({type(e).__name__}: {e})"]
    return check(record, entries, load, said(review) + "\n" + final, person, others)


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
    person = [text_of(content_of(e)) for e in (parse(read_file(main)) if agent else entries) if is_typed(e)]

    def others():
        if agent:
            return []
        return [e for f in sorted(glob.glob(os.path.join(glob.escape(folder), "agent-*.jsonl"))) for e in parse(read_file(f))]

    problems = judge(entries, load, final, waiting, person, others)
    if problems is None:
        return None
    if not problems:
        told = [] if agent else released_subagents(session)
        return {"systemMessage": f"{TAG}: let go after three holds, not checked - " + " | ".join(told)} if told else None
    n = int(state.get("n") or 0) + 1
    state = {"session": session, "agent": agent, "n": n, "released": n > MAX_HOLDS, "problems": problems}
    save_state(spath, state)
    if n > MAX_HOLDS:
        return {"systemMessage": f"{TAG}: let go after three holds; the review was not checked: " + "; ".join(problems)}
    show = ("give your whole report again: your caller gets only the last one" if agent else
            "show only what you added or changed and the verdict as it is now, not the whole report")
    reason = (f"{TAG}: the review does not check out - " + "; ".join(problems) + ". Do the missing work (open the file, "
              "run the command, weigh a simpler way), or write the claim as not-checked with its reason; never write "
              "what you did not do. Write the review record again with review_record.py (or --no-review <reason> when "
              f"there is no review), then {show}.")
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
        backup = path + ".bak-scrutinize-gate"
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
    tmp = path + ".tmp-scrutinize-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"scrutinize gate installed in {hooks_dir}; entries for {', '.join(EVENTS)} in {path}. Restart Claude Code.")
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
        out = {"systemMessage": f"scrutinize gate failed ({type(e).__name__}: {e}); the review was not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
