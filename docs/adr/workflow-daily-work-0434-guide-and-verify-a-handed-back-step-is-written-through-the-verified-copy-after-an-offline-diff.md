# guide-and-verify: a handed-back step is written through the verified copy, after an offline diff

```mermaid
flowchart TD
    Q{the person may let the agent write, but clicks to learn -<br/>then says "do it for me" for one step} -->|chosen| A["the one step is the agent's, made the way Phase 4
    checks it: write through the copy the after-check
    reads; build offline from the last snapshot and write
    only when the diff equals the Phase 2 assertion;
    re-read the last-modified stamp before the write;
    measure after a refusal as after a success, side
    copies and links too; log it as an exception"]
    Q -->|rejected| B["keep 'do not do it for them' with no exception - the
    boundary section was written for changes that are the
    human's by rule; here the human chose who acts, step by
    step, and asked in their own words"]
    Q -->|rejected| C["any write tool the agent holds, checked afterwards - a
    tool that rebuilds its save from a second copy changed
    what nobody asked it to touch, and the refused save was
    taken as harmless"]
```

Ruled 2026-11-06 by the user (Pon) through `/reflect` ("do all"), in a client project's session
that built a low-code flow. Pon handed back about 7 single steps. A flow tool's save, refused
with 400, left the flow's second copy with its connections emptied (the designer showed an invalid
connection) while the copy the agent checked was intact; Pon found it first and repaired it in 2
steps. The method above, used later in the same session through the copy the after-check reads,
caught a script bug in the offline diff, proved a refusal changed 0 keys, and wrote exactly the 40
expected keys.

Renumbered from 0290 on 2026-12-03: those numbers belong to the media-workflows ADRs.
