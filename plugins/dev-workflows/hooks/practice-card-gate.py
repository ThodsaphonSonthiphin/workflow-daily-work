#!/usr/bin/env python
"""
practice-card-gate.py - dev-workflows Stop hook (ADR 0483).

On a turn that ran the usual-practice skill, the turn may end only when the card record the
skill wrote checks out against the turn's own tool calls:

  1  every link on the card was opened in this turn (a row read as "page"), or was seen in a
     search or read result (a row read as "excerpt"); a row "from memory" needs no page;
     a link in the reply that no tool call of the turn ever touched is refused
  2  every option on the table has a row, or a "not found" row
  3  the platform owner's documentation was searched, or the record says why it was skipped
  4  the card has its short answer, its "earlier recommendation" line and a searched or
     skipped entry for each of the four kinds of source

A failed check answers {"decision": "block", "reason": ...}; after three blocks in one turn it
lets the turn end with a warning. A turn with no usual-practice run is not checked; a transcript
without the bytes `usual-practice`, `practice_card_record` or `/std<` is not even parsed.

The gate proves that a page was opened and that the card is complete. It does not prove that
the card says what the page says.

Standard library only: it runs as `python -I`.
  (no argument)       the hook: reads the Stop payload on stdin
  --record ...        write a card record (see record_main); practice_card_record.py calls it
  --install           copies this file and practice_card_record.py to ~/.claude/hooks/, registers
                      one Stop entry in ~/.claude/settings.json and writes the /std command
Environment: PRACTICE_CARD_GATE_STATE names the block-count file (tests).
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = "practice-card-gate.py"
RECORDER = "practice_card_record.py"
MAX_BLOCKS = 3
DAY = 24 * 3600
KINDS = ("formal-standard", "platform-doc", "accepted-practice", "named-pattern")
READS = ("page", "excerpt", "memory", "not-found")
STATES = ("stands", "changes", "none")
TAG = "practice card gate (ADR 0483)"

RECORD_LINE = re.compile(r"card record: ([^\r\n]+)")
RECORD_RUN = re.compile(r"practice_card_record\.py|practice-card-gate\.py[\"']?\s+--record")
COMMAND = re.compile(r"<command-name>/(?:[\w.-]+:)?(?:std|usual-practice)</command-name>")
URL = re.compile(r"https?://[^\s<>\"'`|)\]}\\]+")
# a tool call that opens a page: its input names the page
OPENER = re.compile(r"(?i)fetch|navigate|get_page_text|read_page|^(agent|task)$")
SHELL = re.compile(r"(?i)^(bash|powershell)$")
SHELL_GET = re.compile(r"(?i)\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)\b")
# a tool call whose result may show a page's text
SHOWS = re.compile(r"(?i)search|fetch|navigate|get_page_text|read_page|^(agent|task)$")
MS_DOCS = re.compile(r"(?i)microsoft_(docs|code_sample)")

STD_COMMAND = """---
description: What do people usually do about this? Searches the platform owner's documentation, formal standards, accepted practice and named design patterns for the question in hand and shows a Practice card. Add `deep` for a longer search, or name a kind to add it (`pattern`, `standard`, `practice`, `docs`).
argument-hint: "[deep] [pattern|standard|practice|docs] [the question, when it is not the one just asked]"
---

Use the **`usual-practice`** skill for the design question in hand.

Argument: $ARGUMENTS
"""


# ---- the transcript (the shape check_my_work.py of ado-backlog measured; kept as a copy, as
# ---- sharing it would need a module both plugins ship) ---------------------------------------

def _d(x):
    return x if isinstance(x, dict) else {}


def read_entries(path):
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append(e)
    return out


def blocks_of(entry):
    c = _d(entry.get("message")).get("content")
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def is_typed(entry):
    """A prompt the person typed: not a tool result, not a hook's feedback, not a summary."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    if entry.get("isCompactSummary") or entry.get("isVisibleInTranscriptOnly"):
        return False
    if _d(entry.get("origin")).get("kind") == "task-notification" or entry.get("promptSource") == "system":
        return False
    c = _d(entry.get("message")).get("content")
    if isinstance(c, str):
        return True
    bl = blocks_of(entry)
    return bool(bl) and not any(b.get("type") == "tool_result" for b in bl)


def this_turn(entries):
    start = max((i for i, e in enumerate(entries) if is_typed(e)), default=0)
    return entries[start:], (entries[start] if entries else {})


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(x.get("text", x.get("content", ""))) if isinstance(x, dict) else str(x)
                         for x in content)
    return ""


def tool_uses(entries):
    return [(b.get("id"), str(b.get("name") or ""), b.get("input") if isinstance(b.get("input"), dict) else {})
            for e in entries for b in blocks_of(e) if b.get("type") == "tool_use"]


def tool_results(entries):
    return {b.get("tool_use_id"): text_of(b.get("content"))
            for e in entries for b in blocks_of(e) if b.get("type") == "tool_result"}


# ---- links ------------------------------------------------------------------------------------

def norm(url):
    """A link in the form two spellings of one page share: no fragment, no trailing slash or
    punctuation, lower-case scheme and host, no www., no locale part on a Microsoft Learn path."""
    u = str(url or "").strip().split("#", 1)[0].rstrip(".,;:!?*_")
    m = re.match(r"(?i)(https?)://([^/?]+)(.*)", u)
    if not m:
        return u.lower()
    host = m.group(2).lower()
    host = host[4:] if host.startswith("www.") else host
    rest = m.group(3)
    if host == "learn.microsoft.com":
        rest = re.sub(r"(?i)^/[a-z]{2}-[a-z]{2}(?=/|$)", "", rest)
    return "https://" + host + rest.rstrip("/")


def links_in(text):
    return {norm(u) for u in URL.findall(str(text))}


def is_record_run(name, inp):
    return bool(SHELL.match(name) and RECORD_RUN.search(str(inp.get("command", ""))))


def opened_links(turn):
    """Links a tool call of the turn opened: the link is in the call's own input."""
    out = set()
    for _, name, inp in tool_uses(turn):
        if is_record_run(name, inp):
            continue
        if OPENER.search(name) or (SHELL.match(name) and SHELL_GET.search(str(inp.get("command", "")))):
            out |= links_in(json.dumps(inp, ensure_ascii=False))
    return out


def shown_links(turn):
    """Links in the result of a search or a read of the turn."""
    results = tool_results(turn)
    out = set()
    for i, name, inp in tool_uses(turn):
        if SHOWS.search(name) and not is_record_run(name, inp):
            out |= links_in(results.get(i, ""))
    return out


def host_searched(turn, host):
    """A search or a read of the turn went to the owner's documentation."""
    host = str(host or "").lower().strip()
    results = tool_results(turn)
    for i, name, inp in tool_uses(turn):
        if is_record_run(name, inp) or not (SHOWS.search(name) or SHELL.match(name)):
            continue
        if host == "learn.microsoft.com" and MS_DOCS.search(name):
            return True
        if SHELL.match(name) and not SHELL_GET.search(str(inp.get("command", ""))):
            continue
        if host and (host in json.dumps(inp, ensure_ascii=False).lower() or host in results.get(i, "").lower()):
            return True
    return False


# ---- the checks -------------------------------------------------------------------------------

def check_shape(card):
    """What can be checked from the record alone (checks 2 and 4, and the fields of 1 and 3)."""
    problems = []
    card = _d(card)
    if not str(card.get("shortAnswer") or "").strip():
        problems.append("the card has no short answer")
    rows = [r for r in card.get("rows") or [] if isinstance(r, dict)]
    if not rows:
        problems.append("the card has no row")
    for n, r in enumerate(rows, 1):
        read = r.get("read")
        if read not in READS:
            problems.append(f"row {n}: read must be one of {', '.join(READS)}")
            continue
        if read in ("page", "excerpt") and not links_in(r.get("source")):
            problems.append(f"row {n}: a row read as {read} needs its link")
        if read != "not-found" and r.get("kind") not in KINDS:
            problems.append(f"row {n}: kind must be one of {', '.join(KINDS)}")
    for o in card.get("options") or []:
        key = str(_d(o).get("key") or "").strip()
        if key and not any(str(r.get("option") or "").strip() == key for r in rows):
            problems.append(f"option {key} has no row (write a not-found row when nothing was found)")
    rec = _d(card.get("recommendation"))
    if rec.get("state") not in STATES:
        problems.append("the card has no earlier recommendation line (state: stands, changes or none)")
    elif rec.get("state") == "changes" and not str(rec.get("to") or "").strip():
        problems.append("the earlier recommendation changes, but the record does not say to what")
    searched = [k for k in card.get("searched") or [] if k in KINDS]
    skipped = {_d(s).get("kind"): str(_d(s).get("reason") or "").strip() for s in card.get("skipped") or []}
    for k in KINDS:
        if k in searched:
            continue
        if k not in skipped:
            problems.append(f"the searched / skipped line does not name {k}")
        elif not skipped[k]:
            problems.append(f"{k} is skipped with no reason")
    for n, r in enumerate(rows, 1):
        if r.get("read") in ("page", "excerpt") and r.get("kind") in KINDS and r.get("kind") not in searched:
            problems.append(f"row {n} is of kind {r.get('kind')}, which the card does not list as searched")
    plat = _d(card.get("platform"))
    if plat.get("owner"):
        if not str(plat.get("docsHost") or "").strip():
            problems.append("the platform has an owner but no docsHost (the host of the owner's documentation)")
        if "platform-doc" not in searched:
            problems.append("the platform has an owner, but platform-doc is not listed as searched")
    elif not str(plat.get("skipReason") or "").strip():
        problems.append("the record names no platform owner and gives no reason why its documentation was skipped")
    return problems


def check(card, turn):
    """Every problem of a card record against the tool calls of its turn; empty when it checks out."""
    card = _d(card)
    if card.get("noCard"):
        return [] if str(card.get("reason") or "").strip() else ["a no-card record needs its reason"]
    problems = check_shape(card)
    opened, shown = opened_links(turn), shown_links(turn)
    memory = set()
    for r in [r for r in card.get("rows") or [] if isinstance(r, dict)]:
        for raw in URL.findall(str(r.get("source") or "")):    # reported as the record wrote it
            link = norm(raw)
            if r.get("read") == "page" and link not in opened:
                problems.append(f"{raw} was not opened in this turn (open it, or mark the row excerpt or memory)")
            elif r.get("read") == "excerpt" and link not in opened | shown:
                problems.append(f"{raw} was not opened and is in no search result of this turn")
            elif r.get("read") == "memory":
                memory.add(link)
    plat = _d(card.get("platform"))
    if plat.get("owner") and plat.get("docsHost") and not host_searched(turn, plat["docsHost"]):
        problems.append(f"no search or read of {plat['docsHost']} in this turn (the platform owner's documentation)")
    said = set()
    for e in turn:
        if e.get("type") == "assistant":
            for b in blocks_of(e):
                if b.get("type") == "text":
                    said |= links_in(b.get("text", ""))
    for link in sorted(said - opened - shown - memory):
        problems.append(f"the reply links {link}, which no tool call of this turn opened or showed")
    return problems


# ---- the record -------------------------------------------------------------------------------

def record_dir():
    return os.path.join(tempfile.gettempdir(), "usual-practice")


def record_main(argv):
    """Write a card record and print its path.

      --input <file>      the card as JSON: question, options [{key, text}], shortAnswer,
                          rows [{option, says, source, kind, read}], recommendation {state, from, to},
                          notFit, platform {owner, docsHost | skipReason}, searched [kind],
                          skipped [{kind, reason}], deep
      --no-card <reason>  no card was shown this turn (the question had to be asked first, ...)
    """
    ap = argparse.ArgumentParser(prog=RECORDER)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input")
    g.add_argument("--no-card")
    a = ap.parse_args(argv)
    if a.no_card is not None:
        card = {"noCard": True, "reason": a.no_card}
    else:
        with open(a.input, encoding="utf-8-sig") as fh:
            card = json.load(fh)
        if not isinstance(card, dict):
            print(f"{RECORDER}: the input is not a JSON object", file=sys.stderr)
            return 2
    card["writtenAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    os.makedirs(record_dir(), exist_ok=True)
    path = os.path.join(record_dir(), f"card-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-{os.getpid()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(card, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"card record: {path}")
    if not card.get("noCard"):
        for p in check_shape(card):
            print(f"the gate will refuse: {p}")
    return 0


# ---- the hook ---------------------------------------------------------------------------------

def state_path():
    return os.environ.get("PRACTICE_CARD_GATE_STATE") or os.path.join(record_dir(), "gate-state.json")


def bump(session, marker):
    """Count one more block for this (session, typed prompt); see my-work-gate.py's bump."""
    path = state_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}
    now = time.time()
    key = f"{session}|{marker}"
    kept = {}
    for k, v in state.items():
        if not isinstance(v, dict) or not isinstance(v.get("t"), (int, float)):
            continue
        if k != key and k.split("|", 1)[0] == str(session):
            continue
        if now - v["t"] > DAY:
            continue
        kept[k] = v
    n = _d(kept.get(key)).get("n", 0) + 1
    kept[key] = {"n": n, "t": now}
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(kept, fh)
    os.replace(tmp, path)
    return n


def skill_ran(turn, first):
    if COMMAND.search(text_of(_d(first.get("message")).get("content"))):
        return True
    for _, name, inp in tool_uses(turn):
        if name == "Skill" and str(inp.get("skill") or "").split(":")[-1] == "usual-practice":
            return True
    return False


def last_record(turn):
    """(a record was written this turn, its path or None)."""
    ids = [i for i, name, inp in tool_uses(turn) if is_record_run(name, inp)]
    if not ids:
        return False, None
    found = RECORD_LINE.findall(tool_results(turn).get(ids[-1], ""))
    return True, (found[-1].strip() if found else None)


def gate(payload):
    transcript = payload.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return None
    with open(transcript, "rb") as fh:
        raw = fh.read()
    if not any(m in raw for m in (b"usual-practice", b"practice_card_record", b"practice-card-gate", b"/std<")):
        return None
    turn, first = this_turn(read_entries(transcript))
    wrote, path = last_record(turn)
    if not wrote and not skill_ran(turn, first):
        return None
    if not wrote:
        problems = ["no card record was written in this turn"]
    elif not path:
        problems = ["the record run printed no `card record:` line (it failed)"]
    else:
        try:
            with open(path, encoding="utf-8-sig") as fh:
                problems = check(json.load(fh), turn)
        except Exception as e:  # an unreadable record counts as a failed check
            problems = [f"the card record could not be read ({type(e).__name__}: {e})"]
    if not problems:
        return None
    marker = first.get("uuid") or first.get("timestamp") or ""
    if bump(payload.get("session_id", ""), marker) > MAX_BLOCKS:
        return {"systemMessage": f"{TAG}: ended after three blocks; the Practice card was not checked: "
                                 + "; ".join(problems)}
    return {"decision": "block",
            "reason": f"{TAG}: the Practice card does not check out - " + "; ".join(problems)
                      + ". Open the missing pages or mark the rows as they were read, correct the card, write "
                        "the card record again with practice_card_record.py (or --no-card <reason> when no "
                        "card is shown this turn), show the corrected card, then end the turn."}


# ---- install ----------------------------------------------------------------------------------

def user_entry():
    return {"hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\practice-card-gate.py"',
        "timeout": 30,
    }]}


def is_gate_hook(h):
    return HOOK_NAME in str(h.get("command", ""))


def is_gate_entry(entry):
    return any(is_gate_hook(h) for h in entry.get("hooks") or [])


def recorder_path():
    for d in (HERE, os.path.normpath(os.path.join(HERE, "..", "scripts"))):
        if os.path.exists(os.path.join(d, RECORDER)):
            return os.path.join(d, RECORDER)
    raise FileNotFoundError(f"{RECORDER} is not beside the hook or in ../scripts")


def install(home):
    # the same copy / backup / merge / replace steps as my-work-gate.py's install
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    for name, src in ((HOOK_NAME, os.path.abspath(__file__)), (RECORDER, recorder_path())):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)
    # skills used as copies have no plugin command: /std is written as a user command (D-054)
    commands_dir = os.path.join(home, ".claude", "commands")
    os.makedirs(commands_dir, exist_ok=True)
    std = os.path.join(commands_dir, "std.md")
    mine = True
    if os.path.exists(std):
        with open(std, encoding="utf-8-sig") as fh:
            mine = "usual-practice" in fh.read()
    if mine:
        with open(std, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(STD_COMMAND)
    else:
        print(f"WARNING: {std} exists and is not the usual-practice command; left as it is.")
    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-practice-card-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    stop = settings.setdefault("hooks", {}).setdefault("Stop", [])
    found = [i for i, e in enumerate(stop) if is_gate_entry(e)]
    if found:
        first = stop[found[0]]
        gate_hook, hooks = user_entry()["hooks"][0], []
        for h in first["hooks"]:
            if not is_gate_hook(h):
                hooks.append(h)
            elif gate_hook not in hooks:
                hooks.append(gate_hook)
        first["hooks"] = hooks
        for i in reversed(found[1:]):
            rest = [h for h in stop[i]["hooks"] if not is_gate_hook(h)]
            if rest:
                stop[i]["hooks"] = rest
            else:
                del stop[i]
    else:
        stop.append(user_entry())
    tmp = path + ".tmp-practice-card-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"practice card gate installed in {hooks_dir}; one Stop entry in {path}; /std in {std}. "
          "Restart Claude Code.")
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
        out = {"systemMessage": f"practice card gate failed ({type(e).__name__}: {e}); the turn was not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
