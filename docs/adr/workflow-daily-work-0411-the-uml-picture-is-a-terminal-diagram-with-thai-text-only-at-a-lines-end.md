# The UML picture is a terminal diagram in the chat, with Thai text only at the end of a line

```mermaid
flowchart TD
    Q{"how is the UML picture<br/>of ADR 0410 drawn?"} -->|chosen| A["in the chat, Unicode box-drawing in a fenced block<br/>(ADR 0010): every word stands at the end of its line,<br/>no border or line follows text, width 50 columns or less"]
    Q -->|rejected| B["Mermaid in the chat - shows as source text in a<br/>terminal and possibly in other harnesses;<br/>ADR 0390's reason stands"]
    Q -->|rejected| C["a file (HTML or .md) and its path - the question<br/>and the picture it takes its facts from<br/>are then in two places"]
    Q -->|rejected| D["a small picture in the chat and the full one in<br/>a file - two copies to keep the same"]
    Q -->|rejected| E["closed boxes with Thai inside - Thai vowel and tone<br/>marks take no column, so a right border after<br/>Thai text lands in a different column per reader"]
```

Ruled 2026-11-30 by the user ("เลือก A ตามที่แนะนำ"), on Claude's recommendation.

The picture must sit in the chat, where the question names its parts, and must look the
same in every harness (Claude Code CLI, the VS Code panel, Antigravity). A terminal diagram
is the repo's answer for that (ADR 0010). Thai text breaks a closed box: a line such as
`│ เจ้าหนี้ │` has more code points than columns, and how a reader's font and terminal
count them cannot be known from the skill. So the rule is about text, not about Thai: no
border, arrow or label may follow text on the same line. A shape opens on the left (`┌─`,
`│`, `└─`) and its words end the line. Labels that must sit between two shapes, such as a
multiplicity or a guard, go on their own line.

The test blocks shown with the question were not reported on; the rule does not depend on
them, since it holds whatever a reader's terminal does.
