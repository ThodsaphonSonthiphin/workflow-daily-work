# A hook holds every debugging turn to all four steps of debug-mantra

```mermaid
flowchart TD
    Q{"when does the debug-mantra hook
    hold the agent?"} -->|chosen| B["at the end of every turn that is debugging:
    all four steps are checked, three or more
    hypotheses included"]
    Q -->|rejected| A["only when the agent says it found the cause:
    the lighter check, recommended by the agent;
    a turn that names no cause is never checked"]
    Q -->|rejected| C["before a code file is edited: no run edited code
    before looking at evidence, and it would block the
    temporary logging that step 2 asks for"]
```

- **Status:** Accepted; how each step is proved: D-056, D-057
- **Date:** 2026-12-24
- **Builds on:** ADR 0475 (a Stop hook that runs a checker on a check record), ADR 0483 (the Practice card gate)

Decided 2026-12-24 by Pon ("b"), against the agent's recommendation of the lighter check.

## Context

Measured on the local transcripts, 13 November to 23 December 2026: 50 real runs of
`debug-mantra`. The counts come from words in the replies, so they are approximate.

| what | count |
|---|---|
| the recital was missing from the first turn | 33 of the 45 runs where it was due |
| code edited in the first turn before any command was run | 0 |
| a cause was stated within the first 12 turns | 29 |
| of those, fewer than three numbered hypotheses | 19 |
| of the 11 that looked weak and were read by eye, a cause clearly stated before it was tested and then taken back | 1 |

The one clear failure (23 December): the agent said a call waited for ever because a timeout was
0, before it had read the call's transcript; the transcript showed that it asked again after 5
minutes.

## Consequences

- Turns whose evidence was already enough are held too, when they show fewer than three
  hypotheses. That cost was stated before the choice.
- The hook can prove that a command ran. It cannot prove that the command was the right test.
- The recital is a separate question: it belongs at the start of the work, where a check at the
  end of the turn cannot put it.
