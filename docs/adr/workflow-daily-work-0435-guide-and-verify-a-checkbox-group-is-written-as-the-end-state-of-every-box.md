# guide-and-verify: a checkbox group is written as the end state of every box

```mermaid
flowchart TD
    Q{a step sets a group of boxes<br/>such as run-after statuses} -->|chosen| A["write every box with its final value -
    'is successful ☑, is skipped ☑, has failed ☐,
    has timed out ☐' - so the line is also the
    person's self-check"]
    Q -->|rejected| B["name only the boxes to tick - 'is successful and
    is skipped' left the other box to chance: two saves
    each kept one of the two boxes"]
```

Ruled 2026-11-06 by the user (Pon) through `/reflect` ("do all"), in a client project's session
that built a low-code flow. A step said "Run after: <the previous action> is successful and is
skipped"; the first two saves each held one of the two boxes, and the step passed only on the third
save.

Renumbered from 0291 on 2026-12-03: those numbers belong to the media-workflows ADRs.
