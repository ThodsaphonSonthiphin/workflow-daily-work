# The PR picture is a terminal UML diagram whose type matches the kind of change, with every changed part marked

```mermaid
flowchart TD
    Q{"how is the PR picture of ADR 0415 drawn?"} -->|chosen| A["a terminal diagram in the chat (ADR 0010; text only at<br/>the end of a line, as ADR 0411 rules); UML type by the<br/>kind of change (diagram-convention Rule 2); parts marked<br/>[+] added, [~] changed, [-] removed, with file:line<br/>under the picture"]
    Q -->|rejected| B["Mermaid in the chat: shows as source text<br/>in a terminal"]
    Q -->|rejected| C["an HTML walkthrough file: that is<br/>problem-description's job, and the picture<br/>would sit apart from the findings"]
    Q -->|rejected| D["always one diagram type (a flowchart):<br/>a data change or a state change<br/>reads wrong in it"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Proposed by Claude and confirmed by the user in the design recap, 2026-12-03 ("ok").

**Where and how.** In the chat, inside a fenced block: Unicode box-drawing, top to bottom,
50 columns or less (ADR 0010). No border, arrow or label follows text on the same line, so Thai
text never breaks a box; this is the rule ADR 0411 sets for `learn-the-business`'s UML picture.
That ADR is not yet committed on 2026-12-03, so this ADR states the rule itself rather than
depending on it.

**Which UML.** Chosen by the kind of change, from the table in
`plugins/dev-workflows/references/diagram-convention.md` Rule 2:

| What the PR changes | Diagram |
|---|---|
| calls or messages between components, services, jobs | sequence |
| classes, types, their fields and operations | class |
| tables, columns, keys | ER |
| an entity's states and transitions | state |
| a condition, a branch, a rule | flowchart |
| a pipeline, a dependency between projects | graph |

A PR that changes two kinds gets two pictures, at most one per kind.

**Marks.** Every part the PR touches carries `[+]` added, `[~]` changed or `[-]` removed, and
the lines under the picture give each mark's `file:line`, so the reviewer can go from the
picture straight to the code.

**Big PR (ADR 0417).** An overview picture of the areas and their seams first; each area's own
picture is shown with that area's findings.

**Re-review (ADR 0416).** The picture shows only what changed since the last reviewed commit.
