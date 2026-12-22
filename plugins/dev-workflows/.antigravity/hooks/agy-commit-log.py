#!/usr/bin/env python
"""Antigravity PostToolUse adapter wrapping untouched commit-log.py.

Best-effort commit logging to daily-state.md on `run_command`.
HARD CONTRACT: always emits `{}` and exits 0; never blocks or slows non-commit calls.

Standard library only (runs under `python -I`).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "commit-log.py")
COMMIT_VERBS = ("commit", "merge", "rebase", "cherry-pick", "revert", "git am")


def main():
    try:
        raw = sys.stdin.buffer.read() or b"{}"
        payload = json.loads(raw)
        if isinstance(payload, dict) and not payload.get("error"):
            tool_call = payload.get("toolCall") or {}
            if isinstance(tool_call, dict) and tool_call.get("name") == "run_command":
                args = tool_call.get("args") or {}
                cmd = str(args.get("CommandLine") or args.get("command") or "")
                if any(v in cmd for v in COMMIT_VERBS):
                    ws = payload.get("workspacePaths")
                    fallback_cwd = ws[0] if isinstance(ws, list) and ws else os.getcwd()
                    claude_payload = {
                        "tool_name": "Bash",
                        "tool_input": {"command": cmd},
                        "cwd": payload.get("cwd") or fallback_cwd,
                    }
                    subprocess.run(
                        [sys.executable, "-I", SCRIPT],
                        input=json.dumps(claude_payload, ensure_ascii=False).encode("utf-8"),
                        capture_output=True,
                        timeout=12,
                    )
    except Exception:
        pass
    print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
