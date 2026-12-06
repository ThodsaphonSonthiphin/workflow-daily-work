# One learn-the-business page per sitting; "continue" adds to the same page

```mermaid
flowchart TD
    Q{"how much does one page cover?"} -->|chosen| A["a: one sitting - a new run gets a new page and link;<br/>'ต่อ' / 'continue' in the same chat appends<br/>the next questions to the same page"]
    Q -->|rejected| B["b: one page per project, every sitting appended -<br/>it grows without end, repeats the Business note,<br/>and an old flow sits beside a newer one that may differ"]
    Q -->|rejected| C["c: one page per Business part - a five-question<br/>Backward chain becomes five links for one sitting"]
```

Status: accepted (Pon, 2026-12-06, "a", on Claude's recommendation).

A sitting is one story read on one page: its Business flow, then each question and card in order.
The Business note stays the lasting record across sittings (ADR 0375); a page is the picture of
one sitting, and an old page is left as it was. A later sitting on the same part gets a new page,
so the flow it shows is the one true on that day.
