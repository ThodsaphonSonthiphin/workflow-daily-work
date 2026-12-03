# guide-and-verify: a mode classifies an existing runbook; a project's backfill is a separate plan

```mermaid
flowchart TD
    Q{what happens to runbooks written<br/>before the other-environments line?} -->|chosen| A["the skill gains a mode that adds the line to each step
    of an existing runbook and drafts the Environment Story;
    a separate plan in the project runs it on the runbooks
    with Production content first"]
    Q -->|rejected| B["skill change only, old runbooks wait for a re-check -
    closed tickets are never checked again, and three of
    them hold Production work"]
    Q -->|rejected| C["skill change and a backfill of all 22 runbooks in one
    plan - two repos and two reviews mixed together"]
```

Ruled 2026-12-03 by the user (Pon), option B. The same mode answers a `not classified` row of
resolve-the-ticket's check (ADR 0430), so one mode serves both. The skill plan lives in this repo;
the client project's backfill is its own plan afterwards, in that project, starting with the
runbooks that already name Production work (about 10), then the rest, whose steps default to
"do again, unproven".
