# The Sitting page draws its UML with Mermaid, from one page template the skill ships

```mermaid
flowchart TD
    Q{"what draws the UML on the Sitting page?"} -->|chosen| A["a: Mermaid, a pinned version loaded by the page -<br/>flowchart with one subgraph per person for the activity<br/>diagram, sequenceDiagram for the sequence; mark styles<br/>and the card's highlight as classDef; one template file"]
    Q -->|rejected| B["b: problem-description's UML kit, copied in -<br/>coordinates drawn by hand each sitting,<br/>so two sittings' pictures differ"]
    Q -->|rejected| C["c: a bundled script that draws SVG from a JSON model<br/>(as er-diagram, ADR 0398) - the most control, the most<br/>to build; the way forward if Mermaid's layout fails often"]
```

Status: accepted (Pon, 2026-12-06, "ใช่ แบบนี้เลย", on Claude's recommendation).

Mermaid draws both diagrams ADR 0467 asks for, and its sequence notation matches ADR 0363's
subset (a solid arrow for a message, a dashed arrow for a reply). The mark styles (ADR 0469) and
the card's highlighted path (ADR 0468) are classDef and linkStyle lines, so the agent writes text,
not coordinates. ADR 0390 rejected Mermaid because a chat may show its source; on a page it is
drawn, so that reason does not apply here, and the chat keeps no diagram.

Consequences:
- The skill ships `references/sitting-page.html`: the page's frame (title, the picture with its
  zoom controls, the source list, the legend, then question and card blocks in order) and the
  styles of the four marks and of the highlight. Every sitting fills the same template, so pages
  look alike.
- Every picture carries a legend (ADRs 0363, 0386) that names where it departs from UML: a
  partition is drawn as a framed group, not a full-width lane.
- A pinned Mermaid version from a CDN the page may load (cdn.jsdelivr.net/npm/). If the page
  cannot load it, the picture's Mermaid text is shown as plain text and the numbered source list
  still carries every fact.
