# Tracker items are created only through the create skills; a direct create command is stopped

> **Amended 2026-12-08 by ADR 0476:** changes to existing items (tags, comments, links, State) are now in scope: through update-ticket.cs, whose real run asks the person; direct update commands are denied.

```mermaid
flowchart TD
    Q{"which ways of creating a tracker item
    does the hook of ADR 0454 check?"} -->|chosen| C["a real run of ado-create-work-items /
    github-create-issues is checked against the
    parent's Task table; any direct create command
    (curl / az boards / gh issue create) is stopped"]
    Q -->|rejected| A["the skill path only:
    a direct create command slips past the gate"]
    Q -->|rejected| B["also parse the parent out of every direct command:
    the body is often in a file or built in a script,
    so the check would be unreliable"]
```

Decided 2026-12-04 by Pon ("C").

The create skills always name the parent ticket in their input file (`"parent": {"id": <n>}`), so the hook can find the parent's Task table ([ADR 0455](workflow-daily-work-0455-the-task-table-is-one-file-per-ticket-in-the-runbook-home.md)) and check it. A direct command can create an item in too many shapes to read reliably, so it is stopped with a message that names the create skill to use instead.

- Checked: a create-skill run that writes (for `create-backlog.cs`, `AZDO_DRY_RUN` set to `false`). A dry run writes nothing and is never stopped.
- Stopped: a direct command that creates an item - an Azure DevOps REST `POST`/`PATCH` to `_apis/wit/workitems/$<type>`, `az boards work-item create`, `gh issue create`.
- Not gated (ADR 0454): comments, links, tags, State and sprint changes on items that already exist.
