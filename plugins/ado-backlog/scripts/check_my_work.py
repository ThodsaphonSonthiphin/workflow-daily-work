#!/usr/bin/env python
"""check_my_work.py - check the check record of a my-work run (ADR 0475, spec section 8).

  python check_my_work.py <day folder> [--transcript <path>]

Compares findings.json with raw/board.json of the same day folder and with the knowledge
base's current state and, given a transcript, that the knowledge base was read after the board
run. Prints one line per problem and exits 1, or prints "check record complete" and exits 0.
It also holds the one transcript parser; my-work-gate.py imports it, so the two cannot drift.
Standard library only (it runs as python -I).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime

KINDS = {"work-deadline", "reminder", "other-deadline"}
VERDICTS = {"cleared", "your-move", "still-blocked", "ask-owner", "yours", "not-marked"}
PICK_KINDS = ("ticket", "pr", "deadline", "none")
RULES = {1, 2, 3, 4, 5}
HEX = re.compile(r"[0-9a-f]{7,40}")


def _load(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def _time(text):
    """Parse a time; .NET writes 7 fractional digits, which fromisoformat of older Pythons refuses,
    so the fraction is cut to 6 digits (Task 5 ruling)."""
    try:
        s = re.sub(r"(\.\d{6})\d+", r"\1", str(text).replace("Z", "+00:00"))
        return datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def _is_date(text):
    try:
        date.fromisoformat(str(text)[:10])
        return True
    except (TypeError, ValueError):
        return False


def _slash(text):
    return str(text).replace("\\\\", "/").replace("\\", "/").lower()


# ---- the transcript (shape measured in Task 1; my-work-gate.py imports these) -------------

def read_entries(path):
    """Every JSON object line of a transcript, in order."""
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
    c = (entry.get("message") or {}).get("content")
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def is_typed(entry):
    """A prompt the person typed. Not a tool result, and not an isMeta entry: the feedback of
    a Stop hook block is a user entry with string content and isMeta true (Task 1 probe), and
    must not start a new turn."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    c = (entry.get("message") or {}).get("content")
    if isinstance(c, str):
        return True
    bl = blocks_of(entry)
    return bool(bl) and not any(b.get("type") == "tool_result" for b in bl)


def this_turn(entries):
    """(the entries from the last typed prompt on, that prompt's entry)."""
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
    """(id, name, input) of every tool_use block, in order."""
    return [(b.get("id"), b.get("name"), b.get("input") if isinstance(b.get("input"), dict) else {})
            for e in entries for b in blocks_of(e) if b.get("type") == "tool_use"]


def is_board_run(tool_input):
    cmd = str((tool_input or {}).get("command", ""))
    return "my-work.cs" in cmd and "--full" in cmd


def kb_read_after_board(transcript, folder):
    """True when a tool call after the last `my-work.cs --full` run names a path under the folder."""
    uses = tool_uses(read_entries(transcript))
    last = max((i for i, (_, _, inp) in enumerate(uses) if is_board_run(inp)), default=None)
    if last is None:
        return False
    want = _slash(folder).rstrip("/")
    return any(want in _slash(json.dumps(inp)) for _, _, inp in uses[last + 1:])


# ---- the knowledge base's state ---------------------------------------------------------

def kb_state(folder):
    """The folder's current state, read as my-work.cs reads it (Task 4): the last commit's full
    hash when it has .git, else the date (yyyy-MM-dd, local) of its newest file outside .git;
    None when it cannot be read or holds no file."""
    if os.path.isdir(os.path.join(folder, ".git")):
        try:
            r = subprocess.run(["git", "-C", folder, "log", "-1", "--format=%H"],
                               capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    newest = None
    try:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                m = os.path.getmtime(os.path.join(root, name))
                newest = m if newest is None or m > newest else newest
    except OSError:
        return None
    return None if newest is None else datetime.fromtimestamp(newest).date().isoformat()


def same_state(a, b):
    """Equal, or two hashes of which one is the start of the other (a short hash names the commit)."""
    a, b = str(a or "").lower(), str(b or "").lower()
    if not a or not b:
        return False
    return a == b or bool(HEX.fullmatch(a) and HEX.fullmatch(b) and (a.startswith(b) or b.startswith(a)))


def earlier_state(day):
    """The knowledge base state named by findings.prev.json, the check record of the day's run
    before (my-work.cs --full moves findings.json there, Task 5); None when there is none."""
    try:
        kb = _load(os.path.join(day, "findings.prev.json")).get("knowledgeBase") or {}
    except (OSError, ValueError, AttributeError):
        return None
    return (kb.get("commit") or kb.get("lastChange")) if isinstance(kb, dict) else None


def check(day, transcript=None):
    board_path = os.path.join(day, "raw", "board.json")
    findings_path = os.path.join(day, "findings.json")
    if not os.path.exists(board_path):
        return ["step 1: no raw/board.json in the day folder - run my-work.cs --full first"]
    if not os.path.exists(findings_path):
        return ["steps 2-4: no findings.json in the day folder - write the check record (my-work SKILL)"]
    board, f = _load(board_path), _load(findings_path)
    problems = []

    # step 1
    run, generated = _time(f.get("run")), _time(board.get("generatedAt"))
    if run is None:
        problems.append("step 1: findings.run is not a time")
    elif generated is not None and run < generated:
        problems.append("step 1: findings.json is older than the latest board run - update it from this board")

    # step 2
    bkb, fkb = board.get("knowledgeBase") or {}, f.get("knowledgeBase") or {}
    kb_on = bool(bkb.get("folder")) and not bkb.get("unavailable")
    if not kb_on:
        if not fkb.get("unavailable"):
            problems.append("step 2: the board has no knowledge base "
                            f"({bkb.get('unavailable')}); findings.knowledgeBase.unavailable must say why")
    else:
        # spec section 8 step 2: the folder's CURRENT state, not the one the board recorded
        current = kb_state(bkb["folder"])
        recorded = fkb.get("commit") or fkb.get("lastChange")
        if current is None:
            problems.append(f"step 2: the knowledge base folder {bkb['folder']} cannot be read now")
        elif not same_state(recorded, current):
            problems.append(f"step 2: findings name knowledge base state {recorded}, the folder is now at "
                            f"{current} - read the pages that changed")
        elif fkb.get("reused"):
            # only the run before can be evidence: the agent writes readings.jsonl itself (ADR 0475)
            if not same_state(earlier_state(day), current):
                problems.append("step 2: findings say reused, but findings.prev.json (the run before today) "
                                f"does not name knowledge base state {current} - read the knowledge base")
        elif transcript is not None and not kb_read_after_board(transcript, bkb["folder"]):
            problems.append("step 2: no read under the knowledge base folder after the board run in this turn")

    # step 3
    revs = {t.get("id"): t.get("rev") for t in board.get("tickets") or []}
    items = f.get("items")
    if not isinstance(items, list):
        problems.append("step 3: findings.items is not a list")
        items = []
    for it in items:
        kind, what = it.get("kind"), it.get("what", "?")
        if kind not in KINDS:
            problems.append(f"step 3: '{what}' has kind {kind!r} (one of {sorted(KINDS)})")
            continue
        if kind == "work-deadline":
            t = it.get("ticket")
            if t is None and not it.get("draft"):
                problems.append(f"step 3: work deadline '{what}' has no ticket and no draft")
            elif t is not None and t not in revs:
                problems.append(f"step 3: work deadline '{what}' names #{t}, which is not on the board")
        if kb_on:
            src = it.get("source")
            if not src or not os.path.exists(os.path.join(bkb["folder"], src)):
                problems.append(f"step 3: '{what}' cites {src!r}, not a file in the knowledge base")
            if not _is_date(it.get("sourceDate")):
                problems.append(f"step 3: '{what}' has no sourceDate")

    # step 4
    pick_ids, waiting_ids, blocked = set(), set(), {}
    for p in board.get("projects") or []:
        pick_ids |= {r["id"] for r in p.get("pickUp") or []}
        waiting_ids |= {r["id"] for r in p.get("waitingForReview") or []}
        for r in p.get("blocked") or []:
            blocked[r["id"]] = revs.get(r["id"])
    gh_repos = (board.get("github") or {}).get("repos") or []
    waiting_on_me = {(r.get("name"), n) for r in gh_repos for n in r.get("waitingOnMe") or []}
    mine = {(r.get("name"), n) for r in gh_repos for n in r.get("mine") or []}
    rows = {b.get("ticket"): b for b in f.get("blocks") or []}
    for tid, rev in sorted(blocked.items()):
        b = rows.get(tid)
        if b is None:
            problems.append(f"step 4: blocked ticket #{tid} has no verdict in findings.blocks")
        elif rev is not None and b.get("rev") != rev:
            problems.append(f"step 4: the verdict of #{tid} is for revision {b.get('rev')}, the board has {rev}")
        elif b.get("verdict") not in VERDICTS:
            problems.append(f"step 4: #{tid} has verdict {b.get('verdict')!r} (one of {sorted(VERDICTS)})")
    # the pick, by the rules of spec section 6
    pick = f.get("pick") or {}
    kind, rule = pick.get("kind"), pick.get("rule")
    if kind == "ticket":
        if pick.get("id") not in pick_ids | waiting_ids:
            problems.append(f"step 4: the pick #{pick.get('id')} is not in Pick up next or Waiting for review")
    elif kind == "pr":
        key = (pick.get("repo"), pick.get("number"))
        if not ((rule == 2 and key in waiting_on_me) or (rule == 3 and key in mine)):
            problems.append(f"step 4: the pick PR {key[0]}#{key[1]} is neither waiting on you (rule 2) "
                            "nor yours (rule 3)")
    elif kind == "deadline":
        i = pick.get("item")
        it = items[i] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(items) else None
        if not (isinstance(it, dict) and it.get("kind") == "work-deadline"
                and it.get("ticket") is None and it.get("draft")):
            problems.append(f"step 4: the pick names items[{i}], which is not a work deadline with no ticket "
                            "and a draft")
        elif rule != 1:
            problems.append(f"step 4: a deadline pick is rule 1, not {rule!r}")
    elif kind == "none":
        if pick_ids or waiting_on_me:
            problems.append("step 4: the pick is none, but there is pick-up work or a review waiting on you")
    else:
        problems.append(f"step 4: pick.kind is {kind!r} (one of {', '.join(PICK_KINDS)})")
    if kind in ("ticket", "pr", "deadline") and rule not in RULES:
        problems.append(f"step 4: the pick's rule is {rule!r} (1-5, spec section 6)")
    if not str(pick.get("reason", "")).strip():
        problems.append("step 4: the pick has no reason")
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("day")
    ap.add_argument("--transcript")
    a = ap.parse_args(argv)
    problems = check(a.day, a.transcript)
    for p in problems:
        print(p)
    if not problems:
        print("check record complete")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
