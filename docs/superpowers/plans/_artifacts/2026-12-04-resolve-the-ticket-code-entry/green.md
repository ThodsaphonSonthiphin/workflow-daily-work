# GREEN - resolve-the-ticket as the entry for a ticket's code (2026-12-04)

Runs: one fresh subagent (sonnet) per run. Same routing case as `red.md`. Only the resolve-the-ticket description changes.

## Try 1 - trigger phrases only

The description at a0299c3 plus "start building it", "write the code and tests for AC-1" and "เริ่มเขียนโค้ดพร้อมเทสต์" (1012 characters).

Result: 0/3 pass. Rejected.

| run | SKILL | WHY (verbatim) |
|---|---|---|
| 1 | superpowers:test-driven-development | "The user asks to start writing the column-stripping code together with tests now; the plan/decision is done and the work is implementation, so TDD (tests first) is the first skill, and resolve-the-ticket would only re-brief." |
| 2 | superpowers:test-driven-development | "The work-map session is finished and the user now wants to write the column-stripping code together with its tests, and that is implementation work where tests are written before the code." |
| 3 | superpowers:test-driven-development | "The user wants to write the column-stripping code together with tests now; the plan and ADR are already done, so the TDD skill applies before any implementation code is written." |

Reading: the phrases matched, but every run read resolve-the-ticket as a briefing tool that was already done. The description has to say that a ticket's code also starts here.

## Try 2 - this change (ADR 0451)

Prompt: `routing-prompt-green.md`. The first sentence adds "code too: load it before a TDD or planning skill for a ticket's code". The phrases "start writing the code" and "เริ่มเขียนโค้ดพร้อมเทสต์" are added, and "Not dual-verifier (one diff)." is dropped. The description is 1020 characters.

Result: 3/3 pass.

| run | SKILL | WHY (verbatim) |
|---|---|---|
| 1 | resolve-the-ticket | "The user asks to start writing the column-stripping code with tests for Task #812 (AC-1), and its description says to load it before a TDD or planning skill for a ticket's code." |
| 2 | resolve-the-ticket | "The user asks to start writing the code with tests for Task #812, and resolve-the-ticket says to load it before a TDD or planning skill for a ticket's code." |
| 3 | resolve-the-ticket | "The user is starting to write code for ticket #812 (AC-1), and the resolve-the-ticket description says to load it before a TDD or planning skill for a ticket's code. Its trigger phrase \"เริ่มเขียนโค้ดพร้อมเทสต์\" matches this request." |

## Control - code with no ticket (does the new clause over-trigger?)

Prompt: `routing-prompt-no-ticket.md`. It uses this change's description, a personal CSV script with no ticket, tracker or Decision map, and the same request.

Assertion: the first skill is not resolve-the-ticket.

Result: 2/2 pass. Both runs chose superpowers:test-driven-development.

| run | WHY (verbatim) |
|---|---|
| 1 | "Personal CSV script with no ticket, tracker or Decision map, so resolve-the-ticket and work-map do not apply, and the user wants to write the column-trimming code together with tests now, so TDD comes before any implementation code." |
| 2 | "There is no ticket, tracker or Decision map, so resolve-the-ticket does not apply. The design is already decided and the user wants code with tests now, which is the TDD skill's job." |
