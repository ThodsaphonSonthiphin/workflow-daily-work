# The Criteria table (ADRs 0491, 0492)

Used by SKILL.md steps 1, 5 and 6. It compares the ticket that the pull request fixes with the pull
request: one row per criterion and per logic rule, each with a result. A hook holds the end of the
review until every line of the ticket has one.

## 1. Read the tickets (step 1)

```bash
python -I "${CLAUDE_PLUGIN_ROOT}/scripts/pr_tickets.py" https://github.com/<o>/<r>/pull/<n>
```

It finds every ticket that the title, the commits and the body name, reads each with its parent,
children and comments, and gives each listed criterion an id (`AC-1`). It prints `ticket file:
<path>` first; keep that path. Run it in every review, also in a re-review: the hook does not accept
the file of an earlier one. Do not cut its output (`head`, `grep`): the logic rules are in the text.

- **The organization is not known** (a bare `AB#<n>`, and nothing names it): ask the reviewer once,
  then run it again with `--org <organization>`.
- **401 or 403**: load **ado-auth** through your harness's mechanism, then run it again. Still
  unread: go on; the table then carries `criteria not read: <ticket> - <why>`.
- **`[image: ...]` in a ticket's text**: read the picture through **read-picture**; criteria often
  live in a screenshot.

## 2. Which tickets the PR fixes (D-067)

A ticket in the title or in a commit message always counts. For each ticket named **only in the
body**, say in `sorted` whether the PR fixes it or only mentions it (a follow-up, a stacked PR,
background), with a short reason that the reader will see.

The parent and the children are context and give no rows, except when the PR also fixes them. A
ticket with no criteria of its own uses its parent's; the script says so.

## 3. The rows

- **`AC-<n>`** - every criterion the script lists, with the script's id. One line that holds two
  obligations may be split into `AC-1a` and `AC-1b`, each with its `text`.
- **`L-<n>`** - every logic rule in the ticket's text: a filter, a threshold, a mapping, a default.
  Quote it in `text`. How to split:
  `${CLAUDE_PLUGIN_ROOT}/skills/why-this-logic/references/splitting-rules.md`. The hook cannot count
  these: they rest on you.
- **Criteria written as a paragraph**: split them into `AC-1`, `AC-2` ... yourself, each with its
  `text` quoted. The table says that you did.

Every row is checked against the newest code, also in a re-review and also a row that passed last
time (D-069).

| `result` | when | also needed |
|---|---|---|
| `passes` | you traced the code that does it, or ran a test that passes (CI counts) | `evidence`; `how`: `read` or `test`; `test`: the test that covers it, or `none` |
| `does-not-pass` | the code does not do it, or nobody wrote down that it was left out | `why` |
| `not-checked` | you could not check it | `why` |
| `not-in-this-pr` | the PR or the ticket says that this part comes elsewhere | `written` (where that is said), `rest` (where the rest of the work is) |

A row that holds only partly is `does-not-pass`, and `why` says which part is missing; or split it
into `a` and `b`.

## 4. Write the table (step 5)

Write this JSON to a file in `<temp>` and run
`python -I "${CLAUDE_PLUGIN_ROOT}/scripts/criteria_table.py" --input <criteria.json>`:

```json
{
  "tickets": "<the path that pr_tickets.py printed>",
  "sorted": [{"ticket": "AB#815", "fixes": false, "why": "the PR names it as the follow-up"}],
  "rows": [
    {"ticket": "AB#812", "id": "AC-1", "does": "compares with <=, so the last day counts", "result": "passes",
     "how": "test", "test": "test_last_day", "evidence": [{"file": "shop/orders.py:14"}, {"command": "pytest tests/test_filter.py"}]},
    {"ticket": "AB#812", "id": "AC-2", "does": "nothing refuses an empty range", "result": "does-not-pass",
     "why": "an empty list comes back", "evidence": [{"file": "shop/orders.py:21"}]},
    {"ticket": "AB#812", "id": "L-1", "text": "days are in UTC", "does": "uses utcnow", "result": "passes",
     "how": "read", "test": "none", "evidence": [{"file": "shop/orders.py:9"}]}
  ]
}
```

- `evidence`: `file` (the real file name, with its line), `command` (the command only, copied as you
  ran it) or `page` (a link you opened). A subagent's reading counts.
- A ticket with no criteria anywhere and nothing to check: `"noRows": [{"ticket": "AB#812", "why": "..."}]`.
- No ticket named, or none could be read: `{"tickets": "<path>"}` alone.

The script prints what the hook would refuse, the findings to add (the PR says that it closes a
ticket while a row is not done, D-070), and the finished table. Fix a refusal by doing the missing
work, never by writing what you did not do.

## 5. Show it (step 6)

Paste everything between `--- show this in the report ---` and `--- end ---` as it is. Row names and
result words stay in English, whatever the language of the report: the hook looks for them. The
detail of a row that does not pass goes into the findings.

The script is missing, or your harness has no hooks: make the same table by hand and put `criteria
not checked by the gate` under it.
