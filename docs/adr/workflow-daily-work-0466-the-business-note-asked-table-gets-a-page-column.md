# The Business note's Asked table gets a `page` column with the sitting's link

```mermaid
flowchart TD
    Q{"where does a row keep the link<br/>to its sitting's page (ADR 0465)?"} -->|chosen| A["a new last column, page:<br/>the link, or - when no page was published"]
    Q -->|rejected| B["at the end of the mark cell - mixes a link<br/>into the Source marks and is hard to read back"]
    Q -->|rejected| C["no link at all - a later reader, or learn-with-flashcard,<br/>cannot get back to the flow the row was asked on"]
```

Status: accepted (Pon, 2026-12-06, "คอลัมน์ใหม่").

This amends the note's shape in ADR 0376: the Asked table becomes
`| date | part | kind | result | trick | answer (one line) | mark | page |`. A row from a sitting
with no page (a harness that cannot publish, or a publish that failed) writes `-`. A note written
before this change keeps its old rows: when the skill next writes a row to such a note, it adds the
`page` column to the header and gives each old row `-`, and changes nothing else. The person's own
edits to the note still win (ADR 0375).

**Amended 2026-12-06 (the implementation plan of ADR 0473).** The cell holds the link and then
the slug (`https://claude.ai/artifact/<id> <slug>`): a partial edit names the slug, and the
publish hook knows a Sitting page by it.
