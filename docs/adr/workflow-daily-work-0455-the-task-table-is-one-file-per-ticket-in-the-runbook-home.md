# The Task table is one file per ticket in the runbook home

```mermaid
flowchart TD
    Q{"where is a ticket's Task table saved,
    so the hook of ADR 0454 can read it?"} -->|chosen| C["its own file in the runbook home:
    &lt;home&gt;/&lt;tracker project&gt;/task-tables/&lt;tracker&gt;-&lt;id&gt;.md"]
    Q -->|rejected| A["a block in the ticket's runbook:
    code work usually has no runbook"]
    Q -->|rejected| B["the ticket's Decision map folder:
    a ticket with nothing to decide has no map"]
```

Decided 2026-12-04 by Pon ("C").

The hook can read only files, so the Task table of [ADR 0454](workflow-daily-work-0454-tracker-items-for-a-ticket-are-created-only-after-its-task-table-has-a-task-on-every-line.md) must be saved before it can gate anything. The runbook home is the one place that exists for every ticket - click work or code work, with a Decision map or without one.

- Path: the folder the `Runbooks: <folder>` line names (project CLAUDE.md / AGENTS.md, else the global one; ADR 0441), then the tracker project folder (`ado-<org>-<project>`, `gh-<owner>-<repo>`, lowercase), then `task-tables/<tracker>-<id>.md` - for example `task-tables/ado-197.md`. The hook finds it from the ticket's number and tracker alone.
- The file is committed in the runbook home's own repository, as runbooks are.
