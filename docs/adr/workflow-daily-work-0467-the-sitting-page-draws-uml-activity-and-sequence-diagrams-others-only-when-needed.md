# The Sitting page explains with UML: an activity diagram or a sequence diagram, another UML diagram only when needed

```mermaid
flowchart TD
    Q{"how is the Business flow drawn<br/>on the Sitting page?"} -->|chosen| A["UML: an activity diagram (a flowchart, one partition<br/>per person) or a sequence diagram (one lifeline per person);<br/>another UML diagram only when neither can carry the fact"]
    Q -->|rejected| B["a: the plain numbered lines, styled -<br/>Pon wants the picture to do the explaining"]
    Q -->|rejected| C["b: an activity diagram only - a handoff by email,<br/>report or call reads as messages, which is a sequence"]
    Q -->|rejected| D["c: one fixed UML diagram per kind of Business part<br/>(class for data, use case for people ...) - more notation<br/>to learn than the business needs; kept only as the exception"]
```

Status: accepted (Pon, 2026-12-06: "อยากให้ใช้ uml เป็นสิ่งอธิบาย เน้น flowchart กับ sequence diagram ถ้าจำเป็นใช้ diagram อื่นได้").

This answers two questions ADR 0410 left open: where the UML picture is drawn (on the Sitting page,
ADR 0463, which can draw what a chat cannot) and which diagrams (activity and sequence first).
The choice between the two follows the work: people doing steps and handing work on is an activity
diagram with one partition per person; people or organisations sending something to each other in
order (a call, an email, a report, an API call across the boundary) is a sequence diagram. Another
UML diagram - a state machine for a status, a class diagram of business things for "one case has
many creditors" - is drawn only when the fact the question needs cannot be put on either, and the
page says in one line why that diagram was chosen.

Consequences:
- ADR 0390's plain lines stay the form for a chat with no page; on a page the picture carries the
  same facts, and ADR 0390's rules (a person, an action, a handoff; what happens, never why; a
  Source mark on everything) bind the picture.
- ADR 0410 is accepted in practice by this change and is committed with it.
- Still open: whether the picture also appears in the card, how Source marks sit on it, the UML
  rule set and legend (ADRs 0363, 0386), and size limits.
