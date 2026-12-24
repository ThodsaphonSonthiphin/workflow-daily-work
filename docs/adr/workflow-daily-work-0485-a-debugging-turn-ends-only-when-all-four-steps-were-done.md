# A debugging turn ends only when all four steps were done

```mermaid
flowchart TD
    Q{"may a debugging turn end with a step
    of debug-mantra not done?"} -->|chosen| B["no: all four steps are done before the turn
    ends; after three blocks the turn is let go
    with a warning"]
    Q -->|rejected| A["yes, when the step is reported as not reached
    with its reason and no cause is stated:
    recommended by the agent; a step could be
    left out by writing not reached"]
```

- **Status:** Accepted
- **Date:** 2026-12-24
- **Builds on:** ADR 0484 (the hook checks every debugging turn), D-021 (a gate lets go after three blocks)

Decided 2026-12-24 by Pon ("b"), against the agent's recommendation.

## Consequences

- `debug-mantra` says the opposite for a bug that cannot be reproduced: stop, and do not
  hypothesise. The skill and the hook cannot both hold as written; which one changes is the next
  decision.
- A turn that waits for the person (a look at their screen, a test only they can run) cannot
  finish the steps. It is blocked up to three times and then ends with a warning.
- The agent may write hypotheses only to reach three. The hook cannot tell those from real ones.
