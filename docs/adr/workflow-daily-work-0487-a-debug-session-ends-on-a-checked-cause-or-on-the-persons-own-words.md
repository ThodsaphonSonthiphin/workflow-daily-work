# A debug session ends on a checked cause or on the person's own words

```mermaid
flowchart TD
    Q{"when does the hook stop
    checking for debugging?"} -->|chosen| A["when the cause is found with all four steps
    done, or when the person says stop or changes
    the subject, quoted and checked"]
    Q -->|rejected| B["after the turn that loaded the skill: 14 of 29
    causes were first stated in a later turn"]
    Q -->|rejected| C["when the session ends: other work after the
    debugging is blocked too"]
```

- **Status:** Accepted
- **Date:** 2026-12-24
- **Builds on:** ADR 0484 (every debugging turn is checked), ADR 0485 (all four steps done)

Decided 2026-12-24 by Pon ("a").

- A debug session starts when `debug-mantra` is loaded.
- Evidence adds up over its turns: a step that is done is not done again in the next turn.
- The agent cannot end it alone. When the person ends it, the record quotes the person's words and
  the hook checks that the person typed them in this debug session, after the message that
  opened it: that message asked for the debugging, so it cannot end it.
