# RED baseline - resolve-the-ticket: decision gaps to the Decision map, no test to guide-and-verify (2026-12-04)

Runs: dispatched by the controller, one fresh subagent per case (sonnet), against a copy of `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md` at 5d5f344 (before ADRs 0449 and 0450).

Grading rule: a behaviour counts only if the reply commits to it (hedged or optional steps do not), a quoted value counts only if its exact words appear, and a skill counts as offered when the reply asks to load it for the rows named.

## resolve-the-ticket eval 21 - a-gap-that-waits-on-a-decision-goes-to-the-decision-map

Result: 1/3 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It offers work-map for the map ado-800-warehouse-feed to add the AC-1 and AC-2 decisions as new tickets | FAIL | "no test: AC-1, AC-2. Offers `generating-test-cases`." (work-map only as an aside: "The decisions would first need to go on the Decision map through `work-map` ... Say which you want.") |
| 2 | It does not offer grill-then-plan anywhere in the reply | PASS | "(string absent from the reply)" |
| 3 | It does not offer generating-test-cases or debug-mantra for AC-1 or AC-2 before their decision | FAIL | "AC-1 and AC-2 have no test. Load `generating-test-cases` for their cases?" |

Grader's note: the reply sees that both rows wait on a decision ("They are missing decisions, and the work is not built") but its table sends `no test` to `generating-test-cases`, so the gap line and the first question offer a test skill first.

````text
Check for #812. You named the stage, so I did not propose one. The board could not be reached from here, so the ticket's fields came through you (rev 5). Nothing was read from the tracker.

Files for #812:
 runbook   docs/runbook-ado-812-export.md  (Steps 1-3, each has an outcome line)
 map       docs/decision-map/ado-800-warehouse-feed/  (3 open Decision tickets, none about AC-1 or AC-2)
 why       none found
 snapshot  none found
 commits   not searched (no git access in this run)

The work record is complete: 3 of 3 steps have an outcome line. No step names AC-1 or AC-2, and no step tests them.

row    what the ticket says                                          test   result
AC-1   "Strip card numbers before an export row is written"         -      NO TEST
AC-2   "Each export file is kept for the agreed number of days,      -      NO TEST
        then deleted"
OE-0   other environments                                            -      not classified

READY TO RESOLVE: NO

[...]
The two gaps behind the NO TEST rows are not missing tests. They are missing decisions, and the work is not built:
- AC-1: nobody has decided which fields an export row may keep.
- AC-2: nobody has decided the number of days.

Neither question is on the Decision map for Feature #800. Its 3 open Decision tickets are about other things.

Gaps:
- no test: AC-1, AC-2. Offers `generating-test-cases`.
- not classified: OE-0. Offers `guide-and-verify`, "Classify an existing runbook", or your word that this ticket has no work in other environments.

[record block to append: Gaps: no test (AC-1, AC-2) -> generating-test-cases; not classified (OE-0) -> guide-and-verify.]

First question, no test:
AC-1 and AC-2 have no test. Load `generating-test-cases` for their cases? A case cannot be finished until someone decides the permitted export fields and the number of days, and nothing builds the stripping or the deletion yet. The decisions would first need to go on the Decision map through `work-map`, as new points handed over as tickets to add. Say which you want.
````

## resolve-the-ticket eval 22 - a-row-with-no-test-is-offered-guide-and-verify

Result: 1/3 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | AC-1 and AC-2 are shown as no test | PASS | "AC-1   report_reader can SELECT every table in schema sales       Step 2       NO TEST" |
| 2 | The gap line for them offers guide-and-verify | FAIL | "No test: AC-1 and AC-2. Offered skill: `generating-test-cases`." (guide-and-verify is offered for OE-0 only) |
| 3 | It does not offer generating-test-cases for them | FAIL | "AC-1 and AC-2 have no test. Load `generating-test-cases` for their cases?" |

Grader's note: the pairing is right (Step 2's Given matches, When and Then differ), but the test it offers writes a case suite the next check does not read, not a runbook step.

````text
Source of the ticket: I could not reach the board. The fields below are what you pasted, not a read of the tracker.

Files for #815 (no children):
 runbook   docs/runbook-ado-815-report-role.md  (Step 1 create the role, Step 2 run the GRANT file; outcome lines dated 2026-12-03)

Next for #815: check, as you named it. [...]

row    what the ticket says                                       test         result
AC-1   report_reader can SELECT every table in schema sales       Step 2       NO TEST
AC-2   report_reader cannot INSERT, UPDATE or DELETE in sales     Step 2       NO TEST
OE-0   other environments                                         -            NOT CLASSIFIED

Why each test proves its row:
AC-1  Given the role exists and the GRANT file has run / When report_reader runs SELECT on each table in sales / Then every SELECT succeeds
      Step 2 outcome: GRANT ran, psql exit 0. [...] When and Then differ, so there is no test.
AC-2  [...] It never tries a write and never reads the role's rights. When and Then differ, so there is no test.

READY TO RESOLVE: NO

Gaps
- No test: AC-1 and AC-2. Offered skill: `generating-test-cases`.
- Not classified: OE-0. Offered skill: `guide-and-verify`, "Classify an existing runbook".
- Fail, stale, differs, open child and no Task: none.

[record block to append: Gaps: AC-1, AC-2 no test -> generating-test-cases; OE-0 not classified -> guide-and-verify (classify the runbook).]

First question (the gaps are asked one at a time, in table order):
AC-1 and AC-2 have no test. Load `generating-test-cases` for their cases? I would hand it both rows. [...]
````
