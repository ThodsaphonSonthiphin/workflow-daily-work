# Diagram mode: a line stops at the wall that blocks it, and every line carries a label at every step

```mermaid
flowchart TD
    Q{"how are the lines of a<br/>diagram-mode walkthrough drawn?"} -->|chosen| A["Visio style: a blocked line ends on the wall,<br/>dashed = a command through a control channel,<br/>solid = traffic, a label on every line at every step,<br/>right angles, no crossings, path codes A1/B2"]
    Q -->|rejected| B["one path per step: step 0 shows boxes only,<br/>each step draws only its own lines -<br/>the reader never sees the whole picture"]
    Q -->|rejected| C["number badges on the lines and a table under<br/>the picture - the reader looks back and forth"]
    Q -->|rejected| D["keep the pack's default: labels hidden until<br/>their step, free curves - the overview is unreadable"]
```

Ruled 2026-12-01 by the user ("Visio style, all lines shown"), after five corrections of one
diagram in the MG-AI-Creditor-Enquiry-Agent walkthrough `2026-12-01-db-vnet-path`.

Each rule answers one correction from that session:

- A failed direct connection was drawn into the VNet and up to the database, so it read as a
  connection that works ("why is there a line from Pon's computer to PostgreSQL in the
  subnet"). A blocked line now ends with its arrowhead on the boundary that blocks it.
- A command sent through the cloud API (Run Command, creating a job) crossed the wall like
  network traffic, so the reader thought their PC entered the subnet. A command is now
  dashed, traffic is solid, and a legend inside the SVG says which is which.
- Labels showed only in their own step, so the overview had unlabelled lines. Every line now
  shows its label at every step; a step about one path fades the others.
- Curved lines crossed, labels floated off their lines, a label covered a short line, and two
  paths both used ①②③. Lines now use right angles with no crossings, a label sits on its line
  (above it on a short segment), and each path has its own letter code.

The literal-id rule of step 2 stands: a scene that sets many lines writes one literal call
per line. A helper that loops over a map of ids hides them from `check-walkthrough.py`, and
`setArrow` skips a missing id with no error.
