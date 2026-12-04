# resolve-the-ticket: a gap's work moves to another ticket only when four tests hold, and the row passes only after the owner accepts

```mermaid
flowchart TD
    Q{a NOT READY row needs work outside this ticket} -->|chosen| A["move it only when (1) this ticket did not cause it,
    (2) it cannot be fixed in this ticket's systems,
    (3) no open ticket covers it (read the board first),
    (4) a named owner accepts; the row reads
    'differs by decision' only after the owner accepts"]
    Q -->|rejected| B["move any gap that is hard to close to a new
    ticket: tickets multiply, some with no owner,
    and the row passes on our own say-so"]
```

Decided 2026-12-04 by Pon ("ทำ 1-5", reflect item 3), after Pon challenged the move of a row's work to a new ticket on MackayGoodwin/Elevate Task #394: "ใช้หลักการอะไรถึงย้ายงานไป ticket ใหม่ ถ้าทำแบบนี้ไปเรื่อยๆ ทิคเกตจะงอกเรื่อยๆไหม" (what rule moves work to a new ticket; will tickets keep multiplying). The skill had no rule; the agent recommended the move without stating one. In that case tests 1-3 held (the apps signed in as the server admin before the ticket; the fix is in another team's start-up code and pipeline; a board search found no open item) and test 4 was open (the owner had not answered).

Change: `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md` section 4.5 adds "Moving a gap's work to another ticket". It refines ADR 0339 (the skill does no work itself: the new ticket is created by the tracker skill on the person's yes) and the Differs rule of 4.2 (an approved decision: here the owner's acceptance).
