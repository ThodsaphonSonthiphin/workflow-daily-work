#!/usr/bin/env python
"""Antigravity SessionStart adapter wrapping untouched session-start.py.

Translates session-start.py's Claude Code hookSpecificOutput.additionalContext
into Antigravity's strict protojson SessionStart injectSteps output.

Standard library only (runs under `python -I`).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, "session-start.py")


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        # Consume stdin cleanly (Antigravity passes SessionStart metadata JSON)
        _ = sys.stdin.buffer.read()
        env = os.environ.copy()
        env["CLAUDE_PLUGIN_ROOT"] = env.get("PLUGIN_ROOT") or PLUGIN_ROOT
        proc = subprocess.run(
            [sys.executable, "-I", SCRIPT],
            capture_output=True,
            env=env,
            timeout=10,
        )
        out_text = proc.stdout.decode("utf-8", errors="replace").strip()
        if proc.returncode == 0 and out_text:
            data = json.loads(out_text)
            ctx = (data.get("hookSpecificOutput") or {}).get("additionalContext")
            if isinstance(ctx, str) and ctx.strip():
                emit({
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": ctx,
                            }
                        }
                    ]
                })
                return 0
    except Exception:
        pass
    emit({})
    return 0


if __name__ == "__main__":
    sys.exit(main())
