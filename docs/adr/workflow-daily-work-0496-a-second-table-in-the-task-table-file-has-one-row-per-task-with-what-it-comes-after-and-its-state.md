# A second table in the Task table file has one row per Task, with what it comes after and its State

> **Superseded in part by ADR 0498 (2026-12-29).** This says the `## Tasks` table has a State column and that After is read from the file. Now: the table has no State column, and once a Task exists its Predecessor links on the board are what the tools read. After in the file is the plan before the Tasks exist.

```mermaid
flowchart TD
    Q{"where is 'this Task comes after that Task'
    written, so the script and the gate can
    read it?"} -->|chosen| A["a second table, ## Tasks, in the ticket's
    Task table file: one row per Task key, with
    After and State"]
    Q -->|rejected| B["an After column on the line table: a Task on
    several lines (t3 on AC-1 and L-1) gets
    several After cells that can disagree"]
    Q -->|rejected| C["Predecessor links on the board only: the
    gate reads no tracker, so it cannot check
    them"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0493 (the gate and the rank), ADR 0494 (the table holds each Task's State),
  ADR 0455 (the Task table file)

Decided 2026-12-29 by Pon: "B".

## Context

The Task table has one row per line of the ticket, and one Task may serve several lines. A
dependency is a fact about a Task, not about a line.

## Decision

The Task table file gets a second table under the heading `## Tasks`, after the line table:

```markdown
## Tasks

| Task | What it does | After | State |
|---|---|---|---|
| `t0` #479 | Create the shared table | - | Closed |
| `t1` #480 | Load the product codes | `t0` | Active |
| `t3` #482 | The report screen | `t1` `t2` | New |
```

- **One row per Task key** named in the line table; the id follows the key once the Task exists.
- **After**: the backticked keys of the Tasks that must be done first, or `-` for none. An empty
  cell is "not decided yet", and the gate denies the create run.
- **State**: the Task's State as the skill last read it from the board; empty before the Task
  exists.
- The line table keeps its shape and its meaning: which line of the ticket is done by which Task.

## Consequences

- `tracker-gate.py` reads every `|` row of the file as a line today. It must read the two tables
  apart, by the `## Tasks` heading.
- A key in the line table with no row in `## Tasks`, or a row whose key no line names, is a
  problem the gate reports.
