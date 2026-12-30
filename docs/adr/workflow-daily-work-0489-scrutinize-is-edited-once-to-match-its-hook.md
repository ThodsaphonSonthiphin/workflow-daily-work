# scrutinize is edited once, to match its hook

```mermaid
flowchart TD
    Q{"scrutinize is frozen, and its hook needs an
    evidence record: who tells the agent
    to write it?"} -->|chosen| A["the skill: it gains a step that writes the
    record; the review steps are not touched"]
    Q -->|rejected| B["the hook, when it holds the turn: every
    review is held at least once"]
    Q -->|rejected| C["a second hook, when the skill loads: the rule
    lives in two places and a reader of the skill
    does not see it"]
```

- **Status:** Accepted
- **Date:** 2026-12-24
- **Builds on:** ADR 0488 (one check of all four steps when the review ends)
- **Narrows:** ADR 0084 (`scrutinize` is not edited)

Decided 2026-12-24 by Pon: "แก้สกิลได้ ให้ตรงกับ hook" (the skill may be edited, to match the hook).

## What changes

- `scrutinize/SKILL.md` gains what the hook needs: a step that writes the evidence record. Its
  stance, its four steps and its report keep their meaning.
- The same change records the file's new hash in the vendoring manifest (ADR 0088).

## What stays

- `scrutinize` stays a frozen file: any other edit is still reported by the resync checker and
  needs its own decision. The first one since is D-095 (2026-12-30): its `effort` line is removed.
- `scrutinize-dispatch` is not changed. A dispatched reviewer does not read `scrutinize`, and its
  report is read by a controller, not by this hook.
