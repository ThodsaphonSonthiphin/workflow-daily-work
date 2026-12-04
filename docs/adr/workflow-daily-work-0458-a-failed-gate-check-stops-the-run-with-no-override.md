# A failed gate check stops the run, with no override

```mermaid
flowchart TD
    Q{"a check of ADR 0457 fails:
    what does the hook do?"} -->|chosen| A["deny: the run is cancelled, the reason
    goes back to the agent, the way through
    is to finish the plan"]
    Q -->|rejected| B["ask the person: a quick approve
    lets the same mistake through again"]
    Q -->|rejected| C["deny with a written override line in the table:
    a second way through to maintain; closing the
    Decision ticket as out of scope already records it"]
```

Decided 2026-12-04 by Pon ("A").

The person asked to force the order, so the hook answers `deny` (PreToolUse `permissionDecision`), which holds in every permission mode, `auto` and `bypassPermissions` included. Its reason names the failed check and the lines, Decision tickets or keys behind it, so the agent can go back to the plan stage. The only way through is the normal one: finish the plan - for example close a Decision ticket as out of scope, which is itself a recorded decision - and show the Task table again.

The hook also fails closed: if the gate script itself errors or times out, the run is stopped, not let through.
