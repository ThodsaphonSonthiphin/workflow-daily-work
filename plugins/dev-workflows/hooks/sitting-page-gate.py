#!/usr/bin/env python
"""
sitting-page-gate.py - dev-workflows PreToolUse hook (ADR 0473).

Stops a learn-the-business Sitting page whose sources do not check out:
  - publish_version / publish_files: a page that carries the sitting block
    (<script type="application/json" id="sitting">) is checked with
    check-sitting-page.py; a failure denies, with the check's list;
  - edit_version on an artifact a Business note's `page` column names is denied:
    the hook cannot see the whole page a partial edit would make.
A page without the block, and every other tool, exits 0 with no output, so the
normal permission flow runs. Any error denies (fail closed, as ADR 0458).

Standard library only: it runs as `python -I`.

Modes:
  (no argument)  the hook: reads the PreToolUse payload on stdin
  --install      copies this file and check-sitting-page.py to ~/.claude/hooks/
                 and registers the hook once in ~/.claude/settings.json (ADR 0459's way)
"""

import glob
import importlib.util
import json
import os
import re
import shutil
import sys

HOOK_NAME = "sitting-page-gate.py"
CHECK_NAME = "check-sitting-page.py"
MATCHER = "mcp__.*__(publish_version|publish_files|edit_version)"
SITTING = re.compile(r'<script\s+type="application/json"\s+id="sitting"', re.I)
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
INSTALL = "run scripts/install-sitting-page-gate.ps1 from the workflow-daily-work repository, then restart Claude Code"


def find_check(here=None):
    """The check beside this file (an --install copy), else in the plugin's skill."""
    here = here or os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, CHECK_NAME),
              os.path.join(here, "..", "skills", "learn-the-business", "scripts", CHECK_NAME)):
        if os.path.isfile(p):
            return os.path.normpath(p)
    return None


def load_check(path):
    spec = importlib.util.spec_from_file_location("check_sitting_page", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def page_of(tool, tool_input):
    if tool.endswith("__publish_version"):
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    for f in tool_input.get("files") or []:
        if isinstance(f, dict) and f.get("as") == "index.html" and f.get("path"):
            try:
                with open(f["path"], encoding="utf-8") as fh:
                    return fh.read()
            except OSError:
                return None
    return None


def page_slugs(note_text):
    """The slugs in the `page` column of every table in one Business note."""
    slugs, col = set(), None
    for line in note_text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            col = None
            continue
        cells = [x.strip() for x in s.strip("|").split("|")]
        if col is None:
            if "page" in cells:
                col = cells.index("page")
            continue
        if col < len(cells):
            slugs |= {u.lower() for u in UUID.findall(cells[col])}
    return slugs


def sitting_slugs(home):
    slugs = set()
    for path in glob.glob(os.path.join(home, ".claude", "learn-the-business", "*.md")):
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            slugs |= page_slugs(fh.read())
    return slugs


def gate(payload, home, here=None):
    """The deny reason for one PreToolUse payload, or None to let it go on."""
    tool = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if tool.endswith("__edit_version"):
        slug = str(tool_input.get("slug") or "").lower()
        if slug and slug in sitting_slugs(home):
            return ("Sitting page gate (ADR 0473): this artifact is a learn-the-business Sitting page, and a "
                    "partial edit cannot be checked. Change the page file, run scripts/check-sitting-page.py, "
                    "and republish the whole page with publish_version.")
        return None
    if not (tool.endswith("__publish_version") or tool.endswith("__publish_files")):
        return None
    page = page_of(tool, tool_input)
    if not page or not SITTING.search(page):
        return None
    path = find_check(here)
    if not path:
        return f"Sitting page gate (ADR 0473): {CHECK_NAME} was not found, so nothing was published - {INSTALL}."
    errors, _ = load_check(path).check_text(page, home=home)
    if not errors:
        return None
    return ("Sitting page gate (ADR 0473): the page was not published - " + "; ".join(errors)
            + ". Fix each one (read the source again, or lower the mark to assumed), run "
              "scripts/check-sitting-page.py on the page file, then publish again. Never work around this.")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}, ensure_ascii=False))


def user_entry():
    """The PreToolUse entry --install writes to ~/.claude/settings.json."""
    return {"matcher": MATCHER, "hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\sitting-page-gate.py"',
        "timeout": 30,
        "onFailure": "block",
    }]}


def _is_gate_hook(hook):
    return HOOK_NAME in str(hook.get("command", ""))


def is_gate_entry(entry):
    return any(_is_gate_hook(h) for h in entry.get("hooks") or [])


def install(home):
    """Copy this file and the check to ~/.claude/hooks/; register the hook once in settings.json."""
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    check = find_check(here)
    if not check:
        print(f"cannot install: {CHECK_NAME} not found beside {here} or in its skill", file=sys.stderr)
        return 1
    for src, name in ((os.path.abspath(__file__), HOOK_NAME), (check, CHECK_NAME)):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)

    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-sitting-page-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    pre = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
    found = [i for i, e in enumerate(pre) if is_gate_entry(e)]
    if found:
        first = pre[found[0]]
        if all(_is_gate_hook(h) for h in first["hooks"]):
            pre[found[0]] = user_entry()
        else:
            gate_hook, hooks = user_entry()["hooks"][0], []
            for h in first["hooks"]:
                if not _is_gate_hook(h):
                    hooks.append(h)
                elif gate_hook not in hooks:
                    hooks.append(gate_hook)
            first["hooks"] = hooks
        for i in reversed(found[1:]):
            rest = [h for h in pre[i]["hooks"] if not _is_gate_hook(h)]
            if rest:
                pre[i]["hooks"] = rest
            else:
                del pre[i]
    else:
        pre.append(user_entry())
    tmp = path + ".tmp-sitting-page-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"Sitting page gate installed: {hooks_dir}; one PreToolUse entry in {path}. "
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
    except Exception as e:  # fail closed, as ADR 0458
        reason = (f"Sitting page gate: the gate script failed ({type(e).__name__}: {e}), so the call is "
                  f"stopped (fail closed, ADR 0473). {INSTALL[0].upper() + INSTALL[1:]} if the files are missing.")
    if reason:
        deny(reason)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
