# The do stage starts from a Task named in the Task table

```mermaid
flowchart TD
    Q{"what keeps the do stage from
    starting before the plan is done?"} -->|chosen| A["resolve-the-ticket starts do and verify only
    for a Task that exists on the tracker and is
    named in the Task table; Tasks exist only after
    the gate of ADR 0457, so the order follows"]
    Q -->|rejected| B["a second hook on loading guide-and-verify /
    sp-writing-plans: the Skill tool's hook input is
    not documented and a typed slash command skips it"]
```

Decided 2026-12-04 by Pon ("A").

No work starts without a ticket (the person's standing rule), a Task can be created only after the Task table has a Task on every line ([ADR 0457](workflow-daily-work-0457-the-gate-checks-the-task-table-the-decision-map-and-the-planned-tasks.md)), and the do stage starts from such a Task. So briefing -> plan -> do and verify -> check holds through one hook and one skill rule. A second hook can be added later if this does not hold in practice.
