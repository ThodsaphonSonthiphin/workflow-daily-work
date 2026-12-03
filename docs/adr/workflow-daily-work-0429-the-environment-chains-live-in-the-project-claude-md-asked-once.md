# guide-and-verify: the environment chains live in the project's CLAUDE.md, asked once

```mermaid
flowchart TD
    Q{how does the skill know which<br/>environments come after this one?} -->|chosen| A["an Environments section in the project's
    CLAUDE.md / AGENTS.md, one chain per area; asked once
    when missing and written there in the same turn; each
    runbook header names where it is done and what comes
    after"]
    Q -->|rejected| B["ask at every runbook - the same question
    again and again, and names that differ per card"]
    Q -->|rejected| C["hard-code Dev, Test, Production - wrong for an
    area whose chain is Staging, UAT, Production, and
    for an outside system such as a vendor's portal"]
```

Ruled 2026-12-03 by the user (Pon). The pattern is the ADR prefix's (grill-then-plan ADR-FORMAT:
ask once, write the answer into CLAUDE.md before using it), so every runbook and every Environment
Story uses the same environment names. The client project that raised this has two chains (a
low-code platform Dev → Test → Production, and an app Staging → UAT → Production). A system outside
any chain, such as a vendor portal where someone must allow the Production IP, can still be named
on a step's line; its Task goes under the Environment Story of the matching environment.
