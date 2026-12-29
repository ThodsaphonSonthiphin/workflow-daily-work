# Starting a Task is setting it Active on the board, and the Task table holds each Task's State

> **Superseded in part by ADR 0498 (2026-12-29).** Decision 3 says the skill writes each Task's State into the Task table file and the gate reads it. Now: nothing is copied; `update-ticket.cs` reads the Predecessors' State from the board when a Task is set Active.

```mermaid
flowchart TD
    Q{"the hook of ADR 0493 must see a Task start.
    Nothing sets a Task's State today.
    What is the start?"} -->|chosen| A["resolve-the-ticket offers to set the Task
    Active through update-ticket.cs, on the
    person's yes; the gate checks that run"]
    Q -->|rejected| B["a local script writes 'started' to a file:
    no hook forces the script to be called, so
    the order is again only a request"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0493 (the hook and the rank), ADR 0476 (`update-ticket.cs` is the one way to
  change a ticket), ADR 0460 (do and verify starts from a Task)

Decided 2026-12-29 by Pon: "ยอม ตั้ง Active ได้ ใช้ Azure DevOps เป็นหลัก" (yes, it may set Active;
Azure DevOps is the main tracker).

## Context

A hook sees a command, never the chat. `resolve-the-ticket` is read-only on the board, and no
loaded skill sets a Task's State when its work starts, so "a Task starts" is no command today.

## Decision

1. At do and verify, after the person's yes to the Task, `resolve-the-ticket` offers one
   `set-state` operation that sets that Task to its in-progress State, through `update-ticket.cs`.
   The person answers the gate's question as for any ticket change (ADR 0476).
2. The gate denies that run while a Task the started Task comes after is not done, and names it:
   "`t3` comes after `t2` (#481), which is not done".
3. The gate reads no tracker. On every call the skill writes the State it has just read for each
   Task (step 1 reads every child) into the Task table file. A table older than the board makes
   the gate deny; calling the skill again refreshes it.
4. **Azure DevOps only.** A GitHub issue has no in-progress State, so on GitHub only the create-run
   check of ADR 0493 applies.

## Consequences

- The skill's "read-only on the board, always" rule gets this one exception; it still writes
  nothing without a yes.
- Work started without setting the State is not seen by the hook. The gate guards the way through
  the skill, not every way to start work.
