# Runbook steps that must be done again in another environment go on the board

- **Date:** 2026-12-03
- **Skills changed:** `guide-and-verify`, `resolve-the-ticket`, `architect-and-verify` (dev-workflows);
  `ado-create-work-items` and its script `create-backlog.cs` (ado-backlog)
- **Decisions:** ADRs `workflow-daily-work-0424` to `workflow-daily-work-0433`; the rulings made
  during execution are ADR `workflow-daily-work-0436`
- **Glossary:** `CONTEXT.md`, section "guide-and-verify terms": **Other-environments line**,
  **Environment Story**
- **Examples:** every example in the skills and evals is made up (the repo is public, ADR 0409).
  The made-up project is "Contoso order sync": a low-code app (Dev → Test → Production) and a
  nightly order sync job (Staging → UAT → Production).

```mermaid
graph TD
    E["project CLAUDE.md: ## Environments<br/>(asked once, ADR 0429)"] --> W
    W["guide-and-verify writes a step<br/>+ its Other-environments line (ADR 0427)"] --> L{"line value"}
    L -->|travels, with source| CK["check line"]
    L -->|do again / unproven| DO["do line + the value there<br/>(settings file if any, ADR 0428)"]
    L -->|this environment only| DN["Do not line"]
    CK & DO & DN --> D["after the last step: one draft<br/>Environment Story (found or new) + one Task<br/>per source ticket (ADRs 0425, 0426)"]
    D -->|person says yes| C["ado-create-work-items<br/>dry run → yes → create (ADR 0433)"]
    C --> B["Task IDs written back on each line<br/>+ one outcome-log line"]
    B --> R["resolve-the-ticket Stage 4: OE rows<br/>count only with a Task ID (ADR 0430)"]
    M["classify mode: an existing runbook<br/>(ADR 0431)"] --> D
    R -->|not classified| M
    A["architect-and-verify: document as-built"] -->|one Task: write the next<br/>environment's document (ADR 0432)| D
```

## 1. Why

A runbook records how a change was made in one environment. Nothing in `guide-and-verify` asks
whether a step must be made again in the next environment, so the work for Production ends up
scattered: in a Deployment section of one runbook, a Status line of another, a note under a step,
a Decisions row. In the client project that raised this, 22 runbooks held Production work in about
10 of them, three of those tickets were already closed, and no list or ticket held it together.
On deploy day the person has to hunt through every file.

The fix puts that work on the board, where it has an owner and a state, and keeps a step from
being written without saying what it means for the next environment.

## 2. The Other-environments line (guide-and-verify, ADR 0427)

Every step in the fixed shape gets one more line, after **Then report**:

```
**Other environments:** <one of the three values below>
```

| Value | Written as | Goes on the Task as |
|---|---|---|
| travels | `travels with <release unit> — source: <doc link or measurement>` | a **check** line: what to look at after the deploy |
| do again | `do again in <environment>[, <environment>] — because <why it does not travel>; value there: <each environment's value, "same" with the value or file it names, or "in <settings file>">` (ADR 0436) | a **do** line, with the value for that environment |
| do again, unproven | `do again in <environment> (unproven) — <what is not known>` | a **do** line marked unproven: check whether it is already there first |
| this environment only | `this environment only — because <test data / probe / placeholder>` | a **Do not** line |

Rules:

```
 a step is written
        │
 does its effect travel with the release?
        │
  ┌─────┴───────────────┬──────────────────────┐
 yes, and a doc link   not known / no source   no
 or a measurement            │                  │
 says so                     ▼                  ▼
        │            do again (unproven)   is it test data, a probe
        ▼                                  or a placeholder?
     travels                                │yes        │no
                                            ▼           ▼
                                  this environment   do again
                                        only
```

- "Travels" is a claim about the platform, so it follows Phase 2's rule: it needs a doc link or a
  measurement. Without one the line says *do again (unproven)*. Example that showed the need: a
  Power Platform environment variable's current value **is** exported with the solution unless
  "Remove from this solution" is chosen (Microsoft Learn), and the default is announced to change.
- A value set per environment is *do again* in every later environment, even when the release
  would carry this environment's value; each environment's value is named, and "same" is written
  only with the value or file it names (ADR 0436).
- A value that is a secret is never written: the line names where it lives (a Key Vault secret's
  name), never the value (ADR 0428) - not in a step, a line, a Task or a before-snapshot, which
  records the secret's name and version (ADR 0436).
- When the project deploys with a settings file or pipeline (for example a Power Platform
  deployment settings file), a do-again value goes into that file and the Task line becomes a
  check line. When it has none, the line names the value, and the Story draft carries one finding:
  "N values are typed by hand in <environment> and can drift; consider a settings file" (ADR 0428).
- After the Tasks exist, each do-again and unproven line gets ` → Task #<id>[, Task #<id>]`
  appended: one id for each environment the line names, in the line's order (ADR 0436). No other
  text of the line changes.
- A Corrected step (ADR 0220) carries its own line; when the original step's line already has a
  Task, the corrected line names the same Task and the outcome log says the Task needs the new
  wording (the person edits the card; ADR 0426 keeps board writes to the approved draft).

## 3. The environment chains (ADR 0429)

The skill reads `## Environments` in the project's `CLAUDE.md` (or `AGENTS.md`): one chain per
area, for example

```
## Environments
- Low-code app: Dev → Test → Production
- Order sync job: Staging → UAT → Production
```

When the section is missing, the skill asks once, in one question, proposes the chain it can see
(environment names in the runbook, the ticket, the repo), and does not hold the runbook for the
answer (amended 2026-12-03, ADR 0429 amendment 1): the same reply gives the baseline and first
step, with the header line and each line written for the proposed chain and marked
`(chain to confirm)`; when the answer is at hand it is written into `CLAUDE.md` first, the mark is
dropped and the lines are corrected if the chain changed. Each runbook header gets one line:
`Environments: done here in <environment>; after this: <environment>, <environment>`.
A system outside every chain (a vendor portal where someone must allow the Production IP) may be
named on a line; its Task goes under the Environment Story of the matching environment.

## 4. Hand the next environment its work (guide-and-verify, ADRs 0424-0426)

A new section of the skill, run after the last step's outcome is recorded (and by the classify
mode, §6).

```mermaid
sequenceDiagram
    participant G as guide-and-verify
    participant P as person
    participant A as ado-create-work-items
    participant T as tracker
    G->>T: read: open Environment Story for <environment> + <area>?
    G->>P: draft: Story (found #id or new), one Task per source ticket, finding lines
    P->>G: yes / changes
    G->>A: backlog_input.json (parent id, Markdown, StackRank)
    A->>T: dry run
    A->>P: PASS lines, "create?"
    P->>A: yes
    A->>T: create
    A->>G: backlog_result.json (ids)
    G->>G: append → Task #id to each line; one outcome-log line
```

1. **Collect** every do-again, unproven, travels and this-environment-only line of the runbook,
   grouped by target environment.
2. **Find the Story.** Read the tracker (read-only) for an open Story for that environment and
   area (title and parent). Found: its id is the parent. Not found: the draft proposes a new Story
   under the area's parent item. A found Story's open children are read too: a Task for the same
   source ticket and environment is reused - its id is written back, no second Task is drafted
   (ADR 0436).
3. **Draft**, in the project's work-item format when its `CLAUDE.md` names one, else
   `### Why`, `### Work` (numbered steps), `### Done when` (`- [ ]` lines), `### Do not`:
   - one Task per source ticket, titled `<source ticket> in <environment>: <what>`;
   - Work: the do lines in step order, each with its value and a link to its runbook step;
   - Done when: one `- [ ]` per check line and per do line's check;
   - Do not: the this-environment-only lines;
   - the drift finding (§2) on the Story when values are typed by hand.
4. **Ask once:** show the draft, wait for an explicit yes. Writing to the board reaches other
   people, so silence or a vague reply is not a yes.
5. **Create** through `ado-create-work-items` (§7): a new Story takes two runs - the Story under
   the area's parent, then the Tasks under the new Story. Both runs are dry-run first, real run on
   a yes, as that skill already requires. Order: a new Task gets the largest order value among the
   Story's open children plus 1, a new Story the smallest among the open Stories under its parent
   minus 1; the order field is the process's (`Microsoft.VSTS.Common.StackRank`, or
   `Microsoft.VSTS.Common.BacklogPriority` on Scrum) (ADR 0436).
6. **Write back:** ` → Task #<id>[, Task #<id>]` on each line, one id for each environment the line
   names, in the line's order (ADR 0436), and one dated outcome-log line naming the Story, the
   Task ids and the count of lines per kind.

**GitHub tracker:** the Environment Story is a milestone named `<area> - <environment>`;
`create_github_issues.py` already gets or creates a milestone by title. Anything more falls back
to a Markdown draft the person creates by hand.

## 5. resolve-the-ticket Stage 4 (ADR 0430)

New row kind in 4.1, after the child rows:

- **OE-n** - one row per do-again or unproven line of the runbook, quoted with its step.
- **OE-0 not classified** - one row when the runbook has steps and none carries an
  Other-environments line.

Results (added to the 4.3 table):

| result | counts for READY |
|---|---|
| OE row whose line has ` → Task #<id>[, Task #<id>]` - one id for each environment it names (ADR 0436) - and each item exists on the board (read-only check) | yes |
| OE row without a Task id | no |
| OE-0 not classified | no |
| the person says "this ticket has no work in other environments" | yes - told, counted in "N rows rest on your word" |

4.5: an OE row that does not count names `guide-and-verify` as the next skill - its §4 for lines
without a Task, its classify mode (§6) for OE-0. Stage 3's hand-off asks `guide-and-verify` to
write the line on every step. The skill still writes nothing to the tracker.

## 6. Classify mode (guide-and-verify, ADR 0431)

Run on a runbook that exists: by the person ("classify this runbook"), or from an OE-0 row.

1. Read the runbook and the environment chains (§3).
2. For each step, in order: decide the value by §2's rules - a "travels" needs a source found now
   (a doc page, or a read of the next environment when the skill may read it); everything else is
   do again (unproven) or this environment only. Read the step's Decisions rows and Deployment notes:
   a decision that names a value for the next environment is that line's value.
3. Write each line under its step. Change no other line of the runbook.
4. Run §4.

The project backfill (the client project's 22 runbooks) is a separate plan in that project. It is
not part of this plan.

## 7. ado-create-work-items: two script changes and one documented field (ADR 0433)

All opt-in; an input without them behaves exactly as today (classify-work-items →
findings-to-ado-backlog is unchanged).

| Input | Today | New |
|---|---|---|
| `"parent": {"id": 1207}` | `parent` is always created from `type` + `fields` | a `parent` with `id` and no `fields` links every item to that item and creates nothing; the dry run reads it (`GET …/workitems/<id>`) and prints `PASS parent #<id> <type> <title>` or FAIL |
| `"format": "Markdown"` on an item (and on a created parent) | Description is HTML | adds `{"op":"add","path":"/multilineFieldsFormat/<field>","value":"Markdown"}` for each multi-line field the item sets (`System.Description`, `Microsoft.VSTS.Common.AcceptanceCriteria`, `Microsoft.VSTS.TCM.ReproSteps`) |
| `Microsoft.VSTS.Common.StackRank` in `fields` | already written (`BuildPatch` writes every key of `fields`) | documented in `data-contracts.md`; no code change. The order field is the process's: `Microsoft.VSTS.Common.BacklogPriority` on Scrum (ADR 0436) |

`backlog_result.json` gains `"parent": {"id": …, "created": false}` for a linked parent. The
skill's text says when the two new inputs are used.

## 8. architect-and-verify (ADR 0432)

When Phase 7 marks the document as-built, read the environment chains (§3). If an environment
comes after the document's one, draft one Task, `Write the <next environment> architecture
document for <system>`, under that environment's Environment Story (found or proposed), and create
it through §4's steps 4-6. The status line then reads `as-built (<n> of <n> rows passed, <date>);
next: Task #<id>`, or `; next: not on the board yet` when the person declines; an open Task of
that name under the Story is reused, its id written into the status line (ADR 0436). The change
steps in `references/change-steps.md` are not changed.

## 9. Tests

Each skill's `evals/evals.json` gains cases, written RED first against the current skill, then
GREEN against the changed one. Prompts use the made-up Contoso project and script every answer
the skill will ask for (ADR 0269).

| Skill | Case | What it must show |
|---|---|---|
| guide-and-verify | new runbook, low-code env var + a test row | three line values; the env var current value marked unproven or sourced, not "travels" by assertion; the test row as this environment only |
| guide-and-verify | runbook finished, an open Story exists | draft under the found Story, one Task per source ticket, waits for yes, creates through ado-create-work-items, writes `→ Task #id` back |
| guide-and-verify | no `## Environments` in CLAUDE.md | asks once without holding the runbook; lines marked `(chain to confirm)` until the answer is written to the section |
| guide-and-verify | a step sets a secret | the line names the secret's location, never its value |
| guide-and-verify | classify mode on an existing runbook with a Deployment note | lines added under each step only; the Deployment note's value used |
| resolve-the-ticket | runbook with lines, one without a Task id | NOT READY, the OE row names guide-and-verify |
| resolve-the-ticket | runbook with no lines; person vouches | READY with "rows rest on your word" counting OE-0 |
| architect-and-verify | document as-built, chain has a next environment | one Task drafted for the next document, nothing created before yes |
| create-backlog.cs | offline print-patch run (`AZDO_PRINT_PATCH=true`, no network) with `parent.id`, an item with `format: Markdown`, StackRank in `fields` | the linked parent is not created and every item links to it; the patch shows the `multilineFieldsFormat` op per multi-line field set; an old-style input gives the same patch as today (the plan adds this mode so the script is testable by pytest) |

## 10. Order of work

1. `create-backlog.cs` + `data-contracts.md` + `ado-create-work-items/SKILL.md` (no other skill
   depends on it yet).
2. `guide-and-verify`: §2 line, §3 chains, §4 hand-off, §6 classify mode, evals.
3. `resolve-the-ticket`: §5, evals.
4. `architect-and-verify`: §8, evals.
5. Run `scripts/sync-personal-skills.ps1 -DryRun`, then the sync, so `~/.claude/skills/` matches.

## 11. Constraints

- **Uncommitted work in the same files.** `plugins/dev-workflows/skills/guide-and-verify/SKILL.md`
  carries uncommitted rules from ADRs 0434 and 0435 (first numbered 0290 and 0291), and about 20 other skills have uncommitted
  changes. The plan edits on top of them and never reverts, stashes or commits them as part of
  this work; commits of this work stage only the files it changes, by path.
- **No client data** in any committed file: made-up names, ticket numbers and values only.
- **Commits** carry no Claude attribution line (the user's global rule).
- The ADR 0433 sequence question: `plugins/ado-backlog/docs/adr/` has its own ADR sequence; this
  change is recorded in the root sequence because the decision is guide-and-verify's.

## 12. Out of scope

- The client project's backfill of its 22 runbooks and its Production Environment Stories
  (a separate plan in that project, using §6).
- Building a settings file or deploy pipeline for any project (ADR 0428 only names the gap).
- GitHub sub-issues; changes to `github-create-issues`.
