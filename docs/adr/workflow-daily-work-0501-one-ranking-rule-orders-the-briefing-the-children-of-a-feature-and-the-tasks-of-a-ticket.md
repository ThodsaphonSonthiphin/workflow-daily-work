# One ranking rule orders the briefing, the children of a Feature and the Tasks of a ticket

```mermaid
flowchart TD
    Q{"resolve-the-ticket chooses work in three
    places. Which of them use the rank of
    ADRs 0499-0500?"} -->|chosen| A["all three: the same script, given Tasks or
    given the children of a Feature with their
    Predecessor links"]
    Q -->|rejected| B["only the Task of a ticket: a Feature would
    still propose the child nothing waits on,
    the fault this work started from"]
```

- **Status:** Accepted
- **Date:** 2026-12-29
- **Supersedes in part:** ADR 0336 (the suggested order's rule: "the task nothing waits on … last
  the task that waits on the most")
- **Builds on:** ADRs 0493, 0499, 0500

A ruling of the agent, 2026-12-29, following from Pon's decisions in ADRs 0493-0500; Pon was told
in the same session.

## Decision

1. **The Tasks of a ticket** (do and verify): the script ranks the ticket's Tasks.
2. **The children of a Feature**: the script ranks the children that are not skipped, from the
   Predecessor links between them and their Tags. The child proposed is rank 1.
3. **The briefing's suggested order**: after "send every question of group 1 in one round", the
   list is the script's order over what the briefing's map shows, not an order worked out in
   prose. Where no Task exists yet, the map's arrows are the links.
4. Every proposal carries the script's reason line.
