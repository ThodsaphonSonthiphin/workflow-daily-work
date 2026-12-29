# Enabling work gets its own `En-n` lines in the Task table, and a table with none must say `En: none`

```mermaid
flowchart TD
    Q{"work that no AC line states - a shared table,
    a migration, a pipeline, an access request -
    has no line in the Task table.
    Where does it go?"} -->|chosen| A["its own line En-n with its own Task; a table
    with no such work carries one line En: none,
    and the gate denies a create run without
    either"]
    Q -->|rejected| B["inside the first Task that needs it: the
    ranking script cannot see that a second Task
    needs it too, so nothing says which is first"]
    Q -->|rejected| C["En-n lines, but none required: a table
    without them means 'no enabling work' or
    'nobody asked', and the gate cannot tell"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0493 (the rank reads only the Task table), ADRs 0454-0455 (the Task table),
  ADR 0429 (an `Env:` line says `not needed` in words - the same pattern)

Decided 2026-12-29 by Pon: "ตกลง เอาแถว En-n กับบังคับ En: none" (agreed: `En-n` lines, and
`En: none` is required).

## Context

The Task table has one line per thing the ticket states. Work that must exist first and that the
ticket never states has no line, and it is often the work that blocks the most Tasks.

## Decision

1. **`En-n` lines.** Enabling work is a line `En-1`, `En-2` … with its own Task key. Its *What the
   ticket asks* cell says what must exist, in the person's words, and which lines need it.
2. **Asked at the plan stage**, when the Task table is filled: for each Task, "what must exist
   before this can be done or tested, that no line covers?" Each answer is an `En-n` line.
3. **`En: none`.** A table with no enabling work carries the line `En: none`, Task cell
   `not needed`. The skill writes it on the person's answer.
4. **The gate denies a create run** for a table with neither an `En-n` line nor `En: none`.
5. A ticket that is itself a Task has no Tasks to order and needs neither.

## Consequences

- The gate's `not needed` rule, today allowed only on an `Env:` line, also allows `En: none`.
- A Task table written before this decision has neither line; its next create run is denied until
  the question is answered once.
