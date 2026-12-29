---
name: my-work
description: >-
  The morning board and the one pick: the Azure DevOps tickets assigned to you with their GitHub
  pull requests, then your knowledge base laid over them - work deadlines matched to tickets
  (a deadline with no ticket gets a draft), reminders, every Blocked mark checked against what
  the knowledge base says, and ONE piece of work to do next with its reason. Use whenever the
  user asks "what's on my plate", "what should I work on next", "my work items / my tasks",
  "show my backlog", "daily standup prep", or starts the day. The START station of the
  daily-work flow. It writes nothing to the knowledge base; it changes an existing ticket only
  through update-ticket.cs after the user's yes, and a hook checks its four steps.
effort: high
---

# my-work

The board comes from the tracker; the knowledge base is laid over it (ADR 0474). Four steps,
in order, every time the board is the main work of the turn (`/daily start`, this skill by
name, "what do I work on"). A bare `/daily` shows only the table (step 1 without `--full`).

## Step 0 - the gates must be installed

Check each gate once (hook registered, or its plugin enabled, and `disableAllHooks` not true):

```powershell
python -I -c "import json,os; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=s.get('hooks',{}); st=json.dumps(h.get('Stop',[])); pt=json.dumps(h.get('PreToolUse',[])); pl=lambda n:[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]==n]; off=bool(s.get('disableAllHooks')); m=[n for n,ok in (('my-work gate',('my-work-gate.py' in st) or pl('ado-backlog')),('tracker gate',('tracker-gate.py' in pt) or pl('dev-workflows'))) if not ok or off]; print('MISSING: '+', '.join(m) if m else 'ok')"
```

`ok`: go on. `MISSING: <which>`: stop and tell the user to run
`scripts/install-my-work-gate.ps1` (my-work gate) or `scripts/install-tracker-gate.ps1` (tracker
gate) from the workflow-daily-work repository (with `disableAllHooks` true, to turn hooks back
on), then restart Claude Code.

## Step 1 - the tracker first

```powershell
$env:UseAppHost = "false"; dotnet run --no-cache -p:UseAppHost=false "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs" -- --full
```

Run it yourself, in the main conversation - never inside a subagent: the my-work gate reads only
the main transcript. It prints the board and, last, `day folder: <path>`. In that folder (ADR 0477):
`readings.jsonl` (every read with its query), `raw/` (raw answers, `raw/board.json` the
classified board), and - yours to write - `findings.json`, the check record. A second run the
same day still reads the one full ticket batch; it reuses only the per-ticket history (tag
date, comments) and the pull-request views whose checks had finished. It prints
`since HH:mm: …` and moves the last `findings.json` to `findings.prev.json`: start from that
file, redo only what the change touches, and write a new `findings.json`.

Two lines in CLAUDE.md (the project's first, else `~/.claude/CLAUDE.md`) steer it:
`Knowledge base: <folder>` and `Pick-up order: <rule>`. The board prints both and the
knowledge base's last change. With no knowledge base, skip steps 2-3 and write
`"knowledgeBase": {"unavailable": "<the board's reason>"}`.

## Step 2 - dated items from the knowledge base (D-012, D-018)

Read, under the knowledge base folder: its overview page and index, the pages changed in the
last 14 days (on a second run: only the pages changed since the state in `findings.prev.json`),
and the pages that name a ticket on the board or its parent. Append one line per read to
`readings.jsonl`: `{"time": "<iso>", "source": "kb", "key": "<page>", "query": "<search or path>",
"fingerprint": "<the board's knowledgeBase.commit, else lastChange>", "reused": false}`.

Sort every dated item into one kind:

| kind | what | on the board |
|---|---|---|
| `work-deadline` | something the user must build, change in a system or deliver, with a date or "urgent" | needs a ticket |
| `reminder` | a team routine or an HR item (weekly update, timesheet, leave, training) | one line: `also due: <what> <when> (<source>, <date>)` |
| `other-deadline` | another person's date | only when a ticket of the user is tied to it |

Every item keeps its `source` (path relative to the knowledge base) and `sourceDate`. Write
"not found in the knowledge base as of <last change>", never "there is none".

## Step 3 - match each work deadline to a ticket (D-013)

A ticket on the board: put its id in `ticket`. None: `"ticket": null` and a `draft`
(`title`, `type`, proposed `parent`, `sprint`), shown as `⚠ no ticket: …`. On the user's yes,
hand the draft to **resolve-the-ticket** at the proposed parent; the ticket is created there,
through the tracker gate. Never create it here.

## Step 4 - blocks, then the pick

**Blocks (D-017).** For every row of the board's Blocked block write a `blocks` row with the
ticket's `rev` from `raw/board.json` and one verdict:

| verdict | when | draft |
|---|---|---|
| `cleared` | the knowledge base says, after the tag date, that the thing waited for happened | remove the tag, comment naming the source |
| `your-move` | it says a question was to be sent and nothing shows it was | none; say "the next move may be yours" |
| `still-blocked` | nothing newer than the mark | none |
| `ask-owner` | the Predecessor is another person's ticket that looks done | none; never draft removing that link |
| `yours` | the Predecessor is the user's own ticket | none; it feeds the pick |
| `not-marked` | (for a Pick up next ticket) the knowledge base says it waits on someone | add the tag `Blocked` and a comment: who must act, what is needed |

**Two marks (D-022).** A ticket can sit in Blocked for two reasons at once: a `Blocked` tag
and a Predecessor that is not done. Judge each mark: `verdict` is the tag's, and
`predecessors` lists every open link with its own verdict (`yours`, `ask-owner` or
`still-blocked`):
`{"ticket": 406, "rev": 9, "verdict": "cleared", "predecessors": [{"ticket": 460, "verdict": "ask-owner"}]}`.
The ticket leaves Blocked only when every mark clears, so never print `cleared` alone for it:
`#406 tag cleared (release done 8 Dec 09:56Z; drafts d7-d8) · still held by #460 (Lead One, Active, looks done): ask its owner to close it`.

Before showing a draft, open the raw copy behind the wiki page and confirm the words and date.

**The pick (D-014, D-015).** The first rule with a candidate wins:

1. a work deadline due today or tomorrow, or marked urgent;
2. a pull request waiting on the user's review, never a draft (D-023: the board lists a draft
   under *also*, marked `(draft)`, even after a push or a review request);
3. the user's pull request with changes requested or failing checks; a ticket whose pull request is merged and that is still open;
4. Active tickets of any sprint, nearest work deadline first;
5. New tickets by `Pick-up order:` (else sprint, priority, id); a ticket that unblocks another wins a tie.

`"pick"` is one of, with `rule`, `reason`, and `then` (the next two):

| pick | when |
|---|---|
| `{"kind": "deadline", "item": <index in items>}` | rule 1, a work deadline with no ticket yet (`ticket: null`, with its `draft`) |
| `{"kind": "pr", "repo": "<owner/name>", "number": n}` | rule 2, a pull request waiting on the user; rule 3, the user's own pull request |
| `{"kind": "ticket", "id": n}` | a ticket in Pick up next or Waiting for review (rules 1, 3, 4, 5 - never 2) |
| `{"kind": "none"}` | no rule has a candidate |

A candidate these forms cannot hold is NOT the pick; the pick goes to the next rule. That is a
rule-1 work deadline whose ticket is in Blocked, Later or any block other than Pick up next and
Waiting for review, and a rule-3 ticket with a merged pull request that sits in Resolved. Show it
under the board instead: `due <date>, but #n is blocked/later/resolved: <what to do>` (for
example `due 2026-12-09, but #406 is blocked: ask Lead One about #460`).

## findings.json (the check record)

```json
{ "run": "<ISO time with its UTC offset, after the board run>", "board": "raw/board.json",
  "knowledgeBase": {"folder": "…", "commit": "<the board's>", "lastChange": "<the board's>", "reused": false, "unavailable": null},
  "items":  [ {"kind": "work-deadline", "what": "…", "due": "…", "ticket": 399, "source": "wiki/…", "sourceDate": "…"} ],
  "blocks": [ {"ticket": 406, "rev": 9, "verdict": "still-blocked", "source": "wiki/…", "sourceDate": "…"} ],
  "pick":   {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 2, "reason": "…", "then": ["…", "…"]},
  "drafts": [ {"id": "d1", "op": "remove-tag", "ticket": 430, "rev": 4, "answer": null} ] }
```

`run` is an ISO time WITH a UTC offset, like `2026-12-08T09:05:00+07:00`: the checker refuses
one without.
`knowledgeBase.commit` / `lastChange` are the knowledge base's current state (the checker reads
the folder again). Step 2 passes on one of two proofs: a Read, Grep, Glob, Bash, PowerShell or
Agent tool use in this turn, after the `--full` run, that names a path under the knowledge base
folder (writing `readings.jsonl` is not a read); or `reused: true` backed by
`findings.prev.json` - the run before - naming that same current state. Otherwise read the
knowledge base in this turn.
Check it yourself before you answer: `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_my_work.py" "<day folder>"`.
Run by hand without `--transcript`, it does not check step 2's read in this turn; the gate does.
The my-work gate (a Stop hook, ADR 0475) runs the same check with the transcript and holds the
turn until it passes, up to three times (D-021).

## Output, under the table

```
  since 09:02: #412 closed · PR #57 merged
  Knowledge base: last change 2026-12-08 (0 working days ago)
  also due: weekly update Tue afternoon (team-rhythm, 2026-12-08)
  ⚠ no ticket: "…" due 2026-12-12 - draft: Story under #310, Sprint 4 (email-…, 2026-12-07)
  blocked: #406 still blocked as of 2026-12-08 · #483 your move?
  ▶ pick: review PR #57 (rule 2: a teammate waits on you since 3 Dec)
    then: close #394 (rule 3) · #399 (rule 4)
  held only by marks: #406 - clear its tag (d7, d8), ask Lead One to close #460; then the first Staging sync
```

A Blocked ticket whose every mark is `cleared` or `ask-owner` gets the `held only by marks:`
line, under `then:`, naming what frees it and the work it frees (D-022); the pick rules do not
change.

Write the same to `board.md` in the day folder.

## Changing a ticket (ADR 0476)

Every draft that changes an existing ticket goes through one script, after the user says yes
to that draft. Direct PATCH, DELETE, comment or `az boards work-item update` commands are
denied by the tracker gate.

1. Write the operations file in its own command, BEFORE any run of the script (if the same
   command writes the file or changes folder, the gate's ask cannot list the operations):
   `<day folder>\drafts.json` =
   `{"operations": [{"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked",
   "comment": "Unblocked: … (<source>, <date>)."}]}`. `op` is `add-tag`, `remove-tag`,
   `add-comment` (needs `comment`), `edit-comment` (needs `commentId` and `comment`, the new
   text; it replaces that comment's text), `add-predecessor` or `remove-predecessor` (needs `predecessor`),
   `add-related` (needs `related`; a link the ticket already has is not sent again), `set-state`
   (needs `state`; a set to an in-progress State stops with exit 4 while a Predecessor of the
   ticket is not done, ADR 0498), `set-description` or `set-acceptance-criteria` (each needs `html`, or
   `htmlFile`: a path relative to the operations file; it replaces the whole field, once per
   ticket). A comment is plain text: update-ticket.cs escapes it and turns line breaks into
   `<br>`. A comment written in Markdown (headings, tables) carries `"format": "markdown"` on
   its operation and is sent as written; the run warns when a plain comment looks like
   Markdown (ADR 0480). The HTML of the two text fields is sent as written.
2. Show the dry run, with `AZDO_DRY_RUN` appearing exactly once in the command, as `true`:

   ```powershell
   $env:AZDO_DRY_RUN='true'; dotnet run --no-cache -p:UseAppHost=false "${CLAUDE_PLUGIN_ROOT}/scripts/update-ticket.cs" -- "<day folder>\drafts.json"
   ```

   (Bash: `AZDO_DRY_RUN=true dotnet run … update-ticket.cs …`.) Any other form is asked as a real
   run. It prints, per change, the before and after and each request it would send (method,
   URL, the JSON Patch or the comment's HTML); `--json` adds `planned`.
3. On the user's yes, the real run (the tracker gate asks the user once more and names the
   absolute operations file):

   ```powershell
   $env:AZDO_DRY_RUN='false'; dotnet run --no-cache -p:UseAppHost=false "${CLAUDE_PLUGIN_ROOT}/scripts/update-ticket.cs" -- "<day folder>\drafts.json"
   ```

Exit 0: done. 1: bad input (including a duplicate operation). 2: the ticket moved since the
draft - read it again and redo the draft. 3: a write failed or the tracker did not take the tag
change (`--json` then has `done`, what was written). Record each answer in `findings.json`
`drafts[].answer`; a draft already answered is not shown again unless its evidence changed.

## Run it by hand

Prerequisites: `az login` (or `$env:AZDO_PAT`), the .NET 10 SDK, `AZDO_ORG` set once in
`~/.claude/settings.json` (`{"env": {"AZDO_ORG": "<your-organization>"}}`, the bare name after
`dev.azure.com/`). The GitHub CLI is optional: without it the board prints
`GitHub: unavailable (<reason>)`.

Options: `--full` (day folder), `--json`, `--json-out <file>`, `$env:AZDO_SHOW_DONE = "true"`,
`$env:AZDO_INCLUDE_CLOSED = "true"`, `$env:NO_COLOR = "1"`; tests: `--fixture <dir>`,
`--today yyyy-MM-dd`, `--temp-root <dir>`, `--claude-home <dir>`.

## The board's blocks (ADR 0452)

| block | rule |
|---|---|
| pick up next | no child, not blocked, in the current sprint or already Active. Sorted Active before New, current sprint first, priority, a ticket that unblocks another, id. |
| waiting for review | its pull request is open, not a draft, awaiting review or approved and not merged |
| blocked | tag `Blocked` (with the date it was added and the latest comment), or a Predecessor not yet done |
| later sprints, containers you own, finished lines | ids only |

A pull request belongs to a ticket when its title or body says `AB#<id>` or its branch starts
with `<id>-`. The GitHub block lists *mine, open* · *waiting on me* · *waiting on them* · stale.

## After the pick

- A ticket: hand it to **resolve-the-ticket** with its URL when the user wants to start it.
- A pull request waiting on the user: **review-pr**.
- For 401/403/wrong-organization errors: **ado-auth**.
