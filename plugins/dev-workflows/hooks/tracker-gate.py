#!/usr/bin/env python
"""
tracker-gate.py - dev-workflows PreToolUse hook (ADRs 0454-0462).

Stops a tracker create run until the ticket's plan is complete:
  - a direct create (REST POST/PATCH to _apis/wit/workitems/$<type> by an HTTP
    client command, az boards work-item create, gh issue create, or an MCP create
    tool) is denied: items are created only through create-backlog.cs /
    create_github_issues.py (ADR 0456);
  - a real create-backlog.cs / create_github_issues.py run is checked (ADR 0457):
    1. the Task table of each ticket exists and every line is complete,
    2. no open or claimed Decision ticket names the ticket,
    3. every item key is named in the table.
    4. when the ticket's own Tasks are created: the table names the enabling work
       (an En-n line) or says `En: none`, and its `## Tasks` table says what every
       Task comes after, with no unknown key and no cycle (ADRs 0493, 0495, 0496).
  - a change to an existing ticket goes only through update-ticket.cs: a direct update
    command is denied, a real update-ticket.cs run answers "ask" and its reason lists the
    operations of the input file (ADR 0476).
Only tracker projects with a folder in the runbook home are guarded; a create whose
tracker project cannot be told is denied (ADR 0462).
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
from urllib.parse import unquote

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
# The same URL with its organization and project (dev.azure.com or visualstudio.com).
ADO_URL = re.compile(
    r"(?:dev\.azure\.com/(?P<org>[^/\s\"'`]+)|(?P<org2>[^./\s\"'`]+)\.visualstudio\.com)"
    r"/(?P<proj>[^/\s\"'`]+)/_apis/wit/workitems/`?(?:\$|%24)[A-Za-z]", re.I)
# An HTTP client counts only as a command word (ADR 0462); in PowerShell it also
# starts after "=" ($r = Invoke-RestMethod ...).
HTTP_CLIENT = re.compile(
    r"(?:^|[;&|(){}\n=]|\b(?:do|then|else|elif)\b|\bcmd(?:\.exe)?\s+/c)\s*" + AT
    + ENV_PREFIX + LAUNCH_PREFIX
    + r"(?:curl(?:\.exe)?|Invoke-RestMethod|Invoke-WebRequest|irm|iwr|az(?:\.exe)?\s+rest)\b",
    re.I)
# A Python command that sends the request itself (python - <<EOF ... requests.patch(...)).
PY_LAUNCH = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX + r"(?:python[\w.]*|py(?:\.exe)?)[\"']?(?=\s)",
    re.I)
PY_HTTP = re.compile(r"\b(?:requests|httpx|urllib)\b")

ADO_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX + r"dotnet(?:\.exe)?[\"']?\s+run\b"
    + SEGMENT + r"create-backlog\.cs", re.I)
GH_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX
    + r"(?:python[\w.]*|py(?:\.exe)?|uv\s+run)[\"']?(?=\s)"
    + SEGMENT + r"create_github_issues\.py", re.I)
ADO_INPUT = re.compile(r"create-backlog\.cs[\"']?\s+(?:--\s+)?" + ARG, re.I)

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
# --input, --input=<path>, or an argparse abbreviation (--i, --in, --inp, --inpu).
GH_INPUT = re.compile(r"--i(?:n(?:p(?:u(?:t)?)?)?)?(?:=|\s+)" + ARG)
# The target of a direct create (ADR 0462).
GH_REPO_FLAG = re.compile(r"(?:^|\s)(?:--repo|-R)(?:=|\s+)" + ARG)
AZ_ORG_FLAG = re.compile(r"(?:^|\s)--org(?:anization)?(?:=|\s+)" + ARG)
AZ_PROJECT_FLAG = re.compile(r"(?:^|\s)(?:--project|-p)(?:=|\s+)" + ARG)
HELP_FLAG = re.compile(r"(?:^|\s)(?:--help|-h)(?=\s|$)")
ORG_URL = re.compile(
    r"^(?:https?://)?(?:dev\.azure\.com/([^/\s]+)|([^./\s]+)\.visualstudio\.com)", re.I)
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


def assigned(command, name, before=None, shell=None):
    """Last value the command assigns to env var `name` (bash or PowerShell), or None.

    An assignment that starts in quoted text, a comment or a heredoc body is only named
    there (echo "AZDO_DRY_RUN=true"), so it does not count.
    """
    text = command if before is None else command[:before]
    spans = quiet_spans(command, shell)
    rx = re.compile(r"\b" + re.escape(name) + r"\s*=\s*" + ARG)
    values = [first_group(m) for m in rx.finditer(text) if not _quiet(spans, m.start())]
    return values[-1] if values else None


# The escape character inside double quotes, by shell; None (unknown) takes both.
ESCAPES = {"bash": "\\", "powershell": "`"}
# Where a word starts, so a "#" there starts a comment (not a#b, ${#a}, $#).
WORD_BREAK = " \t\r\n;&|"


def quiet_spans(command, shell=None):
    """(start, end) spans of the command where a command cannot start.

    Heredoc and here-string bodies, the inside of each quoted string (it may span lines),
    and each comment: a "#" at the start of a word, to the end of its line. The scan runs
    on a copy with the here-strings (their delimiters too) and heredoc bodies blanked, so
    their quote characters pair with nothing. In single quotes nothing is escaped; in
    double quotes the shell's escape character (bash: backslash, PowerShell: backtick,
    unknown: both) escapes the next character. A quote that never closes is not quiet.
    """
    spans, chars = [], list(command)
    for m in HEREDOC.finditer(command):
        spans.append((m.start(3), m.end(3)))
        chars[m.start(3):m.end()] = [c if c == "\n" else " " for c in command[m.start(3):m.end()]]
    for m in HERESTRING.finditer(command):
        spans.append((m.start(2), m.end(2)))
        chars[m.start():m.end()] = [c if c == "\n" else " " for c in command[m.start():m.end()]]
    text, esc = "".join(chars), ESCAPES.get(shell, "\\`")
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if c == '"' and text[j] in esc else 1
            if j < n:
                spans.append((i + 1, j))
                i = j
        elif c == "#" and (i == 0 or text[i - 1] in WORD_BREAK):
            j = text.find("\n", i)
            j = n if j < 0 else j
            spans.append((i, j))
            i = j - 1
        i += 1
    return spans


def _quiet(spans, pos):
    return any(a <= pos < b for a, b in spans)


def _segment_end(command, start, spans):
    """Where the shell segment that goes on at `start` ends (a separator outside quotes)."""
    pos = start
    while True:
        m = SEGMENT_END.search(command, pos)
        if not m:
            return len(command)
        if not _quiet(spans, m.start()):
            return m.start()
        pos = m.end()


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


def _rest_create(command, spans):
    """A work item create URL sent by an HTTP client command (the URL may be anywhere,
    quoted or in a variable), or by a Python command that names an HTTP library."""
    if not WORKITEM_CREATE_URL.search(command):
        return False
    return bool(_loud(HTTP_CLIENT, command, spans)
                or (_loud(PY_LAUNCH, command, spans) and PY_HTTP.search(command)))


def classify(command, shell=None):
    """List the tracker create runs in a command.

    [] - not a create; [("direct", None)] - a direct create command;
    else one ("ado", input_path) / ("gh", input_path) per real run.
    A create or run whose command word lies in quoted text, a comment or a heredoc /
    here-string body only names it (quiet_spans). `shell` is "bash", "powershell" or
    None (unknown): it picks the escape character inside double quotes.
    """
    if direct_targets(command, shell):
        return [("direct", None)]
    return create_runs(command, shell)


def create_runs(command, shell=None, spans=None):
    """One ("ado", input_path) / ("gh", input_path) per real create run in the command.

    create-backlog.cs dry-runs unless AZDO_DRY_RUN is "false"; the variable can come
    from outside the command, so without an explicit "true" set in the same command
    before the run, the run may be real and is checked. AZDO_PRINT_PATCH "true" prints
    and exits with no network call. create_github_issues.py requires --input
    (argparse), so a command with no --input flag (--help, py_compile, a linter) creates
    nothing and is not a run (ADR 0462).
    """
    if spans is None:
        spans = quiet_spans(command, shell)
    runs = []
    for m in _loud(ADO_RUN, command, spans):
        # The script name starts the last len("create-backlog.cs") characters of the match.
        script = m.end() - len("create-backlog.cs")
        if any((assigned(command, v, before=script, shell=shell) or "").lower() == "true"
               for v in ("AZDO_DRY_RUN", "AZDO_PRINT_PATCH")):
            continue
        im = ADO_INPUT.match(command, script)
        runs.append(("ado", first_group(im) if im else None))
    for m in _loud(GH_RUN, command, spans):
        # Search for --input only up to the end of the same shell segment.
        im = GH_INPUT.search(command[m.end():_segment_end(command, m.end(), spans)])
        if im:
            runs.append(("gh", first_group(im)))
    return runs


def _known(value):
    """A literal name: a non-empty string with no shell variable or expression in it."""
    return isinstance(value, str) and value.strip() != "" and not any(c in value for c in "$({`")


def _gh_target(segment):
    m = GH_REPO_FLAG.search(segment)
    value = first_group(m) if m else None
    if not _known(value):
        return None
    parts = [p for p in value.strip("/").split("/") if p]
    return ("gh", parts[-2], parts[-1]) if len(parts) >= 2 else None


def _az_target(segment):
    org_m, proj_m = AZ_ORG_FLAG.search(segment), AZ_PROJECT_FLAG.search(segment)
    if not org_m or not proj_m:
        return None
    url = ORG_URL.match(first_group(org_m))
    org = (url.group(1) or url.group(2)) if url else None
    proj = first_group(proj_m)
    return ("ado", org, proj) if _known(org) and _known(proj) else None


def direct_targets(command, shell=None):
    """The tracker project of each direct create in the command, in command order:
    ("ado", org, project) / ("gh", owner, repo), or None when it cannot be told."""
    spans = quiet_spans(command, shell)
    found = []
    for kind, rx in (("ado", DIRECT_CREATE[0]), ("gh", DIRECT_CREATE[1])):
        for m in _loud(rx, command, spans):
            segment = command[m.end():_segment_end(command, m.end(), spans)]
            if HELP_FLAG.search(segment):
                continue  # prints the command's help, creates nothing
            found.append((m.start("at"), _gh_target(segment) if kind == "gh"
                          else _az_target(segment)))
    if _rest_create(command, spans):
        urls = {u.end(): u for u in ADO_URL.finditer(command)}
        for m in WORKITEM_CREATE_URL.finditer(command):
            u, target = urls.get(m.end()), None
            if u:
                org, proj = unquote(u.group("org") or u.group("org2")), unquote(u.group("proj"))
                target = ("ado", org, proj) if _known(org) and _known(proj) else None
            found.append((m.start(), target))
    return [t for _, t in sorted(found, key=lambda f: f[0])]


KEY = re.compile(r"`([^`]+)`")
TOUCHES = re.compile(r"\bTouches\b(.*?)(?=\n[ \t]*\n|\Z)", re.S)
# "#12", or a range "#194-#197" / "#194–#197" / "#194 - #197" / "#194-197".
TICKET_NUM = re.compile(r"#(\d+)(?:\s*[-–]\s*#?(\d+))?(?!\d)")
# A Waits on cell that waits on nothing.
EMPTY_WAITS = {"-", "—", "–", "none", "n/a"}
STATUS = re.compile(r"^status:[ \t]*[\"']?(\w+)", re.M)
MALFORMED = "malformed row:"
# The second table of a Task table file: one row per Task, with what it comes after.
TASKS_HEADING = re.compile(r"^##[ \t]+Tasks[ \t]*$", re.M)
NEXT_HEADING = re.compile(r"^#{1,2}[ \t]+\S", re.M)
EN_LINE = re.compile(r"^en-\d+$", re.I)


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
    text = text.replace("\r\n", "\n")
    m = TASKS_HEADING.search(text)
    if m:
        text = text[:m.start()]  # the `## Tasks` table is not a line table (ADR 0496)
    for raw in text.split("\n"):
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


def _is_en_none(line):
    """The line `En: none`: the ticket has no enabling work (ADR 0495)."""
    return re.sub(r"\s+", "", line).lower() == "en:none"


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
        if waits.strip() and waits.strip().lower() not in EMPTY_WAITS:
            if waits.startswith(MALFORMED):
                named = waits.strip()
            else:
                named = ", ".join(KEY.findall(waits) or [waits.strip()])
            out.append(f"{line} waits on {named}")
        if _task_keys(task):
            continue
        if _is_not_needed(task):
            if not _is_env(line) and not _is_en_none(line):
                out.append(f"{line}: 'not needed' is allowed only on an Env: line")
        else:
            out.append(f"{line} has no Task")
    return out


def parse_tasks_table(text):
    """Rows of the `## Tasks` table: (key, after cell), or None when the file has none.
    A row with no backticked key or fewer than 3 cells is (None, the row)."""
    text = text.replace("\r\n", "\n")
    m = TASKS_HEADING.search(text)
    if not m:
        return None
    rest = text[m.end():]
    nxt = NEXT_HEADING.search(rest)
    out = []
    for raw in (rest[:nxt.start()] if nxt else rest).split("\n"):
        s = raw.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells[0].lower() == "task" or _is_separator(cells):
            continue
        keys = KEY.findall(cells[0])
        out.append((keys[0], cells[2]) if keys and len(cells) >= 3 else (None, s))
    return out


def order_problems(text, rows):
    """Why the ticket's Tasks cannot be ordered yet; [] when they can (ADRs 0493, 0495,
    0496): the enabling work is named or said to be none, and every Task has a row in
    `## Tasks` that says what it comes after, with no unknown key and no cycle."""
    out = []
    if not any(_is_en_none(line) or (EN_LINE.match(line.strip()) and _task_keys(task))
               for line, task, _ in rows):
        out.append("the Task table has no En-n line and no `En: none` line: name the work "
                   "that must exist first, or say there is none (ADR 0495)")
    tasks = parse_tasks_table(text)
    if tasks is None:
        return out + ["the Task table file has no `## Tasks` table: every Task needs a row "
                      "that says what it comes after (ADR 0496)"]
    after, seen = {}, set()
    for key, cell in tasks:
        if key is None:
            out.append(f"{MALFORMED} {cell}")
            continue
        if key in seen:
            out.append(f"`{key}` has two rows in ## Tasks")
            continue
        seen.add(key)
        if not cell.strip():
            out.append(f"`{key}` has no After cell: write `-` when it comes after nothing")
        elif cell.strip().lower() in EMPTY_WAITS:
            after[key] = []
        elif not KEY.findall(cell):
            out.append(f"`{key}`: the After cell names no backticked key")
        else:
            after[key] = KEY.findall(cell)
    own = set()
    for line, task, _ in rows:
        if not _is_env(line):
            own |= set(_task_keys(task))
    all_keys = table_keys(rows)[0]
    out += [f"`{k}` has no row in ## Tasks" for k in sorted(own - seen)]
    out += [f"`{k}` in ## Tasks is named on no line" for k in sorted(seen - all_keys)]
    for key, befores in after.items():
        for b in befores:
            if b == key:
                out.append(f"`{key}` comes after itself")
            elif b not in seen:
                out.append(f"`{key}` comes after `{b}`, which has no row in ## Tasks")
    # a cycle: walk each Task's chain of After keys
    state = {}

    def walk(k, path):
        if state.get(k) == 2 or k not in after:
            return None
        if state.get(k) == 1:
            return path[path.index(k):] + [k]
        state[k] = 1
        for b in after[k]:
            if b != k:
                loop = walk(b, path + [k])
                if loop:
                    return loop
        state[k] = 2
        return None

    for k in list(after):
        loop = walk(k, [])
        if loop:
            out.append("the After cells form a cycle: " + " -> ".join(f"`{x}`" for x in loop))
            break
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


def _names(match, n):
    """A TICKET_NUM match names ticket n: the number itself, or a range that holds it."""
    a, b = int(match.group(1)), match.group(2)
    if b is None:
        return n == a
    b = int(b)
    return a <= n <= b if a <= b else n in (a, b)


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
            if any(_names(m, n) for m in TICKET_NUM.finditer(t.group(1))):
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
    return f"{kind}-{_slug(owner)}-{_slug(name)}"


def _slug(s):
    return re.sub(r"\s+", "-", str(s).strip()).lower()


NO_RUNBOOKS = ("no 'Runbooks:' line names an absolute folder, so the gate cannot find the "
               "Task table or tell which tracker projects it guards")


def runbook_home(cwd, home):
    """(the runbook home, None), or (None, why it cannot be used)."""
    runbooks, _ = config_line("Runbooks", cwd, home)
    if not runbooks or not os.path.isabs(runbooks):
        return None, NO_RUNBOOKS
    if not os.path.isdir(runbooks):
        return None, f"the runbook home {runbooks} (the 'Runbooks:' line) does not exist"
    return runbooks, None


def gated(runbooks, kind, owner, name):
    """The tracker project's folder when the runbook home holds it, else None (ADR 0462).

    owner None (an Azure DevOps MCP create names only the project) matches the
    project's folder under any organization.
    """
    if owner is None:
        pattern = os.path.join(glob.escape(runbooks), f"{kind}-*-{glob.escape(_slug(name))}")
        hits = sorted(p for p in glob.glob(pattern) if os.path.isdir(p))
        return os.path.basename(hits[0]) if hits else None
    folder = tracker_folder(kind, owner, name)
    return folder if os.path.isdir(os.path.join(runbooks, folder)) else None


NO_TICKET = ("the run names no ticket: give parent.id (GitHub: parent) or a source "
             "on every item (D-010)")


def _load_plan(input_path, cwd):
    path = input_path if os.path.isabs(input_path) else os.path.join(cwd, input_path)
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


PLAN_REASON = re.compile(r"#\d+: ")
PLAN_TAIL = (". Go back to the plan stage: give every Task table line a Task, close its "
             "Decision tickets, name the enabling work and what each Task comes after, then "
             "run again.")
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
    runbooks, problem = runbook_home(cwd, home)
    if problem:
        return [problem]
    if gated(runbooks, kind, owner, name) is None:
        return []  # the runbook home does not guard this tracker project (ADR 0462)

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
        if any(not has_source for _, _, has_source in items):
            # the ticket's own Tasks are created: they must be orderable first
            reasons += [f"#{n}: {p}" for p in order_problems(text, rows)]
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


SHELLS = {"Bash": "bash", "PowerShell": "powershell"}
# MCP tools that create tracker items: GitHub (create_issue, issue_write with method
# create) and Azure DevOps (wit_create_work_item, wit_add_child_work_items).
MCP_OPS = "create_issue|issue_write|wit_create_work_item|wit_add_child_work_items"
MCP_CREATE = re.compile(r"mcp__.+__(" + MCP_OPS + r")")
MATCHER = "Bash|PowerShell|mcp__.*__(" + MCP_OPS + ")"
DIRECT_HEAD = ("Tracker gate (ADR 0456, ADR 0462): tracker items are created only through "
               "ado-create-work-items or github-create-issues (create-backlog.cs / "
               "create_github_issues.py), so the plan can be checked first - ")
UNKNOWN_TARGET = ("the gate cannot tell which tracker project the create writes to: name it "
                  "(gh: --repo <owner>/<repo>; az: --org <url> and --project <name>; REST: the "
                  "full https://dev.azure.com/<org>/<project>/ URL; MCP: owner and repo, or "
                  "project), so it can be checked against the runbook home")


def mcp_target(op, tool_input):
    """The tracker project of an MCP create: ("gh", owner, repo) / ("ado", None, project),
    None when it cannot be told, False when the call creates nothing (issue_write update)."""
    if not isinstance(tool_input, dict):
        return None
    if op == "issue_write" and str(tool_input.get("method") or "create").lower() != "create":
        return False
    if op in ("create_issue", "issue_write"):
        owner, repo = tool_input.get("owner"), tool_input.get("repo")
        return ("gh", owner, repo) if _known(owner) and _known(repo) else None
    project = tool_input.get("project")
    return ("ado", None, project) if _known(project) else None


def direct_reason(targets, cwd, home):
    """The deny reason for direct creates, or None when none of them is guarded."""
    runbooks, problem = runbook_home(cwd, home)
    if problem:
        return DIRECT_HEAD + problem + "."
    folders = sorted({f for f in (gated(runbooks, *t) for t in targets if t) if f})
    parts = [f"it writes to {', '.join(folders)}, which the runbook home guards"] if folders else []
    if any(t is None for t in targets):
        parts.append(UNKNOWN_TARGET)
    return DIRECT_HEAD + "; ".join(parts) + "." if parts else None


def gate(payload, home):
    """The deny reason for one PreToolUse payload, or None to let it go on."""
    tool = payload.get("tool_name")
    cwd = payload.get("cwd") or os.getcwd()
    mcp = MCP_CREATE.fullmatch(tool) if isinstance(tool, str) else None
    if mcp:
        target = mcp_target(mcp.group(1), payload.get("tool_input"))
        return None if target is False else direct_reason([target], cwd, home)
    if tool not in SHELLS:
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        # a Bash / PowerShell payload with no command is a broken delivery (ADR 0458)
        raise ValueError("the payload has no tool_input.command")
    shell = SHELLS[tool]
    targets = direct_targets(command, shell)
    if targets:
        reason = direct_reason(targets, cwd, home)
        if reason:
            return reason
    runs = create_runs(command, shell)
    if not runs:
        return None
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
    return {"matcher": MATCHER, "hooks": [{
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
