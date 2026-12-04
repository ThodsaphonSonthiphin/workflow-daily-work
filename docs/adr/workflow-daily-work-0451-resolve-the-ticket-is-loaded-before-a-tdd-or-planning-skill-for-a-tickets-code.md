# resolve-the-ticket is loaded before a TDD or planning skill when the code is for a ticket

```mermaid
flowchart TD
    Q{"the person asks to start writing a ticket's code with tests,
    after its decisions are made - which skill is loaded first?"} -->|chosen| D["resolve-the-ticket's description says it is the entry
    for a ticket's code too, and is loaded before a TDD
    or planning skill; two trigger phrases added.
    It then offers sp-writing-plans (Stage 3), whose
    tasks write the failing test first"]
    Q -->|rejected| P["trigger phrases only (first try): GREEN 0/3 -
    every run still chose superpowers:test-driven-development,
    reading resolve-the-ticket as a briefing that is already done"]
    Q -->|rejected| N["change nothing: RED 0/3 - the upstream
    using-superpowers text ('1% chance - MUST invoke')
    sends the request to the standalone TDD skill"]
```

Decided 2026-12-04 by Pon. Asked to start writing the code and tests for Task #394 AC-1 after its Decision ticket was closed ("เริ่มเขียนส่วนตัดฟิลด์พร้อมเทสต์เลย"), the agent loaded `superpowers:test-driven-development` and was about to write code. Pon: "ทำไมใช้ superpower", then "ต้องใช้ workflow /reflect", then chose the reflection's items "1,2".

Why: Stage 3 of `resolve-the-ticket` already sends "code the agent can write" to `sp-writing-plans`, which hands off to its own executing skill. The skill was not loaded, so that route never started. The cause is the description, not the body. Every run read `resolve-the-ticket` as a briefing or check tool, and when the decisions were done it chose the TDD skill instead.

Measured with one routing case: the same session summary and the request "เริ่มเขียนส่วนตัดคอลัมน์พร้อมเทสต์เลย", the upstream session-start rule, and ten competing descriptions. Each run was one fresh sonnet subagent.

| description | runs | result |
|---|---|---|
| before (at a0299c3) | 3 | 0/3 chose resolve-the-ticket (3/3 superpowers:test-driven-development) |
| trigger phrases only | 3 | 0/3 (3/3 superpowers:test-driven-development) |
| this change | 3 | 3/3 resolve-the-ticket |

Change, `resolve-the-ticket/SKILL.md` description:
- The first sentence adds "code too: load it before a TDD or planning skill for a ticket's code".
- Two trigger phrases are added: "start writing the code" and "เริ่มเขียนโค้ดพร้อมเทสต์".
- "Not dual-verifier (one diff)." is dropped to stay under the 1024-character listing cap (ADR 0287). The description is now 1020 characters. The body's "Not this skill" section still names dual-verifier.

Not changed: the body. Stage 3 already routes code work to `sp-writing-plans`.

Also measured in this reflection, with no change made: `work-map` Step 3 already tells the agent to load `sp-grill-with-doc` on a grilling ticket, and fresh runs did so (RED 2/2). The session that skipped it had resumed after a compaction. Pon's rule "ต้องทำเสมอ" is kept as a line in the user's `~/.claude/GOTCHAS.md`, not as a skill edit.

Records: `docs/superpowers/plans/_artifacts/2026-12-04-resolve-the-ticket-code-entry/red.md` and `green.md`.
