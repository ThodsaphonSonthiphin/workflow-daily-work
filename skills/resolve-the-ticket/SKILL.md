---
name: resolve-the-ticket
description: 'The one entry for working a ticket (Azure DevOps or GitHub Issues), code too: load it before a TDD or planning skill for a ticket''s code. Give it the ticket URL: it reads the ticket, its parent and children and the files in the repo, says which of four stages comes next - BRIEFING, PLAN, DO AND VERIFY, CHECK - and asks once. It does no work itself: at each stage it offers the skill that does (chart-map / work-map, guide-and-verify, sp-writing-plans) and loads it on a yes. CHECK: one row per Acceptance Criteria line, logic rule and child ticket, each with its test and result, then READY or NOT READY and, on READY, a closing comment to paste. Use for "resolve the ticket", "work on this ticket", "start this ticket", "what is next on this ticket", "is this ticket ready to resolve", "check before I resolve", "brief me on this ticket", "ticket นี้ resolve ได้ยัง", "เช็คก่อน resolve", "อ่าน ticket นี้ให้หน่อย", "ทำ ticket นี้ต่อ", "start writing the code", "เริ่มเขียนโค้ดพร้อมเทสต์". Picks the next Task with a script, by what it blocks. Writes to the tracker only on a yes.'
argument-hint: "<ticket URL - Azure DevOps or GitHub issue> [brief|plan|do|check]"
---

# Resolve the ticket

A ticket gets set to Resolved on "I think it is done". A week later it is reopened, because
one rule in its details had no passing test on that day. This skill is the one door for a
ticket: call it with the ticket's URL at any time, and it says where the ticket is and what
comes next.

**The failure this prevents:** a ticket resolved over a rule nobody tested, a pass that is
older than the last change, a child task nobody did - and a person who has to remember
which skill comes when.

## What it never does

- It **does no work itself.** It builds nothing and fixes nothing. The work happens inside
  the skill it loads, under that skill's own rules (ADR 0339).
- It **never loads a skill that does work without a yes.** It names the skill, says why,
  and waits. `ticket-trace` and `read-picture` are read helpers: they are loaded to read
  the ticket and need no yes.
- It **never writes to the tracker on its own**; a change the user asks for (a tag, a comment,
  State) goes only through `update-ticket.cs`, after the user's yes (ADR 0476). It ticks no box
  and asks nobody to tick one: the closing comment is the proof (D-096). It offers two writes itself, each through `update-ticket.cs` and each
  on a yes: the Predecessor links and order Tags after a create run, and the Task's
  in-progress State when its work starts (section "The order of the work", ADRs 0494, 0497).
  A skill it loads follows its own rules: `guide-and-verify` records its readings on the
  ticket as it goes.
- It **never works an order out itself.** Which Task or child comes next is the output of
  `task_order.py`, printed with its reason (ADR 0493).
- It **never writes a runbook.** `guide-and-verify` creates it.

Its only writes are two kinds of dated block appended to the ticket's runbook - one stage
block after a briefing (only when the runbook exists), and one block per check - and the
ticket's **Task table** file in the runbook home (Stage 1, ADR 0455).

## The flow

```
 ┌──────────────────────────────────┐
 │ 0. Wait for the ticket URL       │
 └────────────────┬─────────────────┘
                  ▼
 ┌──────────────────────────────────┐
 │ 1. Read ticket, parent, children │
 │ 2. Find files by ticket number   │
 └────────────────┬─────────────────┘
                  ▼
 ┌──────────────────────────────────┐
 │ 3. Say which stage comes next,   │
 │    with one line of evidence.    │
 │    Ask once. The person may name │
 │    another stage.                │
 └──┬─────────┬──────────┬────────┬─┘
    ▼         ▼          ▼        ▼
 Stage 1   Stage 2    Stage 3   Stage 4
 BRIEFING  PLAN       DO AND    CHECK
 chat      chart-map  VERIFY    rows +
           work-map   guide-    verdict
                      and-verify
                      or sp-
                      writing-plans
```

## Before anything - the tracker gate must be installed (ADR 0459)

Run this once at the start of every call:

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('tracker-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: stop and say "The tracker gate is not installed: run
`scripts/install-tracker-gate.ps1` from the workflow-daily-work repository, then restart
Claude Code." The gate is the hook that stops a tracker create run until the ticket's Task
table is complete (ADRs 0454-0458); without it the stage order below is only a request.

## 0. Open - wait for the URL

One thing is needed: the **ticket's URL**. If the invocation did not give it, ask:

> The ticket's URL, please.

Do not ask which stage. Read nothing until you have the URL. A bare number is not enough -
the URL names the tracker, the organization and the project in one string, so the right
number is never read in the wrong project. Do not take the organization or project from an
environment variable.

| URL | tracker |
|---|---|
| `dev.azure.com/<org>/<project>/_workitems/edit/<id>` | Azure DevOps |
| `github.com/<owner>/<repo>/issues/<n>` | GitHub Issues |
| anything else | say "I cannot read this tracker." and stop |

If the person named a stage in the call ("brief me", "check", "start the work"), that is
the stage: steps 1 and 2 still run, step 3 says one line and does not ask.

## 1. Read the ticket family

| who | how much |
|---|---|
| the ticket | in full |
| its direct parent | in full |
| every direct child | in full, with its Tags and its Predecessor links |
| predecessor, successor, related tickets | type, title and State only |
| the grandparent and above | not read |

**In full** means: type, title, State, revision (on GitHub: `updatedAt`), description (for an Azure DevOps Bug also
the repro steps), Acceptance Criteria, every comment, and **every attached image**. Fetch
one ticket the way `ticket-trace` does it - load that skill through your harness's
mechanism and follow its Operation B steps 4 and 5; images go through `read-picture`
(kind `requirement`). An image is often the whole requirement: never report "the
description is empty" without opening it.

The parent, the children, the other links and which States count as done are in
`references/ticket-family.md` - use its commands as written.

If you cannot reach the tracker, say so and ask the user to paste the ticket's fields. What
they paste is the ticket for this run; say in the output that it came through them.

## 2. Find the files, list them, read them

Search the project you run in for the ticket's number and each child's number:

1. file and folder names (`runbook-ado-151-…`, `151-…`, `ado-151-…`)
2. file contents (`#151`, `AB#151`, `ado-151`)
3. commit messages (`git log --all --grep`)
4. every file the ticket or the runbook names

Match the number whole: `151` does not match `1510`, a date or a GUID. Drop a hit that only
shares the digits.

**The runbook home.** When the project's CLAUDE.md / AGENTS.md or the user's global
`~/.claude/CLAUDE.md` names one (`Runbooks: <folder>`), search it too, in the subfolder for the
ticket's tracker project (`ado-<org>-<project>`, `gh-<owner>-<repo>`, lowercase): file names, file
contents, and `git -C <folder> log --all --grep`. Give its path explicitly - it is outside the
project, so a search of the project never reaches it. A runbook found there is the ticket's
runbook: this skill's blocks are appended there and committed in that repository (ADR 0441).

**The Task table file.** A file under `<runbook home>/<tracker project>/task-tables/` is the
ticket's **Task table** (Stage 1, ADR 0455), never its runbook: list it as `task table`, read
it, and never append a block to it - the tracker gate reads every row of it.

Print the list before reading, grouped by kind:

```
Files for #151 (and child #297):
 runbook   documents/runbook-ado-151-overduereport-flow.md
 task table C:/runbooks/ado-contoso-shop/task-tables/ado-151.md
 why       docs/why/151-loggingstatus-filter.md
 register  docs/why/requirements.md  (R-001)
 snapshot  documents/snapshots/ado-151-before/  (4 files)
 commits   7 with "151" in the message
```

Then read the documents. A snapshot folder is listed with its file count, not read file by
file.

**No runbook found.** Say so in one line. What happens next depends on the stage that step 3 proposes or the call names:

- **briefing or plan** - go on without one. A briefing with no runbook writes no runbook and
  no stage block; it still writes the Task table (Stage 1).
- **do and verify** - for click work `guide-and-verify` creates it (Stage 3). Code work
  gets none there; its check takes the route below.
- **check** - the work was done with no runbook. Hand off to `guide-and-verify` (load it
  through your harness's mechanism, on the person's yes) and ask it for the runbook
  **file** only - in its own shape and the project's own naming, holding the title, the
  ticket link, the file list and the boundary line - with no baseline measurement and
  nothing written to the ticket: a baseline cannot be measured after the change. Give it
  what you have already read as its head start; your block is then appended to the file it
  creates (4.6). Do not write a runbook yourself, do not use the parent's runbook, and do
  not go on as if there were none. Continue when the runbook exists.

## 3. Say which stage comes next

A ticket has four stages. Each ends on something a file shows:

| stage | what happens | ends when |
|---|---|---|
| 1. briefing | the ticket, its family and its files are read; the open points are shown | the person has read it and says go on |
| 2. plan | the open points of groups 1 and 2 are decided on a Decision map; every line of the Task table gets its Task | the map has no open Decision ticket for the ticket and the Task table has a Task on every line |
| 3. do and verify | the work is done step by step, each step measured | every step has a recorded result |
| 4. check | one row per AC line, logic rule and child; READY or NOT READY | READY, and the person resolves the ticket |

Read the table below from the top. The first row that fits is the proposal:

| what the files show | propose | the evidence line names |
|---|---|---|
| the last `## Resolve check` block says READY and nothing that can make it stale changed after it - no commit to its files, no edit to the ticket's requirement text (a comment or a State change is not one, ADR 0331) | nothing - say it was READY on that date and the person resolves it on the board; offer a new check | the block's date |
| the last `## Resolve check` block says NOT READY and no work is recorded after it | the gap's skill (4.5), else the check again | the block's gap lines |
| the work record is complete - click work: the runbook has steps and every one has an outcome line; code work: every task of the plan has a `Task <N>: complete` line in the executing skill's ledger (no ledger left after a run: ask the person once whether the run finished). Work of both kinds: both records | check | the count of steps |
| the work record is started and not complete | do and verify, at the first step with no result (code work: the first task with no complete line) | which steps have a result and which is first without one |
| the ticket's Decision map has open Decision tickets whose `Touches` sentence names the ticket | plan | the count of those tickets |
| the briefing is known to be done - the ticket's Task table file, a `## Stage` block in the runbook, or a Decision map with no open ticket for the ticket | plan when the Task table is not complete (a line with no Task, a line that waits on a Decision ticket, or - for a ticket whose Tasks are not created yet - no `En` line, no `First run:` line or no `## Tasks` table), or when that block counts open points in group 1 or 2 and no map exists; else say "Plan: skipped, nothing to decide" and propose do and verify | the table's path, the block's date or the map's path |
| none of the above | briefing | "no runbook and no map found" |

**The work record** is what the loaded skill writes, never a file of this skill
(ADR 0343): for click work the runbook's steps and outcome lines; for code work the plan
file under `docs/superpowers/plans/`, the executing skill's ledger and `git log --all` (the work may sit on a branch that is not merged yet).

**The Decision map for a ticket** is found like the runbook - by number, matched whole: a
map folder whose name carries the Feature's number (`ado-193-…`, `gh-12-…`), or the
ticket's own number when no Feature is above it. Where to look comes from a line
`Decision maps: <folder>` in the project's CLAUDE.md / AGENTS.md, else in the user's global
`~/.claude/CLAUDE.md` (the **Map home**; the project's line wins):

- an absolute folder: the maps are in `<folder>/<tracker project>/decision-map/`, where the
  tracker project is the ticket's folder name, lowercase (`ado-<org>-<project>`,
  `gh-<owner>-<repo>`), the same one as in the runbook home. Search that folder - list its
  map folders and match the number whole - and write its full path, not just `<folder>`, in
  the search command: it is outside the project, so a search of the project never reaches it;
- a relative folder: the maps are in `<folder>/<slug>/` of the project;
- no line: the maps are in `docs/decision-map/<slug>/` (ADRs 0442-0443).

Say the proposal in this shape, then wait:

```
Next for #195: do and verify, at step 3 - click work, with guide-and-verify.
Steps 1-2 have a result; step 3 has none - it may have partly landed, so it is measured first.
Go on? Or name another stage.
```

One question, once. A yes starts the stage. Another stage's name starts that stage. Never
start a stage on silence.

## The order of the work (ADRs 0493-0501)

Every time this skill names a Task or a child to work on next - the briefing's suggested
order, the child of a Feature, the Task do and verify starts from - the order comes from one
script, and the proposal carries the script's reason line. Never rank by reading.

**The rule the script applies.** A Task is *ready* when it is not done, not in progress, and
every Predecessor is done. Ready Tasks are ordered by, the first that differs deciding:

| # | criterion | where it comes from |
|---|---|---|
| 1 | someone else must act - an access request, an approval, an answer | Tag `order:wait` |
| 2 | it is on the first path that runs | Tag `order:first-run` |
| 3 | how many Tasks come after it, through the whole chain - more is first | Predecessor links |
| 4 | how long the longest chain after it is - longer is first | Predecessor links |
| 5 | nobody knows yet whether it can be done | Tag `order:risk` |
| 6 | the lower id | the board |

A big Task that blocks nothing is not first for being big; no hour estimate is read (ADR 0499).

**Run it.** Write what step 1 read to a temporary JSON file - one entry per Task (or per child
of the Feature), and one entry with `"outside": true` for a Predecessor that is not one of them:

```json
{ "tasks": [
  { "id": 479, "key": "t0", "title": "Create the shared table", "status": "done", "after": [], "tags": [] },
  { "id": 481, "key": "t2", "title": "The API", "status": "new", "after": [479], "tags": ["order:first-run"] },
  { "id": 272, "status": "active", "outside": true }
] }
```

`status` is `done` for a done State (`references/ticket-family.md`), `removed` for `Removed`,
`active` for an in-progress State, else `new`. `after` is the ids of its Predecessor links,
read from the board - never from the Task table once the Task exists (ADR 0498).

```powershell
python "${CLAUDE_SKILL_DIR}/scripts/task_order.py" "<the file>"
```

Before the Tasks exist, the plan is ranked from the Task table file instead:
`python "${CLAUDE_SKILL_DIR}/scripts/task_order.py" --table "<the Task table file>"`.

Print the script's output as it is. Rank 1 is the proposal, and its reason is the evidence
line: "`t0` #479 first - 3 Tasks come after it (`t1` #480, `t2` #481, `t3` #482)". Exit 1 (a
cycle, a Predecessor not in the list): say what it printed and stop - fix the links first.

**The rank is a proposal.** The person may name any other ready Task. What is not a choice is
a Task whose Predecessor is not done: `update-ticket.cs` refuses to start it (below).

**After a create run - links and Tags (ADRs 0497, 0500).** Offer one `update-ticket.cs` run,
on the person's yes: `add-predecessor` for every After key of the `## Tasks` table, and
`add-tag` `order:first-run` for every key of the `First run:` line. Azure DevOps only.

**The board and the file differ.** Once a Task exists the board is right (ADR 0498). At the
briefing, say each difference in one line - "#482 has no Predecessor #481 on the board; the
table's After names `t2`" - and offer to bring the file in line. Change neither without an
answer.

**Starting a Task (ADR 0494).** After the person's yes to the Task, offer one `set-state`
operation that sets it to its in-progress State (the State whose category is `InProgress`
and that is not named `Resolved`: `Active`, `In Progress`, `Doing`), through
`update-ticket.cs`. The script reads the Task's Predecessors from the board at that moment
and stops with exit 4 when one is not done: "#482 cannot be set to Active: its Predecessor
#481 (New) is not done". Then load no skill for that Task: say what it waits on and propose
the script's rank 1 instead. On GitHub there is no in-progress State: skip this step.

## Stage 1 - the briefing

Chat, in this order:

1. **The ticket** - one line: type, id, title, State, revision, URL. On GitHub the revision
   is `updated <timestamp>`, from `updatedAt`.
2. **The family** - a table: parent, children, linked tickets, each with type, title, State.
3. **What it asks** - every AC line and every logic rule, quoted **as written**, each with
   a locator (`#151 AC-2`, `#151 description`, `#151 image <name>`).
4. **The files** - the list from step 2, and which to open first (the runbook, when it has
   steps).
5. **Open points** - an AC line that names something no file mentions; a linked ticket that
   is still open; a place where the ticket and its parent disagree; a count, a name or a
   rule in the ticket that its own attachments or an approved decision contradict. Print
   them in the shape below, never as one flat list.
6. **The Task table** - below.

#### The open points - sorted by what they do to the work (ADR 0336)

A flat list makes the person work out for themselves which point stops which task. Sort
every point into exactly one of four groups, in this order, and give each point a letter
(`A`, `B` …) so the map and the order can name it:

| group | a point goes here when | columns |
|---|---|---|
| **1. Fix before the work starts** | a task or an AC cannot be done until someone answers | point · touches (ticket / AC) · who must answer · if it is not fixed |
| **2. Decide while designing** | the work can start, but a design choice is open | point · touches · what must be decided |
| **3. Rules to keep** | it is a thing not to do, not a thing to resolve | the rule and its reason, one line each |
| **4. Touches no task** | it blocks no build - it matters at the check, or it is housekeeping | the point, and "touches no task" or "matters at the check before resolve" in words |

Rules for the table:

- **Touches** names the tickets and AC lines the point affects - of the ticket itself, its
  children and its linked tickets. A point that touches nothing says so in group 4; it is
  never dropped.
- **Who must answer** is a name or a role the ticket, the runbook or the project's files
  give. None found: write `not named`. Never guess a person.
- **If it is not fixed** is one concrete consequence ("AC-1 cannot pass as written"), not
  "may cause problems".
- A point the person can settle alone, under a written decision, goes in group 2 and says
  so ("no one to wait for - follow decision D6").
- An empty group is printed with `none`.

Then **what depends on what** - one small monospace map, points and tickets as nodes, an
arrow meaning "must be done before". Only arrows a file supports, or that follow from the
table (a point that touches a ticket comes before it); mark a dependency you inferred from
a ticket's wording with `(inferred)`:

```
 A sandbox or production ─┐
 B fixed outbound IP ─────┼─▶ #195 ─┐
 C password ──────────────┘         ├─▶ #196
 D shared table ────────────────────┘
 D + E ticket counts ───────────────▶ #197
```

Then **a suggested order** - a short numbered list: first send every question of group 1 in
one round (name who gets which letters), then the tickets and Tasks in the order
`task_order.py` gives for them (section "The order of the work"; the map's arrows are the
`after` of each entry), each with the script's reason. A ticket that blocks others comes
before one nothing waits on (ADR 0501). It is a suggestion: say so in one line, and build
nothing.

#### The Task table (ADRs 0454, 0455, 0461)

After the open points, show the ticket's **Task table**: one line per AC line, logic rule and
numbered spec item (an optional spec item too), one per piece of **enabling work** (`En-n`,
below), and one per target environment of the project's environment chain after the first
(ADR 0429). Each line says which Task does it, or which
Decision ticket it waits on. Write it to
`<runbook home>/<tracker project>/task-tables/<tracker>-<id>.md` (`ado-12.md`, `gh-12.md`) -
the runbook home of section 2 - and commit it there; the commit message names the ticket
(`AB#<id>` on Azure DevOps, `#<id>` on GitHub). Write it whether or not the ticket has a
runbook. When no `Runbooks:` line names an absolute folder, stop and ask for one: the gate
reads the table only there. When the file exists already (a second briefing), read it, keep
every line that has a Task, add the lines that are new, and change a line only when the
ticket's text for it changed. Keep this shape exactly; the tracker gate reads it:

```markdown
# Task table - ado-12

| Line | What the ticket asks | Task | Waits on |
|---|---|---|---|
| AC-1 | All product codes loaded with their active flag | `t1` `t3` | |
| L-1 | A code is inactive when either source flag says so | `t3` | |
| Spec-3 | Optional refresh from the live API | | `12-api-refresh` |
| En-1 | The shared code table exists (AC-1 and L-1 need it) | `t0` | |
| Env: UAT | Do the work again in UAT | not needed | |
| Env: Production | Do the work again in Production | `12-production` | |

First run: `t0` `t1`

## Tasks

| Task | What it does | After |
|---|---|---|
| `t0` | Create the shared code table | - |
| `t1` | Load the product codes | `t0` |
| `t3` | The inactive rule | `t1` |
```

- **Line**: `AC-n`, `L-n`, `Spec-n`, `En-n` or `Env: <environment>`, with the locator of section
  "What it asks". `Spec-n` is item n of the numbered spec in the ticket's description
  (locator `#12 description item 3`). **What the ticket asks**: quoted as written, no `|` in it.
- **Task**: one or more backticked keys - the `key` each Task gets in the create run's input
  - or `not needed`, only on an `Env:` line (a recorded decision). An `Env:` line's key is
  `<ticket id>-<environment>` (`12-production`), so keys stay unique when one Environment
  Story run serves several tickets. Once the Task exists, its id follows its key in the same
  cell - `` `t4` #480 `` - written from `backlog_result.json` right after the create run and
  committed; the gate reads only the backticked key.
- **Waits on**: the backticked key of the Decision ticket that must close first - at the
  briefing, the key this skill hands `chart-map` (`<child id>-<short name>`, Stage 2). Every
  group 1 and group 2 point is the Waits on of the lines it touches; an `Env:` line nobody
  can decide yet waits on a Decision ticket too.
- **`En-n` - enabling work (ADR 0495)**: work that must exist first and that no AC line
  states - a shared table, a migration, a pipeline, an access request. Its *What the ticket
  asks* cell says what must exist and which lines need it, in the person's words. A ticket
  with none carries the line `| En: none | No enabling work | not needed | |`. The gate
  stops the create run for a table with neither. A ticket that is itself a Task has no
  Tasks to order and needs none of `En`, `First run:` and `## Tasks`.
- **`First run:`** (ADR 0500): the keys of the Tasks that must be done before the thing runs,
  or can be looked at, for the first time - or `First run: runs already`.
- **`## Tasks`** (ADR 0496): one row per Task key of the lines above (an `Env:` line's key
  needs none). **After** is the backticked keys of the Tasks that must be done first, or `-`
  for none; an empty cell means "not decided", and the gate stops the create run, as it does
  for a key with no row, an unknown key or a cycle. This table is the plan: once the Tasks
  exist, their Predecessor links on the board are what is read (ADR 0498).
- A line is complete when it has a Task and waits on nothing. While any line is not complete,
  no tracker item for the ticket's work is created: the tracker gate stops the run.
- **A ticket whose Tasks already exist** (work started before the Task table): write the
  table from them - each line names the existing Task's key you give it and its id
  (`` `t1` #480 ``). Create nothing again.
- **A ticket that is itself a Task**: every line names the ticket itself - key
  `<ticket id>` and its id (`` `480` #480 ``); nothing is created, and the do stage starts
  from the ticket.

Show a rule with logic the way the project asks for it (some projects fix a flowchart
shape in their `CLAUDE.md` / `AGENTS.md` - follow it). Print no check table and no verdict.

**After the briefing.** When the ticket has a runbook, append one block to it, after its
last section, and never edit a line above it:

```
## Stage - <date> <time UTC> - briefing done

Ticket #<id> rev <n> (GitHub: updated <timestamp>). Open points: group 1: <count>, group 2: <count>.
```

When the ticket has no runbook, write no stage block: the Task table file marks the briefing
as done for the next call (section 3; ADRs 0341, 0455).

Then propose the next stage in the same turn and wait for the yes: plan when group 1 or 2
has a point or the Task table is not complete; else say "Plan: skipped, nothing to decide"
and propose do and verify.

## Stage 2 - the plan

The open points of **group 1** and **group 2** of the briefing are decided on a Decision
map (ADR 0345). Groups 3 and 4 never become Decision tickets. When both groups are empty
and the Task table is complete, say so in one line - "Plan: skipped, nothing to decide" - and
propose do and verify.

Offering `chart-map` needs the briefing's open points - their letters, what each touches,
and the "what depends on what" map. If they are not in this conversation, work them out
again from the ticket and the files and print them before the offer; the `## Stage` block
holds only the counts. A call that offers `work-map` does not print them again.

**The map skills must be there.** The stage needs `chart-map` and `work-map`, which ship in
another plugin. If either skill is not available in this session, say so, print this, and
end the run (ADR 0349). Do not decide the points another way, and do not skip the stage:

```
The plan stage needs the chart-map and work-map skills, and they are not installed.
- Claude Code:  /plugin install decision-map@workflow-daily-work
- npx skills:   npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --skill chart-map
                npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --skill work-map
- Antigravity:  the decision-map plugin has no installer. Copy the folders skills/chart-map
                and skills/work-map from the workflow-daily-work repo into your skills directory.
Install them and call resolve-the-ticket again - or name another stage.
```

**One call does one of these - the first row that fits, then the run ends** (ADR 0348). `chart-map` ends its
session after charting and `work-map` stops after one decision; this skill ends there too.

| the ticket's Decision map | this call |
|---|---|
| does not exist | offer `chart-map`; on a yes load it through your harness's mechanism; when it stops, end |
| exists, and a child's briefing has a group 1 or 2 point that is not on it | offer `work-map` for that map and hand it the new points as tickets to add through its own gate; when it stops, end (ADR 0355) |
| has open Decision tickets for the ticket (their `Touches` sentence names it) | offer `work-map` for that map; on a yes load it; when it stops, end |
| has no open Decision ticket for the ticket | fill the Task table: each line that waited gets its Task from the decision and its Waits on cell is emptied; a line still with no Task gets one now (the person names it) or a Decision ticket when no one can. Then ask the three order questions below, show the table complete, commit it, then propose do and verify |

**The three order questions (ADRs 0495, 0496, 0500).** Asked once, when the lines have their
Tasks, each with your own proposal and its evidence; the person's answer is what is written:

1. **Enabling work** - for each Task: "what must exist before this can be done or tested,
   that no line covers?" Each answer is an `En-n` line with its own Task. None: `En: none`.
2. **What comes after what** - for each Task, the Tasks that must be done first: the After
   cell of its `## Tasks` row. Propose only an order a file or the ticket supports, and mark
   one you inferred `(inferred)` when you ask; write `-` when it comes after nothing.
3. **The first path that runs** - "which Tasks must be done before this runs, or can be looked
   at, for the first time?" Their keys are the `First run:` line. For click work, "runs" is
   the first end-to-end result measured in the first environment. "It runs already" is an
   answer: write `First run: runs already`.

Then show the order `task_order.py --table` gives, so the person sees what the answers mean
before any Task exists.

Say in the offer that the run ends when that skill stops. End the run with one line: the tracker ticket's own open Decision tickets (the ones whose `Touches` sentence names it, as `work-map`'s close report counts them), or the map's open tickets when no tracker ticket was handed (a Feature's URL), and that the next call carries on - "#196: 3 Decision
tickets are still open on `<the map's folder>`. Call
resolve-the-ticket again for the next one."

**What to hand `work-map`** on the yes, in the same request that loads it (ADRs 0392-0394,
0396). `work-map` opens every message to the person with its **Frame line** -
`#196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)` - and lists the tracker ticket's
own Decision tickets first; it can do neither without these:

| thing | value |
|---|---|
| the tracker ticket | `for #196` - the ticket this call is for; on a child's URL, that child; on a Feature's URL at the plan stage, hand no `for` and no row list — only the stage: the map is the family's and the tickets name the children |
| the row list | the rows of 4.1, quoted as written: `rows: AC-1 "…", AC-2 "…", L-1 "…"` - so the AC line in the Frame line means the same thing as in the check |
| the stage | `stage: plan (2/4)` |
| the ask | "open every message with the Frame line, and show the tickets for #196 first" |

The line itself is `work-map`'s to write on its own messages; this skill writes none for
it. A new point handed over as a ticket to add (the row above, ADR 0355) carries its letter
and its locator the way the `chart-map` table below has them, so the ticket's Question gets
its `Touches` sentence.

**What to hand `chart-map`.** One map per Feature, shared by all its children; a ticket
with no Feature above it gets its own (ADR 0346):

| thing | value |
|---|---|
| the map's folder | `<tracker>-<Feature id>-<short name>` - `ado-193-creditor-sync`, `gh-12-export` |
| a group 1 point | a ticket of type `task`: the question, who must answer (or `not named`) |
| a group 2 point | a ticket of type `grilling` |
| every point | its letter and its locator, as one line: `C · #196 AC-4 · <the question> · <who must answer>` (`not named` for a group 2 point). `chart-map` opens each question with its **Frame line** from these (`#196 AC-4 · briefing point C · chart map ado-193-… · question 3 of 4 · plan (2/4)`, ADR 0397) and keeps the `Touches` sentence this skill ends each question with (next row) |
| a ticket's key | `<child id>-<short name>` - `195-shared-table`. A point that touches several children takes the first child's id, and its question names every ticket it touches - the `Touches` sentence, last in the Question: `Touches #195 AC-2 and #196.` (ADRs 0346, 0395) - this skill writes it from the point's locator, which is everything the point touches (`#195 AC-2, #196`); `chart-map` appends one only when a question lacks it |
| the stage | `stage: plan (2/4)` |
| blocking edges | read from the briefing's "what depends on what" map |

`chart-map` asks for the destination and runs its own gate; do not answer its questions
for the person. On a map that already exists `chart-map` runs only its own sweep; new points go through `work-map` (the table above). On a small ticket `chart-map` may say no map is needed - say
that to the person, without its pointer to `grill-then-plan` (this skill offers
`grill-then-plan` only when the person names it, ADR 0449), and end the run with one line: "chart-map found nothing to
chart. The next call proposes the plan again - name do and verify then to go on."
Nothing records that stop, so the person carries it (ADR 0354).

A **closed** Decision ticket is the record of the decision (ADR 0347). The check reads it
(4.2).

## Stage 3 - do and verify

This skill does not do the work. It says what kind of work the ticket is, offers the skill
for it, and loads that skill on a yes (ADR 0339).

| the ticket's work | the skill to load | the proof it leaves for the check |
|---|---|---|
| a person must click in a console, a portal, a settings page | `guide-and-verify` | runbook steps and outcome lines |
| code the agent can write | `sp-writing-plans`, which hands off to its own executing skill | tests in the repo |
| both | each part goes to its own skill, the click part first unless the briefing's order says otherwise | both |

Say the kind with the proposal, in the same question: "#195 is click work (a flow in the
portal) - load `guide-and-verify`?" The person may correct the kind.

**Start from a Task (ADR 0460).** Do and verify starts only from a Task that exists on the
tracker and is named in the Task table. When the table is not complete, say which lines are not
and propose the plan instead. When a key in the table has no id beside it (its Task is not
created yet), offer `ado-create-work-items` (GitHub: `github-create-issues`) first: one item
per Task key of the table, `key` as the table writes it, under the ticket
(`"parent": {"id": <ticket>}`; GitHub: `"parent": <issue>`), and for an `Env:` line the
Environment Story Task that `guide-and-verify` drafts. The tracker gate checks that run. After
the run, write each new id beside its key in the table and commit it, and offer the links and
Tags run (section "The order of the work"). Then name the Task the work starts from - rank 1
of `task_order.py`, with its reason: "#195 Task #479 (`t0`) first - 3 Tasks come after it.
Click work, load `guide-and-verify`?" On the yes, offer to set that Task to its in-progress
State (same section) before loading the skill; when `update-ticket.cs` refuses, do not load
it.

**Before loading, write the row list** - the rows of 4.1 (`AC-1`, `L-1` …), quoted as
written. Then hand the loaded skill four things:

1. what you have already read - the ticket, its parent and children, the file list;
2. the row list, with this request: "name on each step (or task, or test) the rows it
   proves, for example `Step 3 - set the schedule (AC-2)`";
3. for a call after a break, the evidence line of section 3: which steps have a result and which
   is the first without one - "measure it first; do not do it again blind" (ADR 0343);
4. for `guide-and-verify` only: the request to end every step with its `Other environments` line, so the check can read
   which work the next environment needs (ADR 0430).

Ask the loaded skill, in the same request, to say before the first step which rows no
step (or task, or test) names - "L-4 has no step that proves it" - so the gap is seen
before the work, not at NOT READY.

**`guide-and-verify`** runs in full: it measures the baseline before the first
instruction and creates the runbook when the ticket has none (ADR 0341). Do not ask it for
a file only here. Its own fields are what the check reads (ADR 0340):

| the check needs | `guide-and-verify` writes |
|---|---|
| Given | the baseline |
| When | the step's **Do** lines |
| Then | the assertion declared before the person acts |
| result and date | the outcome line with its measurement and time |

**`sp-writing-plans`** takes the ticket's AC lines and logic rules as its requirements.
No before / after measurement is asked of code work: a test written first, failing before
and passing after, is its measurement (ADR 0342).

**After a break in code work** the plan file already exists: offer the executing skill
that was running it (`sp-subagent-driven-development` or `sp-executing-plans`) on that
plan, not `sp-writing-plans`, with the evidence line of section 3 (ADR 0343).

When the loaded skill is done, propose the other part's skill when the work is of both
kinds, else the check - and wait for the yes. When it stops
part-way, say what is left in one line and end the run.

## Stage 4 - the check

### 4.1 The rows

One row per:

- **AC line** - each Acceptance Criteria statement, one per clause that binds behaviour (a
  value, a condition, a trigger, a recipient, an ordering). A sentence with "and" between
  two obligations is two rows; a heading, an example or a rationale is none. The full rules
  are `why-this-logic`'s:
  `skills/why-this-logic/references/splitting-rules.md`.
  Use its *Split* and *Do not split* tables for logic rules and its *Splitting a requirement
  text* section for AC lines. Its row 0 (the origin of the text) and its twelve-row cap
  belong to why-this-logic's own run and do not apply here.
- **logic rule** - each decision point in the ticket's details: a filter, a threshold, a
  mapping, a default. Same splitting rules: a filter `f eq A or f eq B` is two rows - the
  term (why filter on `f` at all) and the codes `A` / `B` together.
- **child** - each direct child ticket, with its State.
- **other environments** - one row per `Other environments` line of the runbook that says
  *do again* or *do again (unproven)*, quoted with its step. A *travels* or *this environment
  only* line gives no row. When the runbook has steps and none carries the line, one row
  `OE-0 not classified` instead (ADR 0430).

Quote each row as written, with its locator. Name them `AC-1`, `AC-2` … and `L-1`, `L-2` …
in the order the ticket has them; a child row is named by its id; an other-environments row is
`OE-1`, `OE-2` … in step order, or `OE-0`. When the project has
`docs/why/requirements.md` and the statement is registered there, put its ID beside the row.
Write the row list before you look for any test.

**A later check on the same ticket:** read the last `## Resolve check` block in the runbook
first. If the ticket's revision is the same (on GitHub: `updated <timestamp>` from
`updatedAt` is the same), keep the rows; a row that was a pass is kept only when its proof
is still where the block says and it is not stale now - re-check every other row. A
**told** row is asked again: its only proof was the earlier block. If the revision changed
because the requirement text was edited, split the rows again; a comment or a State change alone does not count (ADR 0331). An earlier block is never the proof of a pass; the test result it
points at is.

### 4.2 The result of one row

Ask these in order and stop at the first that decides:

```
 a test for this row?  ── none ───────────────▶ NO TEST
        │ yes
 does it prove the row?
 (Given / When / Then) ── a part differs ─────▶ NO TEST (names the part)
        │ all three match
 its result?           ── fail ───────────────▶ FAIL
        │ pass
 older than the last
 change to the thing?  ── yes ────────────────▶ STALE
        │ no
 built as the ticket   ── yes ────────────────▶ PASS + mark
 says?                 ── no, written decision ▶ PASS - differs by decision
                       ── no, no decision ────▶ DIFFERS
```

**Where a test is found.** The runbook's steps and Outcome log, a ticket comment, a test
file in the repo, a case in a test-case suite, the register's *tested by* cell. A step,
task or test that names the row (`Step 3 - set the schedule (AC-2)`) is the first place to
look - and it is still compared part by part below; a tag never replaces that comparison
(ADR 0340). Nothing found: ask the user once, naming every such row - "Rows L-1 and AC-3 -
no test found in the runbook, the comments or the repo. Was either tested?"

**Does the test prove the row? Given / When / Then (ADR 0335).** A test that is only
*about* the same thing proves nothing. Break the row into three parts, break the test into
the same three, and compare part by part:

| part | the question | example row: "a caller who does not agree is disconnected" |
|---|---|---|
| **Given** | the state before | the caller was asked for consent |
| **When** | the event | the caller says "I don't agree" |
| **Then** | the result that must be seen | the call ends |

All three match: the test proves the row - go on to its result. One part differs: the row
is **no test**, and the row says which part - `no test - When differs: test says "no", row
says "I don't agree"`. A part the test does not state is a part that differs. Do not stretch
a test to fit: "close enough" is how a rule with no test gets resolved. A **told** row gets
the same three questions - ask the user what state, what event and what result they tested.

**A row that says someone has no access** ("neither X nor Y has SELECT on T", "only Z can
read it"): its Then is "no path", not "no grant". So the test also lists who can obtain the
login of every principal that has the access - the readers of its password, key or token (a
vault's secret readers, an app's secrets, a CI variable). A test that reads only the grants
inside the system proves the direct path: the row is `no test - Then differs: the credential
path was not read` (ADR 0437).

When what was built differs from the ticket under a written decision (**Differs**, below),
compare the test with the row as the decision states it; when all three parts match and
the test passes, the row is `pass - differs by decision <id> (<locator>)`, the locator being the
decision's path (ADR 0324).

Write one reasoning line per AC and logic row under the table (4.3), so the person can see
why each test was paired with its row.

**Boundary values - a note, never a verdict.** When a row holds a threshold or a range
("older than 7 days"), look at which values the test used. If no value sits on the edge (6,
7, 8 days), add one line under the verdict: `AC-2: tested at 30 days only - the edge (7) is
not tested`. It does not change the result of the row.

**The mark on a pass - exactly one:**

| mark | proof |
|---|---|
| **cited** | a result written in the runbook, a ticket comment or a test file - give the locator and the date |
| **measured** | a test you ran in this session - give the command and its result line |
| **told** | the user says it was tested - write `told: <who>, <date>` |

A told pass counts. It is never shown as anything else.

A test run in this session is **measured**, even when the test lives in a file; **cited** is
for a result someone wrote down earlier.

**Stale.** Compare the pass's date with the last change you can see: a git commit on the
file (`git log -1 --format=%cI -- <file>`), a modified date written in the runbook or a
snapshot, the last edit to the ticket's requirement text - its description, acceptance
criteria or repro steps (see `references/ticket-family.md`); a comment, a tag or an
assignment is not a change. A pass older than the change is **stale**: show both
dates (`passed 2026-11-10; changed 2026-11-12`). It stops being stale when the test is run
again, or when the user says the change does not touch this row (then `told`). A pass with
no date cannot be compared: show `pass (no date)`. A change date that only the live system
holds needs one read-only query - write the exact query and ask once per query, per run:

> The last change to `<thing>` is only in the live system. This read-only query shows it:
> `<the query>`
> Run it? On no, the row shows "change date not checked".

Never write to a live system. A yes is for that one query. A change to an existing ticket follows the tracker rule at the top of this skill (`update-ticket.cs`, ADR 0476).

**Differs.** Compare what the ticket says with what was built (the code, the flow
definition, a snapshot, the runbook's design). Something built that the ticket does not state - an extra
recipient, an extra condition - is a difference too. When they differ, look for a **written,
approved decision** that covers the difference - a **closed** Decision ticket on the
ticket's Decision map (the record, ADR 0347), an ADR, a runbook decision, a ticket
comment, with who approved it. Found: `pass - differs by decision <id>`, with its locator
(for a Decision ticket: its key and path), when the test passes. An open or claimed
Decision ticket is not a decision. Not found: **differs** - a passing test of the wrong rule is not a
pass. The user approving it now, in this session, closes the row as `told`.

**Child rows.** A child whose State is a done State (see `references/ticket-family.md`) is
`done`. A child in State `Removed` is shown `removed` and left out of the verdict - it is
neither done nor open (`references/ticket-family.md`, ADR 0330). Any other State is **open**, unless the user says it stays open on purpose - then
`open on purpose - told: <who>, <date>`. Do not check the child's own AC here.

**An other-environments row** is not a test row and skips the flowchart above. It is
*on the board* when its line ends with one ` → Task #<id>` for each environment it names
(` → Task #1215, Task #1216`) and a read of the tracker finds every one, in any state; *no Task*
when an id is missing or an item is not found; `OE-0` is *not classified*. When the person says
the ticket has no work in other environments, the row is *told* (who, date). The tracker is read,
never written (ADR 0430). When the tracker cannot be reached, ask the person for the State of each
id, as for the ticket itself, and say that the row came through them.

### 4.3 The table and the verdict

Print in monospace:

```
row    what the ticket says        test   result
AC-1   runs Mon-Fri 08:00          S3c    pass   cited (runbook:255, 2026-11-09)
L-2    cut-off = UTC day - 7       S3c    pass   differs by decision D2 (runbook:70)
AC-3   PDF digest to admin         S6c    STALE  passed 2026-11-10; changed 2026-11-12
L-4    status Created or Partial   -      NO TEST
#297   child Task                  -      OPEN   State = New

Why each test proves its row:
AC-1  Given the flow is on / When it is Monday 08:00 / Then it runs
      S3c: flow on / pinned Monday 08:00 / run recorded - all three match
L-4   Given a row with status Partial / When the flow lists rows / Then it is selected
      S4c: only status Created rows - Given differs -> no test

READY TO RESOLVE: NO
```

The *Why* block has one entry per AC and logic row: the row's Given / When / Then, then the
test's, then which parts match. Child rows need none.

| result | counts for READY |
|---|---|
| pass (cited / measured / told) | yes |
| pass - differs by decision | yes |
| pass (no date) | yes - counted with the told rows |
| change date not checked | yes - counted with the told rows |
| child done, or open on purpose (told) | yes |
| on the board (other environments) | yes |
| told: no work in other environments | yes - counted with the told rows |
| no Task, not classified (other environments) | no |
| removed (child) | not counted - left out of the verdict |
| no test, fail, stale, differs, open | no |

READY needs every row that is not `removed` to count. When told rows, `pass (no date)` rows
or `change date not checked` rows exist, the verdict reads
`READY TO RESOLVE: YES (N rows rest on your word)`, N counting all three. A linked ticket that is an open Bug is
pointed out in one line under the verdict; it does not change it.

### 4.4 On READY - draft the closing comment

Give the comment as raw Markdown in **one code block**, ready to paste. If the project's
`CLAUDE.md` / `AGENTS.md` fixes a comment format, use it. Otherwise:

```
## Ready to resolve - <date>, <time> UTC
Checked against the runbook and the repo (read-only).

| Item | Result |
|---|---|
| AC-1 <statement> | pass - cited (<locator>, <date>) |
| L-2 <statement> | pass - differs by decision <id> (<locator>) |
| AC-3 <statement> | pass - told (<who>, <date>) |
| OE-1 <step> other environments | on the board - Task #<id> |
| OE-0 other environments | none - told (<who>, <date>) |

### Built differently from the ticket, by decision
- L-2: <what was built>, decision <id> (<locator>)

### Left open on purpose
- #<child>: <reason as the user gave it>

Details in the runbook: <path>
```

Leave out a `###` section that has no line. Then say:

> Paste this on the ticket, then set the State yourself (on GitHub: close the issue). The
> boxes in the acceptance criteria need no tick: this comment is the proof. The check has
> changed nothing on the board.

Then record the check (4.6).

### 4.5 On NOT READY - record, then offer the next skill

Draft no comment. Work out the gap lines - at most one per kind of gap, naming every row
of that kind - then record the check with them (4.6), then print them all:

| gap | the line offers |
|---|---|
| no test | `guide-and-verify`: one step per row, named with the row (`Step 7 - test L-4 (L-4)`) - its baseline is the row's Given, its **Do** lines the When, its assertion the Then, its outcome line the result: the fields this check reads (4.2, ADR 0340). A row whose thing is not built yet is not a test gap: offer do and verify (Stage 3) for it first (ADR 0450) |
| fail | `debug-mantra` |
| stale | the test step to run again (or: say the change does not touch the row) |
| differs, no decision | the ticket's Decision map, always (ADR 0449): `work-map` when the map holds an open Decision ticket for it (ADR 0355); `work-map` with the point handed as a new ticket to add through its own gate when the map has none for it; `chart-map` when the ticket has no map yet. Each is handed `for #<ticket>`, the row list and `stage: check (4/4)` as in Stage 2 (on a Feature's own check, the stage only). `grill-then-plan` only when the person names it |

**A gap that waits on a decision.** A `no test` or `fail` row whose cause is a decision
nobody has made - what to build, which ticket carries it, whether the row moves to another
ticket - takes the `differs, no decision` route: the decision goes on the map first, and
the row's test or fix comes after it (ADR 0449).
| open child | `resolve-the-ticket` on that child |
| no Task (OE) | `guide-and-verify`, its "Hand the next environment its work", for those lines - or the person's word that this environment needs no work (told) |
| not classified (OE-0) | `guide-and-verify`, its "Classify an existing runbook" - or the person's word that the ticket has no work in other environments |

> L-4 has no test - load `guide-and-verify` for a step that tests it?
> AC-1 waits on a decision (what the allow-list keeps) - load `work-map` to add it to the ticket's map `ado-193-creditor-sync`?
> #297 is still New - go on to #297, or say it stays open on purpose?
> OE-0: no step says what the next environment needs - load `guide-and-verify` to classify the runbook, or say this ticket has no work in other environments?

**Moving a gap's work to another ticket** (ADR 0438). Propose it only when all four hold, and
say each one with its evidence: (1) this ticket's work did not cause it; (2) it cannot be fixed
in the systems this ticket changes; (3) no open ticket covers it - read the board first, and
when one does, the work becomes a line on that ticket, not a new one; (4) a named owner
accepts it. Then one new ticket, created through the tracker skill on the person's yes, and the
row reads `pass - differs by decision <id>` only after the owner accepts; until then it keeps
its result. Any of the four fails: the work stays here, or the person records the risk as
accepted, by name, in a decision.

Then ask about them one at a time, in the order of the table. On a yes: load the named
skill through your harness's mechanism and hand it the row and what you read; for a stale
row, name the test step to run again - the person or the skill that owns that step runs
it; for an open child, go on with that child as if this skill were called with its URL; on
the person's word that the ticket has no work in other environments, mark the OE-0 row told
(who, date), print the table and the verdict again, record a new block (4.6), and on READY
draft the closing comment (4.4).
On a no, ask about the next gap; when a loaded skill is done, ask about the next gap;
after the last one, or on no answer, stop. Never load one without a yes (ADR 0339).

### 4.6 Record the check in the runbook

Append to the runbook, after its last section. Never edit a line above your own block:

```
## Resolve check - <date> <time UTC> - READY | NOT READY

Ticket #<id> rev <n> (GitHub: updated <timestamp>). Checked by resolve-the-ticket (read-only).

<the table of 4.3, as a Markdown table>

Gaps: <the lines of 4.5, or "none">
```

One block per check, newest last. Say the runbook's path.

## A Feature and its children

When the URL is an Azure DevOps **Feature** or **Epic** with children, the URL is the one
address for the whole family (ADR 0351). On GitHub, an issue with sub-issues is asked about inside the stage question - "#12 has 4
sub-issues - walk them one at a time, or treat #12 as one ticket?" - on each call: the
answer is kept nowhere.
A User Story or Bug with child Tasks is one ticket: its Tasks stay rows of its own check.

| stage | for the family |
|---|---|
| briefing | once, for the Feature and every child |
| plan | once, on the Feature's map |
| do and verify | per child, one at a time: rank 1 of `task_order.py` over the children that are not skipped, from the Predecessor links between them and their Tags (ADR 0501) |
| check | per child; when no child is left, the Feature's own check (a row per child, by State) |

On every call, run step 3 for each child from its own runbook and work record. While the
family is still at the briefing or the plan, propose that stage for the family. After
that, propose **one** child. A child whose last check is READY, or whose State is done or
`Removed`, is skipped; when every child is skipped, propose the Feature's own check.

```
Next for Feature #193: #195 - do and verify, from the start.
#195 first - 2 tickets come after it (#196, #197). #194 is READY (checked 2026-11-17).
Go on? Or name another child or stage.
```

The person may also call the skill with a child's URL. Read the parent as always. When the
parent's map exists and has no open Decision ticket, the family's briefing and plan are
done - propose that child's own next stage; while it has open ones, propose the plan.

## Rules that keep it honest

- **It leads; it does not act.** Every act of the work happens in a skill it loaded on a
  yes.
- **This skill writes to the board only what the order needs, and only on a yes.** The
  Predecessor links and order Tags after a create run, and a Task's in-progress State at its
  start - each through `update-ticket.cs`. No comment, no tick, no done State. A skill it
  loaded keeps its own rules.
- **The script ranks; the skill prints.** A proposal with no reason line from
  `task_order.py` is a guess.
- **One mark on every pass.** A pass with no mark is a row nobody can trust later.
- **A test about the same thing is not a test of the row.** Given, When and Then all match,
  or the row has no test.
- **A person's word is shown as a person's word.** `told` is never written as `cited`.
- **Stale is not a warning.** A warning beside READY is read as READY.
- **Quote, do not paraphrase.** A row is the ticket's own words with a locator.
- **Say what you could not read.** A tracker you could not reach, an image that would not
  open, a change date not checked - name it in the output, never inside a confident summary.

## Not this skill

| not this | because |
|---|---|
| `work-map` | it resolves a **Decision ticket** on a Decision map; this skill loads it in the plan stage |
| `dual-verifier` | two agents verify one finished task from its diff; no ticket, no AC rows |
| `why-this-logic` | traces each rule to its source and teaches it; its splitting rules and marks are used here, its phases are not run |
| `ticket-trace` | answers why one line exists; its ticket fetch is loaded here |
| `guide-and-verify` | owns the runbook and the click work; loaded in do and verify |
| `sp-writing-plans` | owns the plan for code work; loaded in do and verify |
| `generating-test-cases` | writes a repeatable test-case suite; a `no test` row goes to `guide-and-verify` instead (ADR 0450) |
| `grill-then-plan` | grills and plans in one session with no map behind it; a decision here goes on the ticket's Decision map, so this skill offers it only when the person names it (ADR 0449) |

## Language

Mirror the language the user asked in - Thai in, Thai out. Keep identifiers, file paths,
the result words (`pass`, `no test`, `fail`, `stale`, `differs`, `open`, `removed`, `on the board`, `no Task`, `not classified`), the three marks
and the verdict line in English.
