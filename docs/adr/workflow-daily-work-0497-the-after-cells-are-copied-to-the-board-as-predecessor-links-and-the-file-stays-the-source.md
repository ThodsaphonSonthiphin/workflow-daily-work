# The After cells are copied to the board as Predecessor links, and the file stays the source

> **Superseded in part by ADR 0498 (2026-12-29).** Decision 2 says the file is the source. Now: once a Task exists the board is; when they differ the board is right.

```mermaid
flowchart TD
    Q{"the ## Tasks table is a file in the runbook
    home. Does the board show which Task
    comes after which?"} -->|chosen| A["yes: after the create run the skill offers one
    update-ticket.cs run that adds a Predecessor
    link per After key; the file stays the source
    the gate and the script read"]
    Q -->|rejected| B["no, the file only: a teammate who takes a
    Task from the board cannot see that it
    waits on another"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0496 (the `## Tasks` table), ADR 0476 (`update-ticket.cs`, which already has
  `add-predecessor` and `remove-predecessor`)

Decided 2026-12-29 by Pon: "B" (copy to the board), of the two offered.

## Decision

1. After a create run, and after any change to an `After` cell, `resolve-the-ticket` offers one
   `update-ticket.cs` run: `add-predecessor` for each After key that has no link, and
   `remove-predecessor` for a link between two Tasks of the table that no After cell names.
2. **The file is the source.** The gate and the ranking script read only the file.
3. A Predecessor link on the board between two Tasks of the table that the file does not have is
   reported in one line at the briefing: "#482 has Predecessor #480 on the board; the table does
   not. Which is right?" The skill changes neither without the person's answer.
4. Azure DevOps only; GitHub's backend is not changed here.

## Consequences

- One more yes per ticket, after the create run.
- Two places can disagree; rule 3 is how the person learns of it.
