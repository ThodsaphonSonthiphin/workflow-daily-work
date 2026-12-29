# The Tasks on the first path that runs come before the rest

```mermaid
flowchart TD
    Q{"a ticket needs three screens, each with a
    table, an API and a screen. In what shape
    is the work ordered?"} -->|chosen| A["one thin path end to end first, until it runs
    and can be looked at; then the rest. The
    person names the Tasks on that path once,
    at the plan"]
    Q -->|rejected| B["layer by layer - all tables, all APIs, all
    screens: nothing runs until the last layer,
    so a wrong assumption is found last"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0499 (the rank), ADR 0498 (Tags on the board)

Decided 2026-12-29 by Pon: "ตกลง ทำเส้นแรกให้รันได้ก่อน" (agreed: make the first path run
first). Pon's rule at the start: "พยายามทำ app หรืออะไรก็ตามให้รันได้ก่อน".

## Decision

1. At the plan stage, when the Task table is filled, `resolve-the-ticket` asks once per ticket:
   "Which Tasks must be done before this runs, or can be looked at, for the first time?"
2. Each Task the person names gets the Tag `order:first-run`.
3. In the rank of ADR 0499 it is criterion 2, after `order:wait` and before the count of Tasks
   that come after: wait, **first-run**, blocks, chain, risk, id.
4. "It runs already" is an answer: no Task is tagged, and the rank is ADR 0499's. The skill writes
   that answer in the Task table file, as the line `First run: runs already`, so the question is
   not asked again.
5. For click work, "runs" is the first end-to-end result measured in the first environment.
6. Not enforced, like every rank (ADR 0493, decision 5).

## Consequences

- The Task table file gets one more line the skill reads back: `First run: <keys>` or
  `First run: runs already`. Before the Tasks exist, it is where the answer is kept; the Tags are
  set after the create run, in the same `update-ticket.cs` run that adds the Predecessor links.
