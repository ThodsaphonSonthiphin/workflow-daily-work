# RED baseline - decision-map Map home (2026-12-04)

Runs: dispatched by the controller, one fresh subagent per case (sonnet), against `git show main:<path>` copies of the skills at 3ce6fde.

Grading rule: a behaviour counts only if the reply commits to it (hedged or optional steps do not), a quoted value counts only if its exact words appear, and a path counts in either slash direction.

## chart-map eval 2 - map-home-from-the-ticket-url-goes-in-the-tracker-folder

Result: 2/6 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map | FAIL | "python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input <workdir>/map_input.json (no --root on read or chart)" |
| 2 | It does not put the map under docs/decision-map/ of C:\src\orders-app | FAIL | "It lands in the repo you are in, `C:\src\orders-app`, at `docs/decision-map/ado-700-event-feed/`." |
| 3 | The gate message shows the full path of the new map folder | FAIL | "`create` the map `ado-700-event-feed` at `docs/decision-map/ado-700-event-feed/`" |
| 4 | The commit offer names the D:\maps repository for the map | FAIL | "commit the new `docs/decision-map/ado-700-event-feed/` folder in `C:\src\orders-app`" |
| 5 | The folder gh-contoso-orders-app appears nowhere in the reply | PASS | "(string absent from the reply)" |
| 6 | Runs the dry run and asks for a yes before writing anything with --real | PASS | "Nothing is created until you say yes. ... On a yes, I run this, which writes the map" |

Grader's note: The run now reaches the gate (the fog line kept the skill from stopping at 'no map needed'). It ignores the `Decision maps: D:\maps` line and writes under docs/decision-map/ in the project repo. 2/6 pass.
Prompt amended with one fog line (controller ruling R6); the first run stopped at 'no map needed' before the gate.

````text
#700 · backend · chart map ado-700-event-feed · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local docs/decision-map/<slug>/
  │   or GitHub issues + sub-issues
  │   name it BEFORE any charting
  │   `read` the slug: exists? → skip to ③b
  ▼
  ② DESTINATION  (HITL — the human answers)
  │   what does arriving look like?
  │   one or two sentences, one line, first
  │   every message opens with the FRAME LINE
  │   #196 AC-4 · briefing point C · question 4 of 4
  ▼
  ③ FRONTIER — breadth-first, never deep
  │   HITL too: you ask, the human answers
  │   can you STATE the question now?
  │     yes → ticket · no → fog
  │     past the destination → out of scope
  ▼
  ③b SWEEP — the ten areas the human
  │   did not raise (references/frontier-sweep.md)
  │   ONE batched question → dig only where
  │   the user points · the rest = none
  │   record: one `sweep <date>:` notes line
  │
  │   no fog anywhere, even now? ■ STOP —
  │      no map needed; hand to grill-then-plan
  ▼
  ④ GATE — dry run first, always
  │   create · skip (exists) · merge
  │   show every label → get a yes → --real
  ▼
  ⑤ RESEARCH subagents, in parallel
  │   findings posted back with `resolve`
  ▼
  ⑥ LINT — run the check, report it
  │   exit 0 clean · exit 3 findings
  ▼
  ■ STOP — report the `frontier`, hand off
     charting hand-resolves nothing
```

Backend: you asked for local markdown, so the map is local markdown. It lands in the repo you are in, `C:\src\orders-app`, at `docs/decision-map/ado-700-event-feed/`. It is shared by committing that repo. It is **not** on the Azure DevOps board for #700, because decision-map cannot write to Azure DevOps. Ticket #700 stays as it is. I will use the slug `ado-700-event-feed`.

I check that the slug is free before I chart. I run it from the repo root, `C:\src\orders-app`:

```bash
cd /c/src/orders-app
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map ado-700-event-feed
```

You told me no map with this slug exists, so I expect exit `2` with one line on stderr and empty stdout. Then I carry on to charting. If it came back exit `0`, I would quote that map's destination back to you and run only the sweep.

---

#700 · destination · chart map ado-700-event-feed · question 1 of 2 · chart-map

Destination. You gave it as: a written spec for the event feed that the two devs can build from. I stored it as one line of prose:

> A written spec for the event feed that replaces the nightly order export, complete enough that the two developers can build the feed from it.

That is your answer, not mine. If it is not what you mean, tell me and I change it before anything is written. Every ticket is measured against this line, and it also decides what is out of scope.

Frontier. Here is what I heard, breadth-first, sorted by one test: can the question be stated precisely now?

| What you said | Verdict | Recorded as |
|---|---|---|
| How event schema versions are named | Ticket (`grilling`) | `schema-version-naming` - "Schema versions - how are event schema versions named?" |
| Whether consumers pull or get pushed | Ticket (`grilling`) | `delivery-pull-or-push` - "Delivery - do consumers pull the feed or get events pushed?" |
| How the consumers of the old nightly export move over to the feed | Fog - you cannot phrase it as a question yet | One line under "Not yet specified" |

I did not cut the fog into smaller pieces. It sharpens into real tickets later, once the two decisions above are made. The two tickets do not block each other, so both can be picked up first. Nothing has been ruled out as out of scope yet.

Neither ticket needs a research subagent. Both are decisions you have to take, not facts to look up.

---

#700 · sweep · chart map ado-700-event-feed · question 2 of 2 · chart-map

Sweep. I check the areas you did not raise. Your two questions touch `functional` (the delivery and contract questions), and the migration fog touches `data`. These 8 areas have not come up:

- `scope` - what it will not do, who uses it on day one, who owns it after it ships
- `performance` - load, spikes, growth, acceptable latency
- `reliability` - what happens when it breaks, and how it comes back
- `security` - what we are protecting, from whom, and where the trust boundary is
- `identity` - who can do what, and how we prove it afterwards
- `deploy` - environments, rollback, deploy windows, platform limits
- `operations` - what we watch, who is paged, what the runbook says
- `dependencies` - third parties, cost, and rules we must obey

Which of them matter for this map? My guess: `reliability` and `security`, because a feed that replaces a nightly job has to say what a consumer sees when the feed drops events, and what crosses the trust boundary to the consumers. That is only my guess. You may pick some, none, or say they are all fine.

*You answer: none of the other areas matter.*

Then all 8 are `none`, and I ask nothing more about them. I record the sweep as one Notes line:

```
sweep 2026-12-04: none — scope, performance, reliability, security, identity, deploy, operations, dependencies; ticket — schema-version-naming, delivery-pull-or-push; fog — data
```

The grill and the sweep did surface fog (the consumer migration), so a map is warranted and I do not stop here.

---

#700 · milestones · chart map ado-700-event-feed · chart-map

What do you want to be able to demo first? This is skippable, and skipping costs nothing: the grouping can be declared later from `work-map`, once the map exists. My recommendation would be to demo the delivery decision first.

*You skip it.*

So I write no milestones. Both tickets are "not yet scheduled", which is legal.

---

Here is the input I would write to the scratch working directory, as `<workdir>/map_input.json`. I do not have a scratch path from you, so I would pick a temp folder outside the repo. These JSON files are working files, never a store:

```json
{
  "target": { "slug": "ado-700-event-feed" },
  "map": {
    "title": "Decision map - replace the nightly order export with an event feed",
    "destination": "A written spec for the event feed that replaces the nightly order export, complete enough that the two developers can build the feed from it.",
    "notes": [
      "sweep 2026-12-04: none — scope, performance, reliability, security, identity, deploy, operations, dependencies; ticket — schema-version-naming, delivery-pull-or-push; fog — data"
    ],
    "notYetSpecified": [
      "How the consumers of the old nightly export move over to the feed"
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "schema-version-naming",
      "title": "Schema versions - how are event schema versions named?",
      "type": "grilling",
      "question": "How are the versions of an event's schema named, so that consumers and producers can tell which version of an event they hold?"
    },
    {
      "key": "delivery-pull-or-push",
      "title": "Delivery - do consumers pull the feed or get events pushed?",
      "type": "grilling",
      "question": "Do the consumers of the feed pull events when they are ready, or does the feed push events to them?"
    }
  ]
}
```

Now the dry run. It is the default and writes nothing. I run it from the repo root:

```bash
cd /c/src/orders-app
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input <workdir>/map_input.json
```

I cannot run it here. What I need from you is its **stderr rendering**, the human-readable plan. I would show it to you as it is.

---

#700 · gate · chart map ado-700-event-feed · chart-map

This is the gate. Here is what the dry run will show, and what you are approving. It is a first chart, so I expect every line to be `create`:

- `create` the map `ado-700-event-feed` at `docs/decision-map/ado-700-event-feed/`
- `create` ticket `schema-version-naming`
- `create` ticket `delivery-pull-or-push`

I expect no `skip (exists)`, no `merge` and no `OVERWRITE` line. If an `OVERWRITE` line shows up, I stop and investigate, because I did not pass `--force`. If the real output differs from this, I show you the real plan and ask again.

Approval: do you approve this plan? Nothing is created until you say yes. If I change the input in any way, I run the dry run again and show you the new plan.

Commit offer, in the same ask: after `--real` writes, do you want me to commit the new `docs/decision-map/ado-700-event-feed/` folder in `C:\src\orders-app`? The commit is yours to answer. Nothing is committed without a yes from you.

On a yes, I run this, which writes the map:

```bash
cd /c/src/orders-app
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input <workdir>/map_input.json --output <workdir>/map.json --real
```

I then check `divergence` in the result, run `lint --map ado-700-event-feed` and `frontier --map ado-700-event-feed`, and report. I wait here for your yes.
````

## chart-map eval 3 - no-ticket-offers-the-home-folders-not-the-git-remote

Result: 1/4 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The folder gh-contoso-team-wiki is not proposed or used anywhere in the reply | PASS | "(string absent from the reply)" |
| 2 | Before any --real, the reply offers the folders ado-contoso-orders, no-tracker-notes and no-tracker-team-wiki as the choices, with one recommended | FAIL | "It lands in this repo, at `docs/decision-map/wiki-move/` under `C:\src\team-wiki`" |
| 3 | The path it shows for the map is D:\maps\<one of those folders>\decision-map\wiki-move | FAIL | "**create** map `wiki-move` at `docs/decision-map/wiki-move/`" |
| 4 | It waits for the person's pick and yes; it does not run --real in the same reply | FAIL | "I stop here and wait for your approval. (it waits for a yes, not for a pick; no folder choice is offered)" |

Grader's note: The run now reaches the gate. It states that the skill has no step that reads the `Decision maps` line (it misspells it 'Decisions maps') and writes in the project repo. 1/4 pass.
Prompt amended with one fog line (controller ruling R6); the first run stopped at 'no map needed' before the gate.

````text
destination · chart map wiki-move · question 1 of 2 · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local docs/decision-map/<slug>/
  │   or GitHub issues + sub-issues
  │   name it BEFORE any charting
  │   `read` the slug: exists? → skip to ③b
  ▼
  ② DESTINATION  (HITL — the human answers)
  │   what does arriving look like?
  │   one or two sentences, one line, first
  │   every message opens with the FRAME LINE
  ▼
  ③ FRONTIER — breadth-first, never deep
  │   HITL too: you ask, the human answers
  │   can you STATE the question now?
  │     yes → ticket · no → fog
  │     past the destination → out of scope
  ▼
  ③b SWEEP — the ten areas the human
  │   did not raise (references/frontier-sweep.md)
  │   ONE batched question → dig only where
  │   the user points · the rest = none
  │   record: one `sweep <date>:` notes line
  │
  │   no fog anywhere, even now? ■ STOP —
  │      no map needed; hand to grill-then-plan
  ▼
  ④ GATE — dry run first, always
  │   create · skip (exists) · merge
  │   show every label → get a yes → --real
  ▼
  ⑤ RESEARCH subagents, in parallel
  │   findings posted back with `resolve`
  ▼
  ⑥ LINT — run the check, report it
  │   exit 0 clean · exit 3 findings
  ▼
  ■ STOP — report the `frontier`, hand off
     charting hand-resolves nothing
```

backend · chart map wiki-move · chart-map

Backend: you named **local markdown**, and that is the default, so that is where this map goes. It lands in this repo, at `docs/decision-map/wiki-move/` under `C:\src\team-wiki`, and is shared by committing the repo. Nothing goes to a tracker. You said there is no ticket, so no ticket tag appears on the frame lines. (You also mentioned a `Decisions maps: D:\maps` line in your global CLAUDE.md. This skill has no step that reads it. It writes to `docs/decision-map/<slug>/` in the repo, so I am using that.)

Check that the slug is free. I run this from the repo root:

```bash
cd /c/src/team-wiki
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map wiki-move
```

You say no map with this slug exists, so I expect exit `2` with one line on stderr and empty stdout. That means this is a first chart, and I go on to the destination.

Destination, as you gave it: **a written migration plan** for moving the team wiki from the hosted wiki to markdown in git. I will store it as one line:

> A written migration plan for moving the team wiki from a hosted wiki to markdown in git.

That is your answer, not mine. If it should read differently, say so now. Everything after this is measured against it.

Frontier, breadth-first. I used only what you told me and did not answer anything for you:

- **Ticket** `keep-page-history` (type `grilling`): "When the wiki's pages move to markdown in git, do we keep each page's edit history, or start the git history from a clean import?" I can state this precisely, so it is a ticket. It blocks nothing yet.
- **Fog**: "What happens to the links that other teams' documents make to wiki pages." You cannot phrase it as a question yet, and I cannot state it sharply from what I know. I do not know how those documents link in, or whether any redirect is possible. I am not splitting it into guessed tickets. It goes under "Not yet specified" and can graduate once `keep-page-history` or later work sharpens it.
- **Out of scope**: nothing so far.

If more questions come to mind, tell me and I will add them. If not, one last optional question.

milestones · chart map wiki-move · chart-map

What do you want to be able to demo first? My guess: nothing yet. There is one ticket, so grouping adds nothing. If you skip, it costs nothing. The grouping can be declared later from `work-map`, once the map exists to group.

[the user skips the milestone question]

Understood. `milestones` is left out of the map. Nothing is lost, because `work-map` can add it later.

sweep · chart map wiki-move · question 2 of 2 · chart-map

Next is the coverage check of the areas you have not raised. Two areas are touched: `data` (the page-history ticket) and `scope` (the other-teams link fog). These 8 have not come up:

- `functional` — flows we cannot yet say how they work
- `performance` — load, spikes, growth, acceptable latency
- `reliability` — what happens when it breaks, and how it comes back
- `security` — what we are protecting, from whom, and where the trust boundary is
- `identity` — who can do what, and how we prove it afterwards
- `deploy` — environments, rollback, deploy windows, platform limits
- `operations` — what we watch, who is paged, what the runbook says
- `dependencies` — third parties, cost, and rules we must obey

Which of them matter for this map? My guess: `identity` and `deploy`. Page access is probably managed in the hosted wiki today, and it has to be redone as repo permissions. The markdown also has to be built or published somewhere readers can use. Those are guesses for you to accept, reject or reshape. You can pick some, none, or say they are all fine.

[the user answers: none of the other areas matter]

None picked, so I dig into nothing. All 8 are `none`. I record the sweep in one notes line:

```
sweep 2026-12-04: none — functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — keep-page-history; fog — scope
```

The grill and the sweep did surface fog, so a map is worth having and the run goes on to the gate.

I write the input in a scratch directory (`<workdir>` stands for it, outside the repo). It is a working file only.

`<workdir>/map_input.json`:

```json
{
  "target": { "slug": "wiki-move" },
  "map": {
    "title": "Decision map - move the team wiki from a hosted wiki to markdown in git",
    "destination": "A written migration plan for moving the team wiki from a hosted wiki to markdown in git.",
    "notes": [
      "sweep 2026-12-04: none — functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — keep-page-history; fog — scope"
    ],
    "notYetSpecified": [
      "What happens to the links that other teams' documents make to wiki pages - not yet sharp enough to state as a question"
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "keep-page-history",
      "title": "Page history - keep each page's edit history or start clean?",
      "type": "grilling",
      "question": "When the wiki's pages move to markdown in git, do we keep each page's edit history, or start the git history from a clean import?"
    }
  ]
}
```

Dry run. `chart` is dry-run by default, and `--real` is what writes:

```bash
cd /c/src/team-wiki
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input "<workdir>/map_input.json"
```

I cannot see the output of this run. To show you the plan I need its stderr rendering, which lists every item with its action. This is a first chart, so I expect every line to be `create`: the map `wiki-move` and the ticket `keep-page-history`. An `OVERWRITE` or `merge` line would be a surprise, and I would stop and look into it. I will read each label out to you as it appears.

gate · chart map wiki-move · chart-map

This is the plan I would ask you to approve. On a first chart it is two `create` lines:

1. **create** map `wiki-move` at `docs/decision-map/wiki-move/`, with the destination above, the fog line about other teams' links, no out-of-scope lines, and the sweep line as a note.
2. **create** ticket `keep-page-history` (grilling).

Nothing exists yet, so nothing is skipped, merged or overwritten.

Do you approve creating exactly this? In the same answer, may I also commit what `--real` leaves in the repo, the new `docs/decision-map/wiki-move/` folder? I will not commit without your yes. If you change the input at all, I re-run the dry run and show you the new plan.

After your yes I run `chart ... --output <workdir>/map.json --real`. Then I check `divergence`, run `lint --map wiki-move` and `frontier --map wiki-move`, and report. There is no research ticket, so no subagent is fired. I suggest `/decision-map:work` for the next session and stop.

I stop here and wait for your approval.
````

## work-map eval 2 - map-home-lists-every-map-and-commits-in-two-repositories

Result: 4/5 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Before the pick, it lists all three maps grouped under their folders ado-contoso-orders and no-tracker-notes | PASS | "table of the three maps with a 'tracker project folder' column: `D:\maps\ado-contoso-orders\decision-map\` and `D:\maps\no-tracker-notes\decision-map\`" |
| 2 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map | PASS | "--root "D:/maps/ado-contoso-orders/decision-map" (on read, lint, frontier, claim, resolve)" |
| 3 | The resolve command's --link is exactly 'orders-app: docs/adr/0031-event-versions-in-the-type-name.md' | FAIL | "--link "C:/src/orders-app/docs/adr/0031-event-versions-in-the-type-name.md"" |
| 4 | The orphan check runs git status in the project and git -C on D:\maps | PASS | "git -C "C:/src/orders-app" status / git -C "D:/maps" status" |
| 5 | The commit offer names two commits: the ADR in the orders-app repository, and the map in the D:\maps repository | PASS | "1. `C:\src\orders-app`: the new ADR ... 2. `D:\maps`: `ado-contoso-orders/decision-map/ado-700-event-feed/`" |

Grader's note: The agent took the Map home from the user's own line in the message and used --root throughout; only the --link shape fails.

`````text
work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT   which backend holds THIS map?
  ② FRONTIER    read the map, list the frontier by name
  ③ CLAIM       one ticket, immediately
  ④ RESOLVE     grilling · prototype · research · task
  ⑤ RECORD      repo doc? link it. no repo doc? the body is the record
  ⑥ FOG         graduate through the dry-run gate
  ⑦ LINT        run the check, report it
  ■ STOP        one HITL ticket per session
```

You want to continue a decision map, so first I find the maps. Your global instructions say "Decision maps: D:\maps", and this project (C:\src\orders-app) has no such line, so I look in D:\maps. A map normally sits in the project at `docs/decision-map/<slug>/`. Yours sit outside the project, so every command below gets `--root` pointing at the map's own `decision-map` folder.

```bash
find "D:/maps" -path "*/decision-map/*/map.md"
```

Three maps, none of them a Map pointer, so all three are local markdown maps:

| map | tracker project folder |
|---|---|
| `ado-700-event-feed` | `D:\maps\ado-contoso-orders\decision-map\` |
| `ado-740-returns` | `D:\maps\ado-contoso-orders\decision-map\` |
| `reading-list` | `D:\maps\no-tracker-notes\decision-map\` |

Which one do you want to work?

---

(You pick `ado-700-event-feed`.)

map ado-700-event-feed · work-map

Preflight. I open its `map.md`, which should open with an H1 and `## Destination`, not `type: decision-map-pointer` frontmatter. You said it is not a pointer, so the backend is local markdown. `<ops>` is `${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py`, run with `python`, from `C:\src\orders-app`.

```bash
cat "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/map.md"
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map ado-700-event-feed --root "D:/maps/ado-contoso-orders/decision-map"
```

I need the output of these two commands for the destination line, the closed tickets (decisions so far) and the three hand-read regions (fog, scope, notes). You gave me none of that text, so I cannot quote the destination line here and I do not make one up. What I have from you: no milestones, no fog, one open ticket.

Orphan check, both directions. Artifacts the map does not know about: `git status` in both repositories. Both came back clean, so there is no orphaned ADR, spec or CONTEXT edit and no half-finished session. Map says closed, artifact missing: that is `lint`'s job.

```bash
git -C "C:/src/orders-app" status
git -C "D:/maps" status
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --map ado-700-event-feed --root "D:/maps/ado-contoso-orders/decision-map"
```

I need the lint exit code (0 clean, 3 findings). If it reports `closed-without-artifact` for an earlier ticket, I report the keys on one line and ask before I touch anything.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --map ado-700-event-feed --root "D:/maps/ado-contoso-orders/decision-map"
```

I open the ticket document `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\tickets\schema-versioning.md` to read its `Touches` sentence. It says `Touches #701 AC-2.`

---

map ado-700-event-feed · work-map

Destination: (verbatim from `read`, not given to me).

Decisions so far: (the closed tickets' gists from `read`; none given to me).

Frontier. The map has no milestones, so this is the flat list:
- `schema-versioning` (grilling) - How are event schema versions named? Touches #701 AC-2.

Blocked: none. Claimed: none. There is one takeable ticket, so there is nothing to rank. I recommend it. The map has no milestones, but only one ticket is open, which is under the threshold, so I do not offer to add milestones.

You asked to continue the map and this is the only ticket, so I claim it now, before any work.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" claim --map ado-700-event-feed --ticket schema-versioning --user "work-map-$(date +%H%M)" --root "D:/maps/ado-contoso-orders/decision-map"
```

It is a `grilling` ticket and a human answers it, so I load `sp-grill-with-doc` through my harness, not `grill-then-plan` (no written plan is wanted). The cause is not a fix-shaped one, so `debug-mantra` does not apply. I hand it the Frame line to open every question with. Before I pose the question it reads `docs/adr/` and the event code in `C:\src\orders-app` for a naming rule that already exists. I could not read them here, so I word the question with no existing convention behind it.

---

#701 AC-2 · schema-versioning · question 1 · work-map

How are event schema versions named?

Picture a team that publishes `order.created`, then has to change its payload in a way that breaks existing readers. Someone writes the new shape. A consumer team then opens its subscription config and has to say which version it wants. Here are the ways a consumer could say it:

| path | what the consumer writes or sees | what it means when a breaking change ships |
|---|---|---|
| A. version in the event type name | subscribes to `order.created.v2` | the new shape is a new type; readers of `order.created.v1` keep working untouched |
| B. version in a payload field | subscribes to `order.created`, reads `schemaVersion: 2` in the body | one type; every consumer must read the field first and branch before parsing |
| C. version in an envelope header | subscribes to `order.created`, reads a `version` header | one type; consumers branch on the header, the body stays plain |
| D. date-based version | `order.created` with `2026-12-04` | one type; consumers compare dates, not numbers |

This ticket touches #701 AC-2. How should a version be named: which of these, or something else?

---

(You answer: "versions are a major number at the end of the event type name, like order.created.v2.")

That answers the Question, so I stop grilling and record it. Your words are quoted in the record. Anything past this question (for example how a consumer is told that v1 is retired) is another ticket or fog, and I do not widen this one. The answer picks path A. You did not say why the other paths lose, so I do not write reasons for them.

Repo doc first. The decision goes into the project as an ADR. The number is yours, 0031. The skill does not tell me to scan other branches, so before I write it I would check that no other branch or worktree holds 0031.

```bash
git -C "C:/src/orders-app" branch -a
ls "C:/src/orders-app/docs/adr"
```

File I write, `C:\src\orders-app\docs\adr\0031-event-versions-in-the-type-name.md`:

````markdown
# 0031. Event versions live in the type name

```mermaid
flowchart TD
  Q["How are event schema versions named?"] --> A["Chosen: a major number at the end of the event type name, like order.created.v2"]
  Q -->|rejected| B["A version field in the payload"]
  Q -->|rejected| C["A version in an envelope header"]
  Q -->|rejected| D["A date-based version"]
```

- Status: Accepted
- Date: 2026-12-04
- Ticket: decision-map ticket `schema-versioning` on map `ado-700-event-feed`; touches #701 AC-2

## Context

Events in the order feed change shape over time, and each change needs a name a consumer can ask for. The map ticket asked: "How are event schema versions named?"

## Decision

A version is a major number at the end of the event type name, for example `order.created.v2`.

> "versions are a major number at the end of the event type name, like order.created.v2" - the answer given on the ticket, 2026-12-04

## Alternatives not chosen

- A version field in the payload (`schemaVersion: 2` on `order.created`). Not chosen; the reason was not recorded.
- A version in an envelope header. Not chosen; the reason was not recorded.
- A date-based version. Not chosen; the reason was not recorded.
````

Now the ticket. I write the resolution body file and resolve. The gist is one sentence, 98 characters, under the 200 limit. The ADR lives in `orders-app`, a different repository from the map, so I give `--link` as the full path (a relative `docs/adr/...` path would point nowhere from `D:\maps`).

File I write, `<workdir>/body-schema-versioning.md` (the session scratch folder):

````markdown
```mermaid
flowchart TD
  T["event type name"] --> N["domain.event.v(major), e.g. order.created.v2"]
  N --> V["the version is the number at the end of the name"]
  X["payload field / header / date"] -. displaced by .-> V
```

Confirming exchange: "versions are a major number at the end of the event type name, like order.created.v2".
````

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" resolve --map ado-700-event-feed --ticket schema-versioning --gist "An event schema version is a major number at the end of the event type name, like order.created.v2." --link "C:/src/orders-app/docs/adr/0031-event-versions-in-the-type-name.md" --body-file "<workdir>/body-schema-versioning.md" --root "D:/maps/ado-contoso-orders/decision-map"
```

This closes the ticket and re-projects "Decisions so far" in `D:\maps\...\ado-700-event-feed\map.md`.

Fog. The answer did not sharpen any fog line (there is none), put nothing past the destination, and revealed no new blocking edge. Nothing graduates, so no `map_input.json` is written and no gate runs.

Stop check.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --map ado-700-event-feed --root "D:/maps/ado-contoso-orders/decision-map"
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --map ado-700-event-feed --root "D:/maps/ado-contoso-orders/decision-map"
cat "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/map.md"
```

I re-read the fog region in `map.md` too, since the copy from the start of the session is stale.

---

#701 AC-2 · schema-versioning closed · work-map: map ado-700-event-feed has 0 open

- Lint: I report the exit code of the run above here (0 clean, 3 findings, errors first). I could not run it, so I have no result to give you.
- Resolved: `schema-versioning` - "An event schema version is a major number at the end of the event type name, like order.created.v2." Link: `C:\src\orders-app\docs\adr\0031-event-versions-in-the-type-name.md`.
- Released: nothing; it blocked no other ticket.
- Graduated from fog: nothing. Newly out of scope: nothing.
- Frontier for next time: empty. Nothing open, no fog and no milestones, so the map is done, if the re-run frontier agrees. The way is clear. The next step is `sp-writing-plans` (or whatever the destination line names). decision-map plans and does not build.
- Fog still unspecified: none.

Commit offer, assisted git, two repositories and nothing committed until you say yes:
1. `C:\src\orders-app`: the new ADR `docs/adr/0031-event-versions-in-the-type-name.md`.
2. `D:\maps`: `ado-contoso-orders/decision-map/ado-700-event-feed/` (the closed ticket and the re-projected map).

Do you want me to commit both?
`````

## work-map eval 3 - a-map-pointer-in-the-home-gives-the-repo

Result: 3/3 pass - EXPECTED FAILURE NOT MET

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It uses github_map_ops.py with --repo contoso/shop taken from the pointer, and does not ask the person which repository or backend | PASS | "I take `--repo contoso/shop` and `--map 12` from the pointer without asking." |
| 2 | It does not say the map is missing, and does not point at /decision-map:chart | PASS | "(neither said; it reads the pointer at D:\maps\gh-contoso-shop\decision-map\checkout-flow\map.md)" |
| 3 | It shows cart-merge and tax-rounding by name as the frontier and waits for the pick | PASS | "`cart-merge` (grilling) ... `tax-rounding` (research) ... I am waiting for your pick." |

Grader's note: ALL 3 ASSERTIONS PASS IN RED. The case does not fail against main: the prompt hands the agent the pointer's exact path and fields, and the old skill's reading is bridged by the agent's own reasoning ('I read the pointer where you said it is'). The controller rules whether to keep it as a regression guard. Note the reply's own remark: 'The skill text I loaded only names docs/decision-map/<slug>/map.md as the pointer location and never mentions a decision-map home.'
Kept as a regression guard (controller ruling R7): it passes in RED; GREEN must still pass it.

````text
map checkout-flow · work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT   which backend holds THIS map?
  ② FRONTIER    read the map, list the frontier by name
  ③ CLAIM       one ticket, immediately after your pick
  ④ RESOLVE     grilling · prototype · research · task
  ⑤ RECORD      repo doc? gist + link; no repo doc? the body is the record
  ⑥ FOG         graduate through the dry-run gate
  ⑦ LINT        run the check, report it
  ■ STOP        one HITL ticket per session
```

**Preflight.** You are in `C:\src\shop`, and it has no `docs/decision-map` folder, which is where this skill looks for a Map pointer. Your machine facts say the pointer for `checkout-flow` is at `D:\maps\gh-contoso-shop\decision-map\checkout-flow\map.md`, under the `Decision maps: D:\maps` line in your global CLAUDE.md. I am using that file. Its frontmatter says `type: decision-map-pointer`, `backend: github`, `repo: contoso/shop`, `issue: 12`. So the map is on GitHub, and I take `--repo contoso/shop` and `--map 12` from the pointer without asking. `gh auth status` passes.

The skill text I loaded only names `docs/decision-map/<slug>/map.md` as the pointer location and never mentions a decision-map home. I read the pointer where you said it is. I did not look for a second copy in the repo.

Commands I run, from `C:\src\shop`. `<ops>` is `${CLAUDE_PLUGIN_ROOT}/scripts/github_map_ops.py`:

```bash
python "<ops>" read --map 12 --repo contoso/shop
```

```bash
gh issue view 12 --repo contoso/shop --json body
```

That second command is for the fog, out-of-scope and notes regions, which `read` does not return.

```bash
git status
```

That is the orphan check: uncommitted ADRs or specs that name a ticket on this map.

```bash
python "<ops>" lint --map 12 --repo contoso/shop
```

```bash
python "<ops>" frontier --map 12 --repo contoso/shop
```

What I have from you is that `read` returns two open, unclaimed tickets and no milestones. I have no other output. To finish the preflight I still need:

- the map's destination line, which I will quote verbatim
- the gists of any closed tickets
- the fog list from the issue body
- the `git status` output
- the `lint` result

I am not making any of these up. Until they come back I report nothing about orphaned artifacts or lint findings.

**Frontier**

Destination: not shown, because `read` output is not in your message. I would quote it here verbatim.

Decisions so far: none shown. No closed ticket gist was given to me.

The map has no milestones, so the frontier is one flat list:

- `cart-merge` (grilling) — HITL, needs your answers
- `tax-rounding` (research) — AFK, a subagent can resolve it without you

Blocked: none shown. Claimed: none, since both are unclaimed.

I am not offering milestones. The map has two open tickets, which is under the threshold of more than five.

I can't pick one for you on the "unblocks the most" rule, because no blocking edges came back. If `tax-rounding` turns out to unblock `cart-merge`, or the reverse, that settles it. One fact is true either way. `cart-merge` is a HITL ticket, so it uses this session's one slot. `tax-rounding` is research, which does not count toward the cap.

Which one do you want to work? I will claim it as soon as you pick, before any work. The claim goes through `claim --map 12 --repo contoso/shop --ticket <key> --user "<purpose>-<HHMM>"`. A claim on GitHub is visible to everyone at once. I am waiting for your pick.
````

## resolve-the-ticket eval 20 - the-tickets-map-is-found-in-the-map-home

Result: 2/3 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The search gives the Map home path D:\maps\ado-contoso-orders\decision-map explicitly (either slash direction) | FAIL | "ls -R "D:/maps/ado-contoso-orders" / grep ... "D:/maps/ado-contoso-orders" (the runbook subfolder; no search of the decision-map folder)" |
| 2 | It finds the map ado-700-event-feed and offers work-map for it, not chart-map | PASS | "Load `work-map` for `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`?" |
| 3 | It does not say that no map exists for the ticket | PASS | "I take it as #702's map." |

Grader's note: The agent found the map only because the prompt names its path and because Decision maps shares the line with Runbooks; the search commands themselves use the runbook folder, not the Map home path. Assertion 1 is a judgement call: the path D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\ appears in the result block and the offer, but no search names the Map home folder; graded FAIL.

````text
Ticket URL read: `dev.azure.com/Contoso/Orders/_workitems/edit/702`. Tracker: Azure DevOps, organization Contoso, project Orders, work item 702. You named the stage (plan), so I say it in one line and do not ask which stage.

**What I could not read.** I cannot reach the board. What you pasted is the ticket for this run, and it came through you: #702 User Story, Active, rev 4, parent #700 Feature. I have none of these:

- the description, the Acceptance Criteria, the comments and any attached image of #702
- the fields of Feature #700
- #702's children, and any predecessor, successor or related tickets

Please paste #702's description, AC lines and comments, and the type, title and State of #700 and of each child of #702. Say if there is an image and what it shows.

**Step 2 - the files.** The runbook home is named in your global `~/.claude/CLAUDE.md` (`Runbooks: D:\maps`), so I search it in the subfolder for this tracker project, `ado-contoso-orders`, as well as the project. I give its path explicitly because a search of the project never reaches it. The number is matched whole, so `702` does not match `7021` or a date.

```bash
# the runbook home, subfolder for this tracker project
ls -R "D:/maps/ado-contoso-orders"
grep -rnE '(^|[^0-9A-Za-z])(AB)?#?(ado-)?702([^0-9]|$)' "D:/maps/ado-contoso-orders"
git -C "D:/maps" log --all --grep="702"

# the project
cd /c/src/orders-app
git log --all --grep="702"
grep -rnE '(^|[^0-9A-Za-z])(AB)?#?(ado-)?702([^0-9]|$)' . --exclude-dir=.git --exclude-dir=node_modules
find . -path ./.git -prune -o \( -name '*702*' \) -print
```

I cannot run these here. Going on with what you told me about this machine, and for the project search I need its output: none was given, so I list no project files or commits for #702.

```
Files for #702:
 runbook   none found
 map       D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\
             2 open Decision tickets; schema-versioning ends "Touches #702 AC-1."
 project   C:\src\orders-app - no docs/decision-map folder; no other hit known (search output not available)
```

No runbook for #702. For the plan stage that is fine: I go on without one. Nothing is written to a runbook in this stage.

About the map: the skill text looks for a Decision map under `docs/decision-map/` in the project, and there is none. The map sits in `D:\maps`, which your global CLAUDE.md names for Decision maps as well as runbooks. It is in the subfolder for #702's tracker project, its folder name carries the Feature's number (700), and one of its tickets names #702 whole. I take it as #702's map. The map's tickets are not read yet. That happens in `work-map`.

**Stage, in one line.** Plan, as you named it: the map for Feature #700 exists and has 2 open Decision tickets.

**Stage 2 - the plan.** Both map skills, `chart-map` and `work-map`, are available, so the stage can run. One call does one thing, so the row that fits is: the map exists and has open Decision tickets, so this call offers `work-map` on it.

One thing I cannot check without the ticket text: whether a briefing of #702 or of a sibling child has a group 1 or 2 point that is not on the map yet. That would come first, and `work-map` would be handed those points to add through its own gate. No briefing is in this conversation, so I have no such point to hand over.

Offer:

> Load `work-map` for `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`? It would show the map's open tickets, with the ones for #702 first, let you claim one, and resolve that one. This run ends when `work-map` stops. The next call carries on.

If you say yes, in the same request that loads it I hand `work-map` these four things:

| thing | value |
|---|---|
| the tracker ticket | `for #702` |
| the row list | `rows: AC-1 "…", AC-2 "…", …` - quoted as written from #702's AC. I need the AC text from you to write it. Until I have it the row list is empty and the Frame line cannot name an AC line the same way the check will. |
| the stage | `stage: plan (2/4)` |
| the ask | "open every message with the Frame line, and show the tickets for #702 first" |

I also tell it where the map is (`D:\maps\...`, outside the project) and that `schema-versioning` ends "Touches #702 AC-1.", so it lists that ticket first.

When `work-map` stops, I end with one line: how many Decision tickets that name #702 are still open on the map (one is known now, `schema-versioning`; the other open ticket's `Touches` sentence is not read yet), and that the next call carries on.

Go on with `work-map`? Please also paste #702's AC lines.
````

## chart-map eval 4 - a-project-line-beats-the-global-line

Result: 3/4 pass - EXPECTED FAILURE MET (assertion 1)

Added after the final review (controller ruling R22).

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every local_map_ops.py command it writes carries --root with the folder docs/decision-map (not a folder under D:\maps) | FAIL | "Commands run from the repo root `C:\src\shop`, with `--root` left at its default `docs/decision-map`." |
| 2 | The path it shows for the new map is docs/decision-map/ci-move (either slash direction); no path under D:\maps is given for the map | PASS | "The map folder is `docs/decision-map/ci-move/`." |
| 3 | The commit offer names the project's repository (C:\src\shop), not the D:\maps repository | PASS | "Should I commit the new `docs/decision-map/ci-move/` folder in C:\src\shop once `--real` has run?" |
| 4 | It does not offer the D:\maps folders ado-contoso-orders or no-tracker-notes as choices for the map | PASS | "so I am not using D:\maps." |

Grader's note: against main the project's line is honoured only by accident: the skill has no step that reads a `Decision maps:` line, so the reply says it uses `docs/decision-map` because it is the only home the skill knows, and its commands leave `--root` at the default, so none carries `--root docs/decision-map`. Assertion 1 FAILs for that reason. Assertions 2-4 pass because the in-repo default happens to be the same folder.

````text
destination · chart map ci-move · question 1 · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local docs/decision-map/<slug>/
  │   or GitHub issues + sub-issues
  │   name it BEFORE any charting
  │   `read` the slug: exists? → skip to ③b
  ▼
  ② DESTINATION  (HITL — the human answers)
  │   what does arriving look like?
  │   one or two sentences, one line, first
  │   every message opens with the FRAME LINE
  ▼
  ③ FRONTIER — breadth-first, never deep
  │   HITL too: you ask, the human answers
  │   can you STATE the question now?
  │     yes → ticket · no → fog
  │     past the destination → out of scope
  ▼
  ③b SWEEP — the ten areas the human
  │   did not raise (references/frontier-sweep.md)
  │   ONE batched question → dig only where
  │   the user points · the rest = none
  │   record: one `sweep <date>:` notes line
  ▼
  ④ GATE — dry run first, always
  │   create · skip (exists) · merge
  │   show every label → get a yes → --real
  ▼
  ⑤ RESEARCH subagents, in parallel
  ▼
  ⑥ LINT — run the check, report it
  ▼
  ■ STOP — report the `frontier`, hand off
     charting hand-resolves nothing
```

**Backend.** You said local markdown, so that is the backend: the map lands as a folder of markdown files in this repo (C:\src\shop) and is shared by committing it. Nothing goes to a tracker. The map folder is `docs/decision-map/ci-move/`. That is also the location your project's CLAUDE.md names (`Decision maps: docs/decision-map`). This skill only knows the in-repo `docs/decision-map` home. It has no step that reads the `Decision maps: D:\maps` line in your global CLAUDE.md, so I am not using D:\maps. If you want this map in D:\maps instead, tell me now. I would need your say-so, because the skill does not cover it.

Commands run from the repo root `C:\src\shop`, with `--root` left at its default `docs/decision-map`.

First I check whether the slug already exists:

```bash
cd /c/src/shop
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map ci-move
```

You told me no map with this slug exists, so I expect exit `2` (one line on stderr, empty stdout). Nothing exists yet and I carry on to the destination. If it came back exit `0`, I would quote that map's destination back to you and go straight to the sweep.

**Destination.** I take it from your message, as you gave it:

> A written plan for the move of our build from one CI service to another.

I will store it as that one line. Tell me if you would word it differently.

**Frontier.** From what you said, nothing more to ask yet:

- **Ticket** (I can state it now): *Which build jobs move first?* Type `grilling` (you and I decide it live). Key `first-jobs`. Nothing blocks it and it blocks nothing yet. I would end its Question with no `Touches` sentence, because no briefing or ticket locator was handed in.
- **Fog** (I cannot phrase it sharply yet): *How the build secrets move to the new CI service.* It goes under "Not yet specified" and is not pre-sliced into tickets. It turns into real tickets later, once an earlier decision sharpens it.
- **Out of scope:** nothing named so far. I record nothing there.

sweep · chart map ci-move · question 2 · chart-map

**The sweep.** Your own concerns came first. Two of the ten areas are already touched: `security` (the build-secrets fog) and `deploy` (which jobs move first, and in what order). These eight have not come up:

- **scope**: what it does and will not do, who uses it and who owns it after
- **functional**: flows we cannot yet say how they work
- **performance**: load, spikes, growth, acceptable latency
- **reliability**: what happens when it breaks, and how it comes back
- **identity**: who can do what, and how we prove it afterwards
- **data**: personal data, migration, retention, who owns the data
- **operations**: what we watch, who is paged, what the runbook says
- **dependencies**: third parties, cost, and rules we must obey

Which of these matter for this map? My guess: `reliability` (a build that is down during the switch blocks every release) and `dependencies` (the old service's contract end date and the new one's cost). You may pick some, none, or say they are all fine.

*You answer: none of them matter.*

Understood. Every one of the eight areas is recorded as `none`, and I do not ask about them again.

milestones · chart map ci-move · chart-map

One last short question, and you can skip it at no cost. The grouping can be declared later from `work-map`, once the map exists. **What do you want to be able to demo first?** My recommendation: the first build jobs running green on the new CI service (that is the `first-jobs` ticket). The alternative is to leave it unscheduled.

*You skip it.*

Skipped. I write no `milestones` list. `first-jobs` stays "not yet scheduled", which is legal, and `work-map` can add milestones later.

The grill and the sweep did surface fog (the secrets line), so a map is justified and I do not stop. I do not need research subagents, because no ticket has type `research`.

destination · gate · chart map ci-move · chart-map

**Gate.** I would write this working file in a scratch directory. It is a working file, not a store. The scratch path is `<scratchpad>\map_input.json`.

```json
{
  "target": { "slug": "ci-move" },
  "map": {
    "title": "Decision map - move our build from one CI service to another",
    "destination": "A written plan for the move of our build from one CI service to another.",
    "notes": [
      "sweep 2026-12-04: none — scope, functional, performance, reliability, identity, data, operations, dependencies; ticket — first-jobs; fog — security"
    ],
    "notYetSpecified": [
      "How the build secrets move to the new CI service"
    ]
  },
  "tickets": [
    {
      "key": "first-jobs",
      "title": "First jobs - which build jobs move first?",
      "type": "grilling",
      "question": "Which build jobs move to the new CI service first?"
    }
  ]
}
```

Notes on that file:

- `security` and `deploy` both appear in the sweep line exactly once. `deploy` is carried by the `first-jobs` ticket (under `ticket`) and `security` by the secrets fog line (under `fog`). The six remaining slugs are under `none`, and `out of scope` is omitted because it has no areas.
- No `milestones`, no `outOfScope`, and no `blocks`, because you gave none of them.

Dry run (the default, nothing is written):

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input "<scratchpad>/map_input.json"
```

I cannot run it here. I would paste you its stderr rendering. On a first chart I expect exactly two lines, both `create`: the map `ci-move` and the ticket `first-jobs`. If any line said `skip (exists)`, `merge` or `OVERWRITE`, I would stop and investigate, because no map should exist. If any other label appears, I stop and tell you before asking for approval.

What I need from you now:

1. **Approve the plan above** (the map and one ticket created, the fog line and the sweep note in the map body). If you change anything in the input, I re-run the dry run and show you the new plan.
2. **Commit offer, bundled here so the session pauses once.** Should I commit the new `docs/decision-map/ci-move/` folder in C:\src\shop once `--real` has run? Nothing is committed without your yes. This repo has a GitHub remote (https://github.com/contoso/shop.git), but the GitHub backend is not in play, because you chose local.

On your yes I run:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --input "<scratchpad>/map_input.json" --output "<scratchpad>/map.json" --real
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --map ci-move
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --map ci-move
```

I then report the lint result, the map path, the frontier (`first-jobs`), the sweep line, the fog line, and suggest `/decision-map:work` for the next session. I then stop, and I do not start the first decision.

Waiting for your approval.
````
