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

Ruled 2026-11-06 by the user (Pon) through `/reflect` ("do all"), in the MG-AI-Creditor-Enquiry-Agent
session that built ADO #150. Step F4-9 said "Run after: `SaveFailed` is successful and is skipped";
the saves at 08:54Z and 08:56Z each held one of the two boxes, and the step passed only at 09:00Z
on the third save.
