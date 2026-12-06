# The Sitting page template follows the mockup confirmed on 2026-12-06

```mermaid
flowchart TD
    Q{"what does every Sitting page look like?"} -->|chosen| A["the confirmed mockup: navy ground, pictures on white paper,<br/>yellow for 'you are here', red dashed for assumed,<br/>a thick red line for the card's reason path; one column:<br/>flow, source list + legend, question, then each answer's card"]
    Q -->|rejected| B["a look chosen per sitting - pages drift apart,<br/>and the marks mean a different colour each time"]
    Q -->|rejected| C["Mermaid lanes forced into rows by a drawing script now -<br/>Mermaid's framed partitions were accepted; the script<br/>(ADR 0470 option c) waits until real pages read badly"]
```

Status: accepted (Pon, 2026-12-06, "ok ทั้งหมด", to the mockup and its five points).

Mockup: https://claude.ai/artifact/XbyQXmLVYbCQyAR53Gz45F (version `1796525472-b602`), the #197
sitting drawn from ADRs 0463-0471. It is the design baseline of `references/sitting-page.html`
(ADR 0470): its colours, its fonts (Red Hat Display and Red Hat Text, IBM Plex Sans Thai for Thai),
its blocks and their order, and its zoom behaviour (ADR 0471). Two lessons from building it bind
the template: Mermaid must draw only after the Thai web font has loaded, or it measures the labels
too narrow and cuts them; and the first view zooms around the picture's left edge, so a picture
wider than the box starts at step ① and pans right.
