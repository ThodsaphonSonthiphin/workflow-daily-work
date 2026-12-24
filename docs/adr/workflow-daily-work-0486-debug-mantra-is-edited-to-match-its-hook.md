# debug-mantra is edited to match its hook

```mermaid
flowchart TD
    Q{"the skill says stop when a bug cannot be
    reproduced, the hook asks for all four steps:
    which one changes?"} -->|chosen| A["the skill: it gains a step that writes the
    evidence record, and its stop rule becomes
    'go on, marked unproven, never state a cause'"]
    Q -->|rejected| B["the skill gains the record step only: the stop
    rule stays, so every bug that cannot be
    reproduced is blocked three times"]
    Q -->|rejected| C["the skill is not edited and the hook explains the
    record when it blocks: every debugging turn is
    blocked at least once"]
```

- **Status:** Accepted
- **Date:** 2026-12-24
- **Builds on:** ADR 0484, ADR 0485
- **Narrows:** ADR 0216 (debug-mantra is not edited), which now covers hand-off text only

Decided 2026-12-24 by Pon: "แก้สกิลได้ ให้ตรงกับ hook" (the skill may be edited, to match the hook).

## What changes in the skill

- A new step writes the evidence record that the hook reads.
- When the bug cannot be reproduced, the agent shows how it tried, writes three or more
  hypotheses marked **unproven**, tries to disprove them as far as it can, and never says that it
  found the cause.
- In the process diagram, the line `no repro at all → ■ STOP (don't hypothesise)` changes to say
  the same. The four lines of the recital do not change.

## What stays

The hand-off text of a calling skill still lives in that skill, not in debug-mantra (ADR 0216).
