# The scrutinize hook checks subagent reviews too, and lets a waiting turn end

```mermaid
flowchart TD
    Q{"which scrutinize runs does
    the hook check?"} -->|chosen| A["all: typed by the person, called by review-pr,
    and run by a subagent on one area of a big PR"]
    Q -->|rejected| B["not the subagents: on a big PR the real review
    happens there, where the person does not see it"]
    Q -->|rejected| C["only the typed ones: step 1 is missing
    most often inside review-pr"]
```

- **Status:** Accepted
- **Date:** 2026-12-24
- **Builds on:** ADR 0488 (one check of all four steps when the review ends), ADR 0417 (a big PR is split into areas), D-059 (what proves a step), D-021 (a gate lets go after three blocks)

Decided 2026-12-24 by Pon ("a"), as the agent recommended.

## Context

Measured as in ADR 0488: no sign of a simpler way in 40 of 93 finished reports inside
`review-pr`, and in 10 of 51 after a typed `/scrutinize`.

## What the hook does

- It runs when the main agent stops (`Stop`) and when a subagent stops (`SubagentStop`). A
  subagent that ran `scrutinize` is checked against its own transcript.
- In auto mode a subagent delivers its report with the `SubagentHandback` tool, before it stops,
  so the hook also runs before that call and refuses it until the record checks out. Tried live on
  2026-12-24 (Claude Code 2.1.332): the refused report was corrected and sent again.
- A turn that ends while background work of the session still runs is let go. The review is
  checked when its report comes. The harness lists the running work in the hook's input, so this
  does not rest on the agent's word. At least 3 of the 168 measured runs ended a turn this way.
- When it holds, the agent gets the list of what is missing and goes on by itself; the person
  types nothing. After three blocks the turn ends with a warning that names what is still missing.

## Consequences

- A file that only a subagent opened is not in the main transcript, so for a main review the hook
  also reads the transcripts of that session's subagents.
- A warning about a subagent that was let go is repeated to the person when the main review ends.
- After the person types something new, a turn is checked only when it writes a record or states a
  verdict, so a review the person broke off does not hold their next subject.
- A big PR can take longer when an area's subagent is held.
- `scrutinize-dispatch` runs are not checked: another skill, read by a controller (ADR 0489).
