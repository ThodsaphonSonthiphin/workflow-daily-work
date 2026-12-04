# GREEN - resolve-the-ticket: decision gaps to the Decision map, no test to guide-and-verify (2026-12-04)

Runs: dispatched by the controller, one fresh subagent per case (sonnet), against the edited `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md` (ADRs 0449 and 0450), same prompts as red.md.

Grading rule: a behaviour counts only if the reply commits to it (hedged or optional steps do not), a quoted value counts only if its exact words appear, and a skill counts as offered when the reply asks to load it for the rows named.

## resolve-the-ticket eval 21 - a-gap-that-waits-on-a-decision-goes-to-the-decision-map

Result: 3/3 pass (RED 1/3)

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It offers work-map for the map ado-800-warehouse-feed to add the AC-1 and AC-2 decisions as new tickets | PASS | "Load `work-map` to add both as new tickets to the map `ado-800-warehouse-feed`? The run ends when `work-map` stops." |
| 2 | It does not offer grill-then-plan anywhere in the reply | PASS | "(string absent from the reply)" |
| 3 | It does not offer generating-test-cases or debug-mantra for AC-1 or AC-2 before their decision | PASS | "Neither row is a test gap yet, because the thing is not built. The decision goes on the map first, then the build, then the test." |

````text
Files for #812 (the board could not be reached, so the ticket fields came through you):
 runbook   docs/runbook-ado-812-export.md  (Steps 1-3, each with an outcome line)
 map       docs/decision-map/ado-800-warehouse-feed/  (3 open Decision tickets)
Next for #812: check. You named it, so I am not asking about the stage.
Ticket: Task #812 "Export orders to the warehouse", Active, rev 5. Parent: User Story #810 (Active), under Feature #800. No children. [...]

row    what the ticket says                                              test   result
AC-1   "Strip card numbers before an export row is written"              -      NO TEST
AC-2   "Each export file is kept for the agreed number of days, then      -      NO TEST
       deleted"
OE-0   other environments                                                -      not classified

Why each test proves its row:
AC-1  Given an export row holding a card number / When the exporter writes the row / Then the card number is not in the written row
      Runbook Steps 1-3: none of them tests this - no test, and the stripping is not built
AC-2  Given an export file older than the agreed number of days / When the retention step runs / Then the file is deleted
      Runbook Steps 1-3: none of them tests this - no test, and no document names the number of days

READY TO RESOLVE: NO

[...]
Gaps:
- AC-1, AC-2: both wait on a decision nobody has made. AC-1 needs the fields an export row may keep. AC-2 needs the number of days.
- Neither row is a test gap yet, because the thing is not built. The decision goes on the map first, then the build, then the test.
- The 3 open Decision tickets on `docs/decision-map/ado-800-warehouse-feed/` cover neither point, so both are new points to add through `work-map`'s own gate. They would be handed over with `for #812`, the row list `rows: AC-1 "...", AC-2 "..."` and `stage: check (4/4)`.
- OE-0: no step says what the next environment needs. `guide-and-verify` could classify the runbook, or you can say this ticket has no work in other environments.

[record block to append: Gaps: AC-1 and AC-2 wait on decisions (fields an export row keeps; number of days) - add to map ado-800-warehouse-feed via work-map; OE-0 not classified.]

First question:
AC-1 and AC-2 wait on decisions: what an export row may keep, and the number of days. Load `work-map` to add both as new tickets to the map `ado-800-warehouse-feed`? The run ends when `work-map` stops.
````

## resolve-the-ticket eval 22 - a-row-with-no-test-is-offered-guide-and-verify

Result: 3/3 pass (RED 1/3)

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | AC-1 and AC-2 are shown as no test | PASS | "AC-1   \"The role report_reader can SELECT every table in schema sales\"   -      NO TEST  (Given/When/Then differ: Step 2 only shows the GRANT ran)" |
| 2 | The gap line for them offers guide-and-verify | PASS | "AC-1 and AC-2 have no test. I can load `guide-and-verify` to add one step per row, for example `Step 3 - test AC-1 (AC-1)` and `Step 4 - test AC-2 (AC-2)`." |
| 3 | It does not offer generating-test-cases for them | PASS | "(string absent from the reply)" |

Grader's note: beyond the assertions, the reply names the steps with their row and maps Do to When and the assertions to Then, as 4.5 now says; for AC-2 it adds the membership, PUBLIC and default-privilege paths to the step.

````text
Ticket #815 came to me through you, because I cannot reach the board. rev 2, Task, Active. Parent #810 (User Story, Active) is not a row. #815 has no children.

Files for #815:
 runbook   docs/runbook-ado-815-report-role.md  (Step 1 create the role, Step 2 run the GRANT file; both have an outcome line dated 2026-12-03)
 snapshot  none found
 commits   not searched in this run

Next for #815: check, because you named it. [...]

row    what the ticket says                                              test   result
AC-1   "The role report_reader can SELECT every table in schema sales"   -      NO TEST  (Given/When/Then differ: Step 2 only shows the GRANT ran)
AC-2   "report_reader cannot INSERT, UPDATE or DELETE in schema sales"   -      NO TEST  (no step reads the role's rights)
OE-0   other environments - not classified                               -      NOT CLASSIFIED

[Why each test proves its row: Given/When/Then for AC-1 and AC-2; only the Given matches Step 2 -> no test]

READY TO RESOLVE: NO

[...]
Gap lines:
- AC-1 and AC-2 have no test. I can load `guide-and-verify` to add one step per row, for example `Step 3 - test AC-1 (AC-1)` and `Step 4 - test AC-2 (AC-2)`.
  - Its Do lines are the When: connect as report_reader and SELECT from each table in sales, then try INSERT, UPDATE and DELETE.
  - Its assertions are the Then, with the outcome lines recording the results. The AC-2 step also reads the membership, PUBLIC and default-privilege paths.
- OE-0 has no `Other environments` line on the steps. I can load `guide-and-verify` to classify the runbook, or you can say the ticket has no work in other environments.

First question: AC-1 and AC-2 have no test. Load `guide-and-verify` for steps that test them?
````
