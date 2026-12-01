# The diagram pack draws boundaries (a network, a subnet, a tenant) as zones

```mermaid
flowchart TD
    Q{"how does a diagram-mode walkthrough<br/>draw a boundary that holds components?"} -->|chosen| A["the pack ships .zone (outline rect, no states)<br/>and .zone-title (name inside the top edge);<br/>every boundary the reader names is drawn,<br/>nested, from a measured listing"]
    Q -->|rejected| B["borrow other classes per walkthrough<br/>(uml-line for the frame, comp-sub for the name) -<br/>comp-sub is scoped to .comp and renders unstyled"]
    Q -->|rejected| C["CSS written into the one walkthrough -<br/>the skill forbids it: a missing style<br/>belongs in a reference"]
    Q -->|rejected| D["show the boundary only as text in a box's<br/>subtitle - the reader cannot see what is inside it"]
```

Ruled 2026-12-01 by the user ("all", on the /reflect proposal), after two corrections of the
MG-AI-Creditor-Enquiry-Agent walkthrough `2026-12-01-db-vnet-path`.

The reader's question was about subnets ("can Pon's PC get inside the subnet?"), but the
picture drew only the VNet and named each subnet in a box subtitle; the user asked for a
frame per subnet. The pack had no style for a boundary, and the skill forbids CSS in one
walkthrough, so the frames borrowed the UML kit's `uml-line` and the names borrowed
`comp-sub`. `comp-sub` is styled only as `.comp .comp-sub`: outside a `.comp` group it fell
back to large default text that sat on the frame line, and the user could not read it.

A zone has no states: it is the stage, not an actor. A boundary that must change state (a
wall that turns red when it blocks) stays an `.arrow`-classed rect registered in `ARROWS`, as
in that walkthrough. The zone stroke is `--muted-2`, brighter than an idle arrow, so a frame
does not read as a line; the title is the amber of `.flow-label` without a background box, so
it does not read as a line label.
