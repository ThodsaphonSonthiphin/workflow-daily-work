# learn-the-business shows a UML picture before the question, and the question takes its facts from it

```mermaid
flowchart TD
    Q{"where in a sitting does UML appear,<br/>and what is it for?"} -->|chosen| A["before the question (step 2, SHOW): a UML picture<br/>matched to the Business part's kind; the question<br/>takes its facts from it (ADR 0391 unchanged)"]
    Q -->|rejected| B["in the Reveal card, after the answer - the person<br/>still guesses the facts the lines cannot carry,<br/>and the picture teaches notation more than business"]
    Q -->|rejected| C["only in the Business note, growing each sitting -<br/>nothing changes in the sitting, where the<br/>learning happens"]
```

Ruled 2026-11-30 by the user ("เลือก A ตามที่แนะนำ"), on Claude's recommendation. Status:
accepted; carried out by ADRs 0467-0473 (2026-12-06), on the Sitting page.

The Business flow's plain lines (ADR 0390) carry one shape of fact: a person, an action, a
handoff. Most parts asked so far are not of that shape - in the user's Business note for one
project, six of seven rows are of kind data, rule, people or output. Facts such as "one code
per case, shared by every creditor of the case" (a multiplicity), the states of a thing, or
who may and may not do something can only be written as sentences on a process line. A UML
picture matched to the part's kind carries them, and ADR 0391's rule then lets the question
reach them: every fact the question needs is on the picture, the answer is not.

Left to later ADRs: which diagram goes with which kind, whether the picture replaces the
plain lines or sits beside them, how it is drawn in a chat that may not render a diagram
language, and how Source marks sit on it. ADR 0390 is not superseded by this ADR alone.
