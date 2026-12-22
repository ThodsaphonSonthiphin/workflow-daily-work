#!/usr/bin/env python
"""Antigravity PreToolUse adapter wrapping untouched Claude Code gate scripts.

Translates Antigravity's camelCase PreToolUse stdin payload into the Claude Code
PreToolUse JSON format expected by tracker-gate.py, sitting-page-gate.py, and
pr-gate.py, executes the untouched gate script, and translates its decision back
into Antigravity's strict protojson PreToolUse output schema.

Standard library only (runs under `python -I`).
Usage: python -I hooks/agy-pre-tool-adapter.py <tracker|sitting|pr>
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

GATES = {
    "tracker": "tracker-gate.py",
    "sitting": "sitting-page-gate.py",
    "pr": "pr-gate.py",
}

MCP_OPS = (
    "create_issue",
    "issue_write",
    "wit_create_work_item",
    "wit_add_child_work_items",
    "publish_version",
    "publish_files",
    "edit_version",
    "create_pull_request",
    "update_pull_request",
)

MCP_CLAUDE_RE = re.compile(r"^mcp__.+__(" + "|".join(MCP_OPS) + r")$")
MCP_SUFFIX_RE = re.compile(r"(?:^|[_\-./:])(" + "|".join(MCP_OPS) + r")$")


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False))


def normalize_tool(raw_name, raw_args):
    args = raw_args if isinstance(raw_args, dict) else {}
    if raw_name == "run_command":
        shell_tool = "PowerShell" if os.name == "nt" else "Bash"
        cmd = args.get("CommandLine")
        if cmd is None:
            cmd = args.get("command", "")
        return shell_tool, {"command": str(cmd)}
    if MCP_CLAUDE_RE.match(raw_name):
        return raw_name, args
    m = MCP_SUFFIX_RE.search(raw_name)
    if m:
        return f"mcp__agy__{m.group(1)}", args
    return raw_name, args


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    gate_key = argv[0] if argv else ""
    if gate_key not in GATES:
        emit({
            "decision": "deny",
            "reason": f"Antigravity gate adapter misconfigured: unknown gate '{gate_key}'.",
        })
        return 0

    gate_path = os.path.join(HERE, GATES[gate_key])
    if not os.path.isfile(gate_path):
        emit({
            "decision": "deny",
            "reason": f"Antigravity {gate_key} gate failed closed: missing {gate_path}.",
        })
        return 0

    try:
        raw = sys.stdin.buffer.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("PreToolUse payload is not a JSON object")

        tool_call = payload.get("toolCall")
        if not isinstance(tool_call, dict) or not tool_call.get("name"):
            raise ValueError("PreToolUse payload missing toolCall.name")

        tool_name, tool_input = normalize_tool(
            str(tool_call.get("name") or ""),
            tool_call.get("args"),
        )
        ws = payload.get("workspacePaths")
        fallback_cwd = ws[0] if isinstance(ws, list) and ws else os.getcwd()
        cwd = payload.get("cwd") or fallback_cwd

        claude_payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": tool_name,
            "tool_input": tool_input,
            "cwd": cwd,
        }

        proc = subprocess.run(
            [sys.executable, "-I", gate_path],
            input=json.dumps(claude_payload, ensure_ascii=False).encode("utf-8"),
            capture_output=True,
            timeout=55,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"{GATES[gate_key]} exited {proc.returncode}: {err}")

        out_text = proc.stdout.decode("utf-8", errors="replace").strip()
        if not out_text:
            emit({})
            return 0

        res = json.loads(out_text)
        hook_out = res.get("hookSpecificOutput") if isinstance(res, dict) else None
        if not isinstance(hook_out, dict):
            emit({})
            return 0

        decision = str(hook_out.get("permissionDecision") or "").lower()
        reason = str(hook_out.get("permissionDecisionReason") or "")
        if decision == "deny":
            emit({"decision": "deny", "reason": reason})
        elif decision == "ask":
            emit({"decision": "force_ask", "reason": reason})
        else:
            emit({})
    except Exception as e:
        emit({
            "decision": "deny",
            "reason": (
                f"Antigravity {gate_key} gate failed closed ({type(e).__name__}: {e})."
            ),
        })
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
