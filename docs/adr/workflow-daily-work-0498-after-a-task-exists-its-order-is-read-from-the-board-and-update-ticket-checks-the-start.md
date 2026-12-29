# After a Task exists its order is read from the board, and `update-ticket.cs` checks the start

```mermaid
flowchart TD
    Q{"Azure DevOps already has Predecessor links,
    State and Tags. ADRs 0494-0497 copy them
    into the Task table file. Keep the copy?"} -->|chosen| A["no: once a Task exists, its Predecessor
    links, State and Tags on the board are what
    the tools read; update-ticket.cs reads them
    when a Task is set Active"]
    Q -->|rejected| B["keep the copy in the file and let the hook
    read it: a teammate changes the board, the
    file does not know, and the hook denies a
    start that is in fact allowed"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Supersedes in part:** ADR 0494 (decision 3), ADR 0496 (the State column, and After once the
  Task exists), ADR 0497 (decision 2: which side wins)
- **Builds on:** ADR 0493, ADR 0476

Raised 2026-12-29 by Pon: "ado ก็มีให้ใช้แล้วไม่ใช่หรอ" (Azure DevOps already has this, doesn't
it?). The ruling that follows from it is the agent's: use what the tracker has, copy nothing.

## Context

ADRs 0494-0497 put the start check in the hook. A hook reads no tracker, so State and the
dependencies were copied into the Task table file. But `update-ticket.cs` reads the ticket from
the board on every run, and the hook already forces every ticket change through it (ADR 0476).
The check can sit where the board is already read.

## Decision

1. **Before the Tasks exist**, `After` is written in the `## Tasks` table (ADR 0496): nothing is on
   the board yet. The gate still denies a create run with an empty After cell, an unknown key or a
   cycle (ADR 0493, decision 2).
2. **At the create run**, each After key becomes a Predecessor link (ADR 0497, decision 1).
3. **After that the board is what the tools read.** The `## Tasks` table has no State column. When
   a link on the board and an After cell differ, the board is right; the skill says so in one line
   at the briefing and offers to bring the file in line.
4. **The start check is in `update-ticket.cs`**, not in the hook: a `set-state` to the in-progress
   State is refused while a Predecessor of that Task is not in a done State, read at that moment.
   The message names it: "#482 has Predecessor #481, State New".
5. **`wait` and `risk` are Tags on the Task** (`order:wait`, `order:risk`), not a column.
6. The ranking script takes the links, States and Tags the skill has just read in its step 1.

## Consequences

- No stale-file denial: a teammate who closes a Task or removes a link on the board is believed.
- `update-ticket.cs` gets one more read (the Predecessors' State) on a `set-state` run.
- The hook's part is now: the create run (ADR 0493 decision 2, ADR 0495) and forcing every change
  through `update-ticket.cs` (ADR 0476, unchanged).
