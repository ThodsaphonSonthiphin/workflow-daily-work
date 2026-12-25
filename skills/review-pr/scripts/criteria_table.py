#!/usr/bin/env python
"""criteria_table.py - check the rows of a Criteria table and print the table (ADRs 0491, 0492).

A thin entry for the review-pr skill: it finds the criteria gate (hooks/criteria-gate.py of the
plugin, or ~/.claude/hooks/criteria-gate.py when the skills are installed as copies) and runs its
--record mode, so the record is written by the same code that later reads it.

Standard library only: it runs as `python -I`.

Usage: python -I criteria_table.py --input <criteria.json>
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = "criteria-gate.py"


def gate_path(home=None):
    home = home or os.path.expanduser("~")
    for d in (HERE, os.path.join(HERE, "..", "hooks"), os.path.join(home, ".claude", "hooks")):
        path = os.path.normpath(os.path.join(d, GATE))
        if os.path.exists(path):
            return path
    return None


def main(argv):
    path = gate_path()
    if not path:
        print("criteria_table: the criteria gate (criteria-gate.py) is not installed: run "
              "scripts/install-criteria-gate.ps1 from the workflow-daily-work repository", file=sys.stderr)
        return 3
    spec = importlib.util.spec_from_file_location("criteria_gate", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate.record_main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
