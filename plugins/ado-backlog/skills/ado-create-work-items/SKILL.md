---
name: ado-create-work-items
description: >-
  Create Azure DevOps work items from a backlog_input.json (the output of
  classify-work-items) via the bundled create-backlog.cs script. Always does a
  dry-run validation first and only creates real items after the user explicitly
  approves. Use this whenever there is a backlog_input.json or any file of items
  to file in ADO, or when the user says "create these work items", "file the
  backlog", "push these to Azure DevOps", "create the tickets/bugs/stories",
  "make the work items", or asks to turn a classified list of findings into a
  real ADO backlog. This is the step that actually writes to the org, so prefer
  it over hand-rolling REST/MCP calls when a backlog_input.json exists. After
  creating, it writes backlog_result.json for ado-writeback-tracking.
effort: max
---

# ado-create-work-items

Take a `backlog_input.json` and create the work items in Azure DevOps by driving
the bundled `create-backlog.cs`. The script creates an optional parent
(Feature/Epic), then every item linked under it, and writes a
`backlog_result.json` mapping each `key` to its new `id`/`url`.

Creating items in a live org is outward-facing and effectively un-undoable (delete
is manual, links and notifications already fired). So this skill is built around a
hard gate: **dry-run always, real run only on an explicit "yes".**

For the exact JSON shapes (`backlog_input.json`, `backlog_result.json`, the `key`
field that threads source row → ticket, and the process→types table) see
`${CLAUDE_PLUGIN_ROOT}/references/data-contracts.md`. Don't duplicate schemas here.

## Linking to an existing parent, Markdown, card order

Three inputs are opt-in; an input without them behaves as it always has
(`${CLAUDE_PLUGIN_ROOT}/references/data-contracts.md` has the shapes):

- `"parent": {"id": <id>}` - every item goes under that existing work item (an open Story, for
  example); no parent is created. The dry run reads it and prints `PASS parent #<id> …`.
- `"format": "Markdown"` on an item - its Description, Acceptance Criteria and Repro Steps
  (`Microsoft.VSTS.TCM.ReproSteps`) are Markdown. The estimate child Task is always created
  without `format`. Use it when the project's work items are written in Markdown; never on an item that holds HTML.
- `Microsoft.VSTS.Common.StackRank` in `fields` - the card's order on the board. Without it a
  card made through the API sorts behind "Show more items". The order field is the process's:
  `Microsoft.VSTS.Common.StackRank` on Agile, Basic and CMMI, and
  `Microsoft.VSTS.Common.BacklogPriority` on Scrum (Microsoft Learn: "Use backlogs to manage
  projects").
- `"source": <id>` on an item - the source ticket an Environment Story item carries
  (guide-and-verify writes it). The script ignores it; the tracker gate checks the item
  against that ticket's Task table instead of the parent's (ADR 0461).

`AZDO_PRINT_PATCH=true` prints the patch each item would send and exits with no network call -
use it to show the person exactly what will be written. It does not validate anything
and does not replace the dry run: always do the dry run before a real run.

This skill creates new items only. To change an existing item (tag, comment, Predecessor or Related link, State, Description) use `update-ticket.cs` in the same plugin (ADR 0476).

## Prerequisites

- **Auth** — sign in once: `az login` (the script fetches an Entra token for the
  Azure DevOps resource). Alternatively set `$env:AZDO_PAT` (PAT with Work Items
  Read & Write). See the `ado-auth` skill for token/PAT details and tenant.
- **Org/project** — set `$env:AZDO_ORG` / `$env:AZDO_PROJECT`, or include `org` /
  `project` in the JSON. Env vars override the JSON.
- **.NET 10 SDK** — `create-backlog.cs` is a .NET 10 file-based program.
- Unsure if prereqs are met? Run the checker:
  `powershell -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/scripts/setup_check.ps1"`

Confirm the `type` of each item is valid for the target project's **process**
(Agile vs Scrum vs Basic vs CMMI) — see the table in data-contracts.md. A type that
doesn't exist on the board is the most common dry-run failure.

## Step 0 — The tracker gate must be installed (ADR 0459)

Before the dry run, check that the tracker gate is registered:

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('tracker-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: stop before any tracker write and say "The tracker gate is not
installed: run `scripts/install-tracker-gate.ps1` from the workflow-daily-work repository,
then restart Claude Code."

The gate is a PreToolUse hook that checks the real run (Step 2) before it starts (ADRs
0454-0458). It stops the run, with the reason, when the ticket's Task table
(`<runbook home>/<tracker project>/task-tables/ado-<id>.md`) has a line with no Task, when a
Decision ticket for the ticket is still open, when an item's `key` is not named in the
table, or - for a ticket's own Tasks - when the table does not name its enabling work (an
`En-n` line or `En: none`) or its `## Tasks` table does not say what every Task comes after
(ADRs 0493, 0495, 0496). So every item's `key` is the key its Task table names, and every item names its ticket: under
`"parent": {"id": <ticket>}` (a parent created in this same run does not count), or with
`source` on an Environment Story item. One item that names no ticket stops the whole run.
A direct REST, `az boards` or `gh issue create` call is stopped too.

A deny says which kind it is. Reasons that start with `#<n>:` are the plan's - no Task table,
a line with no Task or waiting on a Decision ticket, `not needed` outside an `Env:` line, an
open Decision ticket, a key the table does not name: go back to the plan stage of ticket
`#<n>`, never work around it. Any other reason is the run's - no ticket named, no input file,
no tracker project, no `Runbooks:` line, no items: fix the input or the command and run again.
A reason that starts "Tracker gate: the gate script failed" is the gate's own error: relay it to the person and stop - never create the items another way.

## Step 1 — DRY RUN (default; creates nothing)

`AZDO_DRY_RUN` defaults to dry-run unless it is the literal string `false`, so we
set it explicitly to be safe. In this mode the script PATCHes each item with
`validateOnly=true` — ADO checks types, required fields, and field values without
persisting anything.

```powershell
$env:AZDO_ORG     = "Cartagena365"   # or rely on the JSON / already-set env
$env:AZDO_PROJECT = "GlassHull"
$env:AZDO_DRY_RUN = "true"
$env:UseAppHost   = "false"   # no apphost .exe: on Windows a fresh one can be refused ("Access is denied") (ADR 0439)
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/create-backlog.cs" -- "<path>/backlog_input.json"
```

The script prints a `PASS` / `FAIL` line per item (and per parent), then a summary
like `DRY RUN done. valid=N invalid=M. No work items were created.` Relay that
list to the user. **If anything is FAIL, stop and fix the input** (usually a bad
`type` for the process, a missing `System.Title`, or unescaped `& < >` in an HTML
field like `Microsoft.VSTS.TCM.ReproSteps` / `System.Description`) before going on.

## Step 2 — REAL RUN (only after explicit approval)

Do **not** proceed until the user has clearly said yes (e.g. "create them",
"go ahead"). A clean dry-run is necessary but not sufficient — the human owns the
decision to write to their org.

Point `BACKLOG_RESULT` at your working directory so the writeback step can find it,
then flip the gate to `false`:

```powershell
$env:AZDO_DRY_RUN  = "false"
$env:UseAppHost   = "false"
$env:BACKLOG_RESULT = "<your-working-dir>/backlog_result.json"
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/create-backlog.cs" -- "<path>/backlog_input.json"
```

What happens: if the input has a `parent`, it is created first - unless it is `{"id": n}`, an
existing item, which is only linked; every item is then
created and linked to it via `System.LinkTypes.Hierarchy-Reverse` (child → parent). If an item
has an `estimate`, a **child Task** carrying the hours (Original/Remaining Work + the breakdown
in its description) is created under that item — so the hierarchy is Feature → Bug/Story → Task.
`AZDO_AREA_PATH` and `AZDO_ASSIGNED_TO`, if set, are stamped on every item
(`AZDO_ASSIGNED_TO` only on items that didn't already set their own `System.AssignedTo`).
The script prints
`key … -> <type> #<id>` per item and writes `backlog_result.json`
(`key` → `id` / `url` / `type` / `title`). Failures are recorded per-item with an
`error` field instead of an `id`, so a partial run is visible rather than silent.
The tracker gate checks this run before it starts (Step 0). A deny creates nothing: relay its
reason; a `#<n>:` reason sends you to the plan stage of ticket `#<n>`, any other reason to the
input or the command (Step 0 says which is which).

## After creating — verify

Confirm the items landed as intended. Query the new ids in one batch and check
`System.WorkItemType`, `System.State`, and the parent link. Pull the ids from
`backlog_result.json` and use the ADO MCP `wit_get_work_items_batch_by_ids` (or the
workitemsbatch REST endpoint). Spot-check that children show the expected parent.

## Idempotency — don't double-create

`create-backlog.cs` is **not** idempotent: re-running the REAL run on the same
`backlog_input.json` creates a second set of items (duplicates). After a successful
real run, hand off to **ado-writeback-tracking** to stamp `Ticket ID` / `Ticket URL`
back onto the source rows (matched by `key`). Once a row carries a Ticket ID, treat
it as done. If you must re-file a subset, prune the input to only the un-filed
`key`s first. A caller that writes the ids back itself (guide-and-verify, architect-and-verify)
skips this step.

## Windows notes

- The install path can contain spaces — always wrap `"${CLAUDE_PLUGIN_ROOT}/..."`
  and the JSON path in double quotes.
- Console is cp1252; the .cs program emits ASCII status lines, so output is safe.
  (The bundled Python scripts force UTF-8 for source dumps / writeback.)
- `dotnet run` builds an apphost `.exe` under `%TEMP%\dotnet\runfile\` unless `UseAppHost`
  is `false`; a managed PC can refuse to start that `.exe` ("Access is denied") and nothing
  reaches Azure DevOps. Both runs above set `$env:UseAppHost = "false"`, as the test does (ADR 0439).
