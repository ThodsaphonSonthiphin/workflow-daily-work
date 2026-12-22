#!/usr/bin/env python
"""practice_card_record.py - write usual-practice's card record (ADR 0483).

A thin entry for the usual-practice skill: it finds the Practice card gate
(hooks/practice-card-gate.py of the plugin, or ~/.claude/hooks/practice-card-gate.py when the
skills are installed as copies) and runs its --record mode, so the record is written by the
same code that later reads it.

Standard library only: it runs as `python -I`.

Usage:
  python -I practice_card_record.py --input <card.json>
  python -I practice_card_record.py --no-card "<why no card is shown this turn>"
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = "practice-card-gate.py"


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
        print("practice_card_record: the Practice card gate (practice-card-gate.py) is not installed: run "
              "scripts/install-practice-card-gate.ps1 from the workflow-daily-work repository", file=sys.stderr)
        return 3
    spec = importlib.util.spec_from_file_location("practice_card_gate", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate.record_main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
