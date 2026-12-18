#!/usr/bin/env python
"""pr_check_record.py - write open-pr's PR check record (D-040).

A thin entry for the open-pr skill: it finds the PR gate (hooks/pr-gate.py of the plugin,
or ~/.claude/hooks/pr-gate.py when the skills are installed as copies) and runs its
--record mode, so the record is written by the same code that later reads it.

Standard library only: it runs as `python -I`.

Usage:
  python -I pr_check_record.py --repo <owner>/<repo> --head <branch> --base <base>
      --title-file <file> --body-file <file> [--findings <file>] [--cwd <clone>]
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = "pr-gate.py"


def gate_path(home=None):
    home = home or os.path.expanduser("~")
    for d in (os.path.join(HERE, "..", "hooks"), os.path.join(home, ".claude", "hooks")):
        path = os.path.normpath(os.path.join(d, GATE))
        if os.path.exists(path):
            return path
    return None


def main(argv):
    path = gate_path()
    if not path:
        print("pr_check_record: the PR gate (pr-gate.py) is not installed: run "
              "scripts/install-pr-gate.ps1 from the workflow-daily-work repository", file=sys.stderr)
        return 3
    spec = importlib.util.spec_from_file_location("pr_gate", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate.record_main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
