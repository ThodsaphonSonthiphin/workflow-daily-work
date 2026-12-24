# A hook checks all four scrutinize steps once, when the review ends

```mermaid
flowchart TD
    Q{"how does a hook hold scrutinize
    to its four steps?"} -->|chosen| A["one check when the review ends: evidence for
    all four steps, or the turn is held"]
    Q -->|rejected| B["one step at a time: the hook hands out the next
    step after each one; nearly twice as slow, and
    the code was still read in step 1"]
    Q -->|rejected| C["only the simpler way and the verdict: the parts
    most often seen missing or asked about; nothing
    holds steps 2 and 3"]
```

- **Status:** Accepted (design in progress: how each step is proved is not decided yet)
- **Date:** 2026-12-24
- **Builds on:** ADR 0475 (a Stop hook that runs a checker on a check record), ADR 0483 (the Practice card gate)

Decided 2026-12-24 by Pon ("a"), as the agent recommended.

## Context

Measured on the local transcripts, 23 November to 24 December 2026: 168 runs of `scrutinize` in a
main session, 151 of them with a finished report. The counts come from words in the replies, so
they are approximate.

| what the finished report lacks | count |
|---|---|
| any sign that a simpler way was considered (step 1, which the skill calls mandatory) | 27 to 51 |
| any `file:line` | 11 |
| a verdict | 6 |
| a cited file that no tool call of the session had shown | 2 |

After a typed `/scrutinize` the next prompt was "fix all" in 25 of 51 finished reviews, so a
missing step 1 can turn into work that nobody asked whether to do.

The step-at-a-time hook was tried on 2026-12-24 for the AI Driver, `scrutinize` alone, three runs
on one made-up pull request. All four steps came in order each time, but Claude made 8 tool calls
in step 1 and 0 to 3 in steps 2 to 4 together. The median was 573 seconds, against about 300 for
ten runs without it. The runs shared the machine with other runs, so the times are rough.

## Consequences

- The order or the place of tool calls cannot prove a step: a good review reads most of the code
  in step 1. The evidence must be something the review states for each step.
- The hook can prove that a file was opened. It cannot prove that the analysis is right.
- The AI Driver's page does not learn the step live from this hook. The Driver can add a
  step-at-a-time hook to the runs it starts, without slowing the live sessions.
