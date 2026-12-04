---
title: Stage gate - how does the skill stop a stage from starting early, and tracker items before the plan is done?
type: grilling
mode: HITL
status: closed
assignee: pon
blocked_by: []
gist: Tracker items only after the Task table has a Task on every line; a PreToolUse hook denies other creates; do stage starts from a Task (ADRs 0454-0461)
---

## Question

The user wants the stages forced in order (briefing -> plan -> do and verify -> check) and tracker items (Tasks) created only after the plan stage has produced a detailed plan. On a client ticket (2026-12-04) Tasks were drafted and created in the tracker while a spec item marked optional had no decision; the missing point was found only after the Tasks existed. Today step 3 proposes the next stage and the person may name another, and nothing stops a tracker write in the middle of the plan stage. Questions: (1) what counts as 'plan done' - no open Decision ticket whose Touches names the ticket, plus what written plan (each Task's work, prerequisites, Done when)? (2) when the person names a later stage while the plan is open, does the skill refuse, or say the gap and ask once? (3) where is the Task list drafted, and which skill creates it (ado-create-work-items / github-create-issues) after the gate opens? (4) a point found after the gate opened: back to the plan stage (map first), and what happens to Tasks already created? Related: briefing-sources (an answer already given), and the user's rule that every open point, optional spec items included, reaches the map.

<!-- decision-map:graph:start -->
```mermaid
graph TD
    ME["stage-gate (this ticket)"]
```
<!-- decision-map:graph:end -->

<!-- decision-map:resolution:start -->
## Resolution

Tracker items only after the Task table has a Task on every line; a PreToolUse hook denies other creates; do stage starts from a Task (ADRs 0454-0461)

Detail: docs/superpowers/specs/2026-12-04-tracker-gate-design.md

```mermaid
flowchart TD
    B["briefing: Task table shown"] --> P["plan: every line gets a Task,<br/>no open Decision ticket"]
    P --> G{"gate hook on the create run"}
    G -->|checks pass| T["Tasks created"]
    G -->|any check fails| P
    T --> D["do and verify starts from a Task"]
```

Decided 2026-12-04 by Pon through grill-then-plan; recap confirmed ("yes"), spec approved ("yes").

1. Plan done = the ticket's Task table has a Task on every line (AC, logic rule, spec item, target environment) and no open or claimed Decision ticket names the ticket (ADRs 0454, 0457, 0461).
2. A later stage named while the plan is open: the do stage starts only from a Task named in the Task table, and Tasks exist only after the gate, so the skill says the gap and proposes the plan (ADR 0460).
3. The Task table is one file per ticket in the runbook home, `<tracker project>/task-tables/<tracker>-<id>.md` (ADR 0455); Tasks are created only through ado-create-work-items / github-create-issues, and a PreToolUse hook denies a real run that fails the checks, with no override and fail closed (ADRs 0456, 0458). The hook installs with the skills, and the skills check that it is installed (ADR 0459).
4. A point found after the gate opened: it becomes a Decision ticket on the map, its line waits on it, and the gate denies further creates for the ticket until it closes; Tasks already created stay.

Spec: docs/superpowers/specs/2026-12-04-tracker-gate-design.md.

## Confirming exchange

Recap "Does this capture the design?" - Pon: "yes". Spec "Do you approve this spec?" - Pon: "yes".

<!-- decision-map:resolution:end -->
