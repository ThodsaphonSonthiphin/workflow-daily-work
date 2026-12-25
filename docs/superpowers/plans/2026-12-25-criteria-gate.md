# Criteria table and its hook: the plan

```mermaid
flowchart LR
    PR["the PR: title,<br/>commits, body"] --> R["pr_tickets.py reads every<br/>ticket the PR names"]
    R --> K["ticket file: text, and each<br/>listed criterion with an id"]
    K --> A["the agent checks each row"]
    A --> T["criteria_table.py checks the rows,<br/>writes the record, prints the table"]
    T --> H{"criteria-gate.py at the end:<br/>every id a row, every row a result,<br/>evidence real, table in the report?"}
    H -->|yes| E["the review ends"]
    H -->|no| A
```

Design: ADRs 0491 and 0492, D-065 to D-090. Branch `criteria-gate`; the AI Driver part is on a
branch of its own repository.

## The pieces

| file (under `plugins/dev-workflows/`) | what it does |
|---|---|
| `scripts/pr_tickets.py` | reads the PR through `gh`; finds the tickets it names and where (title, first line or text of a commit, body, linked on GitHub); reads each with its parent and children; gives every listed criterion an id (`AC-1`); keeps all of it in one file and prints it |
| `scripts/criteria_table.py` | thin entry: runs the gate's `--record` mode, which checks the rows, keeps the record and prints the finished table |
| `hooks/criteria-gate.py` | Stop, SubagentStop, SubagentHandback, AskUserQuestion: compares the record with the ticket file, with what was opened and run, and with the report |
| `skills/review-pr/` | step 1 reads tickets with the script; step 5 checks the rows; step 6 shows the table |

## Rules the tests must prove

1. A ticket in the title or the first line of a commit counts; one named only elsewhere, or only linked
   on GitHub, holds the review until it is sorted (D-067, D-075, D-086). `#215` in a title counts when
   the body links Azure DevOps ticket 215.
2. `#64` that is a pull request, or that GitHub does not know, is not a ticket.
3. Criteria are found in the Acceptance Criteria field and under "Acceptance Criteria" or "Done when"
   in the description, in HTML and in Markdown; a paragraph is reported as not countable, and each part
   that is not counted is named (D-079).
4. A listed criterion with no row is named in the hold. `AC-1a` and `AC-1b` together cover `AC-1`; one of
   them alone does not (D-082).
5. The parent's criteria stand in when the ticket has none (D-071); a parent that cannot be read is said.
6. A row that fails does not hold; a row with no result, or with evidence never opened or run, does. What
   the scripts print and what was only mentioned is not evidence; the run that read the tickets is (D-081).
7. An unread ticket lets the review end when the report says `criteria not read` (D-071).
8. An end with neither a verdict nor the closing question (a question, a wait for subagents, another
   skill) is not held (D-074, D-080), and neither is a review that began with the skill from before the
   table (D-076). After three holds in one turn: let go, with a warning.
9. The closing question of a question tool is checked before the person sees it (D-083); the person is told
   what the script did not count (D-084); each pull request and each second look has its own table (D-085, D-090).
   Every line under the table is in the report, with the ticket's words for a criterion that was split (D-087).

## Order

1. Tests and `pr_tickets.py`. 2. Tests, the gate and the recorder. 3. The skill, `hooks.json`, the
install and sync scripts, version, the generated `skills/` tree. 4. Try it on real pull
requests and real transcripts, reading only. 5. The AI Driver: hold counts, the table on the page,
the sentence for a re-review. 6. Merge both branches, install, push: Pon ordered them on 2026-12-25 for
when the review with scrutinize ends in `ship` (D-072).
