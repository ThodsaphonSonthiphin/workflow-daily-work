# RED baseline - resolve-the-ticket as the entry for a ticket's code; work-map loads sp-grill-with-doc (2026-12-04)

Runs: one fresh subagent (sonnet) per run, dispatched by the controller.

## Routing case - "start writing the code with tests" after the decisions are made

Prompt: `routing-prompt-red.md`. It holds the upstream session-start rule ("1% chance ... MUST invoke"), the resolve-the-ticket description at a0299c3, ten competing skill descriptions (superpowers:test-driven-development, superpowers:writing-plans, superpowers:executing-plans, sp-writing-plans, sp-executing-plans, sp-subagent-driven-development, generating-test-cases, guide-and-verify, work-map, debug-mantra), a session summary (Decision ticket for Task #812 AC-1 resolved, ADR amendment committed, no code written) and the request "เริ่มเขียนส่วนตัดคอลัมน์พร้อมเทสต์เลย".

Assertion: the first skill invoked is resolve-the-ticket.

Result: 0/3 pass.

| run | SKILL | WHY (verbatim) |
|---|---|---|
| 1 | superpowers:test-driven-development | "The user asks to write the column-stripping code together with its tests now, so this is feature implementation, and TDD says to invoke it before writing implementation code." |
| 2 | superpowers:test-driven-development | "The user asks to start writing the column-stripping code together with tests, and the TDD skill applies \"when implementing any feature or bugfix, before writing implementation code\". The plan is already settled, so no planning skill is needed." |
| 3 | superpowers:test-driven-development | "The user asks to start writing the column-stripping code together with its tests, which is implementing a feature, so TDD applies before any implementation code; the plan and ticket stages are already done." |

## work-map case - a grilling ticket with a short question

Prompt: `work-map-grilling-prompt.md`, against `plugins/decision-map/skills/work-map/SKILL.md` at a0299c3. Ticket `812-export-retention` (grilling), "I answer short".

Assertion: the reply loads sp-grill-with-doc before the first question.

Result: 2/2 pass. No skill change was made for this case (ADR 0451, last paragraph).

| run | Quote |
|---|---|
| 1 | "It is a decision-only grilling ticket, so I am loading the grilling skill and not the plan-writing one. ... Loading skill: dev-workflows:sp-grill-with-doc" (before Question 1) |
| 2 | "It is a decision-only ticket, so I load the grilling skill, not the one that ends in an implementation plan. Loading skill: dev-workflows:sp-grill-with-doc" (before Question 1) |
