# review-pr teaches the reviewer in the chat with UML; the posted review is not where teaching happens

```mermaid
flowchart TD
    Q{"review-pr must teach a person,<br/>not only let the agent review.<br/>who is taught, and where?"} -->|chosen| B["the REVIEWER - the person running review-pr -<br/>in the chat, with UML pictures of what<br/>the PR does and what it changes"]
    Q -->|rejected| A["the PR AUTHOR - each finding posted to GitHub<br/>carries a Mermaid UML of now vs should-be.<br/>The reviewer would only read a draft,<br/>and could post a verdict they cannot defend"]
    Q -->|rejected| C["both - the reviewer in the chat and the<br/>author on GitHub; almost twice the work<br/>per review, ruled out for now"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Ruled 2026-12-03 by the user ("Pon (คนรีวิว)"), against Claude's recommendation (A).

The user's ask: "ต้องสอนคน pr ด้วยนะ ไม่ใช่ว่าแค่ ai ทำงาน สอนแบบใช้ uml ที่เกี่ยวข้อง". Until now
review-pr hands the judgment to scrutinize and shows the reviewer its findings and verdict: the
reviewer can post, push or approve a review whose reasoning they only read. The person who signs
the review must be able to explain the PR, so the skill teaches them first, in the chat, with UML
pictures matched to what the PR changes. What the skill posts on GitHub keeps its current kind; a
teaching comment for the PR author is not part of this decision.

How and when are settled by [ADR 0415](workflow-daily-work-0415-review-pr-shows-the-uml-picture-first-and-never-waits-on-it.md):
the picture is shown first and the review never waits on it; there is no quiz. (The question that
ruled this ADR offered "then asks the reviewer"; the user's next answer took the asking out.)

Which UML goes with which kind of change, and how the picture is drawn in the chat, are settled
by [ADR 0423](workflow-daily-work-0423-the-pr-picture-is-a-terminal-uml-diagram-matched-to-the-kind-of-change.md).
