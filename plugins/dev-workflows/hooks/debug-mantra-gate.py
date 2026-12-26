#!/usr/bin/env python
"""
debug-mantra-gate.py - dev-workflows Stop hook (ADRs 0484 to 0487).

While a Debug session is open, a turn may end only when the last debug record the skill wrote
shows all four steps of debug-mantra, and the record's ledger rows match what really happened:

  1  reproduce     rows that show the bug, or rows that show how the agent tried
  2  fail path     rows that show where the bug occurs
  3  falsify       three or more hypotheses, each with its test and a row where that test ran
  4  breadcrumbs   the ledger: one row per run, with its result and whether it fits the cause

A ledger row is proved by a command the agent ran in this Debug session, or by something the
person sent in this conversation: words, pasted output or a picture (D-056), also a picture sent
together with a slash command (D-091).

A Debug session opens when debug-mantra is loaded. It closes on a record that checks out and
either names a cause, or quotes the person's own words that ended it (ADR 0487). Loading the
skill again while the session is open keeps the evidence.

A failed check answers {"decision": "block", "reason": ...}; after three blocks in one turn it
lets the turn end with a warning.

The gate proves that a command ran and that a message was sent. It does not prove that the test
was the right one, or what a picture shows.

Standard library only: it runs as `python -I`.
  (no argument)       the hook: reads the Stop payload on stdin
  --record ...        check and print a debug record; debug_mantra_record.py calls it
  --install           copies this file and debug_mantra_record.py to ~/.claude/hooks/ and
                      registers one Stop entry in ~/.claude/settings.json
Environment: DEBUG_MANTRA_GATE_STATE names the block-count file (tests).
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
HOOK_NAME = "debug-mantra-gate.py"
RECORDER = "debug_mantra_record.py"
MAX_BLOCKS = 3
MIN_HYPOTHESES = 3
MAX_RECORD = 24000      # a longer tool result may be cut by the harness, and the gate reads it there
DAY = 24 * 3600
STATES = ("cause-found", "unproven", "ended-by-person")
TAG = "debug-mantra gate (ADR 0484)"

# only a transcript that may hold a load of the skill is parsed
LOADED = re.compile(rb'"skill"\s*:\s*"(?:[\w.-]+:)?debug-mantra"|<command-name>/(?:[\w.-]+:)?debug-mantra</command-name>')
COMMAND = re.compile(r"<command-name>/(?:[\w.-]+:)?debug-mantra</command-name>")
# any slash command; only at the start, because a person can quote one in a message
SLASH = re.compile(r"\s*(?:<command-message>[^<]*</command-message>\s*)?<command-name>/")
RECORD_RUN = re.compile(r"debug_mantra_record\.py|debug-mantra-gate\.py[\"']?\s+--record")
RECORD_LINE = re.compile(r"(?m)^debug record: (\{.*\})\s*$")
SHELL = re.compile(r"(?i)^(bash|powershell)$")
# calls that are no evidence: they write, load or ask
NO_EVIDENCE = re.compile(r"^(Edit|Write|MultiEdit|NotebookEdit|Skill|ToolSearch|TodoWrite|Task(Create|Update|List|Get)|AskUserQuestion)$")
# calls that only look; they are evidence, but a new one does not make the record old
LOOKS = re.compile(r"^(Read|Grep|Glob|WebSearch|WebFetch)$")
# the call was refused or cut off, so nothing ran
NOT_RUN = re.compile(r"^\s*(The user doesn't want|PreToolUse:.{0,200}?hook error|Permission (for|to) |\[Tool call interrupted|<tool_use_error>)", re.S)
# text the harness puts into the person's message
HARNESS = re.compile(r"(?s)<(system-reminder|browser_instruction|ide_\w+|command-message|command-name)\b[^>]*>.*?</\1>")


# ---- the transcript (the helpers of practice-card-gate.py, kept as a copy: each gate is
# ---- installed as a file that works alone) -----------------------------------------------------

def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return x if isinstance(x, list) else []


def read_entries(path):
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            # an api-request-blob repeats earlier messages; a sidechain is a subagent's own
            if isinstance(e, dict) and e.get("type") in ("user", "assistant", "attachment") and not e.get("isSidechain"):
                out.append(e)
    return out


def blocks_of(entry):
    c = _d(entry.get("message")).get("content")
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(x.get("text", x.get("content", ""))) if isinstance(x, dict) else str(x)
                         for x in content)
    return ""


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


def sent_by_person(entry):
    """(text, holds a picture) of a message the person sent, also one sent while the agent worked."""
    if is_typed(entry):
        content = _d(entry.get("message")).get("content")
    else:
        a = _d(entry.get("attachment"))
        if a.get("type") != "queued_command" or a.get("commandMode") != "prompt" \
                or _d(a.get("origin")).get("kind", "human") != "human":
            return None
        content = a.get("prompt")
    text = HARNESS.sub(" ", text_of(content))
    if text.lstrip().startswith("Base directory for this skill:"):
        return None
    return text, any(_d(b).get("type") == "image" for b in _l(content))


def sent_with_command(before, entry):
    """The entry holds a picture the person sent together with a slash command. Claude Code stores
    such a message as two entries: the typed command, and right after it an isMeta one with the
    picture and the skill's text. That text is not the person's, so sent_by_person skips the entry."""
    return bool(entry.get("type") == "user" and entry.get("isMeta") and is_typed(before)
                and SLASH.match(text_of(_d(before.get("message")).get("content")))
                and any(b.get("type") == "image" for b in blocks_of(entry)))


def tool_uses(entries):
    return [(b.get("id"), str(b.get("name") or ""), _d(b.get("input")))
            for e in entries if e.get("type") == "assistant" for b in blocks_of(e) if b.get("type") == "tool_use"]


def tool_results(entries):
    """id -> (text, is_error)"""
    return {b.get("tool_use_id"): (text_of(b.get("content")), bool(b.get("is_error")))
            for e in entries if e.get("type") == "user" for b in blocks_of(e) if b.get("type") == "tool_result"}


def squeeze(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def strings_in(x):
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for v in x.values() for s in strings_in(v)]
    if isinstance(x, list):
        return [s for v in x for s in strings_in(v)]
    return []


def is_record_call(name, inp):
    """The call that writes the record, or that writes the record's input file from the shell."""
    cmd = str(inp.get("command", ""))
    return bool(SHELL.match(name) and (RECORD_RUN.search(cmd) or ('"hypotheses"' in cmd and '"ledger"' in cmd)))


def is_load(entry):
    if is_typed(entry) and COMMAND.search(text_of(_d(entry.get("message")).get("content"))):
        return True
    return any(name == "Skill" and str(inp.get("skill") or "").split(":")[-1] == "debug-mantra"
               for _, name, inp in tool_uses([entry]))


# ---- the checks -------------------------------------------------------------------------------

def rows_of(card):
    return {str(r.get("id")).strip(): r for r in _l(card.get("ledger")) if isinstance(r, dict) and r.get("id")}


def check_shape(card):
    """What can be checked from the record alone."""
    card, out = _d(card), []
    state = card.get("state")
    if state not in STATES:
        return [f"state must be one of {', '.join(STATES)}"]
    if state == "ended-by-person":
        return [] if squeeze(card.get("personSaid")) else ["ended-by-person needs personSaid: the person's own words"]
    rows = rows_of(card)

    def cited(owner, name):
        ids = [str(i).strip() for i in _l(_d(owner).get("rows"))]
        if not ids:
            out.append(f"{name}: names no ledger row")
        out.extend(f"{name}: ledger row {i} does not exist" for i in ids if i not in rows)

    rep = _d(card.get("reproduce"))
    if rep.get("result") not in ("reproduced", "not-reproduced"):
        out.append("step 1 reproduce: result must be reproduced or not-reproduced")
    cited(rep, "step 1 reproduce")
    path = _d(card.get("failPath"))
    if not squeeze(path.get("says")):
        out.append("step 2 fail path: does not say where the bug occurs, or how far the path is known")
    cited(path, "step 2 fail path")

    hyps = [h for h in _l(card.get("hypotheses")) if isinstance(h, dict)]
    if len({squeeze(h.get("says")).lower() for h in hyps} - {""}) < MIN_HYPOTHESES:
        out.append(f"step 3 falsify: fewer than {MIN_HYPOTHESES} different hypotheses")
    for n, h in enumerate(hyps, 1):
        name = f"step 3 falsify, {h.get('key') or n}"
        if not squeeze(h.get("disproof")):
            out.append(f"{name}: does not say what would show it is wrong")
        if h.get("result") not in ("survived", "disproved"):
            out.append(f"{name}: result must be survived or disproved")
        cited(h, name)

    if not rows:
        out.append("step 4 breadcrumbs: the ledger is empty")
    for i, r in rows.items():
        if not squeeze(r.get("result")):
            out.append(f"step 4 breadcrumbs, {i}: no result")
        if sum(bool(r.get(k)) for k in ("run", "person", "picture")) != 1:
            out.append(f"step 4 breadcrumbs, {i}: needs exactly one of run, person or picture")

    if state == "cause-found":
        if rep.get("result") != "reproduced":
            out.append("a cause is given for a bug that was not reproduced: use state unproven")
        cause = next((h for h in hyps if h.get("key") and h.get("key") == card.get("cause")), None)
        if not cause:
            out.append("cause must be the key of one of the hypotheses")
        elif cause.get("result") != "survived":
            out.append(f"the cause {card.get('cause')} did not survive its test")
        for i, r in rows.items():
            if r.get("fits") is not True:
                out.append(f"step 4 breadcrumbs, {i}: does not fit the cause (fits must be true for every row)")
    return out


def says(message, quote, least):
    """The quote is in the message, not as a part of a longer Latin word."""
    q = squeeze(quote).lower()
    return len(q) >= least and bool(re.search(r"(?<![a-z0-9])" + re.escape(q) + r"(?![a-z0-9])", squeeze(message).lower()))


def check(card, session, before):
    """Every problem of a record against the Debug session (its entries) and the conversation before it."""
    card = _d(card)
    out = check_shape(card)
    if card.get("state") not in STATES:
        return out
    if card["state"] == "ended-by-person":
        # not the message that opened the session: that one asked for the debugging
        sent = [m[0] for m in map(sent_by_person, session[1:]) if m and not COMMAND.search(m[0])]
        if not out and not any(says(m, card["personSaid"], 2) for m in sent):
            out.append(f"the person did not type \"{squeeze(card['personSaid'])[:80]}\" after the message that opened this Debug session")
        return out
    results = tool_results(session)
    ran = []
    for i, name, inp in tool_uses(session):
        if NO_EVIDENCE.match(name) or is_record_call(name, inp) or i not in results:
            continue
        if results[i][1] and NOT_RUN.match(results[i][0]):
            continue
        ran.append(squeeze("\n".join(strings_in(inp))))
    talk = before + session
    sent = [m for m in map(sent_by_person, talk) if m]
    picture = any(m[1] for m in sent) or any(map(sent_with_command, talk, talk[1:]))
    for i, r in rows_of(card).items():
        if r.get("run"):
            q = squeeze(r["run"])
            if len(q) < 6 or not any(q in c for c in ran):
                out.append(f"ledger row {i}: no call of this Debug session ran \"{q[:80]}\"")
        elif r.get("person"):
            if not any(says(m[0], r["person"], 4) for m in sent):
                out.append(f"ledger row {i}: the person did not send \"{squeeze(r['person'])[:80]}\"")
        elif r.get("picture") and not picture:
            out.append(f"ledger row {i}: the person sent no picture in this conversation")
    return out


def look(entries):
    """(open, problems) of the last Debug session: not open means nothing to check."""
    results = tool_results(entries)
    start, card, card_at = None, None, None
    for n, e in enumerate(entries):
        if is_load(e) and start is None:
            start, card, card_at = n, None, None
        if start is None:
            continue
        for i, name, inp in tool_uses([e]):
            if not (SHELL.match(name) and RECORD_RUN.search(str(inp.get("command", "")))) or i not in results:
                continue
            # a command that only names the script, or a run that failed, prints no record
            found = RECORD_LINE.findall(results[i][0])
            try:
                card, card_at = _d(json.loads(found[-1])), n
            except (IndexError, ValueError):
                continue
            if card.get("state") in ("cause-found", "ended-by-person") \
                    and not check(card, entries[start:n + 1], entries[:start]):
                start = None
                break
    if start is None:
        return False, []
    if card is None:
        return True, ["no debug record was written in this Debug session"]
    problems = check(card, entries[start:], entries[:start])
    later = [name for i, name, inp in tool_uses(entries[card_at + 1:])
             if not (NO_EVIDENCE.match(name) or LOOKS.match(name) or is_record_call(name, inp))]
    if later:
        problems.append(f"{len(later)} call(s) ran after the last debug record: add what they showed to the ledger")
    return True, problems


# ---- the record -------------------------------------------------------------------------------

def record_main(argv):
    """Print a debug record as one line, which the gate reads from the transcript.

      --input <file>            the record as JSON (its shape is in the skill)
      --ended-by-person <words> the person said stop or changed the subject: their own words
    """
    ap = argparse.ArgumentParser(prog=RECORDER)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--input")
    g.add_argument("--ended-by-person")
    a = ap.parse_args(argv)
    if a.ended_by_person is not None:
        card = {"state": "ended-by-person", "personSaid": a.ended_by_person}
    else:
        with open(a.input, encoding="utf-8-sig") as fh:
            card = json.load(fh)
        if not isinstance(card, dict):
            print(f"{RECORDER}: the input is not a JSON object", file=sys.stderr)
            return 2
    # ASCII only: a Windows console code page cannot damage it on the way to the transcript
    line = json.dumps(card, separators=(",", ":"))
    if len(line) > MAX_RECORD:
        print(f"{RECORDER}: the record is {len(line)} characters, more than {MAX_RECORD}: shorten the texts", file=sys.stderr)
        return 2
    print(f"debug record: {line}")
    for p in check_shape(card):
        print("the gate will refuse: " + p.encode("ascii", "backslashreplace").decode())
    return 0


# ---- the hook ---------------------------------------------------------------------------------

def state_path():
    return os.environ.get("DEBUG_MANTRA_GATE_STATE") or os.path.join(tempfile.gettempdir(), "debug-mantra", "gate-state.json")


def bump(session, marker):
    """Count one more block for this (session, typed prompt); see my-work-gate.py's bump."""
    path = state_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        with open(path, encoding="utf-8") as fh:
            state = _d(json.load(fh))
    except (OSError, ValueError):
        state = {}
    now, key = time.time(), f"{session}|{marker}"
    kept = {k: v for k, v in state.items()
            if isinstance(v, dict) and isinstance(v.get("t"), (int, float)) and now - v["t"] <= DAY
            and (k == key or k.split("|", 1)[0] != str(session))}
    n = _d(kept.get(key)).get("n", 0) + 1
    kept[key] = {"n": n, "t": now}
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(kept, fh)
    os.replace(tmp, path)
    return n


def gate(payload):
    transcript = payload.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return None
    with open(transcript, "rb") as fh:
        if not LOADED.search(fh.read()):
            return None
    entries = read_entries(transcript)
    is_open, problems = look(entries)
    if not is_open or not problems:
        return None
    first = next((e for e in reversed(entries) if is_typed(e)), {})
    if bump(payload.get("session_id", ""), first.get("uuid") or first.get("timestamp") or "") > MAX_BLOCKS:
        return {"systemMessage": f"{TAG}: ended after three blocks; the four debugging steps are not all shown: "
                                 + "; ".join(problems)}
    return {"decision": "block",
            "reason": f"{TAG}: the four steps are not all done - " + "; ".join(problems)
                      + ". Do what is missing, really run it, write the record again with "
                        "debug_mantra_record.py --input <file>, correct your answer, then end the turn. A bug you "
                        "cannot reproduce: state unproven, and do not say that the cause is found. The person said "
                        "stop or changed the subject: --ended-by-person \"<their words>\"."}


# ---- install ----------------------------------------------------------------------------------

def user_entry():
    return {"hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\debug-mantra-gate.py"',
        "timeout": 30,
    }]}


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
        backup = path + ".bak-debug-mantra-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    stop = settings.setdefault("hooks", {}).setdefault("Stop", [])
    # drop every older entry of this gate, keep other hooks that share its entry, add one
    for entry in stop:
        entry["hooks"] = [h for h in entry.get("hooks") or [] if HOOK_NAME not in str(h.get("command", ""))]
    stop[:] = [e for e in stop if e["hooks"]] + [user_entry()]
    tmp = path + ".tmp-debug-mantra-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"debug-mantra gate installed in {hooks_dir}; one Stop entry in {path}. Restart Claude Code.")
    return 0


def main(argv):
    if "--install" in argv:
        return install(os.path.expanduser("~"))
    if argv and argv[0] == "--record":
        return record_main(argv[1:])
    try:
        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        out = gate(_d(payload))
    except Exception as e:  # never hold a session on a broken payload: warn only
        out = {"systemMessage": f"debug-mantra gate failed ({type(e).__name__}: {e}); the turn was not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
