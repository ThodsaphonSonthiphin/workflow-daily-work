# guide-and-verify: the other-environments line has three values, and "travels" needs a source

```mermaid
flowchart TD
    Q{what may a step's<br/>other-environments line say?} -->|chosen| A["three values - travels with the release (a check
    line on the Task), do again (a do line, with the
    other environment's value), this environment only
    (a Do not line); travels needs a doc link or a
    measurement, unproven is written as do again, unproven"]
    Q -->|rejected| B["the writer's judgement with no source -
    'a current value does not travel' was believed
    in this session and is false"]
    Q -->|rejected| C["ask the user for every step"]
```

Ruled 2026-12-03 by the user (Pon): "3 values + A". The rule extends Phase 2 ("the predicted
outcome is a claim, and it needs evidence") to the claim that a step travels. The case that showed
the need: while grilling this change, the agent's example said a Power Platform environment
variable's current value does not travel with the solution; Microsoft Learn says it is exported
unless "Remove from this solution" is chosen, and announces a coming "Export value" toggle that
will change the default. A wrong "travels" leaves Production broken; a wrong "do again" costs one
check. "This environment only" exists so test data, probes and placeholder values reach the other
environment's Task as a Do not line, never as work.
