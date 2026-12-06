# The Reveal card redraws the flow's picture with the path of the business reason highlighted

```mermaid
flowchart TD
    Q{"where does the UML picture appear in a sitting?"} -->|chosen| A["c: before the answer, the flow's picture with facts only;<br/>in card line ① the same picture again, the steps<br/>the business reason runs through highlighted, the rest faded"]
    Q -->|rejected| B["a: before the answer only - the card stays text,<br/>and the reason is told, not shown"]
    Q -->|rejected| C["b: in the card only - the question loses the picture<br/>its facts come from (ADR 0410)"]
```

Status: accepted (Pon, 2026-12-06, "c", on Claude's recommendation).

The picture before the question carries facts and no reason (ADRs 0390, 0391). The card is where
the reason belongs (ADR 0369), so the card shows it on the picture the person already knows: the
same diagram, with the steps and handoffs the reason passes through highlighted and the others
faded, and line ① of the card naming them in words as well. No new notation is taught for the card.
A separate diagram of another kind (ADR 0467) appears in the card only when the reason needs a fact
neither the activity nor the sequence diagram carries.
