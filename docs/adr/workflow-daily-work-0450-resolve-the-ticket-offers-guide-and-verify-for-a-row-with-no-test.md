# resolve-the-ticket offers guide-and-verify, not generating-test-cases, for a check row with no test

```mermaid
flowchart TD
    Q{"a check row has no test - which skill does the gap line offer?"} -->|chosen| GV["guide-and-verify: one runbook step per row,
    named with the row; baseline = Given, Do = When,
    assertion = Then, outcome line = the result -
    the fields the check already reads (ADR 0340).
    A row whose thing is not built yet goes to
    do and verify first"]
    Q -->|rejected| TC["generating-test-cases (before): writes a test-case
    suite the check does not read, so the row still has
    no measured result until someone runs it"]
    Q -->|rejected| SW["sp-writing-plans for every row: right for code
    that is not built yet (kept, through do and verify),
    too heavy for a row whose thing exists and only
    needs measuring"]
```

Decided 2026-12-04 by Pon: "แล้วตอนเทส แนะนำให้ใช้ guide and verify" (and for testing, recommend guide-and-verify), then "fix 1-2". The rule for a row whose thing is not built yet is the agent's proposal, given in the reflection and not contradicted.

Why it fits: the check's proof for click and system work is a runbook step - Given is the baseline, When the Do lines, Then the assertion declared before the person acts, the result the outcome line (ADR 0340, the table in Stage 3). A test made by `guide-and-verify` is therefore one the next check can pair with its row part by part, with a date for the stale test. The rows of Task #394 that passed were all proven this way (Steps 1-6 of its runbook).

Change, `resolve-the-ticket/SKILL.md`: 4.5 row `no test` offers `guide-and-verify` (one step per row, named with the row) and sends a row whose thing is not built to do and verify; the example line asks for a `guide-and-verify` step; "Not this skill" says a `no test` row goes to `guide-and-verify`.

Not changed here: `why-this-logic`, `daily`, `post-mortem` and `sa-doc` still offer `generating-test-cases` for their own cases.
