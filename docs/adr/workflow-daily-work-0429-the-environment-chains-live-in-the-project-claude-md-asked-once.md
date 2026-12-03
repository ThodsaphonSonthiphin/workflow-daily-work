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

The order "written there in the same turn" is amended for guide-and-verify: see Amendment 1 below.

Ruled 2026-12-03 by the user (Pon). The pattern is the ADR prefix's (grill-then-plan ADR-FORMAT:
ask once, write the answer into CLAUDE.md before using it), so every runbook and every Environment
Story uses the same environment names. The client project that raised this has two chains (a
low-code platform Dev → Test → Production, and an app Staging → UAT → Production). A system outside
any chain, such as a vendor portal where someone must allow the Production IP, can still be named
on a step's line; its Task goes under the Environment Story of the matching environment.

**Amendment 1 (2026-12-03).** The order for guide-and-verify changes; where the chain is kept does
not. When `## Environments` is missing, the skill asks once, proposing the chain it can see, and
does not hold the runbook for the answer:

1. In the same reply it gives the baseline and the first step, with the header line and each line
   written for the proposed chain and marked `(chain to confirm)`.
2. When the answer is at hand, it writes it into `CLAUDE.md` first, then drops the mark, and
   corrects the lines if the chain changed.
3. A system with one visible environment proposes `after this: none`.

Reason: an eval showed that holding the runbook for the chain answer left the person with no
baseline and no first step in that reply (guide-and-verify eval 2 regressed). architect-and-verify
keeps the strict order, ask once and write the answer there before using it: its question comes at
as-built, the last step, so there is no runbook to hold. Decided by the controller's ruling during
execution, for the user (Pon) to confirm at merge.
