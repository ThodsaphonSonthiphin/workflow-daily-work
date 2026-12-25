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

Design: ADRs 0491 and 0492, D-065 to D-073. Branch `criteria-gate`; the AI Driver part is on a
branch of its own repository.

## The pieces

| file (under `plugins/dev-workflows/`) | what it does |
|---|---|
| `scripts/pr_tickets.py` | reads the PR through `gh`; finds the tickets it names and where (title, commit, body); reads each with its parent and children; gives every listed criterion an id (`AC-1`); keeps all of it in one file and prints it |
| `scripts/criteria_table.py` | thin entry: runs the gate's `--record` mode, which checks the rows, keeps the record and prints the finished table |
| `hooks/criteria-gate.py` | Stop, SubagentStop, SubagentHandback: compares the record with the ticket file, with what was opened and run, and with the report |
| `skills/review-pr/` | step 1 reads tickets with the script; step 5 checks the rows; step 6 shows the table |

## Rules the tests must prove

1. A ticket in the title or a commit counts; one only in the body holds the review until it is sorted
   (D-067). `#215` in a title counts when the body links Azure DevOps ticket 215.
2. `#64` that is a pull request, or that GitHub does not know, is not a ticket.
3. Criteria are found in the Acceptance Criteria field and under "Acceptance Criteria" or "Done when"
   in the description, in HTML and in Markdown; a paragraph is reported as not countable.
4. A listed criterion with no row is named in the hold. `AC-1a` and `AC-1b` together cover `AC-1`.
5. The parent's criteria stand in when the ticket has none (D-071).
6. A row that fails does not hold; a row with no result, or with evidence never opened or run, does.
7. An unread ticket lets the review end when the report says `criteria not read` (D-071).
8. An end with no verdict (a question, a wait for subagents) is not held. After three holds: let go,
   with a warning.

## Order

1. Tests and `pr_tickets.py`. 2. Tests, the gate and the recorder. 3. The skill, `hooks.json`, the
install and sync scripts, README, version, the generated `skills/` tree. 4. Try it on real pull
requests and real transcripts, reading only. 5. The AI Driver: hold counts, the table on the page,
the sentence for a re-review. Merge, push and install are asked again (D-072).
