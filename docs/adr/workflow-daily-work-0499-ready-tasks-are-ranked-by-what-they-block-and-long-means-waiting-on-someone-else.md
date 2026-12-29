# Ready Tasks are ranked by what they block, and "long" means waiting on someone else

```mermaid
flowchart TD
    Q{"two Tasks are ready: a 3-day report nobody
    waits for, and a half-day shared table that
    three Tasks wait for. Which is first?"} -->|chosen| A["the one that blocks: rank by the Tasks that
    come after it; 'long' counts only when the
    time is spent waiting on someone else"]
    Q -->|rejected| B["the longer one first, by an hour estimate: an
    estimate is a guess, and three Tasks stand
    still while the big one that blocks nothing
    is built"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Builds on:** ADR 0493 (a script ranks, the rank is not enforced), ADR 0498 (links, States and
  Tags are read from the board)

Decided 2026-12-29 by Pon: "ตกลง งานที่บล็อกคนอื่นก่อน" (agreed: the work that blocks others
first). Pon's rule at the start was "อันไหนบล็อกเยอะ หรือต้องใช้เวลานานมาทำก่อน" (what blocks
the most, or takes long, first); this decides the case where the two disagree.

## Decision

A Task is **ready** when it is not done, not in progress, and every Predecessor is done. The
script orders the ready Tasks by these, the first that differs deciding:

1. **Waits on someone else** - a Task tagged `order:wait` (an access request, an approval, an
   answer). It is started first so that the wait runs beside the other work.
2. **How many Tasks come after it**, through the whole chain of links - more is first.
3. **How long the longest chain after it is** - longer is first.
4. **Risk** - a Task tagged `order:risk` (nobody knows yet whether it can be done).
5. **The Task's id** - lower is first, so the same board always gives the same order.

No hour estimate is read. A big Task that blocks nothing is not first for being big.

The script prints, for each ready Task, the criterion that placed it: "`t0` #479 first - 3 Tasks
come after it (#480, #481, #482)". The skill prints that line as the evidence of its proposal.

## Consequences

- Criteria 2 and 3 need nothing filled in: they are counted from the links.
- The two tags are optional. With none set, the order is by what blocks.
- "Runnable first" is not in this list; it is decided on its own.
