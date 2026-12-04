# The Task table has one line per target environment

```mermaid
flowchart TD
    Q{"the gate stops every tracker item the Task table
    does not name - what about the Environment Story?"} -->|chosen| A["the Task table has one line per target environment
    of the project's chain; the plan decides each:
    do again (its Environment Story Task) or not needed;
    unknown becomes a Decision ticket"]
    Q -->|rejected| B["exempt Environment Stories from the gate:
    the do-again question is then first asked
    after the work in the first environment is done"]
```

Decided 2026-12-04 by Pon ("a").

[ADRs 0424-0433](workflow-daily-work-0433-the-environment-story-and-tasks-are-created-through-ado-create-work-items-extended-by-three-opt-in-fields.md) put the work to do again in another environment on the board as an Environment Story, created through ado-create-work-items. The gate of [ADR 0457](workflow-daily-work-0457-the-gate-checks-the-task-table-the-decision-map-and-the-planned-tasks.md) stops a tracker item the Task table does not name, so the do-again work is planned like the rest.

- **The lines:** one per target environment in the project's environment chain (the project CLAUDE.md, ADR 0429), after the first one - for example `Env: UAT`, `Env: Production`.
- **The plan decides each line:** "do again" with the Environment Story Task that carries it, or "not needed" as a recorded decision. A line nobody can decide yet becomes a Decision ticket, so the gate stays closed until it is decided.
- **How the gate reads it:** an Environment Story run names, on each Task item, the source ticket it carries (an opt-in field of the run's input file); the gate checks that the source ticket's Task table has that environment's line naming the item's `key`. A new Environment Story parent is allowed when at least one of its Tasks passes.
- ADR 0430 still holds: the check stays NOT READY while a do-again line has no Task.
