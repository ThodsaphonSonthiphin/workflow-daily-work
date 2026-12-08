# Tracker items for a ticket are created only after its Task table has a Task on every line

> **Amended 2026-12-08 by ADR 0476:** changes to existing items (tags, comments, links, State) are now in scope: through update-ticket.cs, whose real run asks the person; direct update commands are denied.

```mermaid
flowchart TD
    Q{"when may the agent create tracker items
    (Tasks, Stories, Bugs) for a ticket's work?"} -->|chosen| D["only after the ticket's Task table is shown:
    one line per AC line, logic rule and spec item,
    every line names its Task, no line waits on an
    open Decision ticket; a hook stops it before that"]
    Q -->|rejected| B["stop every tracker write about the ticket
    (comments, links, tags, sprint) during the plan:
    the plan stage itself needs a question as a comment
    and a Blocked tag"]
    Q -->|rejected| N["keep it a written rule only (CLAUDE.md):
    the rule existed and Tasks were still created
    while a Decision ticket was open"]
    Q -->|rejected| M["also gate Decision tickets: they are the plan
    stage's own work and local files, not tracker items"]
```

Decided 2026-12-04 by Pon ("อยากให้สร้างทิคเกตหลังจากที่แสดงตารางเทียบ ac กับ l แล้ว", then "โอเค" to the flow below).

On a client ticket the agent created five Tasks under a Story while one of the Story's Decision tickets was still open; the open point (a spec item marked optional) had never been on the map until after the Tasks existed. The Story's AC lines and logic rules were never laid next to the planned Tasks, so the line with no Task was not seen.

The rule:

1. **The Task table.** The briefing shows one line per AC line, logic rule (L-n) and spec item of the ticket. A clear line gets its Task(s); an unclear line becomes a Decision ticket (plan stage, never gated).
2. **The plan closes the gaps.** Each closed Decision ticket fills its line's Task column.
3. **The gate.** Tracker items for the ticket's work are created only when the Task table is shown again with a Task on every line and no line waiting on an open Decision ticket.
4. **A hook enforces point 3** - a written rule alone did not hold. Decision tickets, comments, links and tags are not gated.

Open, and decided in the following records: where the Task table is saved so a hook can read it, what the hook watches, and how it is installed on a machine where the plugin itself is not installed.
