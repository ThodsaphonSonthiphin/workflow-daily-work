# A hook stops a Task started before its dependency, and a script ranks the ready ones

```mermaid
flowchart TD
    Q{"resolve-the-ticket picks the next Task badly.
    What makes the pick right, and what
    enforces it?"} -->|chosen| A["the Task table names what each Task comes
    after; the tracker gate denies a create run
    with a dependency not declared, and denies
    starting a Task whose dependency is not done;
    a script ranks the Tasks that are ready"]
    Q -->|rejected| B["a better ordering rule in the skill's prose
    only: nothing checks it, and each call works
    the order out again"]
    Q -->|rejected| C["the hook also denies starting any Task that
    is not rank 1: the person can no longer start
    another ready Task on purpose"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0336 (the briefing's suggested order, whose rule this replaces), ADRs 0454-0458
  (the Task table and the tracker gate), ADR 0476 (a ticket changes only through `update-ticket.cs`)

Decided 2026-12-29 by Pon: "ต้องมี hook มากำกับ" (a hook must enforce it), and on the three
strengths offered: "เอาตามที่แนะนำ ไม่เอาแบบเข้มสุด" (the recommended one, not the strictest).

## Context

`resolve-the-ticket` chooses work in three places: the briefing's suggested order, the child of a
Feature it proposes, and the Task that do and verify starts from. Its only written rule is the
briefing's: "the task nothing waits on, then each task as its points close, last the task that
waits on the most". That rule sorts by what a task waits **on**. It never asks what a task
**blocks**, so a report nobody waits for is proposed before the shared table three tickets need.

The Task table has one line per AC line, logic rule, spec item and environment. Its `Waits on`
cell names Decision tickets only: a Task that must follow another Task is written nowhere. The
order is printed in chat and kept in no file, so the next call works it out again.

## Decision

1. **The Task table records Task-to-Task dependencies.** Each Task says which Tasks it comes after.
2. **The tracker gate denies a create run** when a Task has not declared its dependencies, names a
   key the table does not have, or the dependencies form a cycle. This is the proof that the
   dependencies were looked for before any Task exists.
3. **The tracker gate denies starting a Task** (its State set to in progress through
   `update-ticket.cs`) while a Task it comes after is not done.
4. **A script ranks the Tasks that are ready**, from the Task table. The skill prints the script's
   order and its reason; it does not work an order out itself.
5. **The rank is not enforced.** The person may start any ready Task. The hook stops only what is
   wrong for certain: a dependency skipped.

## Consequences

- A hook sees a command and the files on disk, never the chat. So "done" must be readable from a
  file; where it is written is a later decision.
- A judgment the rank uses (what is risky, what is on the thinnest path that runs) must be a value
  in the table, or the script cannot use it.
- The suggested-order sentence of ADR 0336 is replaced by the script's output.
