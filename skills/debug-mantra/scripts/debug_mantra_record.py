#!/usr/bin/env python
"""debug_mantra_record.py - check and print a debug record of debug-mantra (ADR 0486).

A thin entry for the debug-mantra skill: it finds the debug-mantra gate
(hooks/debug-mantra-gate.py of the plugin, or ~/.claude/hooks/debug-mantra-gate.py when the
skills are installed as copies) and runs its --record mode, so the record is printed by the
same code that later reads it.

Standard library only: it runs as `python -I`.

Usage:
  python -I debug_mantra_record.py --input <debug.json>
  python -I debug_mantra_record.py --ended-by-person "<the words the person typed>"
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = "debug-mantra-gate.py"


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
        print("debug_mantra_record: the debug-mantra gate (debug-mantra-gate.py) is not installed: run "
              "scripts/install-debug-mantra-gate.ps1 from the workflow-daily-work repository", file=sys.stderr)
        return 3
    spec = importlib.util.spec_from_file_location("debug_mantra_gate", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate.record_main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
