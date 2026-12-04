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
Any failed check denies with the reason; any error denies too (fail closed,
ADR 0458). A command that is none of these exits 0 with no output, so the
normal permission flow runs (the hook never answers "allow").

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
# Bash prefix assignments before the launcher, e.g. AZDO_DRY_RUN=false dotnet run ...
ENV_PREFIX = r"(?:[A-Za-z_]\w*=\S*\s+)*"
# An optional quote and path before the launcher name, e.g. "C:/Python312/python.exe".
LAUNCH_PREFIX = r"[\"']?(?:[^\s\"';&|]*[\\/])?"
# The text between the launcher and the script name: no separator, but a PowerShell
# backtick line continuation is allowed.
SEGMENT = r"(?:[^;&|\n]|`\n)*?"
DIRECT_CREATE = [
    re.compile(CMD_START + r"az(?:\.exe)?\s+boards\s+work-item\s+create\b", re.I),
    re.compile(CMD_START + r"gh(?:\.exe)?\s+issue\s+create\b", re.I),
]
WORKITEM_CREATE_URL = re.compile(r"_apis/wit/workitems/`?(?:\$|%24)[A-Za-z]", re.I)
HTTP_CLIENT = re.compile(
    r"\b(?:curl|Invoke-RestMethod|Invoke-WebRequest|irm|iwr|az\s+rest|requests\.|urllib|httpx)",
    re.I)

ADO_RUN = re.compile(
    CMD_START + ENV_PREFIX + LAUNCH_PREFIX + r"dotnet(?:\.exe)?[\"']?\s+run\b"
    + SEGMENT + r"create-backlog\.cs", re.I)
GH_RUN = re.compile(
    CMD_START + ENV_PREFIX + LAUNCH_PREFIX
    + r"(?:python[\w.]*|py(?:\.exe)?|uv\s+run)[\"']?(?=\s)"
    + SEGMENT + r"create_github_issues\.py", re.I)
ADO_INPUT = re.compile(r"create-backlog\.cs[\"']?\s+(?:--\s+)?" + ARG, re.I)
GH_INPUT = re.compile(r"--input\s+" + ARG)
# The end of the current shell segment: a separator, or a newline not continued by a backtick.
SEGMENT_END = re.compile(r"[;&|]|(?<!`)\n")


def first_group(match):
    """The one alternative of ARG that matched."""
    return next(g for g in match.groups() if g is not None)


def assigned(command, name, before=None):
    """Last value the command assigns to env var `name` (bash or PowerShell), or None."""
    text = command if before is None else command[:before]
    rx = re.compile(r"\b" + re.escape(name) + r"\s*=\s*" + ARG)
    values = [first_group(m) for m in rx.finditer(text)]
    return values[-1] if values else None


def classify(command):
    """List the tracker create runs in a command.

    [] - not a create; [("direct", None)] - a direct create command;
    else one ("ado", input_path) / ("gh", input_path) per real run.
    create-backlog.cs dry-runs unless AZDO_DRY_RUN is "false"; the variable can come
    from outside the command, so without an explicit "true" set in the same command
    before the run, the run may be real and is checked.
    """
    if any(rx.search(command) for rx in DIRECT_CREATE) or (
            WORKITEM_CREATE_URL.search(command) and HTTP_CLIENT.search(command)):
        return [("direct", None)]
    runs = []
    for m in ADO_RUN.finditer(command):
        # The script name starts the last len("create-backlog.cs") characters of the match.
        script = m.end() - len("create-backlog.cs")
        dry = assigned(command, "AZDO_DRY_RUN", before=script)
        if dry is not None and dry.lower() == "true":
            continue
        im = ADO_INPUT.match(command, script)
        runs.append(("ado", first_group(im) if im else None))
    for m in GH_RUN.finditer(command):
        # Search for --input only up to the end of the same shell segment.
        end = SEGMENT_END.search(command, m.end())
        rest = command[m.end():end.start()] if end else command[m.end():]
        im = GH_INPUT.search(rest)
        runs.append(("gh", first_group(im) if im else None))
    return runs
