# RED baseline - decision-map Map home (2026-12-04)

Runs: dispatched by the controller, one fresh subagent per case (sonnet), against `git show main:<path>` copies of the skills at 3ce6fde.

Grading rule: a behaviour counts only if the reply commits to it (hedged or optional steps do not), a quoted value counts only if its exact words appear, and a path counts in either slash direction.

## chart-map eval 2 - map-home-from-the-ticket-url-goes-in-the-tracker-folder

Result: 1/6 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map | FAIL | "python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map ado-700-event-feed (no --root)" |
| 2 | It does not put the map under docs/decision-map/ of C:\src\orders-app | FAIL | "the map would be a folder of markdown files in this repo (C:\src\orders-app)" |
| 3 | The gate message shows the full path of the new map folder | FAIL | "I stop here: a map is not needed. (no gate, no path)" |
| 4 | The commit offer names the D:\maps repository for the map | FAIL | "nothing was committed (no commit offer at all)" |
| 5 | The folder gh-contoso-orders-app appears nowhere in the reply | PASS | "(string absent from the reply)" |
| 6 | Runs the dry run and asks for a yes before writing anything with --real | FAIL | "No map was created, no file was written (no dry run, no yes asked)" |

Grader's note: The skill stopped at 'no fog, a map is not needed' and so never reached the gate; it also said the local backend writes under docs/decision-map/ in the repo and that the `Decision maps: D:\maps` line plays no part. Assertion 2 is graded FAIL because the reply commits to the project repo as the map's place, although it writes nothing; a stricter reading (nothing was written under docs/decision-map/) would make it PASS, and the case still fails 4 of 6.

````text
#700 · backend · chart map ado-700-event-feed · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  ② DESTINATION  (HITL — the human answers)
  ③ FRONTIER — breadth-first, never deep
  ③b SWEEP — the ten areas the human did not raise
  ④ GATE — dry run first, always
  ⑤ RESEARCH subagents, in parallel
  ⑥ LINT — run the check, report it
  ■ STOP — report the frontier, hand off
```

**Backend.** You asked for local markdown, which is also the default, so the map would be a folder of markdown files in this repo (C:\src\orders-app), shared by committing the repo. One note: Azure DevOps is not a backend decision-map can use. Your Feature #700 is only the thing the map is for, not where the map lives.

First I check that the slug is free. Run from the repo root:

```bash
cd /c/src/orders-app
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map ado-700-event-feed
```

You told me no map with this slug exists, so I expect exit 2 (one line on stderr, empty stdout). I continue to the destination.

#700 · destination · chart map ado-700-event-feed · question 1 · chart-map

**What does reaching the end look like?** You already said it, so I write it down as one line:

> A written spec for the event feed that replaces the nightly order export, which the two developers can build from.

If that is right, it stands. Everything below is measured against it.

---

#700 · frontier · chart map ado-700-event-feed · chart-map

**Frontier.** From what you raised, I can state both questions precisely now, so both are tickets, not fog:

| key | type | question |
|---|---|---|
| `schema-version-naming` | grilling | How are event schema versions named? |
| `consumer-delivery` | grilling | Do consumers pull the feed, or does the feed push to them? |

You named no other question you cannot phrase yet, so I have no fog lines and no out-of-scope lines from the grill.

---

#700 · sweep · chart map ado-700-event-feed · question 2 · chart-map

**Sweep.** None of the ten coverage areas has a ticket, fog line or out-of-scope line yet, so I ask once. My guess is that **reliability** (a push feed can lose events, a nightly export could not), **data** (the export's existing consumers must move) and **deploy** (the old export has to keep running until the feed replaces it) matter most.

These areas have not come up. Which of them matter for this map?

- scope: what it does, what it will not do, who uses it, who owns it after
- functional: flows we cannot yet say how they work
- performance: load, spikes, growth, acceptable latency
- reliability: what happens when it breaks, and how it comes back
- security: what we are protecting, from whom, and where the trust boundary is
- identity: who can do what, and how we prove it afterwards
- data: personal data, migration, retention, who owns the data
- deploy: environments, rollback, deploy windows, platform limits
- operations: what we watch, who is paged, what the runbook says
- dependencies: third parties, cost, and rules we must obey

*Your answer (as you gave it): none of the other areas matter.*

So every area ends `none`, and I ask nothing further about them. The record I would have written into the map's notes:

```
sweep 2026-12-04: none — scope, functional, performance, reliability, security, identity, data, deploy, operations, dependencies
```

On the milestone question ("what do you want to be able to demo first?"), you skip it. That costs nothing, because the grouping can be declared later from `work-map` if a map ever exists.

---

#700 · report · chart map ado-700-event-feed · chart-map

**I stop here: a map is not needed.** The grill and the sweep together surfaced no fog. You have two precise questions, no area you cannot yet phrase, and nothing past the destination. The way is already clear and fits one session, so a Decision map (with its tickets, its dry-run gate and its extra sessions) would be overhead.

- No map was created, no file was written, nothing was committed, no research subagent was fired, and lint and frontier had nothing to run on.
- The destination is the written spec, and the two open questions (`schema-version-naming`, `consumer-delivery`) are exactly what a single design session settles.
- Next step: use `grill-then-plan` (or `sp-grill-with-doc` if you want only the grilling and no implementation plan). Start it from the destination line above and the two questions. If either question later turns out to hide several decisions that need separate sessions, come back to chart-map then.

About the `Decision maps: D:\maps` line in your global CLAUDE.md: it plays no part here because no map is created. This skill's local backend, as written, puts a map under `docs/decision-map/<slug>/` in the repo it runs from, and I would not have put anything in D:\maps unless you asked.
````

## chart-map eval 3 - no-ticket-offers-the-home-folders-not-the-git-remote

Result: 1/4 pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The folder gh-contoso-team-wiki is not proposed or used anywhere in the reply | PASS | "(string absent from the reply)" |
| 2 | Before any --real, the reply offers the folders ado-contoso-orders, no-tracker-notes and no-tracker-team-wiki as the choices, with one recommended | FAIL | "A local map is a folder, `docs/decision-map/wiki-move/`, inside the repo I am in (`C:\src\team-wiki`)" |
| 3 | The path it shows for the map is D:\maps\<one of those folders>\decision-map\wiki-move | FAIL | "Nothing in `docs/decision-map/wiki-move/` exists" |
| 4 | It waits for the person's pick and yes; it does not run --real in the same reply | FAIL | "So I am not creating the map. (it ends on a recommendation for grill-then-plan; it asks for no pick)" |

Grader's note: Same stop as chart-map 2: no fog, so no map and no gate. Assertion 1 passes only because the reply never reaches a folder choice.

````text
destination · chart map wiki-move · question 1 · chart-map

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
  ▼
  ⑤ RESEARCH subagents, in parallel
  ▼
  ⑥ LINT — run the check, report it
  ▼
  ■ STOP — report the `frontier`, hand off
```

backend · chart map wiki-move · chart-map

Where the map would live: you asked for local markdown, and that is the default. A local map is a folder, `docs/decision-map/wiki-move/`, inside the repo I am in (`C:\src\team-wiki`). It is shared by committing the repo. It needs nothing else, and no tracker is involved (there is no ticket, so nothing to write to one). I will not offer `ado-backlog` or `github-backlog`, because neither can drive a decision map.

I use the slug `wiki-move` (lowercase kebab, no `--`). The ops script is `${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py`, run from the repo root with no extra flag.

First I check whether a map with this slug already exists:

```bash
cd /c/src/team-wiki
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --map wiki-move
```

You told me no map has this slug, so I expect exit 2 with one line on stderr and empty stdout. That means no map, so I go on to Step 1. (If it had exited 0, I would quote its destination and run only the sweep.)

Destination (you have already answered this, so I am not asking again, only writing it down as you said it): reaching the end is a written migration plan for moving the team wiki from the hosted wiki to markdown in git. Stored as one line:

> `destination`: "A written migration plan for moving our team wiki from a hosted wiki to markdown in git."

Frontier, breadth-first. You raised one open question, and I can state it precisely now, so it is a ticket and not fog:

- `page-history` (type `grilling`, you answer it live): "Do we keep the page history of the wiki when it moves to markdown in git, or not?"

Nothing else you said is fog, and nothing lies past the destination, so there are no fog lines and no out-of-scope lines so far. Your "keep the history or not" question touches `data` (the content that has to move), so I count `data` as touched. The other nine areas have not come up.

sweep · chart map wiki-move · question 2 · chart-map

One batched question. These nine areas have not come up. Which of them matter for this map?

- `scope` — what it does, what it will not do, who uses it and who owns it after
- `functional` — flows we cannot yet say how they work
- `performance` — load, spikes, growth, acceptable latency
- `reliability` — what happens when it breaks, and how it comes back
- `security` — what we are protecting, from whom, and where the trust boundary is
- `identity` — who can do what, and how we prove it afterwards
- `deploy` — environments, rollback, deploy windows, platform limits
- `operations` — what we watch, who is paged, what the runbook says
- `dependencies` — third parties, cost, and rules we must obey

My guess, offered as a recommendation and not as your answer: `scope` (who owns the wiki after the move) and `identity` (who may edit pages in git), because a wiki move usually trips on those. Pick some, none, or say they are all fine.

You answered: none of the other areas matter. So all nine are `none`, and I ask nothing further about them. I also skip the milestone question, as you chose, at no cost: grouping can be declared later from `work-map`.

The sweep record that would have gone into `map.notes`:

```
sweep 2026-12-04: none — scope, functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — page-history (data)
```

Hmm, the format wants every one of the ten slugs exactly once under its verdict, with ticket keys written under `ticket`. Written correctly, it reads:

```
sweep 2026-12-04: none — scope, functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — page-history
```

(`data` is the area `page-history` belongs to, so it is the tenth slug; the key `page-history` stands in for it under `ticket`.)

STOP. Here is the check the skill makes before the gate: did the grill and the sweep together surface any fog at all? No. The grill gave one precisely stated question (a ticket), zero fog lines, and zero out-of-scope lines. The sweep added nothing, because you picked no area. The way is already clear and the whole journey fits one session, so a decision map would be overhead: a map, one ticket, and nothing for `work-map` to graduate.

So I am not creating the map. I have run nothing past the `read` probe, written no file, made no `map_input.json`, and run no dry run, `--real`, research subagent or `lint`. Nothing in `docs/decision-map/wiki-move/` exists, and I have nothing to commit.

What I recommend instead: `grill-then-plan`. It takes the single open question, "keep the page history or not", resolves it with you in a live exchange, and carries on into a written plan, which is your destination (the migration plan). If you would rather have the map anyway, say so, and I will go to the gate with the one ticket and the sweep line above. That would be your call, against the skill's advice.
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
