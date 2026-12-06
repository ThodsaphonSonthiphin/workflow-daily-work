# learn-the-business shows the sitting on a published page, and the person answers in the chat

```mermaid
flowchart TD
    Q{"what is the artifact page for,<br/>and where does the person answer?"} -->|chosen| A["A: the page is the sitting's board - the Business flow,<br/>the question, then each Reveal card and the next question,<br/>republished to the same link; the answer is typed in the chat"]
    Q -->|rejected| B["B: an answer box on the page, saved to the page's database -<br/>the person must still tell the chat they answered,<br/>so it adds a database and a second place to type for nothing"]
    Q -->|rejected| C["C: a quiz page the person does alone - the page asks Claude<br/>to judge each answer from cards written beforehand; the judge<br/>cannot open the sources, so the push (ADR 0377) and the marks<br/>(ADR 0373) are judged blind - a different product, maybe later"]
```

Status: accepted (Pon, 2026-12-06, "a", on Claude's recommendation).

The Business flow, the question and the Reveal card were printed in the chat (ADR 0390: "the
flow is read in the chat"). In a sitting on 2026-12-06 (ticket #197 of the MG creditor agent)
the flow, with its glosses and Source marks, filled a long code block that was hard to read.
From now on the sitting is also shown on one published page: the agent publishes it after the
ground search with the flow and the first question, and after each answer republishes the same
page with the card and the next question. The person still answers in the chat, so the agent
that judges the answer is the one that can open the sources.

Consequences:
- The page is optional, as the skill must stay harness-neutral (repo CLAUDE.md): where the
  harness has no way to publish a page, the sitting runs in the chat as before. The skill text
  says "publish the page where your harness publishes HTML pages", as ADR 0399 does.
- It needs no page capability: no database, no `sample`. A plain publish and republish.
- ADR 0390's "read in the chat" no longer holds where a page is published. What stays in the
  chat, the page's shape, and what happens to the plain lines are left to later ADRs.
