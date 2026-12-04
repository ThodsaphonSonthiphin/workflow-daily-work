# The gate checks the Task table, the Decision map and the planned Tasks

```mermaid
flowchart TD
    Q{"what must be true before the hook lets a
    create-skill run for ticket N write?"} -->|chosen| C["1 the Task table of N exists, every line has a Task
    2 no open Decision ticket names N on any map
    3 every item in the run is a Task the table names"]
    Q -->|rejected| A["1 only: a table written too early still passes
    after a Decision ticket is added or reopened"]
    Q -->|rejected| B["1 and 2: a Task added to the input file
    at the last minute, in no line of the table, passes"]
```

Decided 2026-12-04 by Pon ("C").

The hook of [ADR 0456](workflow-daily-work-0456-tracker-items-are-created-only-through-the-create-skills-a-direct-create-command-is-stopped.md) reads only local files, and checks three things for the parent ticket N named in the run's input file:

1. **The Task table** ([ADR 0455](workflow-daily-work-0455-the-task-table-is-one-file-per-ticket-in-the-runbook-home.md)) exists, and every line - AC line, logic rule, spec item - names at least one Task.
2. **The Decision maps:** no Decision ticket with status open or claimed, in any map of N's tracker project in the Map home, has a `Touches` sentence that names N. This catches a table written before a Decision ticket was added or reopened (on the client ticket of ADR 0454 the missing Decision ticket was added after the Tasks).
3. **The planned Tasks:** every item in the run's input file is named in the table by its `key`, so the board gets only the Tasks that were shown.

When a check fails, the hook stops the run and says which check failed and which lines, Decision tickets or keys caused it.
