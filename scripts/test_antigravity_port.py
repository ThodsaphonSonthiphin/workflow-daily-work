#!/usr/bin/env python3
"""End-to-end tests for the Antigravity native plugin installer and hook adapters."""
from __future__ import annotations

import filecmp
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALLER = REPO_ROOT / "scripts" / "install-antigravity-plugins.py"
REPO_PLUGINS = REPO_ROOT / "plugins"


def run_hook(cwd: Path, cmd: str, payload: dict, extra_env: dict | None = None) -> dict:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    shell_cmd = ["cmd", "/c", cmd] if os.name == "nt" else ["sh", "-c", cmd]
    proc = subprocess.run(
        shell_cmd,
        cwd=str(cwd),
        input=json.dumps(payload).encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=30,
    )
    if proc.returncode != 0:
        raise AssertionError(f"Hook failed ({proc.returncode}): {proc.stderr.decode()}")
    out = proc.stdout.decode("utf-8").strip()
    return json.loads(out)


class AntigravityPortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.dest = Path(cls._tmp.name) / "plugins"
        proc = subprocess.run(
            [sys.executable, str(INSTALLER), "--dest", str(cls.dest)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            raise AssertionError(f"Installer failed: {proc.stderr}\n{proc.stdout}")
        cls.summary = json.loads(proc.stdout)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_all_five_plugins_installed_cleanly(self):
        by_name = {row["plugin"]: row for row in self.summary}
        self.assertEqual(
            set(by_name.keys()),
            {"dev-workflows", "ado-backlog", "github-backlog", "decision-map", "react-workflows"},
        )
        for name, row in by_name.items():
            self.assertEqual(row["leftovers"], [], f"Leftover refs in {name}")
            self.assertEqual(row["missing_refs"], [], f"Missing refs in {name}")
            manifest = json.loads((self.dest / name / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], name)
        self.assertTrue(by_name["dev-workflows"]["hooks"])
        self.assertTrue(by_name["ado-backlog"]["hooks"])
        self.assertEqual(sum(r["skills"] for r in self.summary), 64)

    def test_resolve_the_ticket_staged_yaml_is_escaped(self):
        staged = (
            self.dest / "dev-workflows" / "skills" / "resolve-the-ticket" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("ticket''s code", staged)

    def test_original_claude_hooks_copied_untouched(self):
        for plugin, fname in (
            ("dev-workflows", "tracker-gate.py"),
            ("dev-workflows", "sitting-page-gate.py"),
            ("dev-workflows", "pr-gate.py"),
            ("dev-workflows", "session-start.py"),
            ("dev-workflows", "commit-log.py"),
            ("ado-backlog", "my-work-gate.py"),
        ):
            orig = REPO_PLUGINS / plugin / "hooks" / fname
            copied = self.dest / plugin / "hooks" / fname
            self.assertTrue(filecmp.cmp(orig, copied, shallow=False), f"Diff in {fname}")

    def test_session_start_adapter(self):
        dw = self.dest / "dev-workflows"
        hooks = json.loads((dw / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["dev-workflows-session-start"]["SessionStart"][0]["command"]
        res = run_hook(dw, cmd, {"conversationId": "t-ss", "workspacePaths": []})
        msg = res["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("sp-brainstorming", msg)
        self.assertIn("scrutinize-dispatch", msg)

    def test_tracker_gate_adapter(self):
        dw = self.dest / "dev-workflows"
        hooks = json.loads((dw / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["dev-workflows-gates"]["PreToolUse"][0]["hooks"][0]["command"]

        res_ok = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "1", "name": "run_command", "args": {"CommandLine": "git status"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_ok, {})

        res_deny = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {
                "id": "2",
                "name": "run_command",
                "args": {"CommandLine": "az boards work-item update --id 999 --state Active"},
            },
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_deny.get("decision"), "deny")
        self.assertIn("update-ticket.cs", res_deny.get("reason", ""))

        res_ask = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {
                "id": "3",
                "name": "run_command",
                "args": {"CommandLine": "dotnet run update-ticket.cs plan.json"},
            },
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_ask.get("decision"), "force_ask")

        res_mcp = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "4", "name": "ado_wit_create_work_item", "args": {"title": "x"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_mcp.get("decision"), "deny")

    def test_sitting_page_gate_adapter(self):
        dw = self.dest / "dev-workflows"
        hooks = json.loads((dw / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["dev-workflows-gates"]["PreToolUse"][1]["hooks"][0]["command"]

        res_ok = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {
                "id": "5",
                "name": "herenow_publish_version",
                "args": {"content": "<html><body>hello</body></html>"},
            },
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_ok, {})

        res_deny = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {
                "id": "6",
                "name": "herenow_publish_version",
                "args": {"content": '<html><script type="application/json" id="sitting">{}</script></html>'},
            },
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_deny.get("decision"), "deny")
        self.assertIn("Sitting page gate", res_deny.get("reason", ""))

    def test_pr_gate_adapter(self):
        dw = self.dest / "dev-workflows"
        hooks = json.loads((dw / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["dev-workflows-gates"]["PreToolUse"][2]["hooks"][0]["command"]

        res_ok = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "7", "name": "run_command", "args": {"CommandLine": "git diff"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_ok, {})

        res_deny = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "8", "name": "run_command", "args": {"CommandLine": "gh pr create --fill"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_deny.get("decision"), "deny")
        self.assertIn("PR gate", res_deny.get("reason", ""))

        res_mcp = run_hook(dw, cmd, {
            "hookEventName": "PreToolUse",
            "toolCall": {"id": "9", "name": "github_create_pull_request", "args": {"title": "t"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res_mcp.get("decision"), "deny")

    def test_commit_log_adapter_fast_path(self):
        dw = self.dest / "dev-workflows"
        hooks = json.loads((dw / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["dev-workflows-commit-log"]["PostToolUse"][0]["hooks"][0]["command"]
        res = run_hook(dw, cmd, {
            "hookEventName": "PostToolUse",
            "toolCall": {"id": "10", "name": "run_command", "args": {"CommandLine": "git status"}},
            "cwd": str(REPO_ROOT),
        })
        self.assertEqual(res, {})

    def test_my_work_gate_adapter(self):
        ado = self.dest / "ado-backlog"
        hooks = json.loads((ado / "hooks.json").read_text(encoding="utf-8"))
        cmd = hooks["ado-backlog-my-work-gate"]["Stop"][0]["command"]

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            state_env = {"MY_WORK_GATE_STATE": str(td_path / "state.json")}

            tr_clean = td_path / "clean.jsonl"
            tr_clean.write_text(json.dumps({
                "step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT",
                "created_at": "2026-12-21T05:00:00Z", "content": "hello",
            }) + "\n", encoding="utf-8")
            res_ok = run_hook(ado, cmd, {
                "conversationId": "conv-clean",
                "transcriptPath": str(tr_clean),
                "terminationReason": "NO_TOOL_CALL",
            }, extra_env=state_env)
            self.assertEqual(res_ok, {})

            day_dir = td_path / "day-2026-12-21"
            (day_dir / "raw").mkdir(parents=True)
            (day_dir / "raw" / "board.json").write_text(
                json.dumps({"items": [], "prs": []}), encoding="utf-8"
            )
            tr_mw = td_path / "mw.jsonl"
            lines = [
                {
                    "step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT",
                    "created_at": "2026-12-21T05:00:00Z", "content": "what is on my plate",
                },
                {
                    "step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-21T05:00:01Z",
                    "tool_calls": [{
                        "name": "run_command",
                        "args": {"CommandLine": json.dumps("dotnet run my-work.cs --full")},
                    }],
                },
                {
                    "step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "DONE",
                    "created_at": "2026-12-21T05:00:05Z",
                    "content": f"Command exited with code 0.\n\nday folder: {day_dir}\n",
                },
            ]
            tr_mw.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
            res_block = run_hook(ado, cmd, {
                "conversationId": "conv-mw",
                "transcriptPath": str(tr_mw),
                "terminationReason": "NO_TOOL_CALL",
            }, extra_env=state_env)
            self.assertEqual(res_block.get("decision"), "continue")
            self.assertIn("my-work gate", res_block.get("reason", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
