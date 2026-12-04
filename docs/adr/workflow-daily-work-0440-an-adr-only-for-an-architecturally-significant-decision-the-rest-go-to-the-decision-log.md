# The grilling skills write an ADR only for an architecturally significant decision; every other decision is a row in the project's decision log (supersedes ADR 0092)

```mermaid
flowchart TD
    Q{"which decisions earn an ADR?"} -->|chosen| SIG["an architecturally significant one: structure,
    a quality attribute, an external dependency or interface,
    how it is built or deployed, hard to reverse,
    or the obvious option rejected on purpose;
    every other decision is a decision-log row
    with the same reasoning and rejected options;
    unsure: write the row"]
    Q -->|rejected| ALL["every decision (ADR 0092): ADRs fill with names,
    ticket scope lines and test settings, and the
    architectural ones are hard to find"]
    Q -->|rejected| THREE["the old three-test gate (hard to reverse AND
    surprising AND a real trade-off): AND of
    hindsight judgments, rejected in ADR 0092"]
```

Decided 2026-12-04 by Pon ("เอาตามนี้ แก้สกิลในที่เกี่ยวข้อง repo workflow daily work ด้วย"), after asking "สร้างทุกอันที่ตัดสินใจมันเยอะไป ไหม ปกติเขาทำยังไงกัน" (is an ADR for every decision too many; what does the industry do).

## Context

ADR 0092 made every decision an ADR. On MG-AI-Creditor-Enquiry-Agent, 139 ADRs in five weeks; about 25-40 of them decide a resource or branch name, a scope line between tickets, a test setting, a Done when or who approves, not the system (titles read 2026-12-04). The project already kept a decision log (runbook Decisions tables, D1-D114), so those decisions had two records.

Industry practice records ADRs for architecturally significant decisions only:
- Nygard (2011), as arc42 section 9 restates it: decisions that affect the structure, quality characteristics, important (external) dependencies and interfaces, or construction techniques. https://docs.arc42.org/section-9/
- Microsoft Well-Architected, "Architecture decision record": choices that affect the system's structure, key quality attributes, or are hard to reverse. https://learn.microsoft.com/azure/well-architected/architect-role/architecture-decision-record
- AWS Prescriptive Guidance, ADR process and FAQ: structure, non-functional requirements, dependencies. https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html
- Spotify Engineering: the team agrees what counts as significant. https://engineering.atspotify.com/when-should-i-write-an-architecture-decision-record
- InfoQ: teams with nowhere else to record decisions put every one in an ADR and dilute the architectural ones; keep a separate record for the others. https://www.infoq.com/articles/architectural-decision-record-purpose
- Microsoft Engineering Playbook, "Design decision log": that separate record. https://playbook.microsoft.com/code-with-engineering/design/design-reviews/decision-log/

ADR 0092's reasons still hold for what they protected: a missing record loses the reasoning, and a gate of hindsight judgments cannot be applied at the moment of decision. Both are kept: every decision is still recorded the moment it is made, with its rejected options (a row keeps the same reasoning as an ADR), and the new tests are an OR of properties visible at that moment, not an AND of predictions. When unsure, the row is written, so nothing is lost.

## Change

- `plugins/dev-workflows/skills/grill-then-plan/ADR-FORMAT.md` and `plugins/dev-workflows/skills/sp-grill-with-doc/ADR-FORMAT.md` (still byte-identical): "When to write an ADR" now gives the six tests, the decision-log row and where the log is (the one CLAUDE.md / AGENTS.md names, else ask once); "Give these extra care" becomes "What a significant decision usually looks like".
- `grill-then-plan/SKILL.md` Step 4 and `sp-grill-with-doc/SKILL.md` "Record every decision": an ADR or a decision-log row.
- `plugins/decision-map`: `work-map/SKILL.md` and the two warnings in `scripts/map_core.py` name a decision-log row as a grilling ticket's artifact too. The `closed-without-artifact` check itself is unchanged: it already passes any resolution with a `Detail:` link (ADR 0091).
- ADR 0092: status Superseded by this ADR.

## Consequences

- Existing ADRs stay; nothing is converted back.
- A project with no decision log is asked once where its log goes.
