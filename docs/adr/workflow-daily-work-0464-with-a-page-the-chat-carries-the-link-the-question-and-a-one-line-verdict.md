# With a page, the chat carries the link, the question and a one-line verdict; the long parts live on the page

```mermaid
flowchart TD
    Q{"when the sitting has a page (ADR 0463),<br/>what does the chat show each turn?"} -->|chosen| A["a: the link and the question in bold; after an answer,<br/>the one-line verdict, the push if any, and the next question;<br/>the flow, the Source marks and the cards are on the page only"]
    Q -->|rejected| B["b: everything in both places - the chat stays as long<br/>as it was, and two copies can disagree"]
    Q -->|rejected| C["c: the link only - the person types in the chat<br/>but must switch windows to read each question"]
```

Status: accepted (Pon, 2026-12-06, "a", on Claude's recommendation).

The question stays where the person types, and the long parts, the reason the page exists, leave
the chat. The push of a system answer (ADR 0377) is part of the conversation, so it is said in
the chat, not written on the page. The one-line verdict says where the card is ("การ์ดอยู่บนหน้า").
Where no page could be published, the chat carries everything, as before ADR 0463.
