# my-work: the knowledge base laid over the board, one pick, and a gate that checks the steps

- **Date:** 2026-12-08
- **Skill:** `plugins/ado-backlog/skills/my-work/SKILL.md`, `plugins/ado-backlog/scripts/my-work.cs` (ado-backlog plugin); the generated copy `skills/my-work/` follows
- **Decisions:** ADRs `workflow-daily-work-0474` to `0477`; decision log rows D-012 to D-021 in `docs/decisions.md`
- **Glossary:** `CONTEXT.md`, "my-work terms": Knowledge base, Work deadline, Reminder, Pick, Day folder, Check record
- **Builds on:** the pick-up board of 2026-12-04 (`2026-12-04-my-work-board-design.md`, ADRs 0452, 0453) and the tracker gate (`2026-12-04-tracker-gate-design.md`, ADRs 0454-0461)
- **Measured against:** one real board and one real knowledge base, read 2026-12-08 (numbers in §1; no name of a person or an organization is written here)

```mermaid
graph TD
    U["/daily start · my-work · 'what do I work on?'"] --> S["my-work.cs --full"]
    S --> A["tracker + GitHub<br/>(only what moved since the last run today)"]
    S --> D["day folder in temp:<br/>readings.jsonl · raw/ · board.json"]
    D --> AG["agent: steps 2-4"]
    KB["knowledge base<br/>(read only)"] --> AG
    AG --> F["findings.json (check record):<br/>dated items · matches · block verdicts · the pick · drafts"]
    F --> OUT["board + 'since last run' + reminders + the pick"]
    F --> G{"my-work gate (Stop hook)<br/>check_my_work.py"}
    G -->|a step is missing| AG
    G -->|complete| END["turn may end"]
    OUT --> Y{"person says yes to a draft"}
    Y -->|block mark| W["update-ticket.cs<br/>dry run, then real run: tracker gate answers 'ask'"]
    Y -->|work deadline with no ticket| R["resolve-the-ticket at the proposed parent"]
```

## 1. Why

The board answers "what is assigned to me" from the tracker and GitHub. On 2026-12-08 it failed the question "what do I work on now" in six ways:

| # | What the board showed | What was true | Fixed by |
|---|---|---|---|
| 1 | rows 11-13 of Pick up next: three Active tickets of the previous sprint, under nine New tickets | started work is work in hand | §3, ADR 0474 amendment 2 |
| 2 | do-next: an Active Task | two pull requests of a teammate waited on the person's review; one ticket's pull request was merged and the ticket still open | §6, D-014 |
| 3 | New tickets by priority and id | the person told the team the day before which work comes next; that is in the knowledge base | §6, D-015 |
| 4 | two tickets `Blocked; Waiting on <colleague>` | the knowledge base says the questions "go by email" and has no record that they were sent: the next move may be the person's | §5, D-017 |
| 5 | nothing about dates | the knowledge base holds two reminders due this week and several work dates | §4, D-012 |
| 6 | every run starts from nothing | a second run the same day repeats ten `gh pr view` calls and would repeat the knowledge-base read | §7, ADR 0477 |

The rule that every tracker write needs the person's yes rests on the agent remembering it; the same holds for "search the knowledge base before asking". §8 and §9 move both into hooks.

## 2. The four steps

```mermaid
flowchart TD
    S1["1. Tracker first<br/>my-work.cs --full"] --> K{"Knowledge base: line set<br/>and folder readable?"}
    K -->|no| S4
    K -->|yes| S2["2. Dated items from the knowledge base<br/>work deadlines · reminders"]
    S2 --> S3["3. Match each work deadline to a ticket<br/>none -> warning + draft"]
    S3 --> S4["4. Block check in both directions,<br/>then the pick (one, with reason, + next two)"]
    S4 --> REC["findings.json complete"]
```

The steps run when the board is the main work of the turn (D-019):

| how the board is called | what runs | checked by the gate |
|---|---|---|
| `/daily start`, my-work by name, "what do I work on" | `my-work.cs --full`, steps 1-4 | yes |
| bare `/daily` (board as a supplement before the menu) | `my-work.cs`, the table, plus one line "knowledge base not laid over: choose START for the pick" | no |
| the script run by hand | the table and the knowledge base's last-change line | no |

## 3. What the script changes (`my-work.cs`)

- **`--full`**: creates the day folder (§7), logs every read, keeps raw answers, writes `raw/board.json`, compares with the previous run of the day, and prints the "since" line. Without `--full` the script behaves as today, except for the sort and the two lines below.
- **Sort of Pick up next** (ADR 0474 amendment 2): Active before New; then current sprint before other sprints; then priority; then a ticket that unblocks another; then id. The team's order (D-015) is applied by the agent in step 4, not by the script, because it reads the knowledge base.
- **Own-ticket predecessors**: a ticket blocked only by Predecessors assigned to the person stays in Blocked; each such Predecessor that is in Pick up next gets `unblocks #n #m` in its row and in the JSON.
- **Blocked rows** (D-016): for a ticket tagged `Blocked`, the date the tag was added (`GET _apis/wit/workItems/<id>/updates`, the update where `System.Tags` gains `Blocked`) and the latest comment (`GET …/comments?$top=1&order=desc`, api-version `7.1-preview.4`), first 90 characters on the row (110-column rule D-008), full text in the JSON. Verified 2026-12-08 on one real ticket: 12 updates, tag added in revision 7, 2 comments.
- **Revision**: `System.Rev` of every ticket, in the JSON; used by §7 and by `update-ticket.cs`.
- **Two settings lines** read from CLAUDE.md / AGENTS.md of the current folder, else `~/.claude/CLAUDE.md`, as `Runbooks:` is read:
  - `Knowledge base: <folder>`: the script prints `Knowledge base: last change <date> (<n> working days ago)` from the folder's latest git commit, or its newest file when it is not a git repository; over 1 working day the line is a warning. Unreadable folder: `Knowledge base: unavailable (<reason>)`.
  - `Pick-up order: <rule>`: printed under the header and written to the JSON; the script does not interpret it.
- **`--json-out <file>`**: writes the JSON to a file while the table prints. (`--json` on stdout can be preceded by an MSBuild warning: seen 2026-12-08, `MSB3026`, when a cached build was locked.)
- Day folders older than 7 days are deleted at the start of a `--full` run.

## 4. Steps 2 and 3: dated items and their tickets (the agent)

What is read (D-018): the knowledge base's overview page, pages changed in the last 14 days, and pages that name a ticket on the board or its parent. On a second run of the day, only the pages that differ between the recorded commit and the current one.

| kind | what it is | on the board |
|---|---|---|
| work deadline | something the person must build, change in a system or deliver, with a date or the word urgent | matched to a ticket id on the board; with none: `⚠ no ticket` and a draft (title, type, proposed parent, sprint, source file, date) |
| reminder | a team routine or an HR item | one line under the board: `also due: <what> <when> (<source>, <date>)` |
| another person's deadline | | shown only when a ticket of the person is tied to it |

A work deadline with no ticket, on the person's yes: my-work hands the draft to resolve-the-ticket at the proposed parent; the ticket is created through the tracker gate (D-013). The board repeats the warning each run until a ticket matches.

Every "not found" is written `not found in the knowledge base as of <last-change date>`.

## 5. Step 4a: the block check (the agent)

For every row of the Blocked block:

| tracker | knowledge base, newer than the mark | verdict | draft |
|---|---|---|---|
| tag `Blocked` | says the thing waited for happened | `cleared?` | remove the tag, with a comment naming the source |
| tag `Blocked`, waiting on a person | says the question was to be sent, no record of sending | `your move?` | none; one line on the board |
| tag `Blocked` | nothing newer | `still blocked as of <date>` | none |
| Predecessor of another person | says it is done, ticket still open | `ask <owner>` | none (the link and that ticket's State are the owner's) |
| Predecessor that is the person's own ticket | | `yours: #n unblocks it` | none; feeds the pick |

And for tickets in Pick up next: a statement that the work waits on someone, with no mark on the tracker, gives the verdict `not marked` and a draft "add the tag `Blocked` and a comment: who must act, what is needed".

Before any draft is shown, the raw copy behind the wiki page is opened to confirm the words and the date (D-017).

## 6. Step 4b: the pick (the agent)

One pick, by the first rule that has a candidate (D-014):

1. a work deadline due today or tomorrow, or marked urgent;
2. a pull request waiting on the person's review (GitHub block, "waiting on me");
3. the person's pull request with changes requested or failing checks; a ticket whose pull request is merged and that is still open;
4. Active tickets of any sprint, nearest work deadline first;
5. New tickets by the team's order: the `Pick-up order:` line, else sprint, priority, id. A ticket that unblocks another wins a tie.

The pick in `findings.json` (§8) takes one of four forms, each with `rule`, `reason` and `then`:

| form | rule |
|---|---|
| `{"kind": "deadline", "item": <index in items>}` | 1: a work deadline with no ticket yet (`ticket: null` and a `draft`) |
| `{"kind": "pr", "repo": "<owner/name>", "number": n}` | 2: in the GitHub block's "waiting on me"; 3: in "mine" |
| `{"kind": "ticket", "id": n}` | 1, 3, 4 or 5: a ticket in Pick up next or Waiting for review |
| `{"kind": "none"}` | no rule has a candidate |

A candidate that none of these forms can hold is not the pick, and the pick goes to the next rule: a rule-1 work deadline whose ticket is in Blocked, Later or another block outside Pick up next and Waiting for review, and a rule-3 ticket with a merged pull request that sits in Resolved. It is shown under the board instead: `due <date>, but #n is blocked/later/resolved: <what to do>` (the checker of §8 is unchanged).

Output under the board:

```
  since 09:02: #412 closed · PR #57 merged · #430 new in Blocked
  Knowledge base: last change 2026-12-08 (0 working days ago)
  also due: weekly update Tue afternoon (team-rhythm, 2026-12-08)
  ⚠ no ticket: "export for the board pack" due 2026-12-12
      draft: Story under #310, Sprint 4 (email-2026-12-07, 2026-12-07)
  blocked: #406 still blocked as of 2026-12-08 · #483 your move?
  ▶ pick: review PR #57 (rule 2: a teammate waits on you since 3 Dec)
    then: close #394 (rule 3) · #399 (rule 4)
```

The "After listing" section of the SKILL changes: the pick, not the first row of Pick up next, goes to resolve-the-ticket or review-pr.

## 7. The day folder (ADR 0477)

`<temp>/my-work/<org>/<yyyy-MM-dd>/`:

| file | writer | content |
|---|---|---|
| `readings.jsonl` | script, at each read | `{time, source, query, count, fingerprint}`; the agent appends its knowledge-base reads in the same shape (`source: "kb"`, `query`: search terms or file path) |
| `raw/<key>.json` | script | the raw answer of each query, keyed as the test fixtures are (`wiql-mine`, `batch-mine`, `gh-pr-<repo>-<n>`, …) |
| `raw/board.json`, `raw/board.prev.json` | script | the classified board of this run and of the run before |
| `findings.json` | agent | the check record, §8 |
| `findings.prev.json` | script | the check record of the run before: a `--full` run moves `findings.json` here at its start, as it moves `board.json` to `board.prev.json` |
| `board.md` | agent | the board as last shown |

Second run of the day:

```mermaid
sequenceDiagram
    participant M as my-work.cs --full
    participant D as day folder
    participant A as tracker
    participant H as gh
    participant K as knowledge base
    M->>D: read raw/board.json, fingerprints
    M->>A: WIQL (ids) + the one full ticket batch (with System.Rev)
    A-->>M: tickets
    M->>A: updates, comments only for tickets whose revision changed
    M->>H: the three searches
    H-->>M: updatedAt per pull request
    M->>H: pr view only for changed updatedAt, or checks still running
    M->>K: git rev-parse HEAD
    M->>D: board.prev.json, board.json, readings
    M-->>M: print table + "since <time>: …" + "knowledge base: unchanged since <time>" or the changed pages
```

The agent, on a second run: reads `findings.prev.json`; reads again only the changed knowledge-base pages; works out again only the verdicts whose ticket revision or cited page changed; does not show again a draft the person answered, unless its evidence changed.

A missing folder is a normal first run. Nothing in it is committed anywhere; it holds no token.

## 8. The check record and the my-work gate (ADR 0475)

`findings.json`:

```json
{
  "run": "2026-12-08T09:02:11+07:00",
  "board": "raw/board.json",
  "knowledgeBase": { "folder": "…", "commit": "84810ee", "lastChange": "2026-12-08", "reused": false,
                     "unavailable": null },
  "items": [
    { "kind": "work-deadline", "what": "…", "due": "2026-12-12", "ticket": null,
      "draft": { "title": "…", "type": "User Story", "parent": 310, "sprint": "Sprint 4" },
      "source": "wiki/sources/email-2026-12-07.md", "sourceDate": "2026-12-07", "mark": "reported" },
    { "kind": "reminder", "what": "weekly update", "due": "Tue afternoon",
      "source": "wiki/concepts/team-rhythm.md", "sourceDate": "2026-12-08", "mark": "reported" }
  ],
  "blocks": [
    { "ticket": 406, "rev": 9, "verdict": "still-blocked", "source": "wiki/overview.md", "sourceDate": "2026-12-08" }
  ],
  "pick": { "kind": "pr", "repo": "acme/shop", "number": 57, "rule": 2, "reason": "…", "then": [ … ] },
  "drafts": [ { "id": "d1", "op": "remove-tag", "ticket": 430, "rev": 4, "answer": null } ]
}
```

`plugins/ado-backlog/scripts/check_my_work.py <day folder> [--transcript <path>]` exits 0 or prints the failed checks:

| step | check |
|---|---|
| 1 | `raw/board.json` exists; `findings.run` is not older than it |
| 2 | `knowledgeBase.commit` equals the folder's current commit (with no git: `lastChange` equals its newest file's date, read as §3 reads it); with `--transcript`, the transcript holds a read (file read or search) under the folder after the board run, or `reused` is true and `findings.prev.json` (the check record of the day's run before, §7) names the same commit; or `unavailable` holds a reason and the folder is in fact not set or not readable |
| 3 | every `work-deadline` has a `ticket` that is in `board.json`, or `null` with a `draft`; every `source` exists under the folder; every `sourceDate` parses |
| 4 | every ticket in the board's Blocked block has a `blocks` row with the board's revision; `pick` is one of the forms of §6: a `ticket` in Pick up next or Waiting for review, a `pr` in "waiting on me" (rule 2) or "mine" (rule 3), a `deadline` naming a `work-deadline` item with no ticket and a draft (rule 1), or `none` only when there is no pick-up work and no review waiting on the person; `rule` is 1-5; `reason` is not empty |

`plugins/ado-backlog/hooks/my-work-gate.py` (Stop): acts only when the turn's transcript holds a `my-work.cs` command with `--full`; finds the day folder from the `day folder:` line (or the JSON `dayFolder` field) that run printed in the transcript, since the hook's environment may lack `AZDO_ORG` (with no such line: the newest `<temp>/my-work/*/<today>/raw/board.json` written after the turn began; with none, it warns and does not block); runs the checker; on failure answers `decision: "block"` with the failed checks. After three blocks in one turn it lets the turn end and prints the missing steps (D-021). A checker crash counts as a failure.

Installation as the tracker gate (ADR 0459): `plugins/ado-backlog/hooks/hooks.json` for plugin installs; `scripts/install-my-work-gate.ps1`, called by `sync-personal-skills.ps1`, copies the hook and the checker to `~/.claude/hooks/` and adds one `Stop` entry to `~/.claude/settings.json`, never duplicated; the SKILL's first step checks the entry exists and stops with the install command when it does not.

## 9. Writes to existing tickets (ADR 0476)

`plugins/ado-backlog/scripts/update-ticket.cs <input.json>`:

```json
{ "org": "…", "project": "…",
  "operations": [
    { "ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked",
      "comment": "Unblocked: <what happened> (<source>, <date>)." },
    { "ticket": 399, "rev": 12, "op": "add-tag", "tag": "Blocked",
      "comment": "Blocked: <who> must <what>." }
  ] }
```

Operations: `add-tag`, `remove-tag`, `add-comment`, `remove-predecessor`, `set-state`. Dry run unless `AZDO_DRY_RUN` is the literal `false`; the dry run prints before and after per ticket. The real run reads each ticket's revision first and stops on a difference. `--fixture` as `create-backlog.cs` has, for the tests; the dry run prints each patch body.

`tracker-gate.py` gains (table in ADR 0476): `ask` on the script's real run; `deny` on a direct update command (REST `PATCH _apis/wit/workitems/<id>`, `POST …/comments`, `az boards work-item update`, `az boards work-item relation add|remove`). The create rules are unchanged.

resolve-the-ticket and guide-and-verify name `update-ticket.cs` where they tell the agent to tag, comment or change State.

## 10. Files touched

| file | change |
|---|---|
| `plugins/ado-backlog/scripts/my-work.cs` | §3, §7 |
| `plugins/ado-backlog/scripts/update-ticket.cs` (new) | §9 |
| `plugins/ado-backlog/scripts/check_my_work.py` (new) | §8 |
| `plugins/ado-backlog/hooks/my-work-gate.py`, `hooks.json` (new) | §8 |
| `scripts/install-my-work-gate.ps1` (new), `scripts/sync-personal-skills.ps1` | §8 |
| `plugins/dev-workflows/hooks/tracker-gate.py` | §9 |
| `plugins/ado-backlog/skills/my-work/SKILL.md` | the four steps, the two CLAUDE.md lines, the day folder, the pick, the drafts, the self-check; description no longer says "Read-only" |
| `plugins/dev-workflows/skills/daily/SKILL.md` | START runs `--full`; the bare path prints the "not laid over" line |
| `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md`, `guide-and-verify/SKILL.md` | ticket changes through `update-ticket.cs` |
| `plugins/ado-backlog/skills/ado-create-work-items/SKILL.md` | one line pointing at `update-ticket.cs` for existing items |
| tests: `test_my_work.py`, `test_update_ticket.py`, `test_check_my_work.py`, `test_tracker_gate.py`, `test_my_work_gate.py` (new ones beside their scripts); `examples/my-work-fixture/` gains updates, comments and a second-run fixture | §11 |
| `README.md`, `QUICKSTART.md` of ado-backlog, `PLAYBOOK.md`, `plugin.json` + `marketplace.json` (ado-backlog and dev-workflows versions, global max) | |
| `skills/` | regenerated; `check_skills_tree.py` must pass |
| ADR 0452, 0454, 0456 | a banner at the top naming the ADR that amends each (0474, 0476) |
| the map ticket `briefing-sources` | questions 1 and 2 answered by D-018; questions 3 and 4 stay open |

## 11. Tests

Each plan task writes its failing test first.

- `my-work.cs` (fixture runs): the new sort (an Active ticket of an earlier sprint above a New ticket of the current one); `unblocks`; the tag date and latest comment on a Blocked row; `System.Rev` in the JSON; the two settings lines from a temp CLAUDE.md; `--json-out`; a second run with a changed fixture reads only the changed ticket and pull request (asserted on the recorded requests) and prints the "since" line; a 7-day-old folder is deleted.
- `update-ticket.cs`: print-patch output per operation; dry run by default; a revision difference stops the run.
- `check_my_work.py`: one passing record; one failing record per check of §8; the no-knowledge-base record passes only when the folder is really unset.
- `tracker-gate.py`: `ask` on the real run, silence on the dry run, `deny` on each direct update command, the create rules unchanged.
- `my-work-gate.py`: silent on a turn with no `--full` run; block with reasons; release after three blocks.
- One live run by hand at the end, on the person's own board, recorded in the plan.

## 12. Out of scope

- Putting tracker items into the knowledge base (D-020): a separate job.
- `github-my-work` and a GitHub twin of `update-ticket.cs`.
- Reading mail, chat or calendar directly: the knowledge base is the only extra source.
- A holiday calendar for "working days".
- Questions 3 and 4 of `briefing-sources` (how resolve-the-ticket shows an answer found there; what may be quoted into a repository file).

## 13. Assumptions and what is not yet verified

- **Verified 2026-12-08** (Claude Code 2026-12 CLI, `claude -p` headless, permission mode `auto`, probe hooks in a scratch folder; docs: https://code.claude.com/docs/en/hooks). (a) A `Stop` hook receives JSON on stdin with `session_id`, `transcript_path` (an existing `.jsonl` file), `cwd`, `permission_mode`, `hook_event_name`, `stop_hook_active`, `last_assistant_message`. Printing `{"decision": "block", "reason": "..."}` kept the turn going: the probe saw two Stop calls, the first with `stop_hook_active: false`, the second (after the block) with `stop_hook_active: true`, and the result text was the word the reason asked for. (b) Transcript lines are JSONL with a top-level `type` (`user`, `assistant`, plus many other kinds such as `attachment`, `system`), `timestamp`, `uuid`, `parentUuid`; an `assistant` entry has `message.content[]` blocks `{type: "tool_use", id, name, input}`; the answering `user` entry has `message.content[]` blocks `{type: "tool_result", tool_use_id, content, is_error}` (a plain prompt or hook feedback has `message.content` as a string). (c) A `PreToolUse` hook printing `hookSpecificOutput.permissionDecision: "ask"` was accepted (no hook error); in headless `-p` mode the command was not run, `permission_denials` listed the call and the tool result was `is_error: true` with the text of `permissionDecisionReason`. The docs say that in auto mode a hook `ask` goes to the permission prompt and the classifier does not decide it; the interactive prompt in auto, acceptEdits and bypassPermissions modes is not measured here (Task 12 checks it). (d) `systemMessage` is a documented common output field ("Warning message shown to the user"); whether a Stop hook shows it was not measured. No field name differs from the plan. Probe commands: `claude -p "Run the shell command: echo probe-run" --settings <probe>/settings.json --output-format json` and the same with `echo probe-ask`.
- The knowledge base is a folder of Markdown pages; a git repository gives the commit fingerprint, otherwise the newest file time is used and "pages that changed" is by file time.
- Which pages are "the overview" and "sources" follows the knowledge base's own index file when it has one; the SKILL names the search, not one person's folder layout.
- The agent's reading of a note can be wrong. Every row carries its source and date; a tracker draft is also confirmed against the raw copy; the person approves every write.
