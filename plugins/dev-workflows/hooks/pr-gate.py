#!/usr/bin/env python
"""
pr-gate.py - dev-workflows hook for pull requests (ADRs 0481, 0482).

PreToolUse (Bash, PowerShell, and the MCP tools that create or edit a pull request):
  - `gh pr create`, and a `gh pr edit` that changes the title or the body, is checked:
      1. the description comes from a file (--body-file): no --fill, no --body, no --web;
      2. the title and the description carry no AI attribution (ADR 0481);
      3. no keyword that changes a ticket's State stands before AB#<id> / #<id> (D-029);
      4. the required parts are there (D-028);
      5. create only: the branch on the remote is this clone's branch (the pull request is
         opened from the remote's copy), and the base's tip on the remote is an ancestor
         of it, so the branch is neither behind its base nor in conflict with it (D-030);
      6. open-pr's PR check record exists for this head commit, holds no blocker the skill
         declared, and its title, description and base are the ones the command sends
         (D-031, D-040);
      7. in a tracker project the Work item line names a ticket (D-041).
    A failed check denies with every reason. When all pass the hook answers "ask", so the
    harness asks the person (D-035).
  - a pull request created or retitled another way (an MCP tool, `gh api .../pulls`) is
    denied: the hook cannot read its description from a file. A gh pr command the hook
    cannot read (a value or argument held in a shell variable) is denied too.
  Any error denies (fail closed, ADR 0458). A command that is none of these exits 0 with
  no output. The hook never answers "allow".

No hook runs after the command: the read-back of the pull request is a step of the skill
(ADR 0481), and the footer a harness asks for is turned off at its source by Claude
Code's `attribution` setting (D-045).

Standard library only: it runs as `python -I`.

Modes:
  (no argument)  the hook: reads the payload on stdin
  --record       writes the PR check record (open-pr calls this; see record_main)
  --install      copies this file to ~/.claude/hooks/ and registers it once
                 in ~/.claude/settings.json (PreToolUse); an older install's
                 PostToolUse and Stop entries of this gate are removed
Environment: OPEN_PR_HOME names the record root (tests); default <temp>/open-pr.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HOOK_NAME = "pr-gate.py"
SHELLS = {"Bash": "bash", "PowerShell": "powershell"}
MCP_OPS = "create_pull_request|update_pull_request"
MCP_PR = re.compile(r"mcp__.+__(" + MCP_OPS + r")")
MATCHER = "Bash|PowerShell|mcp__.*__(" + MCP_OPS + ")"
HEAD = "PR gate (ADR 0482): "

# ---- where a command can start (the tracker gate's rules, ADR 0456) ----------------

CMD_START = r"(?:^|[;&|(){}\n`]|\b(?:do|then|else|elif)\b|\bcmd(?:\.exe)?\s+/c)\s*"
ENV_PREFIX = r"(?:[A-Za-z_]\w*=\S*\s+)*"
WRAPPERS = r"(?:(?:command|builtin|env|exec|nohup|time|winpty|sudo)\s+(?:-\S+\s+)*)*"
# a bare path, or a quoted one that may hold spaces ("C:\Program Files\GitHub CLI\gh.exe")
LAUNCH_PREFIX = r"(?:[\"'][^\"'\n]*[\\/]|[\"']?(?:[^\s\"';&|]*[\\/])?)"
GH = (CMD_START + r"(?P<at>)" + ENV_PREFIX + WRAPPERS + ENV_PREFIX + LAUNCH_PREFIX
      + r"gh(?:\.exe)?[\"']?\s+")
# gh accepts -R / --repo between `pr` and the verb: gh pr -R o/r create
GH_PR = re.compile(GH + r"pr(?:\s+(?:-R|--repo)(?:\s+|=)(?P<prerepo>\"[^\"]*\"|'[^']*'|\S+))?"
                   r"\s+(?P<verb>create|new|edit)\b", re.I)
GH_API = re.compile(GH + r"api\b", re.I)
# a command handed to another shell as a string: bash -lc "...", powershell -Command "..."
SHELL_C = re.compile(r"\b(?P<sh>bash|sh|zsh|dash|pwsh|powershell)(?:\.exe)?(?:\s+-{1,2}[\w-]+)*?"
                     r"\s+-(?:l?i?c|Command|command)\s+(?P<q>[\"'])(?P<body>.*?)(?P=q)", re.S | re.I)
# a command ends at ; & | or a newline - not a newline a backtick (PowerShell) or a
# backslash (bash) continues
SEGMENT_END = re.compile(r"[;&|]|(?<![`\\])(?<![`\\]\r)\n")
HEREDOC = re.compile(
    r"<<-?[ \t]*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*\r?(?=\n|$|\))", re.S)
HERESTRING = re.compile(r"@(['\"])[ \t]*\r?\n(.*?)\r?\n\1@", re.S)
ESCAPES = {"bash": "\\", "powershell": "`"}
WORD_BREAK = " \t\r\n;&|"


def quiet_spans(command, shell=None):
    """(start, end) spans where a command cannot start: heredoc and here-string bodies,
    the inside of each quoted string, each comment."""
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
    pos = start
    while True:
        m = SEGMENT_END.search(command, pos)
        if not m:
            return len(command)
        if not _quiet(spans, m.start()):
            return m.start()
        pos = m.end()


def _loud(rx, command, spans):
    out, pos = [], 0
    while True:
        m = rx.search(command, pos)
        if not m:
            return out
        if _quiet(spans, m.start("at")):
            pos = m.start() + 1
            continue
        out.append(m)
        pos = m.end()


CMD_VAR = re.compile(r"%[A-Za-z_]\w*%")


def tokens(text, shell=None):
    """The shell words of one command segment, as (text, quote, dynamic) triples: quote is
    the quote character the word starts with, or "" for a bare word; dynamic is True when
    the shell expands part of it ($var, $(...), a bash backtick, a PowerShell @splat), so
    the hook cannot know its value."""
    esc = ESCAPES.get(shell, "\\`")
    out, cur, quote, started, kind, dyn = [], [], "", False, "", False
    i, n = 0, len(text)

    def expands(j):
        c = text[j]
        if c == "$":
            return j + 1 < n and (text[j + 1].isalnum() or text[j + 1] in "_{(@*#?!$-")
        return c == "`" and shell == "bash"

    def word():
        w = "".join(cur)
        return (w, kind, dyn or (kind != "'" and bool(CMD_VAR.search(w))))

    while i < n:
        c = text[i]
        if quote:
            if c == quote:
                if quote == "'" and shell == "powershell" and i + 1 < n and text[i + 1] == "'":
                    cur.append("'")     # '' is one apostrophe inside PowerShell single quotes
                    i += 2
                    continue
                quote = ""
            elif quote == '"' and c == "`" and c in esc and i + 1 < n:
                i += 1
                cur.append(text[i])
            elif quote == '"' and c == "\\" and c in esc and i + 1 < n and text[i + 1] in '$`"\\\n':
                i += 1                  # in bash double quotes a backslash escapes only these,
                cur.append(text[i])     # so "C:\Users\x" keeps its backslashes
            else:
                if quote == '"' and expands(i):
                    dyn = True
                cur.append(c)
        elif c in "\"'":
            if not started:
                kind = c                # --body="x" stays the flag --body with the value x
            quote, started = c, True
        elif c in " \t\r\n":
            if started:
                out.append(word())
                cur, started, kind, dyn = [], False, "", False
        elif c in esc and i + 1 < n and text[i + 1] in "\r\n":
            i += 1                      # a line continuation
            if text[i] == "\r" and i + 1 < n and text[i + 1] == "\n":
                i += 1
        elif c in esc and i + 1 < n:
            i += 1
            cur.append(text[i])
            started = True
        else:
            if expands(i) or (c == "@" and shell == "powershell" and not started
                              and i + 1 < n and (text[i + 1].isalpha() or text[i + 1] == "_")):
                dyn = True
            cur.append(c)
            started = True
        i += 1
    if started:
        out.append(word())
    return out


# ---- the gh pr command ------------------------------------------------------------

VALUE_FLAGS = {
    "--title": "title", "-t": "title", "--body": "body", "-b": "body",
    "--body-file": "body_file", "-F": "body_file", "--base": "base", "-B": "base",
    "--head": "head", "-H": "head", "--repo": "repo", "-R": "repo",
}
OTHER_VALUE_FLAGS = {
    "--assignee", "-a", "--label", "-l", "--milestone", "-m", "--project", "-p",
    "--reviewer", "-r", "--template", "-T", "--recover", "--add-assignee", "--add-label",
    "--add-project", "--add-reviewer", "--remove-assignee", "--remove-label",
    "--remove-project", "--remove-reviewer", "--remove-milestone",
}
BOOL_FLAGS = {"--draft": "draft", "-d": "draft", "--web": "web", "-w": "web",
              "--fill": "fill", "-f": "fill", "--fill-first": "fill", "--fill-verbose": "fill"}


def parse_pr(words):
    """The flags of one `gh pr create|edit` segment: a dict of what was given, the list of
    positionals, and the names of values the hook cannot read (a shell variable). A quoted
    flag name ("--body") is the same flag to the shell, so it is read as one."""
    got, positional, unknown = {}, [], []
    i = 0
    while i < len(words):
        w, _, dyn = words[i]
        name, eq, inline = w.partition("=")
        if name in VALUE_FLAGS or name in OTHER_VALUE_FLAGS:
            if eq:
                value, vdyn = inline, dyn
            elif i + 1 < len(words):
                i += 1
                value, _, vdyn = words[i]
            else:
                value, vdyn = "", False
            if name in VALUE_FLAGS:
                got[VALUE_FLAGS[name]] = value
                if vdyn:
                    unknown.append(name)
        elif w in BOOL_FLAGS:
            got[BOOL_FLAGS[w]] = True
        elif w.startswith("-") and not dyn:
            pass                          # a flag with no value that the gate does not read
        else:
            positional.append(w)
            if dyn:                       # $args or @splat may hold --body ...
                unknown.append(f"the argument {w}")
        i += 1
    return got, positional, unknown


def _unquote(s):
    return s[1:-1] if s and len(s) > 1 and s[0] == s[-1] and s[0] in "\"'" else s


def nested(command, shell, spans):
    """(inner command, its shell) for each command string handed to another shell."""
    for m in SHELL_C.finditer(command):
        if not _quiet(spans, m.start()):
            yield m.group("body"), ("powershell" if m.group("sh").lower() in ("pwsh", "powershell")
                                    else "bash")


def pr_commands(command, shell=None, depth=0):
    """One (verb, flags, positionals, unknown) per gh pr create / edit in the command."""
    spans, out = quiet_spans(command, shell), []
    for m in _loud(GH_PR, command, spans):
        end = _segment_end(command, m.end(), spans)
        verb = "create" if m.group("verb").lower() in ("create", "new") else "edit"
        got, positional, unknown = parse_pr(tokens(command[m.end():end], shell))
        if m.group("prerepo") and "repo" not in got:
            got["repo"] = _unquote(m.group("prerepo"))
        out.append((verb, got, positional, unknown))
    if depth < 2:
        for inner, ishell in nested(command, shell, spans):
            out += pr_commands(inner, ishell, depth + 1)
    return out


PULLS_COLLECTION = re.compile(r"repos/[^/\s\"']+/[^/\s\"']+/pulls(?=[\"'\s?]|$)", re.I)
PULLS_ONE = re.compile(r"repos/[^/\s\"']+/[^/\s\"']+/pulls/\d+(?=[\"'\s?]|$)", re.I)
API_WRITE = re.compile(r"(?:^|\s)(?:-X|--method)[=\s]+[\"']?(?:POST|PATCH|PUT)\b"
                       r"|(?:^|\s)(?:-f|-F|--field|--raw-field|--input)(?:[=\s]|$)", re.I)
API_TEXT = re.compile(r"(?:-f|-F|--field|--raw-field)[=\s]+[\"']?(?:title|body)=|--input\b", re.I)


def direct_api(command, shell=None, depth=0):
    """True when a `gh api` call creates a pull request or rewrites its title or body."""
    spans = quiet_spans(command, shell)
    for m in _loud(GH_API, command, spans):
        seg = command[m.end():_segment_end(command, m.end(), spans)]
        if PULLS_COLLECTION.search(seg) and API_WRITE.search(seg):
            return True
        if PULLS_ONE.search(seg) and API_TEXT.search(seg):
            return True
    return depth < 2 and any(direct_api(inner, ishell, depth + 1)
                             for inner, ishell in nested(command, shell, spans))


# ---- the text checks (ADR 0481, D-028, D-029) -------------------------------------

# Attribution is a statement about who wrote the pull request, not a sentence about what
# an AI product does: "The reply is generated by the agent" and "Gemini extracts the
# fields" are product text. So the patterns match the shapes attribution takes - a footer
# line, a trailer, a label line, a sentence about the change itself, a tool's link.
_TOOLS = (r"claude|copilot(?!\s+studio)|chatgpt|openai|gpt-?[\w.]*|gemini|cursor|codex|aider|"
          r"devin|windsurf|an?\s+ai\b|ai\b|an?\s+llm\b|llm\b")
_MADE = r"generated|written|created|authored|produced|drafted|made|built|implemented|assisted"
_HELP = r"(?:(?:the\s+)?help\s+(?:of|from)\s+)?"
ATTRIBUTION = [
    (re.compile("\U0001F916"), "a robot emoji footer"),
    (re.compile(r"^[^\w\n]*(?:" + _MADE + r")\s+(?:with|by|using|via)\s+" + _HELP + r"\[?(?:"
                + _TOOLS + ")", re.I | re.M), 'a "Generated with <tool>" line'),
    (re.compile(r"^[ \t>]*(?:co-authored-by|assisted-by|generated-by|written-by)\s*:[^\n]*"
                r"(?:claude|copilot|chatgpt|openai|anthropic|gemini|cursor|codex|aider|devin|"
                r"\[bot\]|\bai\b|\bllm\b)", re.I | re.M), "a Co-Authored-By or Assisted-by line of a tool"),
    (re.compile(r"\b(?:this|the)\s+(?:pr|pull\s+request|change|changes|description|commit|commits|"
                r"code|patch|diff|fix|branch)\s+(?:was|were|is|are|has\s+been|have\s+been)\s+"
                r"(?:\w+\s+)?(?:" + _MADE + r")\s+(?:with|by|using|via)\s+" + _HELP + r"(?:"
                + _TOOLS + ")", re.I), '"this change was written by <tool>"'),
    (re.compile(r"^[^\w\n]*ai[- ](?:assisted|generated|written|authored)(?:\s+(?:change|changes|pr|"
                r"pull\s+request|code|commit|description|patch))?[^\w\n]*$", re.I | re.M),
     'an "AI-assisted" label'),
    (re.compile(r"claude\.com/claude-code|claude\.ai/code|noreply@anthropic\.com", re.I),
     "a link or address of an AI tool"),
]
# GitHub's closing keywords before an issue (its number or its URL), and the words Azure
# Boards reads before AB# (fix / fixes / fixed, a State name, a State category).
# "Not done: AB#1" and "won't fix #12" are not one.
_NOT = r"(?<!not )(?<!n't )(?<!n\u2019t )"
_CLOSE = r"fix|fixes|fixed|close|closes|closed|resolve|resolves|resolved"
STATE_KEYWORDS = [
    re.compile(_NOT + r"\b(" + _CLOSE + r")\b[:\s]+\[?((?:AB#|(?:[\w.-]+/[\w.-]+)?#)\d+)", re.I),
    re.compile(_NOT + r"\b(" + _CLOSE + r")\b[:\s]+<?(https?://github\.com/[\w.-]+/[\w.-]+/issues/\d+)",
               re.I),
    re.compile(_NOT + r"\b(done|completed|removed)\s+\[?(AB#\d+)", re.I),
]
REQUIRED_PARTS = [
    ("Work item", re.compile(r"work item", re.I)),
    ("Depends on:", re.compile(r"depends on\s*:", re.I)),
    ("Tests", re.compile(r"^\W{0,8}tests\b", re.I | re.M)),
    ("Not tested:", re.compile(r"not tested\s*:", re.I)),
    ("What needs your approval", re.compile(r"what needs your approval", re.I)),
]
# The ticket is read from the Work item line only: elsewhere #<n> is a pull request
# (Depends on: #124) or not a reference at all (#123456).
WORK_ITEM_LINE = re.compile(r"^[^\n]*\bwork item\b[^\n]*$", re.I | re.M)
AB_TICKET = re.compile(r"\bAB#\d+\b")
GH_TICKET = re.compile(r"(?<![\w&])(?:[\w.-]+/[\w.-]+)?#\d+\b|github\.com/[\w.-]+/[\w.-]+/issues/\d+")


def work_item_ticket(body, folder):
    """True when the Work item line names a ticket of the tracker the folder is for:
    #<n> for gh-*, AB#<n> for ado-*."""
    m = WORK_ITEM_LINE.search(body or "")
    return bool(m) and bool((GH_TICKET if folder.startswith("gh-") else AB_TICKET).search(m.group(0)))


def attribution_in(text):
    return [label for rx, label in ATTRIBUTION if rx.search(text or "")]


def state_keyword(body):
    for rx in STATE_KEYWORDS:
        m = rx.search(body or "")
        if m:
            return m.group(1), m.group(2)
    return None


def text_problems(title, body):
    """Problems of a title and a body; either may be None (an edit that leaves it alone)."""
    out = []
    found = attribution_in((title or "") + "\n" + (body or ""))
    if found:
        out.append("the title or description says a tool wrote it (" + ", ".join(found)
                   + "): remove it (ADR 0481)")
    if body is not None:
        kw = state_keyword(body)
        if kw:
            word, ticket = kw
            out.append(f'"{word} {ticket}" would change the ticket\'s State on merge: '
                       f"name the ticket as a plain link, without the keyword (D-029)")
        missing = [name for name, rx in REQUIRED_PARTS if not rx.search(body)]
        if missing:
            out.append("the description lacks: " + ", ".join(missing) + " (D-028)")
    return out


# ---- git and gh -------------------------------------------------------------------

def run(args, cwd, timeout=20):
    """(exit code, stdout, stderr) of one command; a command that cannot start gives 127."""
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, "", f"{type(e).__name__}: {e}"
    return (p.returncode, p.stdout.decode("utf-8", "replace").strip(),
            p.stderr.decode("utf-8", "replace").strip())


def run_git(args, cwd, timeout=20):
    return run(["git"] + args, cwd, timeout)


def run_gh(args, cwd, timeout=20):
    return run(["gh"] + args, cwd, timeout)


# a URL, an scp-style address, or a local path (either slash)
REMOTE_URL = re.compile(r"[:/\\]([^/\\:\s]+)[/\\]([^/\\\s]+?)(?:\.git)?[/\\]?$")


def remotes(cwd):
    """{remote name: "owner/repo" or None} of the clone at cwd."""
    code, out, _ = run_git(["remote", "-v"], cwd)
    found = {}
    for line in out.splitlines() if code == 0 else []:
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in found:
            m = REMOTE_URL.search(parts[1])
            found[parts[0]] = f"{m.group(1)}/{m.group(2)}" if m else None
    return found


def repo_and_remote(cwd, repo_flag):
    """("owner/repo", remote name) the command writes to, or (None, why)."""
    found = remotes(cwd)
    if repo_flag:
        want = repo_flag.strip()
        m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", want)
        want = m.group(1) if m else want
        for name, slug in found.items():
            if slug and slug.lower() == want.lower():
                return want, name
        return None, f"no git remote of this folder points at {want}, so the base cannot be measured"
    for name in ["origin"] + sorted(found):
        if found.get(name):
            return found[name], name
    return None, "this folder has no git remote that names a repository"


def current_branch(cwd):
    code, out, _ = run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd)
    return out if code == 0 and out and out != "HEAD" else None


def head_oid(cwd, branch):
    code, out, _ = run_git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}"], cwd)
    return out if code == 0 and out else None


def remote_head(cwd, remote, branch):
    """(the commit of <remote>/<branch> or None when it has no such branch, error or None)."""
    code, out, err = run_git(["ls-remote", remote, f"refs/heads/{branch}"], cwd)
    if code != 0:
        return None, f"the branch {remote}/{branch} could not be read ({err or 'git ls-remote failed'})"
    return (out.split()[0] if out else None), None


def branch_problems(cwd, remote, base, branch, head_flag):
    """Why the branch may not be opened against the base, or []: gh pr create --head opens
    the pull request from the remote's copy of the branch, so that copy must be this
    clone's branch, and the base's tip must be in it (D-030)."""
    oid = head_oid(cwd, branch)
    if oid is None:
        return [f"{branch} is not a branch of this clone, so it cannot be measured"]
    tip, err = remote_head(cwd, remote, branch)
    if err:
        return [err]
    if tip is None:
        fork = (" (a branch of a fork is not measured here: open it from a clone of the fork)"
                if head_flag and ":" in head_flag else "")
        return [f"{branch} is not on {remote}{fork}: push it first, as its own command - the pull "
                f"request is opened from {remote}'s copy"]
    if tip != oid:
        return [f"{branch} on {remote} is at {tip[:8]} and this clone's {branch} at {oid[:8]}: the pull "
                f"request would open from {remote}'s copy. Push first, as its own command (after a "
                "rebase that is git push --force-with-lease, which the person runs)"]
    behind = behind_problem(cwd, remote, base, branch)
    return [behind] if behind else []


def behind_problem(cwd, remote, base, branch):
    """Why the branch may not be opened against the base, or None: the base's tip on the
    remote must be an ancestor of the branch (so: not behind, and no conflict)."""
    code, out, err = run_git(["ls-remote", remote, f"refs/heads/{base}"], cwd)
    if code != 0:
        return f"the base {remote}/{base} could not be read ({err or 'git ls-remote failed'})"
    tip = out.split()[0] if out else None
    if not tip:
        return f"the remote {remote} has no branch {base}"
    code, _, _ = run_git(["merge-base", "--is-ancestor", tip, f"refs/heads/{branch}"], cwd)
    if code == 0:
        return None
    return (f"{branch} is behind {remote}/{base} (its tip {tip[:8]} is not in the branch): the "
            f"person rebases it - git fetch {remote}; git rebase {remote}/{base}; "
            "git push --force-with-lease - then the branch is checked again (D-030)")


# ---- the tracker project (D-041, ADR 0462) -----------------------------------------

def read_text(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def rule_files(cwd):
    """The rule files of the project: CLAUDE.md, AGENTS.md and .agents/AGENTS.md of cwd and
    each parent."""
    d, out = os.path.abspath(cwd), []
    while True:
        out += [os.path.join(d, "CLAUDE.md"), os.path.join(d, "AGENTS.md"),
                os.path.join(d, ".agents", "AGENTS.md")]
        parent = os.path.dirname(d)
        if parent == d:
            return out
        d = parent


def runbook_home(cwd, home):
    rx = re.compile(r"^[ \t]*Runbooks:[ \t]*(\S[^\n]*?)[ \t]*$", re.M)
    for path in rule_files(cwd) + [os.path.join(home, ".claude", "CLAUDE.md")]:
        text = read_text(path)
        m = rx.search(text) if text else None
        if m:
            value = m.group(1)
            return value if os.path.isabs(value) and os.path.isdir(value) else None
    return None


def _slug(s):
    return re.sub(r"\s+", "-", str(s).strip()).lower()


ADO_LINK = re.compile(r"dev\.azure\.com/([^/\s\"')]+)/([^/\s\"')]+)", re.I)


def tracker_folder(cwd, home, repo, remote, base):
    """The tracker project's folder in the runbook home, or None when the repository is
    not a tracker project (ADR 0462): gh-<owner>-<repo>; ado-<org>-<project> for an Azure
    DevOps project a rule file links; or an ado-<owner>-* folder (the repository's owner
    is the Azure DevOps organization, as mackaygoodwin/MG-Elevate and
    ado-mackaygoodwin-elevate) when the base's recent commits carry AB# tags (D-043)."""
    runbooks = runbook_home(cwd, home)
    if not runbooks:
        return None
    owner, _, name = repo.partition("/")
    folder = f"gh-{_slug(owner)}-{_slug(name)}"
    if os.path.isdir(os.path.join(runbooks, folder)):
        return folder
    for path in rule_files(cwd):
        for m in ADO_LINK.finditer(read_text(path) or ""):
            folder = f"ado-{_slug(m.group(1))}-{_slug(m.group(2).replace('%20', ' '))}"
            if os.path.isdir(os.path.join(runbooks, folder)):
                return folder
    prefix = f"ado-{_slug(owner)}-"
    ado = sorted(os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(runbooks), "ado-*"))
                 if os.path.isdir(p) and os.path.basename(p).lower().startswith(prefix))
    if ado and base:
        code, out, _ = run_git(["log", "-30", "--format=%s%n%b", f"refs/remotes/{remote}/{base}"], cwd)
        if code == 0 and re.search(r"\bAB#\d+", out):
            return ado[0] if len(ado) == 1 else "ado-*"
    return None


# ---- the PR check record (D-040) ---------------------------------------------------

def record_root():
    return os.environ.get("OPEN_PR_HOME") or os.path.join(tempfile.gettempdir(), "open-pr")


def record_dir(repo, branch):
    safe = lambda s: re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-") or "x"
    return os.path.join(record_root(), safe(repo.replace("/", "-")), safe(branch))


def _read_record(path):
    try:
        with open(path, encoding="utf-8") as fh:
            rec = json.load(fh)
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def load_record(repo, branch):
    return _read_record(os.path.join(record_dir(repo, branch), "record.json"))


def save_record(rec):
    d = record_dir(rec["repo"], rec["head"])
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, f"record.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rec, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, os.path.join(d, "record.json"))
    return d


def norm(text):
    """A title or body as compared: line ends made LF, trailing blanks dropped."""
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip()


USE_SKILL = ("Open or update the pull request through the open-pr skill: it checks the branch, "
             "shows the draft and writes the record.")


def record_problems(rec, oid, title, body):
    if rec is None:
        return ["there is no PR check record for this branch. " + USE_SKILL]
    out = []
    if rec.get("head_oid") != oid:
        out.append(f"the PR check record is for commit {str(rec.get('head_oid'))[:8]}, the branch is "
                   f"now at {str(oid)[:8]}: check the branch again with open-pr (D-040)")
    blockers = [f.get("text", "") for f in rec.get("findings") or []
                if isinstance(f, dict) and f.get("weight") == "blocker"]
    if blockers:
        out.append("the PR check record holds a blocker: " + "; ".join(blockers) + " (D-031)")
    if title is not None and norm(title) != norm(rec.get("title")):
        out.append("the title is not the one of the draft the person was shown")
    if body is not None and norm(body) != norm(rec.get("body")):
        out.append("the description is not the draft the person was shown: send the record's "
                   "body.md with --body-file")
    return out


# ---- PreToolUse --------------------------------------------------------------------

def check_pr(verb, got, positional, unknown, cwd, home):
    """(problems, ask text) for one gh pr create / edit."""
    edits_text = "title" in got or "body" in got or "body_file" in got
    if verb == "edit" and not edits_text and not unknown:
        return [], None                   # reviewers, labels, the base: not the gate's
    if unknown:
        return [f"the gate cannot read {', '.join(unknown)} (a shell variable or a splat): "
                "write the value itself"], None
    problems = []
    if got.get("fill"):
        problems.append("--fill writes the description from commit subjects: write it to a file "
                        "and send it with --body-file")
    if got.get("web"):
        problems.append("--web opens the browser form, which the gate cannot read")
    if "body" in got:
        problems.append("--body puts the description on the command line: send it with --body-file")
    body = None
    if "body_file" in got:
        if got["body_file"] == "-":
            problems.append("--body-file - reads the description from stdin: name a file")
        else:
            path = got["body_file"]
            path = path if os.path.isabs(path) else os.path.join(cwd, path)
            body = read_text(path)
            if body is None:
                problems.append(f"the description file {got['body_file']} cannot be read")
    elif verb == "create" and "body" not in got and not got.get("fill"):
        problems.append("the command has no --body-file")
    title = got.get("title")
    if verb == "create" and title is None and not got.get("fill"):
        problems.append("the command has no --title")

    repo, remote = repo_and_remote(cwd, got.get("repo"))
    if repo is None:
        return problems + [remote], None
    branch = (got.get("head") or "").split(":")[-1] or None
    if verb == "edit" and positional and not branch:
        target = positional[0]
        if re.fullmatch(r"\d+", target) or "/pull/" in target:
            code, out, err = run_gh(["pr", "view", target, "-R", repo, "--json", "headRefName",
                                     "--jq", ".headRefName"], cwd)
            if code != 0 or not out:
                return problems + [f"the pull request {target} could not be read ({err})"], None
            branch = out
        else:
            branch = target
    branch = branch or current_branch(cwd)
    if not branch:
        return problems + ["the gate cannot tell which branch the pull request is for"], None
    base = got.get("base")
    rec = load_record(repo, branch)
    if verb == "create":
        base = base or (rec or {}).get("base")
        if not base:
            problems.append("the command names no --base")
        else:
            if rec and rec.get("base") and base != rec.get("base"):
                problems.append(f"the base {base} is not the draft's base {rec.get('base')}, which the "
                                "person was shown: write the record again for this base")
            problems += branch_problems(cwd, remote, base, branch, got.get("head"))
    problems += text_problems(title, body)
    oid = head_oid(cwd, branch)
    if verb == "edit" and oid is None and rec:
        oid = rec.get("head_oid")         # an edit from another clone: the branch is not local
    problems += record_problems(rec, oid, title, body)
    if body is not None:
        folder = tracker_folder(cwd, home, repo, remote, base or (rec or {}).get("base"))
        if folder and not work_item_ticket(body, folder):
            want = "#<id>" if folder.startswith("gh-") else "AB#<id>"
            problems.append(f"{repo} is a tracker project ({folder} in the runbook home) and the Work "
                            f"item line names no ticket ({want}): the ticket comes before the pull "
                            "request (D-041)")
    if problems:
        return problems, None
    kind = "a draft" if got.get("draft") else "a ready"
    shown = rec.get("title") if title is None else title
    if verb == "create":
        ask = (f'open {kind} pull request "{shown}" from {branch} into {base} of {repo}? The title '
               "and description are the draft of the PR check record.")
    else:
        ask = (f'change the title or description of the pull request of {branch} in {repo} to the '
               f'draft of the PR check record ("{shown}")?')
    return [], HEAD + ask


def gate(payload, home):
    """("deny" | "ask", reason) for one PreToolUse payload, or None to let it go on."""
    tool = payload.get("tool_name")
    cwd = payload.get("cwd") or os.getcwd()
    if isinstance(tool, str) and MCP_PR.fullmatch(tool):
        ti = payload.get("tool_input") or {}
        op = MCP_PR.fullmatch(tool).group(1)
        if op == "create_pull_request" or (isinstance(ti, dict) and ("title" in ti or "body" in ti)):
            return "deny", (HEAD + "a pull request is opened or retitled only with gh pr create / "
                            "gh pr edit and --body-file, so the gate can read the description. " + USE_SKILL)
        return None
    if tool not in SHELLS:
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        raise ValueError("the payload has no tool_input.command")
    if not re.search(r"\bgh(?:\.exe)?\b", command, re.I):
        return None
    shell = SHELLS[tool]
    if direct_api(command, shell):
        return "deny", (HEAD + "gh api creates or rewrites a pull request here, which the gate cannot "
                        "read: use gh pr create / gh pr edit with --body-file. " + USE_SKILL)
    found = pr_commands(command, shell)
    if not found:
        return None
    reasons, asks = [], []
    for verb, got, positional, unknown in found:
        problems, ask = check_pr(verb, got, positional, unknown, cwd, home)
        reasons += problems
        if ask:
            asks.append(ask)
    if reasons:
        return "deny", HEAD + "nothing was opened or changed. " + "; ".join(reasons) + "."
    if asks:
        return "ask", " ".join(asks)
    return None


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))


# ---- --record: open-pr writes the PR check record ----------------------------------

def record_main(argv):
    ap = argparse.ArgumentParser(prog="pr-gate.py --record")
    ap.add_argument("--repo", required=True, help="owner/repo")
    ap.add_argument("--head", required=True, help="the branch")
    ap.add_argument("--base", required=True)
    ap.add_argument("--title-file", required=True)
    ap.add_argument("--body-file", required=True)
    ap.add_argument("--findings", help="a JSON file: [{\"weight\": \"blocker|major|nit\", \"text\": ...}]")
    ap.add_argument("--cwd", default=os.getcwd())
    a = ap.parse_args(argv)
    title, body = read_text(a.title_file), read_text(a.body_file)
    if title is None or body is None:
        print("pr-gate --record: the title file or the body file cannot be read", file=sys.stderr)
        return 2
    findings = []
    if a.findings:
        text = read_text(a.findings)
        findings = json.loads(text) if text else None
        ok = isinstance(findings, list) and all(
            isinstance(f, dict) and f.get("weight") in ("blocker", "major", "nit")
            and isinstance(f.get("text"), str) for f in findings)
        if not ok:
            print("pr-gate --record: --findings must be a list of {weight, text}", file=sys.stderr)
            return 2
    oid = head_oid(a.cwd, a.head)
    if not oid:
        print(f"pr-gate --record: {a.head} is not a local branch of {a.cwd}", file=sys.stderr)
        return 2
    rec = {"repo": a.repo, "head": a.head, "head_oid": oid, "base": a.base,
           "title": norm(title), "body": body.replace("\r\n", "\n"), "findings": findings,
           "written": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    d = save_record(rec)
    for name, text in (("title.txt", norm(title) + "\n"), ("body.md", rec["body"])):
        with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    problems = text_problems(rec["title"], rec["body"])
    blockers = [f["text"] for f in findings if f["weight"] == "blocker"]
    print(f"record: {os.path.join(d, 'record.json')}")
    print(f"title: {os.path.join(d, 'title.txt')}")
    print(f"body: {os.path.join(d, 'body.md')}")
    print(f"head: {oid}")
    for p in problems:
        print(f"the gate will refuse: {p}")
    for b in blockers:
        print(f"the gate will refuse: blocker - {b}")
    return 0


# ---- --install ---------------------------------------------------------------------

def _command():
    return 'python -I "$env:USERPROFILE\\.claude\\hooks\\pr-gate.py"'


def user_entries():
    """{event: entry} --install writes to ~/.claude/settings.json."""
    return {
        "PreToolUse": {"matcher": MATCHER, "hooks": [{
            "type": "command", "shell": "powershell", "command": _command(),
            "timeout": 60, "onFailure": "block"}]},
    }


RETIRED_EVENTS = ("PostToolUse", "Stop")


def _is_gate_hook(hook):
    return HOOK_NAME in str(hook.get("command", ""))


def is_gate_entry(entry):
    return any(_is_gate_hook(h) for h in entry.get("hooks") or [])


def install(home):
    """Copy this file to ~/.claude/hooks/ and register it once per event."""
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
        backup = path + ".bak-pr-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    for event in RETIRED_EVENTS:          # an older install's read-back hooks (D-045)
        group = (settings.get("hooks") or {}).get(event)
        if not isinstance(group, list):
            continue
        for i in reversed(range(len(group))):
            rest = [h for h in group[i].get("hooks") or [] if not _is_gate_hook(h)]
            if len(rest) != len(group[i].get("hooks") or []):
                if rest:
                    group[i]["hooks"] = rest
                else:
                    del group[i]
        if not group:
            del settings["hooks"][event]
    for event, entry in user_entries().items():
        group = settings.setdefault("hooks", {}).setdefault(event, [])
        found = [i for i, e in enumerate(group) if is_gate_entry(e)]
        if not found:
            group.append(entry)
            continue
        first, gate_hook, hooks = group[found[0]], entry["hooks"][0], []
        for h in first["hooks"]:
            if not _is_gate_hook(h):
                hooks.append(h)           # other hooks of the entry stay
            elif gate_hook not in hooks:
                hooks.append(gate_hook)
        first["hooks"] = hooks
        if "matcher" in entry and all(_is_gate_hook(h) for h in hooks):
            first["matcher"] = entry["matcher"]
        for i in reversed(found[1:]):     # duplicates collapse
            rest = [h for h in group[i]["hooks"] if not _is_gate_hook(h)]
            if rest:
                group[i]["hooks"] = rest
            else:
                del group[i]
    tmp = path + ".tmp-pr-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"PR gate installed: {dest}; one PreToolUse entry in {path}. "
          "Restart Claude Code (or review it in /hooks) for it to take effect.")
    return 0


def main(argv):
    home = os.path.expanduser("~")
    if "--install" in argv:
        return install(home)
    if argv and argv[0] == "--record":
        return record_main(argv[1:])
    raw = sys.stdin.buffer.read()
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("the hook got no payload")
    except Exception as e:
        # the event cannot be told: answer as PreToolUse, fail closed (ADR 0458)
        decide("deny", f"PR gate: the gate got no readable payload ({type(e).__name__}: {e}), so the "
                       "command is stopped (fail closed, ADR 0458).")
        return 0
    if payload.get("hook_event_name") in RETIRED_EVENTS or (
            "tool_name" not in payload and "stop_hook_active" in payload):
        return 0                          # a registration left by an older install: nothing to do
    try:
        if "tool_name" not in payload:
            raise ValueError("the hook got no PreToolUse payload")
        verdict = gate(payload, home)
    except Exception as e:  # fail closed (ADR 0458)
        verdict = ("deny", f"PR gate: the gate script failed ({type(e).__name__}: {e}), so the "
                           "command is stopped (fail closed, ADR 0458).")
    if verdict:
        decide(*verdict)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
