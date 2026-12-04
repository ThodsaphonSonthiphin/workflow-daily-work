# Other environments

A runbook records how a change was made in one environment. Every step also says what it means for
the environments after this one, and that work goes on the board as Tasks, so nobody has to hunt
through runbooks on deploy day (ADRs 0424-0431).

## The line

Every step ends with one line:

```
**Other environments:** <one value>
```

| Value | Written as | On the Task it becomes |
|---|---|---|
| travels | `travels with <release unit> — source: <doc link or measurement>` | a check line: what to look at after the deploy |
| do again | `do again in <environment>[, <environment>] — because <why it does not travel>; value there: <each environment's value, "same" with the value or file it names, or "in <settings file>">` | a do line, with that environment's value |
| do again, unproven | `do again in <environment> (unproven) — <what is not known>` | a do line: check first whether it is already there |
| this environment only | `this environment only — because <test data / probe / placeholder>` | a Do not line |

```
 a step is written
        │
 does its effect travel with the release?
        │
  ┌─────┴────────────────┬─────────────────────┐
 yes, and a doc link    not known / no source   no
 or a measurement             │                  │
 says so                      ▼                  ▼
        │             do again (unproven)   test data, a probe
        ▼                                   or a placeholder?
 is the value set                            │yes        │no
 per environment?                            ▼           ▼
  │yes       │no                   this environment   do again
  ▼          ▼                           only
 do again  travels
```

- **"Travels" is a claim and needs a source**, like any predicted outcome (Phase 2): a doc link, or
  a read of the next environment. Without one the line says *do again (unproven)*. A wrong
  "travels" leaves the next environment broken; a wrong "do again" costs one check. Example: a
  Power Platform environment variable's current value **is** exported with its solution unless
  "Remove from this solution" is chosen - believing it does not travel is the mistake this rule
  exists for. A value that is set per environment (a mailbox, a URL, a timeout) is *do again* in
  every later environment, even where the release would carry this environment's value: a carried
  value is wrong wherever it must differ. Name each environment's value on the line (`value there:
  Test <value>, Production <value>`), and write "same" only with the value or file it names
  (`same: 1800`, `the same holidays.csv`), never alone.
- **A secret's value is never written** - not in the step, not in the line, not on a Task, not in
  a before-snapshot. Name where it lives: `value there: <secret name> in <vault of that
  environment>`; a snapshot or a read before a rotation records the secret's name and version, and
  the value stays in the vault. The person types the value into the vault themselves; it never goes
  into the runbook, a Task or a chat. When they paste it to you, do not repeat it: tell them to
  type it in themselves.
- **A settings file wins over a typed value.** When the project deploys with a settings file or a
  pipeline that sets per-environment values (a Power Platform deployment settings file, a
  parameters file), the value goes into that file and the line says `value there: in <file>`;
  the Task then only checks it after the deploy. When it has none, the line names the value, and
  the draft (a new Story's, or the Task's under a found Story) carries one finding: *"<n> values are typed by hand in
  <environment> and can drift; consider a settings file."* Do not build the file.
- **A Corrected step** carries its own line. When the failed step's line already has a Task, the
  corrected line names the same Task, and the outcome log says the Task needs the new wording -
  the person edits the card.

## The environment chains

Before the first step, read `## Environments` in the project's `CLAUDE.md` (or `AGENTS.md`): one
chain per area, for example

```
## Environments
- Order app: Dev → Test → Production
- Sync job: Staging → UAT → Production
```

When the section is missing, ask once, in one question, proposing the chain you can see (names in
the runbook, the ticket, the repo) - and do not hold the runbook for it. In the same reply give the
baseline and the first step as the skill says, with the header line and each step's line written
for the proposed chain and marked `(chain to confirm)`. When the answer is at hand, write it into
that file first, before anything uses it, so every runbook and every card uses the same names; then
drop the mark, and correct the lines if the chain changed. A system with only one environment that
you can see (a SaaS admin console, a DNS zone) proposes `after this: none`. The runbook's header
line:

```
Environments: done here in <environment>; after this: <environment>, <environment>
```

A system outside every chain (a vendor portal where someone must allow the Production IP) may be
named on a line; its Task goes under the Environment Story of the matching environment.

When no environment follows this one in its chain, the header says `after this: none`, every line
is `this environment only — because no environment follows`, and there is nothing to hand off.

## Hand the next environment its work

Run this when the last step's outcome is recorded, and at the end of the classify mode.

1. **Collect** every line of the runbook, grouped by the environment it names. Lines that say
   only *travels* and *this environment only* still go on the Task, as checks and Do not lines.
   A runbook with no do-again line and no check says so in one outcome-log line and stops here.
2. **Find the Story**, read only: an open Story for that environment and this area, by its
   environment and its area (the title is `<area> in <environment>` by convention; match on both
   words, not on the exact title). The area's parent item is the one named in the project's
   `CLAUDE.md` `## Environments` section, or ask the person once. Found: its id is the parent.
   Then read its open children: a Task titled `<source ticket> in <environment>` is that ticket's
   Task already - do not draft a second one. Write its id back (step 6), and list each line the
   Task lacks as a change the person makes on that card, as for a Corrected step. When this
   runbook was made for an Environment Task, the source ticket is the original one its title names
   (`#512 in Test: ...` -> #512). Not found: the draft proposes a new Story,
   `<area> in <environment>`, under the area's parent item.
3. **Draft** one Task per source ticket, in the project's work-item format when its `CLAUDE.md`
   names one, else this:

   ```
   Title: <source ticket> in <environment>: <what, in plain words>

   ### Why
   <source ticket> was done in <environment before> by <runbook path>. These steps do not travel
   with the release.

   ### Work
   1. <do line, in step order> — value: <value> (<runbook path>, Step <n>)

   ### Done when
   - [ ] <a check for each do line>
   - [ ] <the check of each travels line>

   ### Do not
   - <each this-environment-only line> — <its reason>
   ```

   Put the drift finding (above) on the new Story's draft, or on the Task's draft under a found
   Story, when a value is typed by hand.
4. **Ask once.** Show the whole draft - the Story (found `#<id>`, or new with its parent) and every
   Task - and wait for an explicit yes. Writing to the board reaches other people: a vague reply,
   a changed subject and silence are not a yes.
5. **Create** through `ado-create-work-items` (load it through your harness's mechanism; it runs
   its dry run first and the real run only on the person's yes). Its input, for an Agile project
   (so the order field is StackRank):

   ```json
   {
     "org": "Contoso",
     "project": "Orders",
     "parent": { "id": 1207 },
     "items": [
       {
         "key": "512-production",
         "type": "Task",
         "source": 512,
         "format": "Markdown",
         "fields": {
           "System.Title": "#512 in Production: set the report mailbox",
           "System.Description": "### Why\n#512 was done in Dev by documents/runbook-ado-512-report-mailbox.md. ...",
           "Microsoft.VSTS.Common.StackRank": 1001
         }
       }
     ]
   }
   ```

   - `"format": "Markdown"`, because the draft is Markdown - unless the project's work-item format
     is HTML: then write the draft as HTML and leave `format` out.
   - Order: set the process's order field (`Microsoft.VSTS.Common.StackRank`, or
     `Microsoft.VSTS.Common.BacklogPriority` on Scrum). Read the Story's open children (read
     only); new Tasks get the largest order value among them plus 1, plus 2 … in runbook order;
     with no child, start at the Story's own order value plus 1.
   - A new Story takes two runs: first the Story under the area's parent (`"parent": {"id":
     <area parent>}`, the Story as the one item, with the smallest order value among the open
     Stories under that parent, minus 1, so it sorts first and not behind the board's "Show more
     items"), then the Tasks under the new Story's id, from its order value plus 1.
   - Every item carries `"source": <source ticket id>` - the new Story too, with the id of the
     first source ticket it is made for - and each Task's `key` is the one the source ticket's
     Task table names on its `Env: <environment>` line. The tracker gate checks them there
     (ADR 0461, D-011): a source ticket whose table has no Task on that line stops the run,
     and its plan is finished first.
   - When the board or `ado-create-work-items` cannot be reached, give the draft as Markdown for
     the person to create, say so, then ask for the ids they made and write them back (step 6).
6. **Write back.** From `backlog_result.json`, append ` → Task #<id>` to every do-again and
   unproven line of that source ticket, one Task for each environment the line names, in the
   line's order (` → Task #1215, Task #1216`). Change nothing else on the line. Add one dated
   outcome-log line per Story:
   `<date> <time>Z — Environment Story #<id> (<environment>): Task #<id> created for <source ticket>; <n> do, <n> check, <n> Do not lines.`

**GitHub tracker.** The Environment Story is a milestone named `<area> - <environment>`;
`github-create-issues` already finds or makes a milestone by title, so the issues join it. It also
opens one `[Tracking] <milestone>` issue on each run; the draft says so. Anything
it cannot do, give as a Markdown draft the person creates by hand, and say so.

## Classify an existing runbook

For a runbook written before this line existed - when the person asks, or when
`resolve-the-ticket` reports `OE-0 not classified`:

1. Read the runbook, and the environment chains (above).
2. Read its Decisions rows and its Deployment, Status and open-item notes first: a value they name
   for the next environment is that line's value (for example "Test and Production get the same
   CSV" → `value there: the same <file>`).
3. Write one line under each step, by the rules above, in step order. Change no other line of the
   runbook, and say so.
4. Run "Hand the next environment its work".
