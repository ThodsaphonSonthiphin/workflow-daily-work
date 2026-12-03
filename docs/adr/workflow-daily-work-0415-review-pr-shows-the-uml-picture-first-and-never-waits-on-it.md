# review-pr shows the UML picture of the PR first and never waits on it; the reviewer asks when they want to

```mermaid
flowchart TD
    Q{"how does review-pr teach the reviewer<br/>(ADR 0414), and does it stop the review?"} -->|chosen| A["SHOW first, no stop: UML pictures of what the<br/>PR does and what it changes come before the<br/>findings; the review goes on in the same turn.<br/>The reviewer asks if they want to; each answer<br/>comes from the code, with file:line"]
    Q -->|rejected| B["teach before the verdict as a quiz: picture,<br/>one question, wait for the answer, reveal,<br/>loop until the reviewer explains the PR.<br/>Blocks the review on the reviewer"]
    Q -->|rejected| C["teach after the verdict, one finding at a time,<br/>now vs should-be. The reviewer learns the<br/>agent's view, and a clean PR teaches nothing"]
    Q -->|rejected| D["an offer at the end: 'learn this PR?'.<br/>The reviewer may post or approve before<br/>they understand the PR - against ADR 0414"]
```

- **Status:** accepted
- **Date:** 2026-12-03
- **Refines:** [ADR 0414](workflow-daily-work-0414-review-pr-teaches-the-reviewer-in-the-chat-with-uml.md) (who is taught and where); this ADR settles how and when.

Ruled 2026-12-03 by the user, against Claude's recommendation (B): "ไม่ต้องให้สอนมา block ai
ทำงาน ตอนสอนคือ show uml ก่อน ว่าทำอะไร pr นี้เปลี่ยนอะไร ถ้าพลสงสัยจะถามเอง".

Teaching is a picture, not a quiz. Before the findings, review-pr shows UML pictures of what the
PR does and what it changes, then carries straight on to the judgment without asking anything or
waiting for a reply. The reviewer reads the picture while the review runs and asks about anything
they doubt; review-pr answers each such question from the code, with `file:line`, and does not
guess. Because the picture comes before the findings, the reviewer sees what the PR does before
they see what the agent thinks is wrong with it.
