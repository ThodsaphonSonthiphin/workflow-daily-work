#!/usr/bin/env python
"""
my-work-gate.py - ado-backlog Stop hook (ADR 0475).

On a turn that ran `my-work.cs --full`, the turn may end only when the check record
(findings.json in the day folder the run printed) passes check_my_work.py. A failed check
answers {"decision": "block", "reason": ...}; after three blocks in one turn it lets the turn
end with a warning (D-021). A turn with no --full run is not checked; a transcript without the
bytes `my-work.cs` is not even parsed. A --full run that printed no `day folder:` line is checked
against today's board.json written in this turn under the temp folder; with none, it warns and
does not block.

The transcript is read by check_my_work's parser (one parser for the checker and the gate).
Without check_my_work.py beside the hook or in ../scripts the gate cannot read the turn: it
warns (systemMessage) and does not block. Once the turn is known to hold a --full run, a
checker that crashes counts as a failed check.

Standard library only: it runs as `python -I`.
  (no argument)  the hook: reads the Stop payload on stdin
  --install      copies this file and check_my_work.py to ~/.claude/hooks/ and registers
                 one Stop entry in ~/.claude/settings.json (the home is the user profile
                 folder: tests point USERPROFILE / HOME at a temp folder)
Environment: MY_WORK_GATE_STATE names the block-count file (tests); default
<temp>/my-work/gate-state.json.
"""
import datetime
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = "my-work-gate.py"
CHECKER = "check_my_work.py"
MAX_BLOCKS = 3
DAY = 24 * 3600
NO_DAY_LINE = ("my-work gate: the --full run printed no day folder line (the board run failed or its output "
               "was cut); the turn was not checked.")
DAY_LINE = re.compile(r"day folder: ([^\r\n]+)")
DAY_FIELD = re.compile(r'"dayFolder":\s*"((?:[^"\\]|\\.)*)"')


def checker_dir():
    """Beside the hook (~/.claude/hooks, after --install) or ../scripts (the plugin)."""
    for d in (HERE, os.path.normpath(os.path.join(HERE, "..", "scripts"))):
        if os.path.exists(os.path.join(d, CHECKER)):
            return d
    raise FileNotFoundError(f"{CHECKER} is not beside the hook or in ../scripts")


def load_checker():
    # python -I keeps the script's folder and PYTHONPATH off sys.path; an explicit insert works.
    d = checker_dir()
    if d not in sys.path:
        sys.path.insert(0, d)
    import check_my_work
    return check_my_work


def full_run(cmw, turn):
    """(ran, day folder or None) for the last my-work.cs --full run of the turn."""
    ids = [i for i, _, inp in cmw.tool_uses(turn) if cmw.is_board_run(inp)]
    if not ids:
        return False, None
    day = None
    for e in turn:
        for b in cmw.blocks_of(e):
            if b.get("type") == "tool_result" and b.get("tool_use_id") == ids[-1]:
                text = cmw.text_of(b.get("content"))
                m = DAY_LINE.findall(text) or [json.loads('"' + x + '"') for x in DAY_FIELD.findall(text)]
                if m:
                    day = m[-1].strip()
    return True, day


def state_path():
    return (os.environ.get("MY_WORK_GATE_STATE")
            or os.path.join(tempfile.gettempdir(), "my-work", "gate-state.json"))


def bump(session, marker):
    """Count one more block for this (session, typed prompt). The state is a map of
    key -> {"n": count, "t": time}; a write drops this session's older prompts and any key
    older than a day, and goes through a temp file and os.replace."""
    path = state_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
        if not isinstance(state, dict):
            state = {}
    except (OSError, ValueError):
        state = {}                        # unreadable: empty, for our own key
    now = time.time()
    key = f"{session}|{marker}"
    kept = {}
    for k, v in state.items():
        if not isinstance(v, dict) or not isinstance(v.get("t"), (int, float)):
            continue
        if k != key and k.split("|", 1)[0] == str(session):
            continue                      # this session's older prompt
        if now - v["t"] > DAY:
            continue
        kept[k] = v
    n = (kept.get(key) or {}).get("n", 0) + 1
    kept[key] = {"n": n, "t": now}
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(kept, fh)
    os.replace(tmp, path)
    return n


def board_of_this_turn(cmw, first):
    """The day folder of the newest <temp>/my-work/*/<today>/raw/board.json written after the
    turn's first entry (the temp folder my-work.cs writes under by default); None when there is
    none or the entry has no time."""
    since = cmw._time(first.get("timestamp"))
    if since is None or since.tzinfo is None:
        return None
    today = datetime.date.today().isoformat()
    found = []
    for bj in glob.glob(os.path.join(tempfile.gettempdir(), "my-work", "*", today, "raw", "board.json")):
        try:
            m = os.path.getmtime(bj)
        except OSError:
            continue
        if m > since.timestamp():
            found.append((m, os.path.dirname(os.path.dirname(bj))))
    return max(found)[1] if found else None


def gate(payload):
    transcript = payload.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return None
    with open(transcript, "rb") as fh:  # fast path: no my-work.cs anywhere, no board run to check
        if b"my-work.cs" not in fh.read():
            return None
    cmw = load_checker()      # missing: main() turns the error into a warning, never a block
    turn, first = cmw.this_turn(cmw.read_entries(transcript))
    ran, day = full_run(cmw, turn)
    if not ran:
        return None
    day = day or board_of_this_turn(cmw, first)
    if not day:     # AZDO_ORG unset, an expired token, no ticket, or the output was cut: warn only
        return {"systemMessage": NO_DAY_LINE}
    try:
        problems = cmw.check(day, transcript)
    except Exception as e:  # a broken checker counts as a failed check
        problems = [f"the check could not run ({type(e).__name__}: {e})"]
    if not problems:
        return None
    marker = first.get("uuid") or first.get("timestamp") or ""
    if bump(payload.get("session_id", ""), marker) > MAX_BLOCKS:
        return {"systemMessage": "my-work gate (ADR 0475, D-021): ended after three blocks; still missing: "
                                 + "; ".join(problems)}
    return {"decision": "block",
            "reason": "my-work gate (ADR 0475): the check record is not complete - " + "; ".join(problems)
                      + ". Do the missing steps of the my-work SKILL, update findings.json in the day folder, "
                        "then end the turn."}


def user_entry():
    return {"hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\my-work-gate.py"',
        "timeout": 60,
    }]}


def is_gate_hook(h):
    return HOOK_NAME in str(h.get("command", ""))


def is_gate_entry(entry):
    return any(is_gate_hook(h) for h in entry.get("hooks") or [])


def install(home):
    # the same copy / backup / merge / replace steps as tracker-gate.py's install (another plugin):
    # kept as a copy, as sharing it would need a module both plugins ship
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    for name, src in ((HOOK_NAME, os.path.abspath(__file__)),
                      (CHECKER, os.path.join(checker_dir(), CHECKER))):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)
    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-my-work-gate"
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
        first["hooks"] = hooks            # only the gate's own hook is replaced; the rest stay
        for i in reversed(found[1:]):     # duplicates collapse; other hooks of their groups stay
            rest = [h for h in stop[i]["hooks"] if not is_gate_hook(h)]
            if rest:
                stop[i]["hooks"] = rest
            else:
                del stop[i]
    else:
        stop.append(user_entry())
    tmp = path + ".tmp-my-work-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"my-work gate installed in {hooks_dir}; one Stop entry in {path}. Restart Claude Code.")
    return 0


def main(argv):
    if "--install" in argv:
        return install(os.path.expanduser("~"))
    try:
        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        out = gate(payload if isinstance(payload, dict) else {})
    except Exception as e:  # never hold a session on a broken payload: warn only
        out = {"systemMessage": f"my-work gate failed ({type(e).__name__}: {e}); the turn was not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
