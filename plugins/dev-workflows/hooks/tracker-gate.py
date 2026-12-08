#!/usr/bin/env python
"""
tracker-gate.py - dev-workflows PreToolUse hook (ADRs 0454-0461).

Stops a tracker create run until the ticket's plan is complete:
  - a direct create command (REST POST/PATCH to _apis/wit/workitems/$<type>,
    az boards work-item create, gh issue create) is denied: items are created
    only through create-backlog.cs / create_github_issues.py (ADR 0456);
  - a real create-backlog.cs / create_github_issues.py run is checked (ADR 0457):
    1. the Task table of each ticket exists and every line is complete,
    2. no open or claimed Decision ticket names the ticket,
    3. every item key is named in the table.
  - a change to an existing ticket goes only through update-ticket.cs: a direct update
    command is denied, a real update-ticket.cs run answers "ask" and its reason lists the
    operations of the input file (ADR 0476).
Any failed check denies with the reason; any error denies too (fail closed,
ADR 0458). A command that is none of these exits 0 with no output, so the
normal permission flow runs (the hook never answers "allow"; it answers "ask" only
for update-ticket.cs).

Standard library only: it runs as `python -I`.

Modes:
  (no argument)  the hook: reads the PreToolUse payload on stdin
  --install      copies this file to ~/.claude/hooks/ and registers it once
                 in ~/.claude/settings.json (ADR 0459)
"""

import glob
import json
import os
import re
import shutil
import sys

# One shell argument: double-quoted, single-quoted, or bare.
ARG = r"""(?:"([^"]+)"|'([^']+)'|([^\s"'`;|]+))"""

# A command starts at the text start, after a separator or a block keyword, or after
# `cmd /c`, so a grep that only mentions a create is not one.
CMD_START = r"(?:^|[;&|(){}\n]|\b(?:do|then|else|elif)\b|\bcmd(?:\.exe)?\s+/c)\s*"
# Where the command word itself starts (after the separator): the point checked
# against the quiet spans, so a heredoc body's first line is quiet too.
AT = r"(?P<at>)"
# Bash prefix assignments before the launcher, e.g. AZDO_DRY_RUN=false dotnet run ...
ENV_PREFIX = r"(?:[A-Za-z_]\w*=\S*\s+)*"
# An optional quote and path before the launcher name, e.g. "C:/Python312/python.exe".
LAUNCH_PREFIX = r"[\"']?(?:[^\s\"';&|]*[\\/])?"
# The text between the launcher and the script name: no separator, but a PowerShell
# backtick line continuation is allowed.
SEGMENT = r"(?:[^;&|\n]|`\n)*?"
DIRECT_CREATE = [
    re.compile(CMD_START + AT + r"az(?:\.exe)?\s+boards\s+work-item\s+create\b", re.I),
    re.compile(CMD_START + AT + r"gh(?:\.exe)?\s+issue\s+create\b", re.I),
]
WORKITEM_CREATE_URL = re.compile(r"_apis/wit/workitems/`?(?:\$|%24)[A-Za-z]", re.I)
HTTP_CLIENT = re.compile(
    r"\b(?:curl|Invoke-RestMethod|Invoke-WebRequest|irm|iwr|az\s+rest|requests\.|urllib|httpx)",
    re.I)

ADO_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX + r"dotnet(?:\.exe)?[\"']?\s+run\b"
    + SEGMENT + r"create-backlog\.cs", re.I)
GH_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX
    + r"(?:python[\w.]*|py(?:\.exe)?|uv\s+run)[\"']?(?=\s)"
    + SEGMENT + r"create_github_issues\.py", re.I)
ADO_INPUT = re.compile(r"create-backlog\.cs[\"']?\s+(?:--\s+)?" + ARG, re.I)
GH_INPUT = re.compile(r"--input\s+" + ARG)

# ADR 0476: an existing ticket is changed only through update-ticket.cs, and its real run asks the person.
UPDATE_NAME = re.compile(r"update-ticket\.cs", re.I)
UPDATE_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX + r"dotnet(?:\.exe)?[\"']?\s+run\b"
    + SEGMENT + r"update-ticket\.cs", re.I)
DRY_NAME = re.compile(r"AZDO_DRY_RUN", re.I)
# The two plain dry forms: the run segment's own prefix, or an earlier top-level segment.
DRY_PREFIX = re.compile(
    CMD_START + AT + r"AZDO_DRY_RUN=[\"']?true[\"']?\s+" + ENV_PREFIX + LAUNCH_PREFIX
    + r"dotnet(?:\.exe)?[\"']?\s+run\b" + SEGMENT + r"update-ticket\.cs", re.I)
DRY_SEGMENT = re.compile(
    CMD_START + AT + r"(?:\$env:AZDO_DRY_RUN\s*=\s*[\"']?true[\"']?|export\s+AZDO_DRY_RUN=[\"']?true[\"']?)"
    r"[ \t]*(?:;|&&|\n)", re.I)
CHANGE_DIR = re.compile(CMD_START + AT + r"(?:cd|chdir|Set-Location|sl|Push-Location|pushd)\b", re.I)
_TYPES = (r"(?:Task|Bug|Epic|Feature|User|Product|Issue|Test|Impediment|Risk|Change|Code|Shared|"
          r"Feedback|Requirement|Review)")
# a work item path part that is not a create type name (those are the create gate's)
WORKITEM_URL = re.compile(r"_apis/wit/workitems/(?!`?(?:\$|%24)" + _TYPES + r"\b)", re.I)
BATCH_URL = re.compile(r"_apis/wit/`?(?:\$|%24)batch", re.I)
COMMENTS_URL = re.compile(r"_apis/wit/workitems/\d+/comments", re.I)
_VERB = r"['\"]?(?:%s)\b"
_METHOD_KEY = r"(?:-Method|--method|--request|--http-method|-X|\bMethod)"
CHANGE_METHOD = re.compile(_METHOD_KEY + r"\s*[:=\s]\s*" + _VERB % "patch|delete"
                           + r"|\.(?:patch|delete)\(", re.I)
NONGET_METHOD = re.compile(_METHOD_KEY + r"\s*[:=\s]\s*" + _VERB % "post|put|patch|delete"
                           + r"|\.(?:post|put|patch|delete)\(|\s(?:-d|--data(?:-raw|-binary)?)\s", re.I)
POST_METHOD = re.compile(_METHOD_KEY + r"\s*[:=\s]\s*" + _VERB % "post"
                         + r"|\.post\(|\s(?:-d|--data(?:-raw|-binary)?)\s", re.I)
URI_VAR = re.compile(r"(?:-Uri|--uri|--url|-Url)[\s:=]+['\"]?(\$\w+)|\bUri\s*=\s*(\$\w+)", re.I)
DIRECT_UPDATE = [
    re.compile(CMD_START + AT + r"az(?:\.cmd|\.exe)?\s+boards\s+work-item\s+(?:update|delete|relation\s+(?:add|remove))\b", re.I),
]
# the same az commands inside a quoted shell -c / -Command argument
QUOTED_AZ_UPDATE = re.compile(
    r"(?:-c|-Command|/c)\s+[\"']\s*az(?:\.cmd|\.exe)?\s+boards\s+work-item\s+(?:update|delete|relation\s+(?:add|remove))\b", re.I)
DEVOPS_INVOKE = re.compile(r"\baz(?:\.cmd|\.exe)?\s+devops\s+invoke\b", re.I)
UPDATE_DENY = ("Tracker gate (ADR 0476): an existing ticket is changed only through update-ticket.cs "
               "(ado-backlog), so the person sees the change and says yes first. Run it with "
               "AZDO_DRY_RUN=true to show the change, then for real once the person said yes.")
UPDATE_ASK = ("Tracker gate (ADR 0476): update-ticket.cs may write to the tracker. Approve only if you "
              "said yes to these changes in this conversation.")
# The input file: the first argument after update-ticket.cs (and an optional --).
UPDATE_INPUT = re.compile(r"update-ticket\.cs[\"']?\s+(?:--\s+)?" + ARG, re.I)
# The end of the current shell segment: a separator, or a newline (LF or CRLF) not
# continued by a backtick.
SEGMENT_END = re.compile(r"[;&|]|(?<!`)(?<!`\r)\n")

# Text where a command cannot start (ADR 0456): a bash heredoc body (<<EOF, <<'EOF',
# <<-EOF), a PowerShell here-string (@' ... '@, @" ... "@), a quoted string that opens
# and closes on one line.
HEREDOC = re.compile(
    r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*\r?(?=\n|$|\))", re.S)
HERESTRING = re.compile(r"@(['\"])[ \t]*\r?\n(.*?)\r?\n\1@", re.S)


def first_group(match):
    """The one alternative of ARG that matched."""
    return next(g for g in match.groups() if g is not None)


def assigned(command, name, before=None):
    """Last value the command assigns to env var `name` (bash or PowerShell), or None."""
    text = command if before is None else command[:before]
    rx = re.compile(r"\b" + re.escape(name) + r"\s*=\s*" + ARG)
    values = [first_group(m) for m in rx.finditer(text)]
    return values[-1] if values else None


def quiet_spans(command):
    """(start, end) spans of the command where a command cannot start.

    Heredoc and here-string bodies, and the inside of each quoted string that opens and
    closes on one line. The quote scan runs on a copy with the here-strings (their
    delimiters too) and heredoc bodies blanked, so their quote characters pair with
    nothing. In single quotes nothing is escaped; in double quotes a backslash (bash)
    or a backtick (PowerShell) escapes the next character.
    """
    spans, chars = [], list(command)
    for m in HEREDOC.finditer(command):
        spans.append((m.start(3), m.end(3)))
        chars[m.start(3):m.end()] = [c if c == "\n" else " " for c in command[m.start(3):m.end()]]
    for m in HERESTRING.finditer(command):
        spans.append((m.start(2), m.end(2)))
        chars[m.start():m.end()] = [c if c == "\n" else " " for c in command[m.start():m.end()]]
    pos = 0
    for line in "".join(chars).split("\n"):
        i = 0
        while i < len(line):
            q = line[i]
            if q in "\"'":
                j = i + 1
                while j < len(line) and line[j] != q:
                    j += 2 if q == '"' and line[j] in "\\`" else 1
                if j < len(line):
                    spans.append((pos + i + 1, pos + j))
                    i = j
            i += 1
        pos += len(line) + 1
    return spans


def _loud(rx, command, spans):
    """Matches of rx whose command word starts outside every quiet span."""
    out, pos = [], 0
    while True:
        m = rx.search(command, pos)
        if not m:
            return out
        if any(a <= m.start("at") < b for a, b in spans):
            pos = m.start() + 1
            continue
        out.append(m)
        pos = m.end()


def classify(command):
    """List the tracker create runs in a command.

    [] - not a create; [("direct", None)] - a direct create command;
    else one ("ado", input_path) / ("gh", input_path) per real run.
    create-backlog.cs dry-runs unless AZDO_DRY_RUN is "false"; the variable can come
    from outside the command, so without an explicit "true" set in the same command
    before the run, the run may be real and is checked.
    A create or run whose command word lies in quoted text or a heredoc / here-string
    body only names it (quiet_spans); a work item create URL with an HTTP client is
    direct wherever it is quoted.
    """
    spans = quiet_spans(command)
    if any(_loud(rx, command, spans) for rx in DIRECT_CREATE) or (
            WORKITEM_CREATE_URL.search(command) and HTTP_CLIENT.search(command)):
        return [("direct", None)]
    runs = []
    for m in _loud(ADO_RUN, command, spans):
        # The script name starts the last len("create-backlog.cs") characters of the match.
        script = m.end() - len("create-backlog.cs")
        dry = assigned(command, "AZDO_DRY_RUN", before=script)
        if dry is not None and dry.lower() == "true":
            continue
        im = ADO_INPUT.match(command, script)
        runs.append(("ado", first_group(im) if im else None))
    for m in _loud(GH_RUN, command, spans):
        # Search for --input only up to the end of the same shell segment.
        end = SEGMENT_END.search(command, m.end())
        rest = command[m.end():end.start()] if end else command[m.end():]
        im = GH_INPUT.search(rest)
        runs.append(("gh", first_group(im) if im else None))
    return runs


KEY = re.compile(r"`([^`]+)`")
TOUCHES = re.compile(r"\bTouches\b(.*?)(?=\n[ \t]*\n|\Z)", re.S)
TICKET_NUM = re.compile(r"#(\d+)(?!\d)")
STATUS = re.compile(r"^status:[ \t]*[\"']?(\w+)", re.M)
MALFORMED = "malformed row:"


def read_text(path):
    """The file's text (UTF-8, CRLF made LF), or None when it cannot be read."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            return fh.read().replace("\r\n", "\n")
    except OSError:
        return None


def _read_required(path):
    """The file's text (UTF-8, CRLF made LF); an unreadable file raises OSError."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read().replace("\r\n", "\n")


def _is_separator(cells):
    return bool(cells[0]) and "-" in cells[0] and all(set(c) <= set("-: ") for c in cells)


def parse_task_table(text):
    """Rows of the Task table: (line, task cell, waits-on cell). Spec section 2.

    A data row with fewer than 4 cells, or an empty Line cell, is kept as a malformed
    row so table_problems reports it instead of dropping it.
    """
    rows = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        s = raw.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells[0].lower() == "line" or _is_separator(cells):
            continue
        if len(cells) < 4 or not cells[0]:
            rows.append((cells[0] or "?", "", MALFORMED + " " + s))
            continue
        rows.append((cells[0], cells[2], cells[3]))
    return rows


def _is_env(line):
    return line.lower().startswith("env:")


def _is_not_needed(task):
    return task.strip().strip("`").strip().lower() == "not needed"


def _task_keys(task):
    """Backticked keys of a Task cell; a `not needed` marker is not a key."""
    return [k for k in KEY.findall(task) if k.strip().lower() != "not needed"]


def table_problems(rows):
    """Why the table is not complete; [] when every line names a Task and waits on nothing."""
    if not rows:
        return ["the Task table has no lines"]
    out = []
    for line, task, waits in rows:
        if waits.strip():
            if waits.startswith(MALFORMED):
                named = waits.strip()
            else:
                named = ", ".join(KEY.findall(waits) or [waits.strip()])
            out.append(f"{line} waits on {named}")
        if _task_keys(task):
            continue
        if _is_not_needed(task):
            if not _is_env(line):
                out.append(f"{line}: 'not needed' is allowed only on an Env: line")
        else:
            out.append(f"{line} has no Task")
    return out


def table_keys(rows):
    """(keys named on any line, keys named on Env: lines)."""
    all_keys, env_keys = set(), set()
    for line, task, _ in rows:
        keys = set(_task_keys(task))
        all_keys |= keys
        if _is_env(line):
            env_keys |= keys
    return all_keys, env_keys


def open_decisions(ticket_files, n):
    """Keys of Decision tickets not closed whose Touches paragraph names #n.

    An unreadable ticket file raises OSError (fail closed); a missing status, or any
    status other than "closed", counts as open.
    """
    out = []
    for path in sorted(ticket_files):
        text = _read_required(path)
        m = STATUS.search(text)
        if m and m.group(1).lower() == "closed":
            continue
        for t in TOUCHES.finditer(text):
            if str(n) in TICKET_NUM.findall(t.group(1)):
                out.append(os.path.splitext(os.path.basename(path))[0])
                break
    return out


def config_line(name, cwd, home):
    """Value of a `<name>: <folder>` line and the folder of the file it is in.

    The project's CLAUDE.md / AGENTS.md (cwd and its parents) first, else the
    user's ~/.claude/CLAUDE.md (folder None). The project's line wins.
    """
    rx = re.compile(r"^[ \t]*" + re.escape(name) + r":[ \t]*(\S[^\n]*?)[ \t]*$", re.M)
    d = os.path.abspath(cwd)
    while True:
        for fn in ("CLAUDE.md", "AGENTS.md"):
            text = read_text(os.path.join(d, fn))
            m = rx.search(text) if text else None
            if m:
                return m.group(1), d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    text = read_text(os.path.join(home, ".claude", "CLAUDE.md"))
    m = rx.search(text) if text else None
    return (m.group(1), None) if m else (None, None)


def ticket_files(maps_value, maps_base, cwd, folder):
    """Every Decision ticket file of the tracker project's maps (work-map's Map home rule)."""
    # glob.escape keeps the literal parts (a folder such as "proj [old]") from being
    # read as wildcards; only the "*" parts below stay wildcards.
    if maps_value and os.path.isabs(maps_value):
        pattern = os.path.join(glob.escape(maps_value), glob.escape(folder),
                               "decision-map", "*", "tickets", "*.md")
    else:
        base = maps_base or cwd
        rel = maps_value or os.path.join("docs", "decision-map")
        pattern = os.path.join(glob.escape(base), glob.escape(rel), "*", "tickets", "*.md")
    return sorted(glob.glob(pattern))


def tracker_folder(kind, owner, name):
    """ado-<org>-<project> / gh-<owner>-<repo>, lowercase, spaces made '-'."""
    if kind not in ("ado", "gh"):
        raise ValueError(f"unknown tracker kind: {kind!r}")

    def slug(s):
        return re.sub(r"\s+", "-", str(s).strip()).lower()
    return f"{kind}-{slug(owner)}-{slug(name)}"


NO_TICKET = ("the run names no ticket: give parent.id (GitHub: parent) or a source "
             "on every item (D-010)")


def _load_plan(input_path, cwd):
    path = input_path if os.path.isabs(input_path) else os.path.join(cwd, input_path)
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


PLAN_REASON = re.compile(r"#\d+: ")
PLAN_TAIL = (". Go back to the plan stage: give every Task table line a Task and close its "
             "Decision tickets, then run again.")
RUN_TAIL = ". Fix the create run's input or command, then run again."


def check_run(kind, input_path, command, cwd, home):
    """Reasons to deny one create run; [] when it may go on (ADR 0457)."""
    if not input_path:
        return ["cannot find the run's input file in the command"]
    try:
        plan = _load_plan(input_path, cwd)
    except (OSError, ValueError) as e:
        return [f"cannot read the input file {input_path}: {e}"]

    # the same order the create script uses: command, then environment, then input
    if kind == "ado":
        owner = (assigned(command, "AZDO_ORG") or os.environ.get("AZDO_ORG")
                 or plan.get("org"))
        name = (assigned(command, "AZDO_PROJECT") or os.environ.get("AZDO_PROJECT")
                or plan.get("project"))
        p = plan.get("parent")
        parent_id = p.get("id") if isinstance(p, dict) and "fields" not in p else None
    else:
        owner = (assigned(command, "GH_OWNER") or os.environ.get("GH_OWNER")
                 or plan.get("owner"))
        name = (assigned(command, "GH_REPO") or os.environ.get("GH_REPO")
                or plan.get("repo"))
        p = plan.get("parent")
        parent_id = p if isinstance(p, int) and not isinstance(p, bool) else None
    if not owner or not name:
        return ["cannot tell the tracker project: set org and project "
                "(GitHub: owner and repo) in the input file"]
    folder = tracker_folder(kind, owner, name)

    tickets = {}  # ticket number -> [(key, type, has_source)]
    for it in plan.get("items") or []:
        src = it.get("source")
        key = str(it.get("key", ""))
        typ = str(it.get("type", "")) if kind == "ado" else "Task"
        if isinstance(src, int) and not isinstance(src, bool):
            tickets.setdefault(src, []).append((key, typ, True))
        elif isinstance(parent_id, int):
            tickets.setdefault(parent_id, []).append((key, typ, False))
        else:
            return [NO_TICKET]
    if not tickets:
        return ["the run has no items"]

    runbooks, _ = config_line("Runbooks", cwd, home)
    if not runbooks or not os.path.isabs(runbooks):
        return ["no 'Runbooks:' line names an absolute folder, so the Task table cannot be found"]
    maps, maps_base = config_line("Decision maps", cwd, home)
    files = ticket_files(maps, maps_base, cwd, folder)

    reasons = []
    for n, items in sorted(tickets.items()):
        still_open = open_decisions(files, n)
        if still_open:
            reasons.append(f"#{n}: Decision tickets still open: {', '.join(still_open)}")
        table = os.path.join(runbooks, folder, "task-tables", f"{kind}-{n}.md")
        text = read_text(table)
        if text is None:
            reasons.append(f"#{n}: no Task table at {table}")
            continue
        rows = parse_task_table(text)
        reasons += [f"#{n}: {p}" for p in table_problems(rows)]
        all_keys, env_keys = table_keys(rows)
        for key, typ, has_source in items:
            if not has_source:
                if key not in all_keys:
                    reasons.append(f"#{n}: item {key} is not named in the Task table")
            elif typ.lower() == "task":
                if key not in env_keys:
                    reasons.append(f"#{n}: item {key} is not named on an Env: line")
            elif not env_keys:
                reasons.append(f"#{n}: no Env: line names a Task, so the Environment "
                               f"Story {key} is not planned (D-011)")
    return reasons


def gate(payload, home):
    """The deny reason for one PreToolUse payload, or None to let it go on."""
    if payload.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        # a Bash / PowerShell payload with no command is a broken delivery (ADR 0458)
        raise ValueError("the payload has no tool_input.command")
    cwd = payload.get("cwd") or os.getcwd()
    runs = classify(command)
    if not runs:
        return None
    if runs[0][0] == "direct":
        return ("Tracker gate (ADR 0456): tracker items are created only through "
                "ado-create-work-items or github-create-issues (create-backlog.cs / "
                "create_github_issues.py), so the plan can be checked first.")
    reasons = []
    for kind, input_path in runs:
        reasons += check_run(kind, input_path, command, cwd, home)
    if not reasons:
        return None
    if any(PLAN_REASON.match(r) for r in reasons):
        head, tail = "nothing was created - the plan is not complete. ", PLAN_TAIL
    else:
        head, tail = "nothing was created. ", RUN_TAIL
    return "Tracker gate (ADR 0457): " + head + "; ".join(reasons) + tail


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))


def update_operations(input_path, cwd):
    """'<op> #<ticket>' for each operation of update-ticket.cs's input file; [] when the file
    cannot be read (best effort: the ask then falls back to the fixed text)."""
    if not input_path:
        return []
    try:
        plan = _load_plan(input_path, cwd or os.getcwd())
    except (OSError, ValueError, RecursionError):
        return []
    ops = plan.get("operations") if isinstance(plan, dict) else None
    return [f"{o.get('op')} #{o.get('ticket')}" for o in ops if isinstance(o, dict)] if isinstance(ops, list) else []


def _segments(command, spans):
    """(start, end) of each shell segment: split at ; & | and newlines outside quotes and
    outside an @{...} hashtable, so a splat's keys stay together."""
    out, start, depth = [], 0, 0
    for i, ch in enumerate(command):
        if any(a <= i < b for a, b in spans):
            continue
        if ch == "{" and i and command[i - 1] == "@":
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
        elif ch in ";&|\n" and not depth:
            out.append((start, i))
            start = i + 1
    out.append((start, len(command)))
    return out


# a segment whose command word is git (a commit message may describe the very request the gate
# denies); quoted text in general is NOT skipped: a quoted -Uri is the normal form of a real call
GIT_SEGMENT = re.compile(r"\s*(?:\w+=\S*\s+)*[\"']?git(?:\.exe)?[\"']?(?:\s|$)", re.I)


def _direct_update(command, spans):
    segs = [command[a:b] for a, b in _segments(command, spans)]
    for seg in segs:
        if GIT_SEGMENT.match(seg):
            continue
        if COMMENTS_URL.search(seg) and POST_METHOD.search(seg):
            return True
        if CHANGE_METHOD.search(seg):
            if WORKITEM_URL.search(seg):
                return True
            for m in URI_VAR.finditer(seg):
                var = m.group(1) or m.group(2)
                assign = re.compile(re.escape(var) + r"\s*=")
                if any(assign.search(o) and WORKITEM_URL.search(o) for o in segs):
                    return True
        if BATCH_URL.search(seg) and NONGET_METHOD.search(seg):
            return True
        if (DEVOPS_INVOKE.search(seg) and re.search(r"--area\s+wit\b", seg, re.I)
                and re.search(r"--http-method\s+['\"]?(?!get\b)\w", seg, re.I)):
            return True
    return False


def update_verdict(command, cwd=None):
    """('deny', reason) for a direct change to an existing ticket, ('ask', reason) for any
    command that runs update-ticket.cs unless it is plainly a dry run (the reason lists its
    operations), else None. Lean toward asking: a wrong ask costs one prompt."""
    spans = quiet_spans(command)
    if (any(_loud(rx, command, spans) for rx in DIRECT_UPDATE) or QUOTED_AZ_UPDATE.search(command)
            or _direct_update(command, spans)):
        return ("deny", UPDATE_DENY)
    if not (UPDATE_NAME.search(command) and re.search(r"\bdotnet\b", command, re.I)):
        return None
    if len(UPDATE_NAME.findall(command)) == 1 and len(DRY_NAME.findall(command)) == 1:
        if _loud(DRY_PREFIX, command, spans):
            return None
        name_at = UPDATE_NAME.search(command).start()
        if _loud(UPDATE_RUN, command, spans) and any(
                m.end() <= name_at for m in _loud(DRY_SEGMENT, command, spans)):
            return None
    im = UPDATE_INPUT.search(command)
    path = first_group(im) if im else None
    if path:
        base = os.path.basename(path.replace("\\", "/"))
        others = [command[x:y] for x, y in _segments(command, spans)
                  if not UPDATE_NAME.search(command[x:y])]
        if _loud(CHANGE_DIR, command, spans) or any(base in o for o in others):
            return ("ask", UPDATE_ASK + " Warning: the operations file is written or the folder "
                    "changes in the same command: read it before you answer.")
    ops = update_operations(path, cwd)
    if not ops:
        return ("ask", UPDATE_ASK)
    full = os.path.abspath(path if os.path.isabs(path) else os.path.join(cwd or os.getcwd(), path))
    return ("ask", UPDATE_ASK + " Operations: " + "; ".join(ops) + ". Input file read: " + full + ".")


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))


HOOK_NAME = "tracker-gate.py"


def user_entry():
    """The PreToolUse entry --install writes to ~/.claude/settings.json (ADR 0459)."""
    return {"matcher": "Bash|PowerShell", "hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\tracker-gate.py"',
        "timeout": 30,
        "onFailure": "block",
    }]}


def _is_gate_hook(hook):
    return HOOK_NAME in str(hook.get("command", ""))


def is_gate_entry(entry):
    return any(_is_gate_hook(h) for h in entry.get("hooks") or [])


def install(home):
    """Copy this file to ~/.claude/hooks/ and register it once in ~/.claude/settings.json."""
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    src, dest = os.path.abspath(__file__), os.path.join(hooks_dir, HOOK_NAME)
    if not (os.path.exists(dest) and os.path.samefile(src, dest)):
        shutil.copyfile(src, dest)

    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-tracker-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    pre = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
    found = [i for i, e in enumerate(pre) if is_gate_entry(e)]
    if found:
        first = pre[found[0]]
        if all(_is_gate_hook(h) for h in first["hooks"]):
            pre[found[0]] = user_entry()
        else:
            # other hooks share the entry: replace only the gate hook, keep the rest
            gate_hook, hooks = user_entry()["hooks"][0], []
            for h in first["hooks"]:
                if not _is_gate_hook(h):
                    hooks.append(h)
                elif gate_hook not in hooks:
                    hooks.append(gate_hook)
            first["hooks"] = hooks
        # duplicates collapse: later gate hooks go, other hooks of their entries stay
        for i in reversed(found[1:]):
            rest = [h for h in pre[i]["hooks"] if not _is_gate_hook(h)]
            if rest:
                pre[i]["hooks"] = rest
            else:
                del pre[i]
    else:
        pre.append(user_entry())
    tmp = path + ".tmp-tracker-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"tracker gate installed: {dest}; one PreToolUse entry in {path}. "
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
        verdict = None
        if not reason and payload.get("tool_name") in ("Bash", "PowerShell"):
            verdict = update_verdict(payload["tool_input"]["command"], payload.get("cwd") or os.getcwd())
    except Exception as e:  # fail closed (ADR 0458)
        reason, verdict = (f"Tracker gate: the gate script failed ({type(e).__name__}: {e}), "
                           "so the command is stopped (fail closed, ADR 0458)."), None
    if reason:
        deny(reason)
    elif verdict:
        decide(*verdict)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
