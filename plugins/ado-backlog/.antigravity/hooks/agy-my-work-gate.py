#!/usr/bin/env python
"""Antigravity Stop adapter wrapping untouched my-work-gate.py (ADR 0475).

Converts Antigravity's transcript.jsonl into a temporary Claude-format JSONL
transcript only when `my-work.cs` appears in the file, invokes the untouched
my-work-gate.py, and translates `{"decision": "block", "reason": ...}` into
Antigravity's Stop contract `{"decision": "continue", "reason": ...}`.

Standard library only (runs under `python -I`).
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "my-work-gate.py")

SKIP_REASONS = {
    "USER_CANCELED",
    "ERROR",
    "MAX_INVOCATIONS",
    "MAX_FORCED_INVOCATIONS",
    "MAX_TOKEN_BUDGET_EXCEEDED",
}

TASK_ID_START_RE = re.compile(r"Tool is running as a background task with task id:\s*(\S+)")
TASK_ID_DONE_RE = re.compile(r'Task id "([^"]+)" finished with result:')


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False))


def _decode_arg(value):
    if isinstance(value, str) and len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        try:
            decoded = json.loads(value)
            if isinstance(decoded, str):
                return decoded
        except ValueError:
            pass
    return value


def _map_tool_call(tc):
    name = str(tc.get("name") or "")
    raw_args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
    args = {k: _decode_arg(v) for k, v in raw_args.items()}
    if name == "run_command":
        return ("PowerShell" if os.name == "nt" else "Bash"), {
            "command": str(args.get("CommandLine") or args.get("command") or ""),
        }
    if name == "read_file":
        return "Read", {"file_path": str(args.get("Path") or "")}
    if name == "invoke_subagent":
        return "Agent", {"prompt": str(args.get("Prompt") or "")}
    if name == "grep_search":
        return "Grep", {
            "path": str(args.get("SearchPath") or ""),
            "pattern": str(args.get("Query") or ""),
        }
    if name == "find_by_name":
        return "Glob", {
            "path": str(args.get("SearchDirectory") or ""),
            "pattern": str(args.get("Pattern") or ""),
        }
    return name, args


def convert_transcript(agy_path, out_path):
    """Translate Antigravity transcript.jsonl lines into Claude-format JSONL."""
    pending_ids = []
    task_to_tid = {}

    with open(agy_path, encoding="utf-8-sig", errors="replace") as src, open(
        out_path, "w", encoding="utf-8", newline="\n"
    ) as dst:
        for line in src:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue

            etype = entry.get("type")
            source = entry.get("source")
            ts = entry.get("created_at") or ""
            idx = entry.get("step_index")

            if etype == "USER_INPUT" and source == "USER_EXPLICIT":
                pending_ids.clear()
                dst.write(json.dumps({
                    "type": "user",
                    "uuid": f"step-{idx}",
                    "timestamp": ts,
                    "message": {"content": str(entry.get("content") or "")},
                }, ensure_ascii=False) + "\n")
                continue

            if etype == "PLANNER_RESPONSE":
                tcs = entry.get("tool_calls")
                if isinstance(tcs, list) and tcs:
                    blocks = []
                    pending_ids.clear()
                    for i, tc in enumerate(tcs):
                        if not isinstance(tc, dict):
                            continue
                        tid = f"tc-{idx}-{i}"
                        tname, tinp = _map_tool_call(tc)
                        blocks.append({
                            "type": "tool_use",
                            "id": tid,
                            "name": tname,
                            "input": tinp,
                        })
                        pending_ids.append(tid)
                    if blocks:
                        dst.write(json.dumps({
                            "type": "assistant",
                            "timestamp": ts,
                            "message": {"content": blocks},
                        }, ensure_ascii=False) + "\n")
                continue

            if etype == "GENERIC" and pending_ids:
                tid = pending_ids.pop(0)
                content = str(entry.get("content") or "")
                m = TASK_ID_START_RE.search(content)
                if m:
                    task_to_tid[m.group(1)] = tid
                dst.write(json.dumps({
                    "type": "user",
                    "timestamp": ts,
                    "message": {
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": tid,
                            "content": content,
                        }]
                    },
                }, ensure_ascii=False) + "\n")
                continue

            if etype == "SYSTEM_MESSAGE":
                content = str(entry.get("content") or "")
                m = TASK_ID_DONE_RE.search(content)
                if m and m.group(1) in task_to_tid:
                    tid = task_to_tid[m.group(1)]
                    dst.write(json.dumps({
                        "type": "user",
                        "timestamp": ts,
                        "message": {
                            "content": [{
                                "type": "tool_result",
                                "tool_use_id": tid,
                                "content": content,
                            }]
                        },
                    }, ensure_ascii=False) + "\n")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    tmp_path = None
    try:
        raw = sys.stdin.buffer.read() or b"{}"
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            emit({})
            return 0

        if payload.get("terminationReason") in SKIP_REASONS:
            emit({})
            return 0

        transcript = str(payload.get("transcriptPath") or "")
        if not transcript or not os.path.isfile(transcript):
            emit({})
            return 0

        with open(transcript, "rb") as fh:
            if b"my-work.cs" not in fh.read():
                emit({})
                return 0

        tmp_dir = os.path.join(tempfile.gettempdir(), "my-work")
        os.makedirs(tmp_dir, exist_ok=True)
        tmp_path = os.path.join(tmp_dir, f"agy-transcript-{os.getpid()}.jsonl")
        convert_transcript(transcript, tmp_path)

        claude_payload = {
            "session_id": str(payload.get("conversationId") or ""),
            "transcript_path": tmp_path,
        }
        proc = subprocess.run(
            [sys.executable, "-I", SCRIPT],
            input=json.dumps(claude_payload, ensure_ascii=False).encode("utf-8"),
            capture_output=True,
            timeout=55,
        )
        out_text = proc.stdout.decode("utf-8", errors="replace").strip()
        if proc.returncode == 0 and out_text:
            res = json.loads(out_text)
            if isinstance(res, dict) and res.get("decision") == "block":
                emit({
                    "decision": "continue",
                    "reason": str(res.get("reason") or ""),
                })
                return 0
    except Exception:
        pass
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    emit({})
    return 0


if __name__ == "__main__":
    sys.exit(main())
