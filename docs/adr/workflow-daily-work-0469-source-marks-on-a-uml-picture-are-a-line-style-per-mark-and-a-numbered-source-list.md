# Source marks on a UML picture: a line style per mark on the shape, a number keyed to a source list under the picture

```mermaid
flowchart TD
    Q{"how does a Source mark (ADR 0373)<br/>sit on a UML picture?"} -->|chosen| A["c: the line style says which mark - cited solid, told dotted,<br/>general knowledge grey, assumed dashed with ?;<br/>a small number on each shape and arrow is keyed to<br/>a source list under the picture"]
    Q -->|rejected| B["a: numbers only - a guess cannot be seen<br/>on the picture without reading the list"]
    Q -->|rejected| C["b: line style only, source on hover - no hover on a phone,<br/>and one shape with several marks has one line style"]
```

Status: accepted (Pon, 2026-12-06, "c", on Claude's recommendation).

An *assumed* fact must be seen at a glance, because it becomes a question for the client (ADR 0373);
the source of every fact must still be readable on any screen. Each node carries a number, and so
does each arrow that carries a fact of its own (a thing handed over, a `?` handoff); an arrow with
no number takes its fact from the number of the node it leaves, and the legend says so (Pon,
2026-12-06, confirming the mockup). Under the picture, the source list gives for each number its mark or
marks and the place (`path:line`, ADR, ticket and comment, or who told it and when). A shape whose
facts carry several marks takes the line style of the weakest: assumed, then general knowledge,
then told, then cited. A step no source states keeps ADR 0390's `?` inside the shape. The same
rule holds in the card's redrawn picture (ADR 0468).

**Amended 2026-12-06 (the implementation plan of ADR 0473).** The page draws every mark style from
the sitting's JSON block; the agent writes no style, so a wrong one cannot be written. A sequence
diagram cannot style one message's line, so there a message's mark is a band behind it - light
navy for *told*, grey for *general knowledge*, light red for *assumed* - and the legend says so.
