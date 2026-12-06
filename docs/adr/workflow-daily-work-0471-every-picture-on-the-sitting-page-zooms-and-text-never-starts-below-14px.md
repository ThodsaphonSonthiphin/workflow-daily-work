# Every picture on the Sitting page zooms, and its text never starts below 14px

```mermaid
flowchart TD
    Q{"the picture's text is sometimes too small -<br/>how does the person read it?"} -->|chosen| A["zoom on every picture: + / - / fit buttons, drag to pan,<br/>Ctrl + wheel on a computer, pinch on a phone, a full-screen<br/>button; at load, text is at least 14px - a wider picture<br/>scrolls sideways instead of shrinking"]
    Q -->|rejected| B["fit to the width only - a 6-partition flow<br/>shrinks its Thai labels until they cannot be read"]
    Q -->|rejected| C["the plain wheel zooms - the page cannot<br/>be scrolled past the picture without zooming it"]
```

Status: accepted (Pon, 2026-12-06: "อยากซูมได้ด้วย บางทีตัวมันเล็ก", then "ใช่ แบบนี้เลย" to the proposal).

`svg-pan-zoom`, a pinned version from cdn.jsdelivr.net (3.6.1 in the mockup), wraps each SVG Mermaid draws, the card's redrawn
picture (ADR 0468) included. A plain wheel scrolls the page; only Ctrl + wheel zooms, so reading
down the page never zooms by accident. Full screen is asked for only from the button's click, as
the viewer's frame allows. Unlike problem-description's ADR 0382 (a supporting diagram is never
shown larger than drawn), here the person chooses the size.
