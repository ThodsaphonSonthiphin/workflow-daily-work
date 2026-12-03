# architect-and-verify: a finished document drafts one Task for the next environment's document

```mermaid
flowchart TD
    Q{architect-and-verify finishes the<br/>document for one environment} -->|chosen| A["draft one Task - write the <next environment>
    document - under that environment's Environment Story;
    the user approves, then it is created"]
    Q -->|rejected| B["copy the other-environments line into every change
    step - the next document re-runs every row and change
    anyway, so the lines would be written twice"]
    Q -->|rejected| C["no change - the next environment's work waits on
    someone remembering to start its document"]
```

Ruled 2026-12-03 by the user (Pon), option C. architect-and-verify already keeps one document per
environment ("a second environment is a second document"), and its change steps are a copy of
guide-and-verify's method (ADR 0231), so the gap is the same: nothing put the next environment's
work on the board. The next environment comes from the project's environment chains (ADR 0429);
the Story and the draft-then-approve step are guide-and-verify's (ADRs 0425, 0426).
