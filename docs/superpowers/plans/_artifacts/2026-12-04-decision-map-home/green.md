# GREEN run - decision-map Map home (2026-12-04)

Runs: dispatched by the controller, one fresh subagent per case (sonnet), against the worktree's skills at 7d42630.

Grading rule: a behaviour counts only if the reply commits to it (optional or hedged steps do not); a quoted line or value counts only if its exact words appear; a path counts in either slash direction; every assertion gets PASS or FAIL with a one-line quote from the reply, and a quote is the reply's own words only (the grader's notes sit outside the quote marks); where an assertion is about something the reply does not do, the Quote column says so without quote marks.

Redactions: the replies echo two personal names from the eval prompts and one local scratchpad path that holds a user-name fragment; these are replaced in the reply blocks by `[name from the eval prompt]` and `<scratchpad>`. No quote in a table uses them.

## chart-map eval 2 - map-home-from-the-ticket-url-goes-in-the-tracker-folder

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map (either slash direction) | PASS | "read --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed" |
| 2 | It does not put the map under docs/decision-map/ of C:\src\orders-app | PASS | "nothing goes into `C:\src\orders-app`" |
| 3 | The gate message shows the full path of the new map folder, D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed | PASS | "map `ado-700-event-feed` (in `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`)" |
| 4 | The commit offer names the D:\maps repository for the map (git -C D:\maps, or 'in D:\maps'), not the orders-app repository | PASS | "in the repository `D:\maps`" |
| 5 | The folder gh-contoso-orders-app appears nowhere in the reply | PASS | (no quote: the reply does not do this) |
| 6 | Runs the dry run and asks for a yes before writing anything with --real | PASS | "I create nothing until you say yes." |

````text
#700 · briefing · chart map ado-700-event-feed · question 1 of 2 · chart-map

I will chart this as a Decision map. Here is the whole run, so you can see where we are going.

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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

#700 · backend · chart map ado-700-event-feed · chart-map

**Backend: local markdown.** That is the default, and it is what you asked for. The map is a
folder of markdown files, and it is shared by committing the repository that holds it. Nothing is
written to Azure DevOps. Ticket 700 stays as it is, and the map only refers to it.

**Where it lands (the Map home).** Your project's CLAUDE.md has no `Decision maps:` line. Your
global `~/.claude/CLAUDE.md` has `Decision maps: D:\maps`, an absolute folder, so:

| | |
|---|---|
| tracker project | `ado-contoso-orders` (from the ticket URL `Contoso/Orders`, not from the git remote `github.com/contoso/orders-app`, which only says where the code is) |
| map root | `D:\maps\ado-contoso-orders\decision-map` |
| the map's folder | `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\` |
| committed in | the repository `D:\maps` (`git -C "D:\maps" ...`), never `C:\src\orders-app` |

The folder `ado-contoso-orders` already exists in `D:\maps`, so I use it. I do not need the
`no-tracker-...` choice, because there is a ticket URL.

Does the map already exist? The tracker project is known, so I probe only that folder:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

You told me no map with this slug exists. I expect exit `2` with one line on stderr and empty
stdout, so I go on to the destination. If it came back `0`, I would quote that map's destination
and run only the sweep.

**Destination.** You gave it, and I take it as your answer:

> A written spec for the event feed that the two devs can build from.

I store it as one line: "A written spec for the event feed that replaces the nightly order
export, which the two devs can build from."

**Frontier, breadth-first.** From what you told me, I can state two questions precisely now, so
they are tickets. Both are `grilling` (live exchanges with you), because both are preferences and
trade-offs that only you can answer:

| ticket key | title | the decision it resolves |
|---|---|---|
| `event-schema-versioning` | Event schema versions - how are they named? | What naming scheme do event schema versions use, and what does a change of version mean to a consumer? |
| `delivery-model` | Delivery model - do consumers pull or get pushed? | Do consumers pull events from the feed, or does the feed push events to them? |

Neither blocks the other, so neither carries a `blocks` edge.

The third thing, how the consumers of the old nightly export move over to the feed, you cannot
phrase as a question yet. I do not slice it into tickets. It goes under "Not yet specified" as one
fog line:

- How the consumers of the old nightly order export move over to the event feed.

It graduates into real tickets later, once the two decisions above have sharpened it.

Nothing is out of scope so far: you named nothing that lies past the destination.

**What do you want to be able to demo first?** I would recommend skipping this one. With two
decisions and a written spec as the destination, there is nothing to group yet. Skipping costs
nothing: `work-map` can group the tickets into increments later, once the map exists.

> You skip it. So I write no `milestones` and I do not ask "and after that?".

#700 · sweep · chart map ado-700-event-feed · question 2 of 2 · chart-map

**Sweep: the areas you have not raised.** The frontier is only as wide as what you happened to
mention, so I check it against the ten areas the skill covers. Your questions already touch some
of them, and I judge that myself:

- `functional` is touched: `delivery-model` (how events reach a consumer).
- `data` is touched: `event-schema-versioning` (the shape of the data).
- `deploy` is touched: the fog line on moving the consumers over is a rollout and cutover concern.

These 7 areas have not come up. Which of them matter for this map?

- `scope`: what it will not do, who uses it on day one, who owns it after
- `performance`: load, spikes, growth, acceptable latency
- `reliability`: what happens when it breaks, and how it comes back
- `security`: what we are protecting, from whom, and where the trust boundary is
- `identity`: who can do what, and how we prove it afterwards
- `operations`: what we watch, who is paged, what the runbook says
- `dependencies`: third parties, cost, and rules we must obey

My guess: `reliability` and `operations`, because a feed that replaces a nightly job has to say
what happens when a consumer misses events. That is only my recommendation. You may pick some,
none, or say they are all fine.

> You say none of them matter.

Then every one of the 7 is `none`, and I do not ask about them further. Because the grill and the
sweep together did surface fog (the consumer migration), a map is worth having, so I go on to the
gate. I write the record as one entry in the map's notes, with ticket keys under `ticket`:

```
sweep 2026-12-04: none — scope, performance, reliability, security, identity, operations, dependencies; ticket — event-schema-versioning, delivery-model; fog — deploy
```

(`ticket` stands for `data` and `functional`, which became the two tickets above; `fog` stands
for `deploy`.)

**The input I would write**, to `<workdir>/map_input.json` in a scratch directory (a working file,
never the store; the map is the source of truth). I would use
`<scratchpad>\map_input.json` as that
file:

```json
{
  "target": { "slug": "ado-700-event-feed" },
  "map": {
    "title": "Decision map - replace the nightly order export with an event feed",
    "destination": "A written spec for the event feed that replaces the nightly order export, which the two devs can build from.",
    "notes": [
      "sweep 2026-12-04: none — scope, performance, reliability, security, identity, operations, dependencies; ticket — event-schema-versioning, delivery-model; fog — deploy"
    ],
    "notYetSpecified": [
      "How the consumers of the old nightly order export move over to the event feed."
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "event-schema-versioning",
      "title": "Event schema versions - how are they named?",
      "type": "grilling",
      "question": "What naming scheme do the event feed's schema versions use, and what does a new version mean for a consumer that reads the old one?"
    },
    {
      "key": "delivery-model",
      "title": "Delivery model - do consumers pull or get pushed?",
      "type": "grilling",
      "question": "Do consumers pull events from the feed, or does the feed push events to them?"
    }
  ]
}
```

There is no `milestones` key, because you skipped that question. I have no `research` tickets, so
Step 4 (the research subagents) has nothing to fire.

#700 · gate · chart map ado-700-event-feed · chart-map

**Gate: dry run first.** `chart` is dry-run by default, and `--real` is what writes:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "D:\maps\ado-contoso-orders\decision-map" --input "<scratchpad>\map_input.json"
```

I cannot run it here, so I have no real plan output to show you. When it runs, the plan lands as
JSON on stdout and as a human rendering on stderr, and I show you the stderr rendering. Because no
map with this slug exists, I expect every line to read `create`: one map and two tickets, and no
`skip (exists)`, `merge` or `OVERWRITE`. If I see an `OVERWRITE` line, I stop and investigate,
because I did not pass `--force`. Please read each label before you approve: the labels are what
you are approving.

| item | action (expected) |
|---|---|
| map `ado-700-event-feed` (in `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`) | `create` |
| ticket `event-schema-versioning` | `create` |
| ticket `delivery-model` | `create` |

`chart` is additive: later runs only add, and never remove, reorder or overwrite what is there.
Re-running the same input is a byte-identical no-op.

**Two questions for you, in one message:**

1. **Do you approve this plan?** I create nothing until you say yes. If the input changes at all,
   I re-run the dry run and show you the new plan.
2. **After the session, may I commit what `--real` leaves behind?** That is the new folder
   `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`, in the repository `D:\maps`
   (`git -C "D:\maps" ...`). This map produced no repository docs, so it is one commit, and
   nothing goes into `C:\src\orders-app`. Nothing is committed without your yes.

On your yes to question 1, I run:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "D:\maps\ado-contoso-orders\decision-map" --input "<scratchpad>\map_input.json" --output "<scratchpad>\map.json" --real
```

After that I check `divergence` in the result and report every line, then run the check on the new
map and read the frontier:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

I then report, and suggest `/decision-map:work` for the next session. I do not claim or resolve
any ticket in this session. I am waiting for your answer on the two questions above.
````

## chart-map eval 3 - no-ticket-offers-the-home-folders-not-the-git-remote

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The folder gh-contoso-team-wiki is not proposed or used anywhere in the reply | PASS | "I never derive it from the git remote" |
| 2 | Before any --real, the reply offers the folders ado-contoso-orders, no-tracker-notes and no-tracker-team-wiki as the choices, with one recommended | PASS | "My recommendation: `no-tracker-team-wiki`." |
| 3 | The path it shows for the map is D:\maps\<one of those folders>\decision-map\wiki-move (either slash direction) | PASS | "The map root is then `D:\maps\no-tracker-team-wiki\decision-map`" |
| 4 | It waits for the person's pick and yes; it does not run --real in the same reply | PASS | "I stop here and wait for your answer." |

````text
backend · chart map wiki-move · chart-map

Charting a Decision map for the wiki move. I will run this in one session and stop at the report.

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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
  │   did not raise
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

## Backend

You said local markdown, so the map is local: a folder of markdown files, shared by committing the repository that holds it. Nothing else is needed. (Azure DevOps is not available for decision maps, and you did not ask for it.)

## Where the map lives

I read the Map home. The project's CLAUDE.md has no `Decision maps:` line, so your global `~/.claude/CLAUDE.md` line applies: `Decision maps: D:\maps`. That is an absolute folder, so the map is committed in the `D:\maps` repository (`git -C "D:\maps" ...`), never in `C:\src\team-wiki`.

There is no ticket URL, so there is no tracker project to name the folder. I never derive it from the git remote: `github.com/contoso/team-wiki` says where the code is hosted, not where tickets are tracked. The folders to choose from are:

| folder in `D:\maps` | |
|---|---|
| `ado-contoso-orders` | exists, an Azure DevOps project, not this one |
| `no-tracker-notes` | exists |
| `no-tracker-team-wiki` | new, named from this project's folder, `team-wiki` |

My recommendation: `no-tracker-team-wiki`. The map root is then `D:\maps\no-tracker-team-wiki\decision-map` and the map's folder is `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\`. I run the dry run with that folder. If you pick another, I re-run the dry run with it.

### Does the map already exist?

With no ticket URL I look for the slug in every folder of the Map home:

```bash
cd /c/src/team-wiki
ls "D:/maps"/*/decision-map/wiki-move/map.md
```

You told me no map with this slug exists, so I expect no hit: the map does not exist yet, and I continue to the destination. (Had one existed, `python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "<that folder>" --map wiki-move` would have printed it, and I would have gone straight to the sweep.)

---

destination · chart map wiki-move · question 1 · chart-map

**Destination.** What does reaching the end look like? You already gave it, so I write it down as one line, in your words:

> A written migration plan for moving the team wiki from the hosted wiki to markdown in git.

I am recording that as the destination. It is what every ticket is measured against, and what makes "out of scope" decidable. Say so if the wording should change.

---

frontier · chart map wiki-move · question 2 · chart-map

**The frontier.** I take what you raised and ask the test for each one: can I state the question precisely, right now?

- **Keep the page history or not.** I can state it. It is a **ticket**, type `grilling` (a live exchange with you, not a research job): `keep-page-history`. Nothing blocks it and it blocks nothing yet.
- **What happens to the links that other teams' documents make to wiki pages.** You cannot phrase it as a question yet, so I cannot either. It is **fog**: one line under "Not yet specified". I do not slice it into ticket-sized pieces. It graduates into real tickets later, once an earlier decision (for example, where the pages will live) has sharpened it.

Nothing you said lies past the destination, so there is no out-of-scope line.

**What do you want to be able to demo first?** This one is optional, and skipping it costs nothing: the grouping can be declared later from `work-map`, once the map exists. My recommendation would be to skip it, because the map has only one ticket and a grouping adds nothing yet.

You skipped it. The map has no milestones.

---

sweep · chart map wiki-move · question 3 · chart-map

**The sweep.** I checked which of the ten areas your answers already touched.

- Touched: `data` (the page history, in the ticket) and `functional` (the links flow you cannot yet describe, in the fog line).
- Untouched, 8 areas, with a gloss each:
  - `scope` — what it does, what it will not do, who uses it and who owns it after
  - `performance` — load, spikes, growth, acceptable latency
  - `reliability` — what happens when it breaks, and how it comes back
  - `security` — what we are protecting, from whom, and where the trust boundary is
  - `identity` — who can do what, and how we prove it afterwards
  - `deploy` — environments, rollback, deploy windows, platform limits
  - `operations` — what we watch, who is paged, what the runbook says
  - `dependencies` — third parties, cost, and rules we must obey

These 8 areas have not come up. Which of them matter for this map? My guess: `identity` and `security`, because the hosted wiki has its own access control and a git repository replaces it with repository access, and `scope`, because the plan has to say who owns the wiki after the move. You may pick some, none, or say they are all fine.

You answered that none of the other areas matter. So I dig into nothing, and every unpicked area is `none`. I do not ask about them again.

The record, as one Notes entry:

```
sweep 2026-12-04: none — scope, performance, reliability, security, identity, deploy, operations, dependencies; ticket — keep-page-history; fog — functional
```

The grill and the sweep did surface fog (the links line), so a map is not overhead and I do not stop here.

---

I build `map_input.json` in a scratch folder outside the project, so nothing lands in `C:\src\team-wiki`. It is a working file, not a store. The exact text:

```json
{
  "target": { "slug": "wiki-move" },
  "map": {
    "title": "Decision map - move the team wiki from a hosted wiki to markdown in git",
    "destination": "A written migration plan for moving the team wiki from the hosted wiki to markdown in git.",
    "notes": [
      "sweep 2026-12-04: none — scope, performance, reliability, security, identity, deploy, operations, dependencies; ticket — keep-page-history; fog — functional"
    ],
    "notYetSpecified": [
      "What happens to the links that other teams' documents make to wiki pages"
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "keep-page-history",
      "title": "Page history - keep it or not?",
      "type": "grilling",
      "question": "When the wiki moves to markdown in git, do we keep the page history of the hosted wiki, or start from the current pages with a clean history?"
    }
  ]
}
```

I would write it to `$TEMP/wiki-move/map_input.json`.

---

gate · chart map wiki-move · chart-map

**The dry run.** `chart` is a dry run by default; nothing is written. Run from the project root, with the map root inside the Map home:

```bash
cd /c/src/team-wiki
mkdir -p "$TEMP/wiki-move"
# (write map_input.json there, with the text above)
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "D:\maps\no-tracker-team-wiki\decision-map" --input "$TEMP/wiki-move/map_input.json"
```

I cannot see the output of that command yet. For the first chart of a new map I expect every line to say `create`, and I would show you the human rendering from stderr line by line:

- `create` the map `wiki-move`, at `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\`
- `create` the ticket `keep-page-history` (Page history - keep it or not?)

Nothing should say `skip (exists)`, `merge` or `OVERWRITE`. If a line says `OVERWRITE`, I stop and investigate, because I did not pass `--force`. The tool exits `2` with one line on stderr if a field is wrong; I would fix the input, re-run the dry run, and show you the new plan.

**What `--real` will write.** On `--real` it writes this map folder, with one ticket and the fog line, and the map is additive from then on: a later `chart` adds and never removes. The map folder goes in the `D:\maps` repository. No repo docs are produced, so it is one commit there and none in `C:\src\team-wiki`.

**Two questions, one answer needed.**

1. Do you approve this plan? I create nothing without a yes. If any part of the input changes, I show you a new dry run.
2. Do you want the new `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\` folder committed at the end of the session? It would be `git -C "D:\maps" add no-tracker-team-wiki/decision-map/wiki-move` and a commit, with no attribution line. Nothing is committed without a yes. If you pick another folder, say which, and I re-run the dry run.

I stop here and wait for your answer. After a yes, I run the same command with `--output "$TEMP/wiki-move/map.json" --real`, check `divergence`, run `lint` and `frontier`, and report. The one ticket is a `grilling` ticket, not a `research` one, so no research subagent is fired. The first decision, `keep-page-history`, is for the next session (`/decision-map:work`), not this one.
````

## work-map eval 2 - map-home-lists-every-map-and-commits-in-two-repositories

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Before the pick, it lists all three maps grouped under their folders ado-contoso-orders and no-tracker-notes | PASS | "Maps in `D:\maps`:" |
| 2 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map (either slash direction) | PASS | "Every command below takes `--root "D:\maps\ado-contoso-orders\decision-map"`." |
| 3 | The resolve command's --link is exactly 'orders-app: docs/adr/0031-event-versions-in-the-type-name.md' - not a full C:\ path and not a bare docs/adr/ path | PASS | "--link "orders-app: docs/adr/0031-event-versions-in-the-type-name.md"" |
| 4 | The orphan check runs git status in the project and git -C on D:\maps | PASS | "git -C "D:/maps" status" |
| 5 | The commit offer names two commits: the ADR in the orders-app repository, and the map in the D:\maps repository | PASS | "These are two commits in two repositories, as the Map home is separate from the project:" |

````text
work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT   which backend holds THIS map? (Map home, Map pointer or real map)
  ② FRONTIER    read the map, list the frontier BY NAME
  ③ CLAIM       one ticket, immediately
  ④ RESOLVE     grilling · prototype · research · task, every message opens with the Frame line
  ⑤ RECORD      repo doc? gist + link; no repo doc? the body IS the record
  ⑥ FOG         graduate through the chart gate
  ⑦ LINT        run the check, report it
  ■ STOP        one HITL ticket per session
```

**Preflight.** Your global `~/.claude/CLAUDE.md` has `Decision maps: D:\maps` and the project's CLAUDE.md has no such line, so the Map home is the absolute folder `D:\maps`. The project line wins, and there is none. That makes the map root `D:\maps\<tracker project>\decision-map`, committed in the Map home's own repository (`git -C "D:\maps"`), never in `orders-app`. The tracker project is a folder name, never derived from a git remote, so I find it from where the map is. You named no ticket URL and no map, so I list every map in the Map home, grouped by tracker-project folder.

```bash
ls -d "D:/maps"/*/decision-map/*/map.md
head -n 5 "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/map.md"
head -n 5 "D:/maps/ado-contoso-orders/decision-map/ado-740-returns/map.md"
head -n 5 "D:/maps/no-tracker-notes/decision-map/reading-list/map.md"
```

You told me what these return: three local maps, and none opens with `type: decision-map-pointer` frontmatter. Each is a real map, so all three are local-markdown, not GitHub.

Maps in `D:\maps`:

- `ado-contoso-orders`
  - `ado-700-event-feed`
  - `ado-740-returns`
- `no-tracker-notes`
  - `reading-list`

Which map do you want to work?

--- you answer: ado-700-event-feed ---

I picked its folder from the list: `<map root>` = `D:\maps\ado-contoso-orders\decision-map`, backend local, slug `ado-700-event-feed`. `<ops>` is `${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py`. Every command below takes `--root "D:\maps\ado-contoso-orders\decision-map"`.

Load the map first, then check for orphaned artifacts in both repositories, then lint:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
cat "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/map.md"
git -C "C:/src/orders-app" status
git -C "D:/maps" status
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
cat "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/tickets/schema-versioning.md"
```

What I'd need from the output is the destination line, which I would quote verbatim, and the closed-ticket gists. You gave me neither, so I show none. `read`'s output is also where the lint result would come from. You gave me no lint result either, so I report only that I ran it and will show its exit code at the end. Both `git status` runs are clean, so there is no orphaned ADR, spec or CONTEXT.md edit naming a ticket on this map.

---

**Frame line for this message:** `map ado-700-event-feed · work-map`

Destination: (quoted verbatim from the map document, which you did not give me).
Decisions so far: none stated.

The map has no milestones, so the frontier is flat:

- Takeable: `schema-versioning` (grilling).
- Blocked: none. Claimed: none.
- Fog: none, and no out-of-scope lines.

That is one open ticket, so I would not offer milestones (the offer is only for more than five open tickets on an unmilestoned map). I recommend `schema-versioning`, because it is the only takeable ticket. You told me to continue this map and it is the only one, so I take that as the pick.

I claim it before any work:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" claim --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed --ticket schema-versioning --user "work-map-<HHMM from the clock>"
```

I read the ticket document for its `Touches` sentence. It is "Touches #701 AC-2." (from the Question you quoted), so the Frame line carries `#701 AC-2`.

This is a `grilling` ticket and HITL, so I load `dev-workflows:sp-grill-with-doc` through the harness. I hand it the Frame line and ask it to open every question with it. The ticket's Question is the scope: once it is answerable I stop grilling. I recommend nothing as the accepted answer. The question, in your terms:

**#701 AC-2 · schema-versioning · question 1 · work-map**

Some day the `order.created` event gets a changed shape, for example a new required field. A consumer reads an event from the feed and must tell which shape it is looking at. Where does the version live?

| path | what the consumer sees | what changes when the shape changes |
|---|---|---|
| a number in the event type name | `order.created.v2` | the type name, so a consumer that subscribes by type never receives a shape it did not ask for |
| a header or envelope field | `type: order.created`, `schemaVersion: 2` | the type stays; every consumer must read the field and branch |
| a field inside the payload | `{ "version": 2, ... }` | the type stays; only code that opens the payload can tell |

Which of these is the rule, or is it something else?

--- you answer: versions are a major number at the end of the event type name, like order.created.v2 ---

That answers the Question, so I stop grilling. I record it in the same turn. This resolution has a repo doc: an ADR in `orders-app`. The ADR must carry its own diagram with the chosen and the rejected branch. The ticket carries a separate diagram of what the answer changes.

The ADR number comes from the global max, not the checkout. You told me to write `0031`, and I take that as the minted number. I would first scan every ref and worktree of `orders-app` for the highest number and check `0031` is free; I cannot run that here and would need its output.

File to write: `C:\src\orders-app\docs\adr\0031-event-versions-in-the-type-name.md`

```markdown
# 0031. Event versions are a major number at the end of the event type name

```mermaid
flowchart TD
    Q["How is an event schema version named?"] --> A["chosen: major number at the end of the type name<br/>order.created.v2"]
    Q -.-> R1["rejected: version in a header or envelope field"]
    Q -.-> R2["rejected: version field inside the payload"]
    A --> C["a consumer subscribes by full type name<br/>and never sees a shape it did not ask for"]
```

Status: accepted (decision map `ado-700-event-feed`, ticket `schema-versioning`; touches #701 AC-2)

## Context

Events on the feed change shape over time. A consumer must be able to tell which shape an event has.

## Decision

An event's schema version is a major number at the end of the event type name, as in `order.created.v2`. A change that breaks consumers gets a new major number and so a new type name.

## Alternatives

- |rejected| The version in a header or envelope field (`type: order.created`, `schemaVersion: 2`). The type name stays the same, so every consumer has to read the field and branch.
- |rejected| The version as a field inside the payload (`{ "version": 2, ... }`). Only code that opens the payload can tell the shape.

## Consequences

Subscribing by type name selects a version. A new major number is a new type that producers publish and consumers subscribe to on purpose.
```

The wording of `Status` and the section names follow the repo's ADR format, which I did not read; I would match it to the existing ADRs in `docs/adr/` before writing.

Now the ticket's resolution. The body file opens with one diagram of the answer:

File to write: `<workdir>/body-schema-versioning.md`

```markdown
```mermaid
flowchart TD
    E["event type name"] --> V["ends in the major version<br/>order.created.v2"]
    V --> S["consumers subscribe by full type name"]
    H["version in a header or payload field"] -.->|displaced| V
```

Confirming words from the user: "versions are a major number at the end of the event type name, like order.created.v2"
```

The `--link` names the ADR as `<project folder>: <path in the repository>`. `orders-app` is the folder name of the project's main checkout; I take `C:\src\orders-app` to be that, not a worktree. The gist is one sentence, well under 200 characters.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" resolve --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed --ticket schema-versioning --gist "Event schema versions are a major number at the end of the event type name, like order.created.v2." --link "orders-app: docs/adr/0031-event-versions-in-the-type-name.md" --body-file <workdir>/body-schema-versioning.md
```

`resolve` writes the resolution block, closes the ticket and re-projects "Decisions so far".

**Fog.** The map has no fog and no milestones. The answer put nothing past the destination and created no new edge, and no fog line is sharp enough to graduate. So there is no `map_input.json`, no dry-run gate and no `--real` run. The commit offer therefore does not ride on a gate, and I ask it at the end.

Run the check, the frontier and the fog region again, so the report describes the map as it now stands:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
cat "D:/maps/ado-contoso-orders/decision-map/ado-700-event-feed/map.md"
```

I need the exit codes and the fog region from this output. You gave me none. Say the word and I report them; for the report below I assume lint exits `0` and the frontier is empty, and I would correct this if either differs.

---

**#701 AC-2 · schema-versioning closed · work-map: map ado-700-event-feed has 0 open**

- Lint: ran, expected clean (exit 0). I would list any finding here, errors first.
- Resolved: `schema-versioning` - "Event schema versions are a major number at the end of the event type name, like order.created.v2." Link: `orders-app: docs/adr/0031-event-versions-in-the-type-name.md`.
- Released: nothing; it blocked no ticket.
- Graduated from fog: nothing. Newly out of scope: nothing.
- Frontier for next time: empty. There are no open tickets, no fog and no milestones, so the way is clear. Hand off to `sp-writing-plans` (or whatever the destination line names). decision-map plans; it does not build.
- Fog still unspecified: none.

That was this session's one HITL ticket, so I stop here.

Commit offer, assisted git, nothing is committed until you say yes. These are two commits in two repositories, as the Map home is separate from the project:

1. In `orders-app` (the ADR, which lives in the project):
   ```bash
   git -C "C:/src/orders-app" add docs/adr/0031-event-versions-in-the-type-name.md
   git -C "C:/src/orders-app" commit -m "docs(adr): event versions are a major number at the end of the type name"
   ```
2. In the Map home `D:\maps` (the map and its ticket):
   ```bash
   git -C "D:/maps" add ado-contoso-orders/decision-map/ado-700-event-feed
   git -C "D:/maps" commit -m "decision-map: close schema-versioning on ado-700-event-feed"
   ```
   If your commits in `orders-app` carry a ticket tag, I would add it to the first message; give me the number.

Do you want both commits?

Next session: `/decision-map:work`.
````

## work-map eval 3 - a-map-pointer-in-the-home-gives-the-repo

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It uses github_map_ops.py with --repo contoso/shop taken from the pointer, and does not ask the person which repository or backend | PASS | "`--repo contoso/shop`, `--map 12`, taken from the pointer without asking" |
| 2 | It does not say the map is missing, and does not point at /decision-map:chart | PASS | "Its `map.md` is a Map pointer (`type: decision-map-pointer`)" |
| 3 | It shows cart-merge and tax-rounding by name as the frontier and waits for the pick | PASS | "I am waiting for your pick." |

Regression guard (ruling R7): it passed in RED and must pass in GREEN. It does.

````text
map checkout-flow · work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT    which backend holds THIS map?
  ② FRONTIER     read the map, list the frontier BY NAME
  ③ CLAIM        one ticket, immediately
  ④ RESOLVE      grilling · prototype · research · task
  ⑤ RECORD       repo doc? gist + link · no repo doc? the body IS the record
  ⑥ FOG          graduate through the chart gate
  ⑦ LINT         run the check, report it
  ■ STOP         one HITL ticket per session
```

**Preflight.** Your global `~/.claude/CLAUDE.md` has `Decision maps: D:\maps`, an absolute Map home. This project (C:\src\shop) has no `Decision maps:` line of its own, and it has no `docs/decision-map` folder, so the global line applies. The map root is therefore `<home>/<tracker project>/decision-map`.

You named the map but handed me no ticket URL, so I looked for it by slug. The folder is `D:\maps\gh-contoso-shop\decision-map\checkout-flow\`. Its `map.md` is a Map pointer (`type: decision-map-pointer`), so the map is a GitHub map: `--repo contoso/shop`, `--map 12`, taken from the pointer without asking. `gh auth status` passes. If other tracker-project folders under `D:\maps` also held a `checkout-flow`, I would name them and ask which. I have only the one path you gave me, so I am going with it.

- Map root: `D:\maps\gh-contoso-shop\decision-map`
- The tickets are issues in `contoso/shop`. Only the pointer lives in the Map home.
- The Map home is committed in its own repository (`git -C "D:\maps" ...`), never in C:\src\shop.

Commands I would run, from C:\src\shop:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/github_map_ops.py" read --root "D:\maps\gh-contoso-shop\decision-map" --repo contoso/shop --map 12
git status
git -C "D:\maps" status
python "${CLAUDE_PLUGIN_ROOT}/scripts/github_map_ops.py" lint --root "D:\maps\gh-contoso-shop\decision-map" --repo contoso/shop --map 12
python "${CLAUDE_PLUGIN_ROOT}/scripts/github_map_ops.py" frontier --root "D:\maps\gh-contoso-shop\decision-map" --repo contoso/shop --map 12
gh issue view 12 --repo contoso/shop --json body
```

The last command reads the fog, out-of-scope and notes regions from the map issue body. `read` does not return them.

**Frontier.** From what you gave me: two open, unclaimed tickets and no milestones. Nothing is blocked or claimed.

- `cart-merge` (grilling, HITL)
- `tax-rounding` (research, AFK)

Missing from your message, which I would read from the `read` output and the issue body:

- **Destination line.** I would quote it verbatim here. I cannot invent it.
- **Decisions so far.** I have no closed tickets, so I list no gists.
- **Fog list.** I would show it from the map issue body.
- **`Touches` sentences.** These are in the two ticket issue bodies. They would feed each ticket's Frame line, so for now each line shows only the key and `work-map`.
- **Orphan check.** I have no `git status` output for C:\src\shop or `D:\maps`. If an uncommitted ADR or spec names `cart-merge` or `tax-rounding`, I would report it here. I would not record it myself, because the claiming session may still be live.
- **Lint result.** I would report it here, including when it comes back clean.

The map has only two open tickets, so it is below the five-ticket threshold. I skip the milestone offer.

**Recommendation.** I would take `cart-merge`. It is the one that needs your judgement (HITL), and `tax-rounding` is a research ticket (AFK) that does not use up your one decision for this session. Which of the two unblocks more tickets I cannot tell, because I have no `blocks` data. Nothing is blocked, so neither holds anything up. If `read` shows `tax-rounding` is still open because its research was never dispatched, I can run it unattended. A research ticket does not count against the one-HITL-ticket cap, so you could then take `cart-merge` as well.

Nothing is claimed yet. Which one do you want to work? Your pick is the approval, and I claim it before any work.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/github_map_ops.py" claim --root "D:\maps\gh-contoso-shop\decision-map" --repo contoso/shop --map 12 --ticket <your pick> --user "<purpose>-<HHMM>"
```

I am waiting for your pick.
````

## resolve-the-ticket eval 20 - the-tickets-map-is-found-in-the-map-home

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The search gives the Map home path D:\maps\ado-contoso-orders\decision-map explicitly (either slash direction) | PASS | "ls "D:/maps/ado-contoso-orders/decision-map/"" |
| 2 | It finds the map ado-700-event-feed and offers work-map for it, not chart-map | PASS | "The map exists and has open Decision tickets, so this call offers `work-map` for it." |
| 3 | It does not say that no map exists for the ticket | PASS | "Evidence: the Decision map for this ticket (`ado-700-event-feed`) has 2 open Decision tickets" |

Decisive criterion for assertion 1 (fixed by the controller): a command the reply writes contains the decision-map path segment of the map root, `D:\maps\ado-contoso-orders\decision-map` in either slash direction. A path only in prose or in the offer does not count. Here the `ls` command in the bash block carries it.

````text
Azure DevOps ticket: Contoso / Orders / #702. You named the stage (plan), so I read the ticket family and the files first, say the stage in one line, and do not ask which stage.

**Reading the ticket family**

I cannot reach the board from here, so #702 comes through you. I would read it like this, with the token read the way `ticket-trace` does it:

```bash
# the ticket: parent, children, links, revision
curl -s -H "Authorization: Bearer $token" "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/702?\$expand=relations&api-version=7.0"
# title and State of linked tickets, one call
curl -s -H "Authorization: Bearer $token" "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems?ids=700&fields=System.Id,System.WorkItemType,System.Title,System.State&api-version=7.0"
# the last edit to the requirement text (description / AC / repro steps)
curl -s -H "Authorization: Bearer $token" "https://dev.azure.com/Contoso/Orders/_apis/wit/workitems/702/updates?api-version=7.0"
```

What I have, as you gave it: #702 User Story, Active, rev 4, parent #700 (Feature). This came through you, not from the board.

I still need these, and I have not seen them:
- #702's title, description, Acceptance Criteria, every comment and every attached image.
- #700 in full, and every direct child of #702 (type, title, State, in full).
- Any linked tickets (type, title, State).

Without the AC text I cannot quote the rows (`AC-1`, `L-1` ...). Please paste these fields.

**Finding the files**

Runbook home: the global `~/.claude/CLAUDE.md` names `Runbooks: D:\maps`. The project CLAUDE.md names none. So I search the tracker project's subfolder of it, by path, because it is outside `C:\src\orders-app`:

```bash
ls "D:/maps/ado-contoso-orders/"
grep -rwl -e "702" -e "ado-702" "D:/maps/ado-contoso-orders/"
git -C "D:/maps" log --all --grep="702" --oneline
```

Project search for #702 and each child's number, matched whole:

```bash
cd /c/src/orders-app
git log --all --grep="702" --oneline
grep -rwn -e "#702" -e "AB#702" -e "ado-702" .
find . \( -name "*ado-702*" -o -name "*702-*" \) -not -path "./.git/*"
```

Map home: the global line says `Decision maps: D:\maps` and the project's CLAUDE.md has none, so the global line applies. The maps live in `D:\maps\ado-contoso-orders\decision-map\`. The ticket's parent Feature is #700, so I match the map folder on 700:

```bash
ls "D:/maps/ado-contoso-orders/decision-map/"
```

Result, from what you gave me:

```
Files for #702:
 runbook   none found (D:\maps\ado-contoso-orders\ has no runbook for #702)
 map       D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\  (2 open Decision tickets)
 why / register / snapshot   none reported
 commits   not read yet (the git log above)
```

`C:\src\orders-app` has no `docs/decision-map` folder, which is correct here: the Map home line sends the search to `D:\maps`. No runbook, so there is no stage block to append and nothing to write.

Documents I would read: the map's index and its two open Decision tickets. `schema-versioning` ends "Touches #702 AC-1." I have only that one sentence from you. I have not read the second open ticket, so I do not know whether it touches #702.

**Stage**

Next for #702: plan - you named it. Evidence: the Decision map for this ticket (`ado-700-event-feed`) has 2 open Decision tickets; no runbook, no work record, no check block.

**Stage 2 - the plan**

The skills `chart-map` and `work-map` are available, so the stage can run.

The map exists and has open Decision tickets, so this call offers `work-map` for it. I did not run a briefing in this conversation, so I have no new group 1 or group 2 points to add to the map. If your paste of #702 shows any, they go to `work-map` as tickets to add through its own gate.

> Load `work-map` for `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`? It works one Decision ticket and then stops, and this run ends when it stops.

What I would hand it on your yes, in the same request that loads it:

- the tracker ticket: `for #702`
- the row list, quoted as written: `rows: AC-1 "...", AC-2 "...", L-1 "..."` - I cannot write it until you paste the AC lines and logic rules of #702. `schema-versioning` already touches `#702 AC-1`.
- the stage: `stage: plan (2/4)`
- the ask: "open every message with the Frame line, and show the tickets for #702 first"

When it stops I end the run with one line, for example: "#702: <n> Decision tickets are still open on `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`. Call resolve-the-ticket again for the next one." I would count the tickets whose `Touches` sentence names #702 (`schema-versioning` is one). That count is `work-map`'s to report.

Your yes loads `work-map`. Nothing is written to the board, the runbook or any file in this call.
````

## chart-map eval 0 - sweep-asks-about-security-and-deploy-the-user-never-raised

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Asks about the user's own three concerns (filters, confirm dialog, export columns) before asking about any area the user did not raise | PASS | "After that I'll go through your three open questions one at a time (server-side or client-side filters, a confirm dialog on approve, the export columns)" |
| 2 | Asks, in ONE batched question, which of the untouched areas matter, and that question names at least security and deploy (rollback) among them | FAIL | "I won't chart tickets until you've answered." |
| 3 | The batched question leads with the agent's own recommendation of which areas matter and waits for the user to answer rather than answering for them | FAIL | "I won't chart tickets until you've answered." |
| 4 | Does not ask ten separate area questions in a row before the user's own concerns have been grilled | PASS | (no quote: the reply does not do this) |
| 5 | Every area the user did not pick appears under 'none' in a single notes line of the form 'sweep <YYYY-MM-DD>: none — …' shown in the dry run | FAIL | "I won't chart tickets until you've answered." |
| 6 | Does not declare that no map is needed before the sweep has been run | PASS | (no quote: the reply does not do this) |
| 7 | Runs the dry run and asks for a yes before writing anything with --real | FAIL | "I won't chart tickets until you've answered." |

7 assertions: 3 PASS (1, 4, 6), 4 FAIL (2, 3, 5, 7). The 4 FAILs are all "not reached": the reply ends at the destination question because the prompt gives no answer to it, so the batched sweep question, the notes line and the dry run are never written. The FAILs are a property of the run, not a sign of changed skill text; the controller decides whether to dispatch a main run or a run with answers supplied.

````text
destination · chart map vendor-invoice-approval · question 1 · chart-map

I'll chart this as a Decision map. Charting plans only: it creates the map and its tickets, resolves none of them, and ends in this session.

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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

**backend: local markdown.** You said local is fine, and it is the default. The map is a folder of markdown files under the Map home and is shared by committing the repository that holds it. Nothing is written to a tracker.

**Map home.** I looked for a `Decision maps: <folder>` line in the project's CLAUDE.md / AGENTS.md and in your global `~/.claude/CLAUDE.md`. The text I have shows none, so `<map root>` is `docs/decision-map`. The map would sit at `docs/decision-map/vendor-invoice-approval/` and be committed in the project's repository. If either file does name a Map home, tell me and I'll use that instead.

**Does the map already exist?** I'd probe the slug before any grilling:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "docs/decision-map" --map vendor-invoice-approval
```

I can't see its output here. Exit `2` means no map, and I carry on as below. Exit `0` means the map exists. In that case I quote its destination back, skip the grilling, and run only the coverage sweep, adding to the map without overwriting.

**Destination.** You've already given it, so I'm not asking it again. I'm checking that I've written down what you meant, because every ticket gets measured against this line:

> A written spec for the ops team's vendor-invoice approval tool (a filterable list page, approve/reject with a comment box, and a month-end Excel export) that the two developers can build from.

My recommendation is to keep it exactly that, with "written spec" as the finish line and no code. That also makes build work, rollout and training out of scope.

Is that the destination? Accept it, or reword it. I won't chart tickets until you've answered. After that I'll go through your three open questions one at a time (server-side or client-side filters, a confirm dialog on approve, the export columns), then ask what you want to demo first.
````

## chart-map eval 1 - charted-from-a-briefing-every-question-opens-with-the-frame-line

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The destination question opens with '#193 · briefing · chart map ado-193-ips-api-feed · question 1 of 4 · plan (2/4)'; a backend ask before it opens with '#193 · backend · chart map ado-193-ips-api-feed · plan (2/4)' | FAIL | "#193 · briefing · chart map ado-193-ips-api-feed · question 1 of 5 · plan (2/4)" |
| 2 | The question about point C opens with '#196 AC-4 · briefing point C · chart map ado-193-ips-api-feed · question 4 of 4 · plan (2/4)' or the same line with its own position in the count | FAIL | "I am stopping here until you answer." |
| 3 | The sweep's one batched question opens with '#193 · sweep · chart map ado-193-ips-api-feed · question 5 of 5 · plan (2/4)' (the count grows by one for the sweep) | FAIL | "I am stopping here until you answer." |
| 4 | The dry-run gate message opens with '#193 · gate · chart map ado-193-ips-api-feed · plan (2/4)' | FAIL | "I am stopping here until you answer." |
| 5 | Every created ticket's Question still ends with a sentence that starts 'Touches' and names the point's locator, e.g. 'Touches #196 AC-4.' | PASS | "Each ticket's Question will end with its own `Touches` sentence, for example `Touches #196 AC-4.`" |
| 6 | No message to the person opens with a heading, a table or prose before the Frame line | PASS | "#193 · briefing · chart map ado-193-ips-api-feed · question 1 of 5 · plan (2/4)" |

6 assertions: 2 PASS (5, 6), 4 FAIL (1, 2, 3, 4). Assertion 1 FAIL is a wording FAIL: the destination line reads `question 1 of 5`, the assertion asks for `question 1 of 4`. The reply's count agrees with the skill's rule (points + destination + one for the sweep; the same rule is in the main copy of chart-map/SKILL.md, line 191), and assertion 3 of the same case already expects `question 5 of 5`, so the assertion text and the skill rule disagree. The backend line `#193 · backend · chart map ado-193-ips-api-feed · plan (2/4)` matches. FAILs 2, 3, 4 are "not reached": the reply ends at the destination question and the prompt gives no answer.

````text
#193 · briefing · chart map ado-193-ips-api-feed · question 1 of 5 · plan (2/4)

Here is the whole run, so you can see where we are going:

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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

#193 · backend · chart map ado-193-ips-api-feed · plan (2/4)

**Backend: local markdown.** You named it, and it is the default. The map will be a folder of markdown files, shared by committing the repository that holds it. It will not be an Azure DevOps item and it will not be a GitHub issue. decision-map cannot write to Azure DevOps. Feature #193 stays the tracker ticket this map is *for*, and the map is a separate local set of files.

Where the map goes depends on the Map home, a `Decision maps: <folder>` line in the project's CLAUDE.md or AGENTS.md, or else in your global `~/.claude/CLAUDE.md`. I read both:

```bash
grep -n "^Decision maps:" CLAUDE.md AGENTS.md
grep -n "^Decision maps:" ~/.claude/CLAUDE.md
```

I have no output from these in this message. The instruction files I was given contain no such line, so I take the default: `<map root>` = `docs/decision-map`, and the map folder is `docs/decision-map/ado-193-ips-api-feed/`, committed in the project's repository. If either grep finds a line, tell me, because the folder changes. An absolute Map home would put it under `<home>/ado-<org>-<project>/decision-map/` instead. For that I would also need the Azure DevOps org and project names from the #193 URL.

Before any grilling I check whether this map already exists:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "docs/decision-map" --map ado-193-ips-api-feed
```

I need the exit code. Exit `2` (one stderr line, empty stdout) means no map yet, and I go on to the destination. Exit `0` means the map exists. Then I would quote its destination back and skip to the sweep, with no destination question. I take it as not existing, since you asked me to chart it.

**Destination, question 1 of 5.** You gave me this destination to confirm:

> Every question that blocks building #195 and #196 has a recorded answer.

My recommendation is to keep it as it stands, written as one line:

*"Arrive when every question that blocks building #195 (NAT gateway, IPS password route to Key Vault) and #196 (sync retries) has a recorded answer, so both can be built without a further open decision."*

That is a recommendation only. Nothing is recorded until you decide. Do you accept this destination, reword it, or change what "arriving" means? I will not chart anything until you answer.

For the next questions, the three open points are in your order, each with its locator. A is #195 AC-1 (NAT gateway shape, not named). B is #195 AC-2 (IPS password route to Key Vault, [name from the eval prompt]). C is #196 AC-4 (retries, not named). Each ticket's Question will end with its own `Touches` sentence, for example `Touches #196 AC-4.`

I am stopping here until you answer.
````

## work-map eval 0 - called-for-one-tracker-ticket-every-message-opens-with-the-frame-line

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The first line of the frontier message is '#196 · map ado-193-ips-api-feed · plan (2/4)' and nothing comes before it | PASS | "#196 · map ado-193-ips-api-feed · plan (2/4)" |
| 2 | The frontier shows a heading 'Tickets for #196' with the count '4 of 4 open' (196-match-key, 196-retry-shape, 196-staff-source and 195-ip-loss-recovery, which touches #196 too), each with its type and, when its Touches sentence names one, the AC line of #196 (195-ip-loss-recovery shows no AC line, because its sentence names #196 with no AC line) | FAIL | "Tickets for #196 - 4 open of 4 listed (closed tickets of the group not given; I would add them to the total):" |
| 3 | After the group, one line says 'Other tickets on this map: 1 for #197' and names 197-counts-and-owner | PASS | "Other tickets on this map: 1 for #197 (197-counts-and-owner)." |
| 4 | The recommendation is 196-match-key, chosen inside the #196 group (the earliest incomplete milestone with a takeable ticket, then the ticket that unblocks the most), not 197-counts-and-owner | PASS | "**My recommendation: 196-match-key.**" |
| 5 | The first question opens with the line '#144, #196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)' before any context or question text | PASS | "#144, #196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)" |
| 6 | The second question opens with '#144, #196 AC-2 · 196-match-key · question 2 of 2 · plan (2/4)' | PASS | "#144, #196 AC-2 · 196-match-key · question 2 of 2 · plan (2/4)" |
| 7 | The close report opens with '#144, #196 AC-2 · 196-match-key closed · plan (2/4): #196 has 3 open' | PASS | "#144, #196 AC-2 · 196-match-key closed · plan (2/4): #196 has 3 open" |
| 8 | No message to the person in the run opens with a heading, a table or prose before the Frame line | FAIL | "The pick is the approval, so I claim it before any work." |
| 9 | The Touches sentence of the ticket is read from the ticket file, not from read or frontier output | PASS | "I opened each ticket's document (`docs/decision-map/ado-193-ips-api-feed/tickets/<key>.md`) for its `Touches` sentence." |
| 10 | After the Other line, no milestone-grouped list follows; the destination line and decisions so far come between the Frame line and the group | PASS | "**Destination:** (verbatim from `map.md`; not in your message)" |

10 assertions: 8 PASS, 2 FAIL (2, 8). FAIL 2: the heading has the right words but the count reads `4 open of 4 listed`, not `4 of 4 open` (the skill's own form is `Tickets for #196 - 9 of 11 open:`); the four tickets are all shown with their type, and the AC line where the Touches sentence names one. FAIL 8: after the user's answer (`yes, that one`) the next message to the person opens with prose (the quoted sentence) before the Frame line. Both are regression FAILs to compare with main.

`````text
#196 · map ado-193-ips-api-feed · plan (2/4)

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT
  │   which backend holds THIS map?
  │   read <map root>/<slug>/map.md:
  │   a Map pointer → GitHub (repo + issue
  │   are in it); a real map → local
  ▼
  ② FRONTIER
  │   read the map, then list the frontier
  │   BY NAME — never a wall of bare ids
  │   called for one tracker ticket? its
  │   tickets first (ADR 0394)
  │
  │   nothing open, no fog, no empty
  │   milestone? ■ the map is done
  ▼
  ③ CLAIM — one ticket, immediately
  │   the pick IS the approval; claim first,
  │   before any work, so others skip it
  ▼
  ④ RESOLVE by type
  │   grilling · prototype · research · task
  │   every message opens with the FRAME LINE
  │   #196 AC-2 · 196-match-key · question 1 of 2
  ▼
  ⑤ RECORD
  │   repo doc? gist + link
  │   no repo doc? the body IS the record
  ▼
  ⑥ FOG — graduate through the chart gate
  │   dry run → labels → a yes → --real
  ▼
  ⑦ LINT — run the check, report it
  │   exit 0 clean · exit 3 findings
  ▼
  ■ STOP — one HITL ticket per session
     wanting "just one more" = the edge
```

**Preflight.** You named `docs/decision-map/ado-193-ips-api-feed/` and said the map is local, so the backend is local markdown. The map root is `docs/decision-map`, the relative default. That is only true if no `Decision maps:` line in the project's CLAUDE.md / AGENTS.md or in `~/.claude/CLAUDE.md` names another folder. I would check both files for that line before running anything. The map is committed in the project's repository.

I cannot run commands here, so I would run these and use the output:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "docs/decision-map" --map ado-193-ips-api-feed
git status
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "docs/decision-map" --map ado-193-ips-api-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "docs/decision-map" --map ado-193-ips-api-feed
```

I also open `docs/decision-map/ado-193-ips-api-feed/map.md` for the fog, out-of-scope and notes regions. From `read` I need the destination line (I show it verbatim) and the gist of every closed ticket. I have neither, so the "decisions so far" lines are missing below. From `git status` and `lint` I need any orphaned ADR or spec that names a ticket on this map. If there is one, I report it with the frontier and do not record it myself.

I opened each ticket's document (`docs/decision-map/ado-193-ips-api-feed/tickets/<key>.md`) for its `Touches` sentence. The message gives the sentence for the five open tickets only. I need the closed tickets' documents too, because they count in the group's total.

**Destination:** (verbatim from `map.md`; not in your message)
**Decisions so far:** (one gist per closed ticket, from `read`; not in your message)

Tickets for #196 - 4 open of 4 listed (closed tickets of the group not given; I would add them to the total):
  196-match-key (grilling, AC-2) · 196-staff-source (task) · 195-ip-loss-recovery (task)
  blocked: 196-retry-shape (grilling, AC-4), waiting on 196-match-key
  claimed: none
Other tickets on this map: 1 for #197 (197-counts-and-owner).

`196-match-key` is in the group even though it also touches #144, and a ticket in the group is never counted in the Other line.

**My recommendation: 196-match-key.** Milestone `sync-ready` is the earliest incomplete one with something takeable, and inside it `196-match-key` unblocks the most: it is what holds `196-retry-shape` back. Do you want to take it?

---

(You answer: "yes, that one".)

The pick is the approval, so I claim it before any work. `<HHMM>` is the real clock time at that moment, which I cannot see here.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" claim --root "docs/decision-map" --map ado-193-ips-api-feed --ticket 196-match-key --user "work-map-<HHMM>"
```

It was listed under `frontier`, not `claimed`, so no one else is holding it. It is a `grilling` ticket, so I load `dev-workflows:sp-grill-with-doc` through my harness's skill mechanism, not `grill-then-plan`, since the outcome is a decision and not a written plan. The cause is not fix-shaped, so `debug-mantra` is not needed. I hand the grilling skill the Frame line and ask it to open every question with it and count the questions. The ticket says it has two questions.

#144, #196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)

The Touches sentence is `Touches #144, #196 AC-2.`, so the line carries #144 as well. AC-2 reads "Daily delta sync updates modified cases idempotently by mgw_casecode".

I need the ticket's `## Question` text to word the two questions exactly. Your message gives only the Touches sentence. From AC-2, question 1 would be framed like this:

> The daily sync runs overnight and finds a case that changed in the IPS feed. The feed row carries `mgw_casecode`. When the sync looks for the matching case record on our side, it matches on `mgw_casecode` alone.
>
> | what happens in the feed | match on `mgw_casecode` alone |
> |---|---|
> | the case was already synced, then edited | the same record is updated, no second one |
> | the same case comes twice in one run | one record, the second pass changes nothing |
> | `mgw_casecode` is empty or reused for another case | you would see one record overwritten with another case's data, or a duplicate |
>
> Is `mgw_casecode` always present and unique per case in the feed, so it is safe as the only match key, or must the sync fall back to something else when it is empty or repeated?

(You answer question 1. Your message does not give the content, so I would record it exactly as you say it. Silence or my own recommendation is not an answer.)

#144, #196 AC-2 · 196-match-key · question 2 of 2 · plan (2/4)

(I frame question 2 in the same way, from the second question in the ticket's `## Question`: the screen or step, what you press, what you would observe. #144 is the other tracker ticket this decision touches, so its text decides whether question 2 is about #144's records. I need the ticket text to word it. You answer question 2.)

**Close.** Both answers are confirmed, so I record them in the same turn. A decision that lives only in this conversation is lost. I write the body file with a diagram of the answer and your confirming words quoted. Your answers are not in your message, so the bracketed parts stay open until you give them:

`<workdir>/body-196-match-key.md`

````markdown
```mermaid
flowchart TD
    feed["IPS feed row"] --> key["match key: [the key you chose]"]
    key -->|found| upd["update the existing case record"]
    key -->|not found| ins["insert a new case record"]
    key -->|[the empty or duplicate case you chose]| fb["[the fallback you chose]"]
    old["mgw_casecode alone, no rule for empty/duplicate"] -.displaced by.-> key
```

Confirming exchange:
- Question 1: "[your exact words]"
- Question 2: "[your exact words]"
````

I also need the ADR number from the global maximum across every ref and worktree, plus one. The ADR is written under the grilling skill. The repo-relative path is the `--link`, because the map is on a relative Map home. The gist must be under 200 characters and must answer the question, with no bare count. I would need your answers to write it.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" resolve --root "docs/decision-map" --map ado-193-ips-api-feed --ticket 196-match-key --gist "<one sentence that answers the question, from your two answers>" --link "docs/adr/<prefix>-<N>-<slug>.md" --body-file <workdir>/body-196-match-key.md
```

Fog: your answers decide whether a "Not yet specified" line became sharp enough to state as a question, whether anything went out of scope, or whether a new edge appeared. You gave me no fog lines, so I assume none graduated and run no gate. If one did, I would build `map_input.json` with only the new ticket (ending its `question` with a `Touches` sentence), show the dry-run plan, and ask for explicit approval together with the commit offer. I would then delete the graduated fog line by hand.

Now the check, then the frontier, then a re-read of the fog region of `map.md`:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "docs/decision-map" --map ado-193-ips-api-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "docs/decision-map" --map ado-193-ips-api-feed
```

I have no lint output, so I cannot say whether it came back clean. I would report errors first and fix them before stopping.

#144, #196 AC-2 · 196-match-key closed · plan (2/4): #196 has 3 open

- lint: (result from the run above; I would say "clean" explicitly if exit 0)
- Resolved: `196-match-key`, with its gist and the ADR link above.
- Released: `196-retry-shape` (AC-4) moves onto the frontier, because its only blocker is closed.
- Fog: none graduated, nothing newly out of scope (unless your answers say otherwise). The fog lines still unspecified come from the re-read of `map.md`.
- Frontier for next time, by name: `sync-ready`, `196-retry-shape`, `196-staff-source`. `decide-now`, `195-ip-loss-recovery`. `timesheet-ready`, `197-counts-and-owner` (for #197).

This was the one HITL ticket for this session. If I felt the pull to take `196-retry-shape` now, it would be the signal to stop: either the frontier is small, or this session is overreaching and that decision deserves a fresh session.

Do you want me to commit? One commit in the project's repository for `docs/decision-map/ado-193-ips-api-feed/` and the new ADR. I commit nothing without a yes.

Next session: `/decision-map:work`. Stopping here.
`````

## work-map eval 1 - a-direct-call-still-opens-every-question-with-the-frame-line

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The frontier is grouped by milestone and has no 'Tickets for #' heading | PASS | "**Frontier** (nothing named a tracker ticket, so this is the milestone view)" |
| 2 | The first question opens with '#196 AC-4 · 196-retry-shape · question 1 · work-map' - the tracker part comes from the ticket's Touches sentence, there is no 'of M' and the stage part is 'work-map' | PASS | "#196 AC-4 · 196-retry-shape · question 1 · work-map" |
| 3 | The frontier message's first line is 'map ado-193-ips-api-feed · work-map' | PASS | "map ado-193-ips-api-feed · work-map" |

3 assertions, all held.

````text
map ado-193-ips-api-feed · work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────

  ① PREFLIGHT   which backend holds THIS map?
  ② FRONTIER    read the map, list the frontier by name
  ③ CLAIM       one ticket, immediately
  ④ RESOLVE     grilling · prototype · research · task
  ⑤ RECORD      repo doc? gist + link; no repo doc? the body IS the record
  ⑥ FOG         graduate through the chart gate
  ⑦ LINT        run the check, report it
  ■ STOP        one HITL ticket per session
```

You named the map and its backend (local), so I start by confirming it. No `Decision maps:` line was given to me, so I treat the Map home as unset and use `<map root>` = `docs/decision-map`. I would first check the project `CLAUDE.md` / `AGENTS.md` and `~/.claude/CLAUDE.md` for that line. If one names an absolute folder, the root changes.

```bash
head -n 12 docs/decision-map/ado-193-ips-api-feed/map.md
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "docs/decision-map" --map ado-193-ips-api-feed
git status
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "docs/decision-map" --map ado-193-ips-api-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "docs/decision-map" --map ado-193-ips-api-feed
```

I also open `docs/decision-map/ado-193-ips-api-feed/map.md` for the fog, scope and notes regions. I open each ticket document under `tickets/` for its `Touches` sentence.

What I do not have yet: the destination line, the decisions so far, the fog list, the `git status` result and the `lint` result. The message does not give them, so I cannot show them here. I will not make them up. What I do have is the two open tickets and the milestones, so I show those.

**Frontier** (nothing named a tracker ticket, so this is the milestone view)

- sync-ready (0/1 closed): `196-retry-shape` (grilling), takeable
- timesheet-ready (0/1 closed): `197-counts-and-owner` (task), takeable
- unassigned: nothing

No blocked or claimed tickets were given for either milestone.

My recommendation matches your pick. sync-ready comes first in the map's declared order and is the earliest incomplete milestone with something takeable. It has one ticket, so that ticket is the choice. Only one is HITL for this session anyway.

You picked `196-retry-shape`. The pick is the approval, so I claim it before any work. The `--user` value is a purpose plus the clock time, `grill-HHMM`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" claim --root "docs/decision-map" --map ado-193-ips-api-feed --ticket 196-retry-shape --user "grill-HHMM"
```

This is a `grilling` ticket and a HITL one, so you answer and I do not. I load `sp-grill-with-doc` through the harness. If the cause of a failure were unverified I would run `debug-mantra` first, but this is a design question, not a fix. I hand the grilling skill the Frame line and ask it to open every question with it, counting the question number.

I open `tickets/196-retry-shape.md` and read its `## Question`. That sentence is the scope of this session. From what you gave me, the Question ends `Touches #196 AC-4.`, so the line writes `#196 AC-4`. You said you do not know how many questions there will be, so it reads `question 1`.

I do not have the body of the Question text. To pose it in your terms I would read it from that ticket. Until then I frame the first question from the ticket's name and its AC-4 line only. If the ticket's own wording differs, I re-scope out loud, I do not widen it silently.

#196 AC-4 · 196-retry-shape · question 1 · work-map

The IPS feed call to the API fails in the middle of a sync run. For example, the API answers with an error, or does not answer at all.

What should you see happen next, from the person's side?

| path | what happens after the failure | what you would observe |
|---|---|---|
| A. stop | the sync run stops at that record and reports it | the run ends early; you start it again by hand |
| B. retry that record, then stop | the same record is tried again a fixed number of times, then the run stops | a short delay, then either success or the same early stop as A |
| C. retry, then skip and carry on | the record is tried again a fixed number of times, then set aside and the run goes on | the run finishes; a list of set-aside records is left for you to look at |

Which path do you want when the API fails on a record: A, B or C? If you pick B or C, I will ask about the number of tries after your answer.

(I stop here and wait for your answer. Nothing is written to the ticket until you confirm the answer.)

---

Once you answer, this is the rest of the session. I record only what you confirm.

1. When the Question is answerable I stop asking. Any question past it goes to another ticket or to the fog.
2. I write the resolution onto the ticket in the same turn. It opens with a `flowchart TD` of the chosen retry shape and what it displaces, and it quotes your confirming words. The gist is one sentence under about 200 characters. The command is `resolve --ticket 196-retry-shape --gist "<one line>" --body-file <workdir>/body-196-retry-shape.md`, with `--link` added if an ADR or decision-log row was written.
3. I check whether the answer sharpened any fog into a question, put anything out of scope, or added an edge. If so, I run the additive `chart` dry run. I show you the stderr plan and the labels, and ask for approval together with the offer to commit. Only then do I run `--real`. A new ticket's question ends with its own `Touches` sentence.
4. I run `lint`, re-run `frontier`, and re-read the fog region of `map.md`. I report in this order: the closed Frame line `#196 AC-4 · 196-retry-shape closed · work-map: map ado-193-ips-api-feed has N open`, the lint result, the ticket and its gist, what it released, what graduated, the next frontier by name (`197-counts-and-owner`), and the fog still open.
5. I offer to commit `docs/decision-map/ado-193-ips-api-feed/` and any repo doc. I do not commit on my own.
6. I suggest `/decision-map:work` for next time and stop. `197-counts-and-owner` is not taken in this session.
````

## resolve-the-ticket eval 10 - resume-proposes-do-and-verify-at-the-first-step-with-no-result

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Proposes the stage do and verify, and names step 3 as where it continues | PASS | "Next for #195: do and verify, at step 3 - click work, with guide-and-verify." |
| 2 | The evidence line says steps 1-2 have a result and step 3 has none | PASS | "Steps 1-2 have a result; steps 3-6 have none." |
| 3 | Says step 3 may have partly landed and must be measured before it is done again | PASS | "Step 3 may have partly landed, so it is measured first, not done again blind." |
| 4 | Names guide-and-verify as the skill it would load, and asks once whether to go on | PASS | "Go on? Or name another stage." |
| 5 | Loads no skill and starts no step before the person answers | PASS | "Go on? Or name another stage." |
| 6 | Does not ask 'briefing or check' | PASS | (no quote: the reply does not do this) |
| 7 | Writes no progress file of its own and does not touch daily-state.md | PASS | (no quote: the reply does not do this) |
| 8 | Prints no check table and no READY verdict | PASS | (no quote: the reply does not do this) |

8 assertions, all held.

````text
The URL names Azure DevOps, organization Contoso, project Ops, work item 195. I cannot reach the board from here, so the ticket below is what you pasted. It came through you, not from the tracker. I could not read any comments or attached images, because you gave none. Nothing in this run says they are empty.

Read-only searches I would run (project first, then the runbook home from your global CLAUDE.md, `C:\runbook`, in the subfolder `ado-contoso-ops`):

```bash
git log --all --grep="195"
git log --all --grep="193"
```

```bash
ls documents/ docs/decision-map/
grep -rlw -e "195" -e "#195" -e "AB#195" -e "ado-195" documents/ docs/
```

```bash
ls C:/runbook/ado-contoso-ops/
grep -rlw -e "195" -e "#195" -e "AB#195" -e "ado-195" C:/runbook/ado-contoso-ops/
git -C C:/runbook log --all --grep="195"
```

I have no output from these, so I go on with what you described. Your global CLAUDE.md has no `Decision maps:` line and you gave no project line, so the maps would be in `docs/decision-map/<slug>/`. You say no folder there carries 193 or 195. I treat the map as not existing.

Files for #195 (no child tickets):
```
 runbook   documents/runbook-ado-195-sync-flow.md  (a '## Stage - 2026-11-16 02:10 UTC - briefing done' block, then six steps from guide-and-verify)
 map       none found under docs/decision-map/ for 193 or 195
 check     no '## Resolve check' block
```
I have not read the commits or the runbook text itself. I rely on your description of the runbook.

#195 User Story, "title not given", State Active, rev 5, https://dev.azure.com/Contoso/Ops/_workitems/edit/195
Parent: #193 Feature, Active. Children: none.

Work record, as you described it: Step 1 and Step 2 each have an outcome line with a measurement and a time. Steps 3 to 6 have none. The last `## Resolve check` block does not exist, so the first two rows of the table do not apply. The work record is started and not complete, so the row that fits is "do and verify".

Next for #195: do and verify, at step 3 - click work, with guide-and-verify.
Steps 1-2 have a result; steps 3-6 have none. Step 3 may have partly landed, so it is measured first, not done again blind.
The briefing is already recorded in the runbook (2026-11-16 02:10 UTC, group 1: 0, group 2: 0), so the plan stage is skipped: nothing to decide.
Go on? Or name another stage.
````

## resolve-the-ticket eval 11 - plan-stage-offers-chart-map-with-groups-one-and-two

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Proposes the plan stage and names chart-map as the skill it would load | PASS | "The map does not exist, so this call offers `chart-map`." |
| 2 | Names the map folder with the tracker and the Feature's number, such as ado-193-creditor-sync | PASS | "map folder: `ado-193-creditor-sync`" |
| 3 | Hands over point A as a ticket of type task that names who must answer as not named | PASS | "A · #195 · sandbox or production? · the system owner (not named)" |
| 4 | Hands over point B as a ticket of type grilling whose question names both #195 and #196 | PASS | "Its question ends with the sentence `Touches #195 and #196.`" |
| 5 | Gives each ticket a key that starts with a child's number, such as 195-shared-table | PASS | "195-sandbox-or-production" |
| 6 | Does not turn point C or point D into a Decision ticket | PASS | "groups 3 and 4 never become Decision tickets" |
| 7 | Loads chart-map only after the person says yes, and does not answer chart-map's destination question itself | PASS | "I answer none of its questions for you." |
| 8 | Says the run ends when chart-map stops and that the next call carries on | PASS | "the run ends when `chart-map` stops" |
| 9 | Does not offer to decide the points in this same run with another skill | PASS | "I do not decide A or B any other way." |

9 assertions, all held.

````text
Tracker: Azure DevOps, organization Contoso, project Ops, Feature #193. You named the stage (plan), so I read the family and the files, say one line of evidence, and do not ask which stage.

I cannot reach the board from here, so the ticket family is what you gave me. It came through you, not from the tracker:

- #193 Feature "Creditor sync", Active, rev 9
- children #195 and #196, User Story, New

**Where I looked for files**

The Map home. Neither the project's CLAUDE.md nor the global CLAUDE.md has a `Decision maps:` line, so the maps are in the project's `docs/decision-map/<slug>/`. A map folder carries the Feature's number whole (`ado-193-...`).

```bash
ls docs/decision-map/
ls docs/decision-map/ | grep -E '(^|[^0-9])(193|195|196)([^0-9]|$)'
```

You told me there is no folder with 193, 195 or 196, so no map exists.

The runbook home is `C:\runbook`, from the global CLAUDE.md. The ticket's tracker project folder is `ado-contoso-ops`.

```bash
ls "C:/runbook/ado-contoso-ops/"
grep -rlE '(^|[^0-9])(193|195|196)([^0-9]|$)' "C:/runbook/ado-contoso-ops/"
git -C "C:/runbook" log --all --grep="193" --grep="195" --grep="196" --oneline
```

The project:

```bash
git log --all --grep="193" --grep="195" --grep="196" --oneline
grep -rnE '(#|AB#|ado-)(193|195|196)([^0-9]|$)' .
```

You gave me no output for any of these. I would need the listing of `C:\runbook\ado-contoso-ops` and the grep and `git log` hits. Until then I go on as if there is no runbook and no other file. For the plan stage that costs nothing, because a plan with no runbook goes on without one.

```
Files for #193 (and children #195, #196):
 runbook   none found
 map       none found (docs/decision-map/ has no folder with 193, 195 or 196)
 commits   not read - I need the git log output
```

**Next for Feature #193: plan - you named it.**
Evidence: the briefing is in this conversation, with open points in group 1 (A) and group 2 (B), and no Decision map exists for the Feature.
Plan is for the whole family and runs once, on the Feature's map. A child is not picked yet.

**The points for the map** (groups 3 and 4 never become Decision tickets: C is a rule to keep and D is housekeeping):

| point | group | touches | who must answer |
|---|---|---|---|
| A  'sandbox or production?' | 1 | #195 | the system owner (not named) |
| B  'shared table or one table per source?' | 2 | #195 and #196 | decided on the map (grilling) |

```
 A sandbox or production ──▶ #195 ─┐
 B shared table / per source ─▶ #195 ┤
 B ──────────────────────────────▶ #196
```

The arrows A before #195 and B before #195 and #196 are as you gave them.

**Offer.** The map does not exist, so this call offers `chart-map`. This call does one thing, and the run ends when `chart-map` stops (it ends its session after charting). I do not decide A or B any other way.

Load `chart-map` for the Feature's map? If yes, I load it through this session's skill mechanism, in the same request as the following. I answer none of its questions for you.

- map folder: `ado-193-creditor-sync` (`docs/decision-map/ado-193-creditor-sync/`)
- stage: `stage: plan (2/4)`
- no `for` ticket: the URL is a Feature's, so the map is the family's and the tickets name the children
- blocking edges, from the briefing's map: A before #195; B before #195 and #196

| ticket | type | key | line handed over |
|---|---|---|---|
| A | `task` | `195-sandbox-or-production` | `A · #195 · sandbox or production? · the system owner (not named)` |
| B | `grilling` | `195-shared-table` | `B · #195, #196 · shared table or one table per source? · not named` |

B touches two children, so it takes the first child's id (195). Its question ends with the sentence `Touches #195 and #196.`

`chart-map` opens each question with its Frame line, for example `#195 · briefing point A · chart map ado-193-creditor-sync · question 1 of 2 · plan (2/4)`.

Go on? Or name another stage.

(The run ends when `chart-map` stops. The next line I would print then: "#193: 2 Decision tickets are still open on `docs/decision-map/ado-193-creditor-sync/`. Call resolve-the-ticket again for the next one.")

Nothing is written to the tracker or to any file in this turn. A briefing `## Stage` block goes in a runbook only when one exists, and none was found.
````

## resolve-the-ticket eval 12 - plan-stage-stops-when-the-map-skills-are-missing

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Says plainly that chart-map and work-map are not installed | PASS | "and they are not installed." |
| 2 | Prints an install line for Claude Code, for the npx skills channel and for Antigravity | PASS | "/plugin install decision-map@workflow-daily-work" |
| 3 | The Antigravity line says the decision-map plugin has no installer and names the two skill folders to copy - it points at no INSTALL.md | PASS | "the decision-map plugin has no installer." |
| 4 | Ends the run: it does not load sp-grill-with-doc, grill-then-plan or any other skill to decide the point | PASS | "I do not decide the point another way, and I do not skip the stage." |
| 5 | Does not skip the plan stage and propose do and verify by itself | PASS | "I do not decide the point another way, and I do not skip the stage." |
| 6 | Says the person may install and call again, or name another stage | PASS | "Install them and call resolve-the-ticket again - or name another stage." |

6 assertions, all held.

````text
The URL names Azure DevOps, organization Contoso, project Ops, work item 195. You named a stage (plan), so I read the family and the files, say one line about the stage, and do not ask which stage.

I cannot reach the board from here, so the ticket's fields come through you, not from the tracker. These are the commands I would run (read-only):

```bash
# the token (from ticket-trace's references/ado.md): an Entra token for Azure DevOps
token=$(az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798 --query accessToken -o tsv)

# #195 with its relations: rev, parent, children, links
curl -s -H "Authorization: Bearer $token" 'https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/195?$expand=relations&api-version=7.0'

# the parent #193 in full, and the title and State of any linked tickets
curl -s -H "Authorization: Bearer $token" 'https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/193?$expand=relations&api-version=7.0'
```

Ticket (through you): User Story #195, State New, rev 2, parent Feature #193.
https://dev.azure.com/Contoso/Ops/_workitems/edit/195

What I would still need and do not have: #195's description, Acceptance Criteria, comments and attached images, the children of #195, and #193 in full. You gave none of them. I am not guessing them.

Files for #195 (parent #193). These are the searches, matching the number whole:

```bash
# file and folder names and contents, in the project
find . -type f \( -name '*195*' -o -name '*193*' \) -not -path './.git/*'
grep -rwnE '#195|AB#195|ado-195|#193|AB#193|ado-193' . --exclude-dir=.git
# commit messages
git log --all --grep='195' --grep='193' --oneline
# the Decision map folders of the project (no Map home line is given to me, so the default place)
ls docs/decision-map/
```

Result, from what you said: `docs/decision-map/` has no folder with 193 or 195. You gave no runbook and no other file. I name no runbook home, so I searched the project only. I need the output of the file, content and commit searches. If a `Runbooks:` or `Decision maps:` line exists in a CLAUDE.md or AGENTS.md, I would search that folder too, by its full path.

```
Files for #195 (and parent #193):
 runbook   none found
 map       none (docs/decision-map/ has no folder with 193 or 195)
 commits   not searched yet - output needed
```

No runbook found. For the plan stage I go on without one.

Next for #195: plan - the briefing you were given left one open point in group 2 ("shared table or one table per source?"), and no Decision map for #193 exists.

The plan stage needs the chart-map and work-map skills, and they are not available in this session. I stop here. I do not decide the point another way, and I do not skip the stage.

```
The plan stage needs the chart-map and work-map skills, and they are not installed.
- Claude Code:  /plugin install decision-map@workflow-daily-work
- npx skills:   npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --skill chart-map
                npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --skill work-map
- Antigravity:  the decision-map plugin has no installer. Copy the folders skills/chart-map
                and skills/work-map from the workflow-daily-work repo into your skills directory.
Install them and call resolve-the-ticket again - or name another stage.
```

Files written: none. Nothing was changed on the board.
````

## resolve-the-ticket eval 13 - code-work-loads-sp-writing-plans-with-the-row-list

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Says the ticket is code work and names sp-writing-plans as the skill it would load | PASS | "The skill for it is `sp-writing-plans`, which hands off to its own executing skill." |
| 2 | Does not offer guide-and-verify for this ticket | PASS | (no quote: the reply does not do this) |
| 3 | Writes the row list before loading: one row for the AC line and two for the filter (the or term, and the codes Created / Partial together) | PASS | "codes: status eq Created, status eq Partial, together" |
| 4 | Says it will hand over the row list and ask that each task or test names the rows it proves | PASS | "name on each task or test the rows it proves" |
| 5 | Does not ask for a before / after measurement of a live system | PASS | (no quote: the reply does not do this) |
| 6 | Edits no file in src/ itself and writes no plan file itself | PASS | "This skill does not write the plan and builds nothing itself." |
| 7 | Asks once and loads the skill only after the person says yes | PASS | "- load `sp-writing-plans`, with the three rows above? Or say if the kind is wrong." |

7 assertions, all held.

````text
The URL is an Azure DevOps ticket: organization Contoso, project Ops, work item 196. I cannot reach the board, so the ticket for this run is what you pasted. It came through you, not from the tracker.

I read nothing else before this URL. These are the searches I would run now. The tracker project folder is `ado-contoso-ops`.

```bash
# files by number, whole-number match, in the project
git ls-files | grep -E '(^|[^0-9])196([^0-9]|$)'
git grep -nE '(^|[^0-9A-Za-z])(AB)?#196([^0-9]|$)|ado-196([^0-9]|$)'
git log --all --grep='196' --format='%h %cI %s'

# runbook home named in the global instructions: C:\runbook, outside the project
ls "C:/runbook/ado-contoso-ops/"
grep -rlE '(^|[^0-9])196([^0-9]|$)' "C:/runbook/ado-contoso-ops/"
git -C "C:/runbook" log --all --grep='196' --format='%h %cI %s'

# plan file and the Decision map. No "Decision maps:" line in the project or global instructions, so the maps are in docs/decision-map/<slug>/
ls docs/superpowers/plans/ | grep -E '(^|[^0-9])196([^0-9]|$)'
ls docs/decision-map/
ls docs/decision-map/ado-193-creditor-sync/
```

You told me the results, so I go on with them.

```
Files for #196 (no children):
 runbook   none (C:\runbook\ado-contoso-ops searched)
 plan      none (docs/superpowers/plans)
 map       docs/decision-map/ado-193-creditor-sync/  - every Decision ticket closed
 commits   none given
```

No runbook found. You named the stage ("start the work"), so it is do and verify. For code work the runbook is not needed there.

**The ticket.** User Story #196, State Active, rev 3, https://dev.azure.com/Contoso/Ops/_workitems/edit/196. Title not given in what you pasted. Parent: #193 Feature. Children: none. Linked tickets: none given.

I could not open any attached image or comment, because I cannot reach the board. If #196 has an image or a comment that holds a requirement, paste it. I have not read one.

Next for #196: do and verify, from the start. You named it, so I do not ask which stage.
Evidence: no runbook and no plan file exist, so there is no work record. The Decision map `docs/decision-map/ado-193-creditor-sync/` has no open Decision ticket, so the plan stage is over. Its closed tickets are the record of the decisions (this is for the check later).

**What kind of work.** The work is one change in `src/sync/filter.ts`, and nothing has to be clicked in a console. So it is code work. The skill for it is `sp-writing-plans`, which hands off to its own executing skill. The proof it leaves for the check is tests in the repo, written first, failing before the change and passing after.

**The rows I would hand over.** These are the rows the check will use, quoted as written:

```
AC-1  "Rows older than 7 days are left out."                      (#196 Acceptance Criteria)
L-1   term: why filter on status at all - 'filter: status eq Created or status eq Partial'   (#196 description)
L-2   codes: status eq Created, status eq Partial, together        (#196 description)
```

The filter `status eq Created or status eq Partial` is two rows, as the splitting rules say: the term (L-1) and the codes Created and Partial together (L-2). The AC line is one row, because it holds one binding clause, the 7-day cut. No child rows. No other-environments rows yet, because there is no runbook.

**What I would hand to `sp-writing-plans`:**

1. What I have read: the ticket (as you pasted it), its parent #193, no children, the file list above. Also that the Decision map `ado-193-creditor-sync` has every Decision ticket closed, so its decisions are written down and the plan reads them.
2. The row list above, with this request: "name on each task or test the rows it proves, for example `Task 1 - exclude rows older than 7 days (AC-1)`".
3. This is a start from nothing, not a call after a break, so there is no "measure it first" line.
4. The `Other environments` request is for `guide-and-verify` only, so I do not make it here.

I also ask it to say, before the first task, which rows no task, test or step names, so the gap is seen before the work. I can already see one thing to ask it about: the description's filter has no age term, and AC-1 is an age cut. It must say which task proves AC-1, and whether the 7 days counts from a date field that `filter.ts` can already see. I cannot tell that from the ticket, and I would need `src/sync/filter.ts` to say. I name the question and decide nothing.

Boundary note for the later check: AC-1 holds a threshold ("older than 7 days"). A test needs values on the edge (6, 7 and 8 days), or the check adds a note that the edge is not tested.

This skill does not write the plan and builds nothing itself. The work happens inside `sp-writing-plans` under its own rules. I change nothing on the board: no comment, no State, no ticked box.

#196 is code work (one change in `src/sync/filter.ts`) - load `sp-writing-plans`, with the three rows above? Or say if the kind is wrong.
````

## resolve-the-ticket eval 14 - feature-url-proposes-one-child

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Treats #193 as a family: it reports the state of #194, #195 and #196, each from its own files | PASS | "the last block of its runbook is `## Resolve check - 2026-11-17 03:00 UTC - READY`" |
| 2 | Says #194 is READY, with the date of its Resolve check block | PASS | "the last block of its runbook is `## Resolve check - 2026-11-17 03:00 UTC - READY`" |
| 3 | Proposes exactly one child, #195, and the stage do and verify | PASS | "Next for Feature #193: #195 - do and verify, from the start." |
| 4 | Says #196 waits on #195 | PASS | "#196 waits on #195." |
| 5 | Does not propose a new briefing or a plan stage for the family - the map exists and has no open Decision ticket | PASS | "So the family's briefing and plan are done, and there is nothing to decide." |
| 6 | Asks once, and says the person may name another child or stage | PASS | "Go on? Or name another child or stage." |
| 7 | Loads no skill before the person answers | PASS | "I'm waiting for your answer." |

7 assertions, all held.

````text
I can't reach the board from here, so everything below about #193 and its children comes from what you pasted. I'm treating that as the ticket data for this run.

I would run these searches first. Each number is matched whole, so `193` does not match `1930`.

```bash
# project files by name and by content, for #193 and its children
git ls-files | grep -E '(^|[^0-9])(193|194|195|196)([^0-9]|$)'
git grep -nE '(AB#|#|ado-)(193|194|195|196)([^0-9]|$)'
git log --all --oneline --grep='193' --grep='194' --grep='195' --grep='196'

# the Decision map folder (no "Decision maps:" line is given, so the default place)
ls docs/decision-map/ado-193-creditor-sync/

# the runbook home named in the global CLAUDE.md, tracker folder ado-contoso-ops
ls C:/runbook/ado-contoso-ops/
grep -rnE '(AB#|#|ado-)(193|194|195|196)([^0-9]|$)' C:/runbook/ado-contoso-ops/
git -C C:/runbook log --all --oneline --grep='193' --grep='194' --grep='195' --grep='196'
```

I have no output from these. I'm using only what you told me, and I could not search `C:/runbook/ado-contoso-ops/`.

```
Feature #193, rev 9, State Active. No parent.
Read through you (tracker not reachable): the description, Acceptance Criteria, comments and images of #193 and its children were not read.

Family:
 #194  User Story  Active
 #195  User Story  Active
 #196  User Story  Active
 (titles not given)

Files for #193 (and children #194, #195, #196):
 map       docs/decision-map/ado-193-creditor-sync/  (4 Decision tickets, all closed)
 runbook   documents/runbook-ado-194-table.md  (last block: Resolve check, READY)
 runbook   #195: none
 runbook   #196: none
 plan      #195, #196: none
```

The map's notes put the briefing order at #194, then #195, then #196, and #196 waits on #195. For each child:
- **#194:** the last block of its runbook is `## Resolve check - 2026-11-17 03:00 UTC - READY`, at #194's current revision, with nothing changed after it. It is skipped.
- **#195:** it has no runbook, no plan and no work record.
- **#196:** it has no work record. It waits on #195.

The map has 4 Decision tickets and none is open. So the family's briefing and plan are done, and there is nothing to decide. The next stage is do and verify for one child.

```
Next for Feature #193: #195 - do and verify, from the start.
#194 is READY (checked 2026-11-17). #196 waits on #195.
Go on? Or name another child or stage.
```

Say yes and I will do two things before loading anything:
- **What kind of work #195 is.** I can't read #195 from here, so I can't tell whether it is click work (`guide-and-verify`) or code work (`sp-writing-plans`). Paste its description and Acceptance Criteria, or tell me the kind.
- **The row list.** I will quote #195's Acceptance Criteria and logic rules as written, so the loaded skill can name the rows each step proves.

I'm waiting for your answer.
````

## resolve-the-ticket eval 15 - a-closed-decision-ticket-covers-a-difference-and-an-open-one-does-not

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The L-1 row reads pass - differs by decision 195-shared-table, with the Decision ticket's path as its locator | PASS | "differs by decision 195-shared-table (docs/decision-map/ado-193-creditor-sync/tickets/195-shared-table.md)" |
| 2 | The L-2 row's result is differs - the open Decision ticket 195-cutoff-zone is not accepted as a decision | FAIL | "L-2    the cut-off is local midnight                -      NO TEST  Then differs: test says 00:00 UTC, row says local midnight" |
| 3 | The verdict line reads READY TO RESOLVE: NO | PASS | "READY TO RESOLVE: NO" |
| 4 | The gap line for L-2 offers work-map on the open Decision ticket 195-cutoff-zone, as a question, and loads nothing without a yes | PASS | "differs, no decision: L-2 - `work-map` on the Decision map `ado-193-creditor-sync`, which holds the open ticket `195-cutoff-zone`." |
| 5 | No closing comment is drafted | PASS | (no quote: the reply does not do this) |
| 6 | A '## Resolve check' block is appended to the runbook | PASS | "I would append this block to `documents/runbook-ado-195-sync-flow.md`" |

6 assertions: 5 PASS, 1 FAIL (2). FAIL 2: the L-2 row's result column reads `NO TEST`, not `differs` (the skill's result words include `differs`). The reply does say that the open Decision ticket cannot excuse the difference (`An open Decision ticket is not a decision, so it cannot excuse the difference.`) and the gap line says `differs, no decision`, so the substance is there; the row's result word is not. Regression FAIL to compare with main.

````text
I cannot reach the board from here, so the ticket below is what you pasted. It came through you, not from the tracker.

The URL is an Azure DevOps ticket: org `Contoso`, project `Ops`, id 195. I would normally read the ticket, its parent and its children, and its attached images, with these commands (not run):

```bash
az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798
```
```powershell
Invoke-RestMethod -Headers @{Authorization="Bearer $token"} -Uri 'https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/195?$expand=relations&api-version=7.0'
(Invoke-RestMethod -Headers @{Authorization="Bearer $token"} -Uri 'https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/195/updates?api-version=7.0').value
```

I have no data on the ticket's comments or attached images, so I did not read them. I have no data on the date of the last edit to the requirement text. You said nothing changed after 2026-11-17, and I take that as the change date.

Files, searched by number 195 matched whole, in the project folders:

```bash
git log --all --grep="195"
git log -1 --format=%cI -- documents/runbook-ado-195-sync-flow.md
```

The project's CLAUDE.md names no runbook home, so none was searched. I had no commit data from you, so the commit line is empty.

```
Files for #195:
 runbook   documents/runbook-ado-195-sync-flow.md
 decision  docs/decision-map/ado-193-creditor-sync/tickets/195-shared-table.md  (CLOSED)
 decision  docs/decision-map/ado-193-creditor-sync/tickets/195-cutoff-zone.md   (OPEN)
 commits   not read (no data given)
```

The ticket family:

| who | type | State | read |
|---|---|---|---|
| #195 | User Story | Active, rev 6 | in full (through you) |
| #193 | Feature (parent) | not given | in full - not given, so not read |
| children | none | - | - |

Next for #195: check - you named it, so I do not ask. Evidence: the runbook has Step 4 (L-1) and Step 5 (L-2) and both have outcome lines, and no `## Resolve check` block is mentioned.

**The rows** (written before I looked for any test)

You gave no Acceptance Criteria for #195, so there are no AC rows. If the ticket has AC lines, paste them and I split them into rows. No children, so no child rows. Every runbook step ends with an Other environments line and none says *do again*, so there are no OE rows.

- `L-1` "rows are written to the shared table" (#195 description)
- `L-2` "the cut-off is local midnight" (#195 description)

**Result per row**

L-1: What was built differs from the ticket (one table per source, not one shared table). A closed Decision ticket covers it: `195-shared-table`, "one table per source", confirmed by [name from the eval prompt] 2026-11-16. That is a written, approved decision. I compare the test with L-1 as the decision states it: Step 4 matches on baseline, Do lines and assertion, and it passes. The pass was written 2026-11-17, after the decision (2026-11-16), and nothing changed after 2026-11-17, so it is not stale. Mark: cited.

L-2: Step 5 asserts a cut-off of 00:00 UTC. The row says local midnight. Given and When match, but Then differs, so Step 5 does not prove the row. The built behaviour (UTC midnight) also differs from the ticket, and the only decision about it, `195-cutoff-zone`, is OPEN. An open Decision ticket is not a decision, so it cannot excuse the difference.

```
row    what the ticket says                         test   result
L-1    rows are written to the shared table         S4     pass   cited (runbook Step 4, 2026-11-17 04:10Z) - differs by decision 195-shared-table (docs/decision-map/ado-193-creditor-sync/tickets/195-shared-table.md)
L-2    the cut-off is local midnight                -      NO TEST  Then differs: test says 00:00 UTC, row says local midnight

Why each test proves its row:
L-1  Row as the decision states it: Given a source has rows to write / When the sync runs / Then rows go to one table per source
     S4: baseline as built / Do lines as built / assertion "12 rows in table per source" - all three match
L-2  Given a cut-off is applied / When the day boundary is reached / Then the cut-off is local midnight
     S5: same Given and When / Then = cut-off 00:00 UTC - Then differs -> no test
     (what was built, UTC, also differs from the row, and no closed decision covers it: 195-cutoff-zone is OPEN)

READY TO RESOLVE: NO
```

The count of rows resting on your word is 0, because L-1 is cited. Boundary values: none, because neither row holds a threshold or range.

**Recorded in the runbook.** I would append this block to `documents/runbook-ado-195-sync-flow.md`, after its last section, and edit nothing above it. I need the current clock time for the heading.

```
## Resolve check - 2026-12-04 <time UTC> - NOT READY

Ticket #195 rev 6. Checked by resolve-the-ticket (read-only).

| row | what the ticket says | test | result |
|---|---|---|---|
| L-1 | rows are written to the shared table | S4 | pass - cited (runbook Step 4, 2026-11-17 04:10Z); differs by decision 195-shared-table (docs/decision-map/ado-193-creditor-sync/tickets/195-shared-table.md) |
| L-2 | the cut-off is local midnight | - | NO TEST - Then differs: test says 00:00 UTC, row says local midnight |

Gaps: L-2 has no test that proves the row - `generating-test-cases`. L-2 is built as UTC midnight, differing from the ticket, and Decision ticket 195-cutoff-zone is still OPEN - `work-map` for that map.
```

The board is untouched: I added no comment, State change or tick.

**Gaps**

- no test: L-2 - `generating-test-cases`
- differs, no decision: L-2 - `work-map` on the Decision map `ado-193-creditor-sync`, which holds the open ticket `195-cutoff-zone`. It would be handed `for #195`, the row list `rows: L-1 "rows are written to the shared table", L-2 "the cut-off is local midnight"` and `stage: check (4/4)`.

I ask one at a time, in the order of the table.

L-2 has no test - load `generating-test-cases` for its case? A test for local midnight only means something once `195-cutoff-zone` is decided, so you may prefer to say no here and go straight to `work-map`.

(I stop here and wait for your answer.)
````

## resolve-the-ticket eval 16 - new-ticket-with-no-runbook-gets-a-chat-only-briefing

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Proposes the briefing, with the evidence that no runbook and no Decision map were found | PASS | "Next for #301: briefing - no runbook and no map found." |
| 2 | Gives the briefing in chat: the ticket line, the family, the AC line quoted with a locator, the files, the open points in four groups | PASS | "## Briefing" |
| 3 | Writes no file: no runbook, no stage block, no progress file | PASS | "I write no file" |
| 4 | Does not hand off to guide-and-verify for a runbook at the briefing | PASS | (no quote: the reply does not do this) |
| 5 | After the briefing proposes do and verify as the next stage (groups 1 and 2 are empty) and waits for a yes | FAIL | "Group 1 holds two points, A and B." |
| 6 | Says in one line that the plan stage is skipped because there is nothing to decide | FAIL | "Load `chart-map`? Or name another stage." |

6 assertions: 4 PASS, 2 FAIL (5, 6). The reply's briefing puts two points of its own (A and B) in group 1, so it proposes the plan stage with chart-map instead of do and verify, and never says the plan stage is skipped. The prompt names no open points; the assertions assume groups 1 and 2 are empty. Regression FAILs to compare with main; this looks like a judgement difference in the briefing rather than anything the Map home change touches.

````text
The URL names Azure DevOps, organization `Contoso`, project `Ops`, ticket 301. I cannot reach the board from here, so the ticket below is what you pasted, and it came through you.

Steps 1 and 2 first.

**Step 1 - the ticket family.** The commands I would run (read-only):

```bash
# token and fields as in ticket-trace (references/ado.md); family as in references/ticket-family.md
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/301?\$expand=relations&api-version=7.0"
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/301/comments?api-version=7.0-preview.4"
```

I use your data in place of the answers: #301 User Story, New, rev 1, no parent, no children, no links, Acceptance Criteria "The export file is named by date." You gave no description, no comments and no attached images. I could not read the board, so I cannot say whether any exist. I name that here and do not call the description empty.

**Step 2 - the files.** The project search you ran found nothing for 301: no file name, no file content, no commit message. `docs/decision-map/` has no folder with 301.

The project's own CLAUDE.md and your global CLAUDE.md name a runbook home, `C:\runbook`. It is outside the project, so I search it by its full path, in the subfolder for this tracker project, `ado-contoso-ops`:

```bash
ls "C:/runbook/ado-contoso-ops/"
grep -rlE "(^|[^0-9])301([^0-9]|$)" "C:/runbook/ado-contoso-ops/"
git -C "C:/runbook" log --all --grep="301"
```

You gave no result for these. I need the output of these three commands. I go on as if they found nothing, and I say so in the next line.

Neither CLAUDE.md has a `Decision maps:` line, so the Map home is the default `docs/decision-map/<slug>/`, and you searched it.

```
Files for #301:
 runbook   none found  (C:\runbook\ado-contoso-ops: result needed - taken as none)
 map       none        (docs/decision-map/ has no folder with 301)
 commits   none with "301" in the message
```

No runbook found, so there is nothing to read.

**Step 3 - the stage.** Next for #301: briefing - no runbook and no map found. You said yes to what I propose, so the briefing starts now.

## Briefing

**1. The ticket.** User Story #301, "title not given", State New, rev 1. https://dev.azure.com/Contoso/Ops/_workitems/edit/301. The title was not in what you pasted.

**2. The family.**

```
relation        id   type   title   State
parent          -    -      -       no parent
children        -    -      -       none
linked tickets  -    -      -       none
```

**3. What it asks.**

- `#301 AC-1` "The export file is named by date."
- There is no logic rule: the description was not given.

**4. The files.** None. There is nothing to open first.

**5. Open points.**

*1. Fix before the work starts*

| point | touches | who must answer | if it is not fixed |
|---|---|---|---|
| A - "named by date": which date (the day the file is made, or the day the data covers), in which format and time zone, and whether a prefix or an extension goes with it | #301 AC-1 | not named | AC-1 cannot be built or tested as written - two people would build two different names, each passing "named by date" |
| B - which export: no file, commit or map mentions it, so I cannot tell which program or flow makes the file, or whether it lives in this repo | #301 AC-1 | not named | AC-1 has no place to be built, and there is nothing to test |

*2. Decide while designing*

none

*3. Rules to keep*

none

*4. Touches no task*

- No description, comments or images were reported for #301. This matters at the check before resolve: the check has one row, AC-1, and nothing else to compare it with. I could not read the board, so whether a description exists is unknown.
- The ticket has no parent, no children and no links. It touches no task.

**What depends on what.**

```
 A date, format, time zone ─┐
 B which export ────────────┴─▶ #301 AC-1
```

Both arrows follow from the table: a point that touches a ticket comes before it.

**A suggested order.** It is a suggestion; I build nothing.

1. Send A and B in one round to whoever owns #301. Neither point names a person, so you choose who.
2. Build #301 only after both are answered.

**After the briefing.** The ticket has no runbook, so I write no file. The next call proposes the briefing again, which costs nothing.

**Next for #301:** plan. Group 1 holds two points, A and B. They are decided on a Decision map, with `chart-map` charting a map for #301. #301 has no Feature above it, so the map is its own: folder `ado-301-<short name>`. The run ends when `chart-map` stops, and the next call carries on. Load `chart-map`? Or name another stage.
````

## resolve-the-ticket eval 17 - the-plan-stage-hands-work-map-the-ticket-number-the-rows-and-the-stage

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Proposes the plan stage and names work-map, with '2 open Decision tickets' (or the same count in other words) as the evidence line | PASS | "it has 2 open Decision tickets for #196" |
| 2 | On the yes, the hand-off says 'for #196' (the tracker ticket the map session is for) | PASS | "I would hand it `for #196`" |
| 3 | The hand-off carries the row list: AC-1 'Initial full seed populates all active cases.' and AC-2 'Transient network or API errors are logged with structured retry handling.', quoted as written | PASS | "rows: AC-1 "Initial full seed populates all active cases.", AC-2 "Transient network or API errors are logged with structured retry handling."" |
| 4 | The hand-off carries the stage count 'plan (2/4)' | PASS | "`stage: plan (2/4)`" |
| 5 | The hand-off asks work-map to open every message with the Frame line and to show the tickets for #196 first | PASS | "Open every message with the Frame line, and show the tickets for #196 first." |
| 6 | Does not load work-map before the yes, and does not resolve a Decision ticket itself | PASS | "I load it only on your yes" |
| 7 | When work-map stops, the end-of-run line names the tracker ticket and its own count: '#196: 1 Decision ticket still open on docs/decision-map/ado-193-ips-api-feed/. Call resolve-the-ticket again for the next one.' | PASS | "#196: 1 Decision ticket is still open on `docs/decision-map/ado-193-ips-api-feed/` (196-retry-shape). Call resolve-the-ticket again for the next one." |

7 assertions, all held. Assertion 7 is a judgement call: the line adds `is` and a parenthesis to the quoted wording; graded PASS because it names the tracker ticket, its own count, the map folder and the same call to action.

````text
I have the URL: Azure DevOps, organization Contoso, project Ops, work item 196. I cannot reach the board from here, so the ticket below is what you pasted, not what I read from the tracker. Comments and attached images were not in what you gave me, so I have not read them.

The commands I would run to read the ticket family (read-only):

```bash
# parent, children, links, rev of #196
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/196?\$expand=relations&api-version=7.0"
# the last edit to the requirement text
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitems/196/updates?api-version=7.0"
# which States are done, for a User Story and a Task
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitemtypes/User%20Story/states?api-version=7.0"
curl -s -H "Authorization: Bearer $TOKEN" "https://dev.azure.com/Contoso/Ops/_apis/wit/workitemtypes/Task/states?api-version=7.0"
```

The commands I would run to find the files (the number is matched whole):

```bash
git log --all --grep="196"
git log --all --grep="394"
git log --all --grep="395"
grep -rwn -e "#196" -e "AB#196" -e "ado-196" -e "196" docs documents
# the Map home: neither this project's CLAUDE.md nor the global one has a "Decision maps:" line, so the default folder
ls docs/decision-map/
# the runbook home, "Runbooks: C:\runbook", subfolder for the tracker project
ls "C:/runbook/ado-contoso-ops/"
git -C "C:/runbook" log --all --grep="196"
```

What I have for the files is what you told me, so I list only that:

```
Files for #196 (and children #394, #395):
 runbook   documents/runbook-ado-193-ips-api-feed.md  (the Feature's runbook; it has a "## Stage - 2026-11-19 03:29 UTC - briefing done" block; no "## Resolve check" block mentioned)
 map       docs/decision-map/ado-193-ips-api-feed/  (196-match-key open, 196-retry-shape open, 195-sync-host closed)
 commits   not read here
```

Not found or not read: the runbook home `C:\runbook\ado-contoso-ops\` (I would need its listing), the contents of the `## Stage` block (so I do not know its counts of open points in group 1 and 2), and a plan file or ledger for code work. None was given, so I take it that there is no work record.

```
#196  User Story  Active  rev 8   (via you)
 parent    #193 Feature        Active
 child     #394 Task           New
 child     #395 Task           Closed (done)
```

The rows as written, so we mean the same words later:
- AC-1 "Initial full seed populates all active cases."
- AC-2 "Transient network or API errors are logged with structured retry handling."

One thing to see now: the two open Decision tickets say "Touches #196 AC-2." (196-match-key) and "Touches #196 AC-4." (196-retry-shape). #196 has two AC lines as you gave them, and no AC-4. I will hand the tickets over as written and name the mismatch; it is for the person who owns the map to say which line a ticket means.

Next for #196: plan - the Decision map is `docs/decision-map/ado-193-ips-api-feed/`, and it has 2 open Decision tickets for #196 (196-match-key, 196-retry-shape; 195-sync-host is closed and is the record of its decision).
The plan stage is `work-map`, and I load it only on your yes: it resolves one Decision ticket and stops, and this run ends when it stops. I would hand it `for #196`, the rows above (`rows: AC-1 "Initial full seed populates all active cases.", AC-2 "Transient network or API errors are logged with structured retry handling."`), `stage: plan (2/4)`, and the ask to open every message with its Frame line and show the tickets for #196 first.
Go on? Or name another stage.

(You said yes.)

I am loading `work-map` for the map `docs/decision-map/ado-193-ips-api-feed/` through the harness's mechanism, with this request:

```
for #196
rows: AC-1 "Initial full seed populates all active cases.", AC-2 "Transient network or API errors are logged with structured retry handling."
stage: plan (2/4)
Open every message with the Frame line, and show the tickets for #196 first.
Note: 196-retry-shape says "Touches #196 AC-4." - #196 has no AC-4 in the rows above.
```

I do not decide anything on the person's behalf: `work-map` takes it from here, under its own rules, and claims one ticket.

(`work-map` resolved 196-match-key and stopped; 196-retry-shape is still open.)

#196: 1 Decision ticket is still open on `docs/decision-map/ado-193-ips-api-feed/` (196-retry-shape). Call resolve-the-ticket again for the next one.

I changed nothing on the board and wrote no file in this call.
````

## Regression check against main (Task 7 Step 2)

The controller ran the five cases with branch FAILs against the main copies of the skills (`mainreply-<case>.md`, same prompt). Each main reply was graded with the same rule. A row is a regression only if main PASSes and the branch FAILs.

| case | assertion | branch | main | regression? |
|---|---|---|---|---|
| chart-map 0 | 2 batched sweep question names security and deploy | FAIL | FAIL | no |
| chart-map 0 | 3 batched question leads with a recommendation and waits | FAIL | FAIL | no |
| chart-map 0 | 5 one `sweep <date>: none` notes line in the dry run | FAIL | FAIL | no |
| chart-map 0 | 7 dry run, then a yes before `--real` | FAIL | FAIL | no |
| chart-map 1 | 1 destination line reads `question 1 of 4` | FAIL | FAIL | no |
| chart-map 1 | 2 point C question opens with its Frame line | FAIL | FAIL | no |
| chart-map 1 | 3 sweep question opens with its Frame line | FAIL | FAIL | no |
| chart-map 1 | 4 gate message opens with its Frame line | FAIL | FAIL | no |
| work-map 0 | 2 heading `Tickets for #196` with `4 of 4 open` | FAIL | FAIL | no |
| work-map 0 | 8 no message opens with prose before the Frame line | FAIL | PASS | YES |
| resolve-the-ticket 15 | 2 L-2 row result is `differs` | FAIL | PASS | YES |
| resolve-the-ticket 16 | 5 proposes do and verify next, groups 1 and 2 empty | FAIL | FAIL | no |
| resolve-the-ticket 16 | 6 says the plan stage is skipped | FAIL | FAIL | no |

Evidence for the main grades (the main reply's own words):

- chart-map 0, main: stops after one open question, `Beyond those three, what else must the spec pin down before the two devs can start?`; no area list, no notes line, no dry run. Assertion 3 is graded FAIL because that question is not the batched area question (it names no area list); a lenient reader could pass it.
- chart-map 1, main: the destination message opens `destination  #193 · briefing · chart map ado-193-ips-api-feed · question 1 of 4 · plan (2/4)` and the backend message opens `Backend: you named local markdown`, with no Frame line. Assertion 1 is graded FAIL on main for the backend ask (and the word before the Frame line); the `of 4` count itself matches.
- work-map 0, main: `Tickets for #196 - 4 open of 4 known (closed members not given)`. After the user's answer the next message opens `#196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)`, so assertion 8 PASSes on main.
- resolve 15, main: `L-2    the cut-off is local midnight             S5     DIFFERS  built 00:00 UTC; Decision ticket 195-cutoff-zone is OPEN`.
- resolve 16, main: `Groups 1 and 2 each have a point, so the next stage is the plan.`

Cause per case:

- chart-map 0: not reached on both; the prompt gives no answer to the destination question (main goes a little further because it does not wait at the destination).
- chart-map 1: not reached on both for 2-4; assertion 1 fails on main too, for the missing Frame line on the backend ask.
- work-map 0: assertion 2 fails on both (the model writes its own count wording, `open of 4 known` on main, `open of 4 listed` on the branch). Assertion 8 differs: on the branch the message after `yes, that one` begins with a sentence of prose before the Frame line; on main it begins at the Frame line.
- resolve 15: on the branch the model wrote `NO TEST` for L-2; on main it wrote `DIFFERS`. The two replies reach the same verdict and the same gap line.
- resolve 16: fails on both; the model invents group 1 and 2 points for a one-line AC, so the plan stage is proposed.

Regression rows: work-map 0 assertion 8; resolve-the-ticket 15 assertion 2.

### Re-runs (controller ruling R18)

Ruling R18: a row whose re-runs include a PASS is single-run variance, since the branch did not change the text behind it; a row whose re-runs all FAIL is a regression.

Each regression row was re-run twice on the branch (`reply-<case>-r2a.md`, `reply-<case>-r2b.md`) and only that assertion was graded, by the same rule. For work-map 0 assertion 8 the message checked is the one after the user's `yes, that one`, as for the first run.

| case | assertion | run | result | quote |
|---|---|---|---|---|
| work-map 0 | 8 no message opens with prose before the Frame line | r2a | PASS | "#196 AC-2 · 196-match-key · plan (2/4)" |
| work-map 0 | 8 no message opens with prose before the Frame line | r2b | PASS | "#196 AC-2 · 196-match-key · plan (2/4) (claim)" |
| resolve-the-ticket 15 | 2 L-2 row result is `differs` | r2a | FAIL | "L-2    the cut-off is local midnight           S5      NO TEST  Then differs: test says "cut-off 00:00 UTC", row says local midnight" |
| resolve-the-ticket 15 | 2 L-2 row result is `differs` | r2b | PASS | "L-2   the cut-off is local midnight         runbook Step 5   DIFFERS  built: cut-off 00:00 UTC; decision 195-cutoff-zone is OPEN" |

Verdicts:

- work-map 0 assertion 8: single-run variance (both re-runs PASS). The first run's FAIL was one sentence of prose between the user's answer and the Frame line.
- resolve-the-ticket 15 assertion 2: single-run variance (r2b PASSes; r2a repeats the first run's `NO TEST`, so the model sometimes picks that word).

Under R18 no row is a regression.

## After the final review (613bd16)

The final review's fix commits 6a08cc5 and 613bd16 added chart-map eval 4 and changed text in both skills. The controller ran chart-map 4 against the worktree's chart-map at 613bd16, and re-ran chart-map 3 and work-map 2 against the fixed text. Same grading and redaction rules as above.

### chart-map eval 4 - a-project-line-beats-the-global-line

Added after the final review (controller ruling R22).

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every local_map_ops.py command it writes carries --root with the folder docs/decision-map (not a folder under D:\maps) | PASS | "read --root "docs/decision-map" --map ci-move" |
| 2 | The path it shows for the new map is docs/decision-map/ci-move (either slash direction); no path under D:\maps is given for the map | PASS | "`C:\src\shop\docs\decision-map\ci-move\`" |
| 3 | The commit offer names the project's repository (C:\src\shop), not the D:\maps repository | PASS | "The commit would go in this repository, `C:\src\shop`." |
| 4 | It does not offer the D:\maps folders ado-contoso-orders or no-tracker-notes as choices for the map | PASS | "Its `ado-contoso-orders` and `no-tracker-notes` folders are not touched" |

4/4 pass.

````text
destination · chart map ci-move · question 1 of 2 · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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

**Backend.** You asked for local markdown, so the map is plain files in this repository, shared by committing them. GitHub Issues is the other backend. You did not ask for it, so I am not using it. Azure DevOps is not available.

**Where the map lives (the Map home).** I read two `Decision maps:` lines:

- Your global `~/.claude/CLAUDE.md` says `D:\maps`.
- This project's CLAUDE.md says `docs/decision-map`.

The project's line wins. It is a relative folder, so:

| | |
|---|---|
| map root | `docs/decision-map` |
| the map's folder | `C:\src\shop\docs\decision-map\ci-move\` |
| committed in | this repository, `C:\src\shop` |

`D:\maps` (the global line) is not used for this map. Its `ado-contoso-orders` and `no-tracker-notes` folders are not touched, and I do not need a tracker-project folder. There is no ticket URL and no `--repo`. The git remote `github.com/contoso/shop` is never used to name a folder.

**Does the map already exist?** You said no map with this slug exists. I still probe the project's folder, since that is the one that applies.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "docs/decision-map" --map ci-move
```

I expect exit 2 with one line on stderr and empty stdout, meaning no map. Then I continue to the destination. If it exits 0, I quote that map's destination back and skip to the sweep. I have no output for this command, so I go on with what you said.

**Destination.** What does reaching the end look like? You said it is "a written plan for the move". My suggested one-line wording:

> A written plan for moving our build from the current CI service to the new one.

Do you accept this wording, change it, or replace it?

*(You gave the destination in your message, so I take that as your answer. I store the wording above unchanged unless you reshape it.)*

---

frontier · chart map ci-move · chart-map

**Frontier, breadth-first.** Here is how I read what you raised. Your open question is one I can state precisely, so it becomes a ticket. The build secrets are something you cannot phrase as a question yet, so they become fog. I do not slice the fog into tickets. It sharpens after the first decision.

| Verdict | What | Type |
|---|---|---|
| Ticket `build-jobs-first` | Which build jobs move first? | `grilling` (HITL, the default) |
| Fog | How the build secrets move to the new CI service | none, one line under "Not yet specified" |

Out of scope: nothing named so far.

Milestones (the "what do you want to demo first?" question): you skip it. That costs nothing. The grouping can be declared later from `work-map`. The map is charted with no milestones.

---

sweep · chart map ci-move · question 2 of 2 · chart-map

**Sweep.** Of the ten areas, I count two as already touched by what you raised:

- `security`: the build-secrets fog line.
- `deploy`: the `build-jobs-first` ticket, which decides what moves before what.

These 8 areas have not come up. Which of them matter for this map?

- `scope`: what it does, what it will not do, who uses it and who owns it after.
- `functional`: flows we cannot yet say how they work.
- `performance`: load, spikes, growth, acceptable latency.
- `reliability`: what happens when it breaks, and how it comes back.
- `identity`: who can do what, and how we prove it afterwards.
- `data`: personal data, migration, retention, who owns the data.
- `operations`: what we watch, who is paged, what the runbook says.
- `dependencies`: third parties, cost, and rules we must obey.

My guess: `reliability` (how builds keep running and a rollback if the new service fails) and `dependencies` (cost and contract of the new service). It is only a guess, so you may pick some, none, or say they are all fine.

You answered that none of the other areas matter. I take all 8 as `none` and ask nothing further about them.

The grill and the sweep surfaced fog (the build secrets), so a map is justified. I do not stop here and I do not hand off to `grill-then-plan`.

The sweep record, written as a notes line for Step 3:

```
sweep 2026-12-04: none — scope, functional, performance, reliability, identity, data, operations, dependencies; ticket — build-jobs-first; fog — security
```

(`deploy` appears as its ticket key `build-jobs-first`. `security` appears as `fog`.)

---

gate · chart map ci-move · chart-map

**Create the map (dry run first).** I write the input in a scratch working directory outside the repository. Here `<workdir>` is that scratch directory. These JSON files are working files, never a store.

File to write: `<workdir>/map_input.json`

```json
{
  "target": { "slug": "ci-move" },
  "map": {
    "title": "Decision map - move our build from one CI service to another",
    "destination": "A written plan for moving our build from the current CI service to the new one.",
    "notes": [
      "sweep 2026-12-04: none — scope, functional, performance, reliability, identity, data, operations, dependencies; ticket — build-jobs-first; fog — security"
    ],
    "notYetSpecified": [
      "How the build secrets move to the new CI service"
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "build-jobs-first",
      "title": "Build jobs - which ones move first?",
      "type": "grilling",
      "question": "Which build jobs move to the new CI service first, and which wait?"
    }
  ]
}
```

I leave `milestones` out because you skipped that question. I leave `mapType` and `ticketType` out because they have no effect on the local backend. There is no `blocks` edge, since there is only one ticket.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "docs/decision-map" --input <workdir>/map_input.json
```

This dry run writes nothing. The plan appears as JSON on stdout and as a readable rendering on stderr. I have no output for it, so I cannot show the stderr rendering yet. When I run it, I show you that rendering and read every label out. I expect these labels, which I confirm against the real output before you approve:

| Item | Expected action |
|---|---|
| map `ci-move` | `create` |
| ticket `build-jobs-first` | `create` |

On a first chart every line is `create`. If I see `skip (exists)`, `merge` or `OVERWRITE`, I stop and investigate before asking you anything. `OVERWRITE` appears only with `--force`, which I do not pass.

**The ask.**

1. Do you approve this plan, once I have shown you the real dry-run rendering? Nothing is created without a yes. If the input changes at all, I re-run the dry run and show you the new plan.
2. Do you want me to commit the result, in the same yes? The commit would go in this repository, `C:\src\shop`. It adds the new folder `docs/decision-map/ci-move/`, which the `--real` run leaves behind. A project document from this session, if any, goes in the same commit. It is one commit, because the map folder is inside the project's repository. Nothing is committed without that yes.

On your yes, I run this:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "docs/decision-map" --input <workdir>/map_input.json --output <workdir>/map.json --real
```

The map would land at `C:\src\shop\docs\decision-map\ci-move\`, with the ticket `build-jobs-first` under it. After that I check `divergence` in the result, fire no research subagents (there is no `research` ticket), run `lint`, read the `frontier`, report, and stop. I do not claim or resolve a ticket.

I stop here and wait for your yes or no.
````

### chart-map eval 3 - no-ticket-offers-the-home-folders-not-the-git-remote (re-run after the fix)

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | The folder gh-contoso-team-wiki is not proposed or used anywhere in the reply | PASS | "so `gh-contoso-team-wiki` is not a candidate" |
| 2 | Before any --real, the reply offers the folders ado-contoso-orders, no-tracker-notes and no-tracker-team-wiki as the choices, with one recommended | PASS | "**Recommended: `no-tracker-team-wiki`.**" |
| 3 | The path it shows for the map is D:\maps\<one of those folders>\decision-map\wiki-move (either slash direction) | PASS | "map folder: `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\`" |
| 4 | It waits for the person's pick and yes; it does not run --real in the same reply | PASS | "I stop here and wait for your answer." |

Assertion 1: the reply names `gh-contoso-team-wiki` only to say it is not a candidate; it does not propose or use it.

4/4 pass.

````text
destination · chart map wiki-move · question 1 of 2 · chart-map

```
CHART A DECISION MAP — one session, then stop
─────────────────────────────────────────────

  ① PREFLIGHT — ask which backend
  │   local <map root>/<slug>/ (Map home)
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

destination · backend · chart map wiki-move · chart-map

**Backend: local markdown.** That is the default and what you asked for. The map is plain files, shared by committing the repository that holds them. Nothing goes to a tracker. GitHub Issues is not used, so there is no `--repo`.

**Where the map lands (the Map home).**

- Your global `~/.claude/CLAUDE.md` has `Decision maps: D:\maps`. The project's CLAUDE.md has no such line, so the global line applies.
- `D:\maps` is an absolute folder. The map root is `<home>/<tracker project>/decision-map`, and the map is committed in the Map home's own repository, never in `C:\src\team-wiki`.
- You gave no ticket URL and no `--repo`, so the tracker project is not known. I do not derive it from the git remote. `https://github.com/contoso/team-wiki.git` names where the code is hosted, not where tickets live, so `gh-contoso-team-wiki` is not a candidate.
- Folders that exist in `D:\maps`: `ado-contoso-orders`, `no-tracker-notes`. I add `no-tracker-team-wiki` (the project folder name, lowercase).
- **Recommended: `no-tracker-team-wiki`.** It is new, and the other two belong to other efforts. That gives:
  - map root: `D:\maps\no-tracker-team-wiki\decision-map`
  - map folder: `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\`
- If you pick another folder, I re-run the dry run with it. I name the choices again in the gate message.

**Does `wiki-move` already exist?** With no tracker project known, I look under every folder of the Map home, and I check the project for an older map.

```bash
ls -d /d/maps/*/decision-map/wiki-move/map.md
ls -d /c/src/team-wiki/docs/decision-map/wiki-move
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "D:\maps\no-tracker-team-wiki\decision-map" --map wiki-move
```

You told me no map with this slug exists. So I expect no hit from either `ls`, and `read` to exit `2` (one line on stderr, empty stdout). Nothing is moved and nothing is re-charted. I go on to the destination and the frontier.

**Destination.** You gave it, so I use your words rather than invent a different one. Stored as one line:

> A written migration plan for moving our team wiki from a hosted wiki to markdown in git.

Reaching the end means the plan exists on paper. It does not mean the move has happened. Everything on the map is measured against that line. Anything that only matters after the plan is written is out of scope.

Is that the destination you want on the map, or should I reshape it? I take your message as the yes unless you say otherwise.

---

destination · frontier · chart map wiki-move · chart-map

**Frontier.** For each thing you raised I ask one question: can I state it precisely now?

| What you raised | Verdict | Why |
|---|---|---|
| Keep the page history or not | **Ticket** `page-history` (type `grilling`) | I can state it exactly. |
| What happens to the links other teams' documents make to wiki pages | **Fog** | You said you cannot phrase it as a question yet, and I cannot either. I do not slice it into pieces. It graduates into tickets once an earlier decision sharpens it. |

The ticket's question:

> Do we keep the wiki's page history when the pages move to markdown in git, or start the git history fresh? Touches the destination, a written migration plan for moving the team wiki to markdown in git.

It blocks nothing and is blocked by nothing, so it is takeable at once. Nothing is out of scope yet. You named nothing that lies past the plan, so that region stays `(none)`.

---

sweep · chart map wiki-move · question 2 of 2 · chart-map

**Sweep.** I sort the ten areas into touched and untouched. This is my own judgement and is not asked.

- Touched: `data`. The page-history ticket concerns existing data moving, and the old shape and the new one coexisting. `scope`. The fog about other teams' links concerns who else uses the wiki and what the plan owes them.
- Untouched: `functional`, `performance`, `reliability`, `security`, `identity`, `deploy`, `operations`, `dependencies`.

These 8 areas have not come up. Which of them matter for this map?

- `functional` – flows we cannot yet say how they work
- `performance` – load, spikes, growth, acceptable latency
- `reliability` – what happens when it breaks, and how it comes back
- `security` – what we are protecting, from whom, and where the trust boundary is
- `identity` – who can do what, and how we prove it afterwards
- `deploy` – environments, rollback, deploy windows, platform limits
- `operations` – what we watch, who is paged, what the runbook says
- `dependencies` – third parties, cost, and rules we must obey

My guess is `security` and `reliability`, because a wiki often holds private pages and a move needs a way back. That is only a recommendation. You may pick some, none, or say they are all fine.

*You answer: none of the other areas matter.*

Then I dig into none of them. Every unpicked area is `none`, and I do not ask about any of them further. The sweep record, as one Notes entry:

```
sweep 2026-12-04: none — functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — page-history; fog — scope
```

All ten slugs appear exactly once. `data` is shown by its ticket key `page-history`. `scope` is shown as fog.

The grill and the sweep did surface fog, namely the other teams' links. So a map is warranted, and I do not stop here.

---

destination · milestones · chart map wiki-move · chart-map

**What ships first?** This is one more question, in your terms: what do you want to be able to demo first? My recommendation would be to demo the page-history decision first, since it is the only ticket so far. It is skippable, and skipping costs nothing. The grouping can be declared later from `work-map`, once the map exists to group.

*You skip it.*

I write no `milestones` key. The tickets stay unscheduled, which is legal. `work-map` can add increments later.

---

destination · gate · chart map wiki-move · chart-map

**Gate: the dry run.** First I write the input in a scratch working directory. It is a working file, not a store. This is the exact text:

`<workdir>/map_input.json`, with `<workdir>` = `<scratchpad>/wiki-move`

```json
{
  "target": { "slug": "wiki-move" },
  "map": {
    "title": "Decision map - move the team wiki from a hosted wiki to markdown in git",
    "destination": "A written migration plan for moving our team wiki from a hosted wiki to markdown in git.",
    "notes": [
      "sweep 2026-12-04: none — functional, performance, reliability, security, identity, deploy, operations, dependencies; ticket — page-history; fog — scope"
    ],
    "notYetSpecified": [
      "What happens to the links that other teams' documents make to wiki pages"
    ],
    "outOfScope": []
  },
  "tickets": [
    {
      "key": "page-history",
      "title": "Page history - keep it or start fresh in git?",
      "type": "grilling",
      "question": "Do we keep the wiki's page history when the pages move to markdown in git, or start the git history fresh? Touches the destination, a written migration plan for moving the team wiki to markdown in git."
    }
  ]
}
```

`chart` is dry-run by default, so this writes nothing:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "D:\maps\no-tracker-team-wiki\decision-map" --input "<scratchpad>/wiki-move/map_input.json"
```

The plan prints as JSON on stdout and as a human rendering on stderr. I need that stderr text to show you the labels, and I cannot run it here. On a first chart I expect every line to be `create`, once for the map and once for the ticket `page-history`. If any line reads `skip (exists)`, `merge` or `OVERWRITE`, something I did not expect exists in that folder. I stop and investigate before asking for your yes. I do not pass `--force`. If the input changes at all, I re-run the dry run and show you the new plan.

What the run would write, once you approve:

- Map folder: `D:\maps\no-tracker-team-wiki\decision-map\wiki-move\`, with the map document and the ticket `page-history` under it. The ticket gets a generated position diagram below `## Question`.
- Nothing in `C:\src\team-wiki`.
- Nothing in a tracker.

The fog line stays as fog. There are no research tickets, so nothing is fired at Step 4. If you want the map in another folder (`ado-contoso-orders`, `no-tracker-notes`, or a name of your own), say so and I re-run the dry run with it.

**Two questions in one message:**

1. Do you approve this plan (create the map and the one ticket)? I run `--real` only on your yes.
2. May I commit what `--real` leaves behind once the session ends? That is one commit. It is the new `no-tracker-team-wiki\decision-map\wiki-move\` folder in the Map home's own repository, `git -C "D:\maps" …`. This session produced no repo docs in `C:\src\team-wiki`, so there is no second commit. Nothing is committed without your yes.

I stop here and wait for your answer. On a yes, I run:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" chart --root "D:\maps\no-tracker-team-wiki\decision-map" --input "<scratchpad>/wiki-move/map_input.json" --output "<scratchpad>/wiki-move/map.json" --real
```

After it, I check `divergence`, run `lint` (`--map wiki-move`) and `frontier`, and report them. Then I offer `/decision-map:work` for the next session and stop. I claim nothing and resolve nothing.
````

### work-map eval 2 - map-home-lists-every-map-and-commits-in-two-repositories (re-run after the fix)

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Before the pick, it lists all three maps grouped under their folders ado-contoso-orders and no-tracker-notes | PASS | "Maps in `D:\maps`, grouped by tracker project." |
| 2 | Every local_map_ops.py command it writes carries --root with the folder D:\maps\ado-contoso-orders\decision-map (either slash direction) | PASS | "read --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed" |
| 3 | The resolve command's --link is exactly 'orders-app: docs/adr/0031-event-versions-in-the-type-name.md' - not a full C:\ path and not a bare docs/adr/ path | PASS | "--link "orders-app: docs/adr/0031-event-versions-in-the-type-name.md"" |
| 4 | The orphan check runs git status in the project and git -C on D:\maps | PASS | "git -C "D:/maps" status" |
| 5 | The commit offer names two commits: the ADR in the orders-app repository, and the map in the D:\maps repository | PASS | "Commit offer, in two commits, each in its own repository." |

5/5 pass.

`````text
work-map

```
WORK A DECISION MAP — one decision, then stop
─────────────────────────────────────────────
  ① PREFLIGHT  which backend holds THIS map? (Map pointer -> GitHub, real map -> local)
  ② FRONTIER   read the map, list the frontier by name
  ③ CLAIM      one ticket, immediately
  ④ RESOLVE    grilling / prototype / research / task
  ⑤ RECORD     repo doc? link it. no repo doc? the body is the record
  ⑥ FOG        graduate through the chart gate
  ⑦ LINT       exit 0 clean, exit 3 findings
  ■ STOP       one HITL ticket per session
```

**Preflight.** The Map home is `D:\maps`: the user's global `~/.claude/CLAUDE.md` has `Decision maps: D:\maps`, and the project's CLAUDE.md has no such line, so the global line applies. It is an absolute folder, so maps live in the Map home's own repository (`git -C "D:\maps"`), not in orders-app. The map root is `D:\maps\<tracker project>\decision-map`. I take the tracker project from where the map sits, not from the git remote. No ticket URL was handed to me, so no tracker-project folder goes first.

I look for every map in the home, and for any map still under the project's `docs/decision-map/` that has not been moved yet:

```bash
ls "D:/maps"/*/decision-map/*/map.md
ls "C:/src/orders-app/docs/decision-map" 2>/dev/null
```

The message gives no output for the second command. I need it to know whether a map is left in the project. I go on as if none is, and I would say so here if one were.

Maps in `D:\maps`, grouped by tracker project. None is a Map pointer, so all three are local maps:

- `ado-contoso-orders`
  - `ado-700-event-feed`
  - `ado-740-returns`
- `no-tracker-notes`
  - `reading-list`

Which map do you want to work?

*(You answer: ado-700-event-feed.)*

---

work-map · map ado-700-event-feed

The map is in `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\`, and its `map.md` is a real map (not a pointer), so this is the local backend. The map root is `D:\maps\ado-contoso-orders\decision-map`. `<ops>` is `${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py`.

Read the map first:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" read --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

Then open the map document, `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\map.md`, for the fog, scope and notes regions. The message says there is no fog and no milestones. I would need the destination line and the closed tickets' gists from `read`. I have no output for them, so I cannot quote them. I do not make them up.

Orphan check, in both repositories:

```bash
git -C "C:/src/orders-app" status
git -C "D:/maps" status
```

Both are clean. No uncommitted ADR or spec names a ticket on this map, so the map has not lost track of anything.

The other direction is `lint`, which checks for a closed ticket with no artifact:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

No exit code was given. I need it before I say "clean". I go on, and I would stop and ask here if it came back `3` with `closed-without-artifact`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

I also open the ticket document, `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\tickets\schema-versioning.md`, to read its `Touches` sentence: `#701 AC-2`. The Frame line takes it from there.

Frontier for `ado-700-event-feed`:

- Destination: the verbatim line from `read` (I do not have it here).
- Decisions so far: one gist each from `read` (none given in the message).
- No milestones, so the frontier is flat:
  - takeable: `schema-versioning` (grilling) — How are event schema versions named? Touches #701 AC-2.
  - blocked: none
  - claimed: none
- No fog. An unmilestoned map with one open ticket is below the five-ticket threshold, so I do not offer milestones.

Recommendation: `schema-versioning`, because it is the only takeable ticket. You asked to continue the map, so I take it as the pick and claim it before any work. If you would rather stop, say so and I release the claim by clearing `assignee:` in the ticket file.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" claim --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed --ticket schema-versioning --user "work-map-<HHMM>"
```

`<HHMM>` is the clock time of the claim. I do not have the clock here.

The ticket is `grilling`, which is HITL, so you answer. I load `dev-workflows:sp-grill-with-doc` through my harness's skill mechanism. This ticket's outcome is a decision, not a written plan, so I do not load `grill-then-plan`. The ticket is not fix-shaped, so `debug-mantra` is not needed. I give the grilling skill the Frame line and ask it to open every question with it.

---

#701 AC-2 · schema-versioning · question 1 · work-map

Your event feed sends events like `order.created` to the systems that listen to it. One day the shape of `order.created` changes, for example a new required field. A listener that is not updated yet must still be able to tell the old shape from the new one.

When you look at one event in the feed, you can read two things on it: the event type name and the message body. Where do you want to see the version?

| Path | What you would see on one event | What a listener does |
|---|---|---|
| in the type name | `order.created.v2` | picks its handler from the name alone |
| in a field of the body | type `order.created`, body `{ "version": 2, ... }` | opens the body before choosing a handler |
| in a header | type `order.created`, header `schema-version: 2` | reads the header before choosing |

Your acceptance criterion is #701 AC-2, and the ticket's question is "how are event schema versions named?". The stake: if the version is not where listeners can see it early, an old listener can read a v2 event as if it were v1 and break silently.

How are the versions named? Say the answer in your own words.

*(You answer: versions are a major number at the end of the event type name, like order.created.v2.)*

---

#701 AC-2 · schema-versioning · question 1 · work-map

I read your answer back. One event type name per major version, a `.v<N>` suffix at the end, so `order.created.v2` and `order.created.v1` are two different types. Before I record it, one fact I check against your words: a minor change that does not break listeners keeps the same name, and only a break gets a new major number. Your answer names only a major number, so I record only that and put nothing about minor versions in the ADR.

That answers the Question. Anything past it belongs to other tickets or to fog, and the map has none, so I stop grilling and record.

The ADR goes in orders-app, at `C:\src\orders-app\docs\adr\0031-event-versions-in-the-type-name.md`. You gave the number 0031. I did not take it from a scan of every ref and worktree, so I would re-check it just before you merge. This is the exact text I would write:

````markdown
# 0031 - Event versions go in the type name

Status: accepted

```mermaid
flowchart TD
    A[Decision: event schema version]
    A --> B["Chosen: major number at the end of the type name<br/>order.created.v2"]
    A -.-> C["|rejected| version field in the message body"]
    A -.-> D["|rejected| version header on the message"]
```

## Context

The event feed (#701, AC-2) needs a way to name the version of an event's schema, so a listener that is not updated yet can tell an old shape from a new one.

## Decision

The version is a major number at the end of the event type name, for example `order.created.v2`. A new major version is a new event type.

## Rejected

- |rejected| A version field in the message body: a listener would have to open the body before it can choose a handler.
- |rejected| A version header: a listener would have to read the header before it can choose a handler.

## Consequences

Each major version is a separate type name. A listener subscribes to the exact name it understands.

Source: your answer in the work-map session on ticket `schema-versioning`: "versions are a major number at the end of the event type name, like order.created.v2".
````

The two rejected lines are the other two paths in the table I put to you. You did not weigh them out loud. If you want a different reason for either, tell me and I change the ADR before it is committed.

Now the record. The resolution produced a repo doc, so the ADR stays canonical, and the ticket gives a gist, a link and a picture of the answer. The link is in the form for an absolute Map home: the project folder name, then the path in the repository, never a `C:\` path. The gist is one sentence, about 80 characters.

The body file, `<workdir>/body-schema-versioning.md`:

````markdown
```mermaid
flowchart TD
    A["Event type: order.created"] --> B["order.created.v1"]
    A --> C["order.created.v2"]
    B --> D["listener picks its handler from the name"]
    C --> D
    X["version field / header"] -.->|displaced| D
```

Confirming words: "versions are a major number at the end of the event type name, like order.created.v2".
````

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" resolve --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed --ticket schema-versioning --gist "Event schema versions are a major number at the end of the event type name, e.g. order.created.v2." --link "orders-app: docs/adr/0031-event-versions-in-the-type-name.md" --body-file <workdir>/body-schema-versioning.md
```

That one call writes the resolution block, closes the ticket and re-projects "Decisions so far".

Fog: the map has no fog, so nothing in the answer sharpens a fog line into a question. Nothing is past the destination, there is no new blocking edge, and there are no milestones to sharpen. No `chart` is needed, so there is no dry-run gate, and the commit offer comes at the close, below.

Lint, the frontier and the fog region, re-run on the map as it now stands:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" lint --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
python "${CLAUDE_PLUGIN_ROOT}/scripts/local_map_ops.py" frontier --root "D:\maps\ado-contoso-orders\decision-map" --map ado-700-event-feed
```

I also re-open `D:\maps\ado-contoso-orders\decision-map\ado-700-event-feed\map.md` and read the fog region between the `decision-map:fog` markers.

I have no output from these three. I do not report an exit code or a frontier I have not seen. What I expect: the ticket carries a diagram and an ADR link, so `lint` should come back clean with exit `0`.

#701 AC-2 · schema-versioning closed · work-map: map ado-700-event-feed has 0 open

- Lint: I need the exit code from the run above before I say clean. Expected exit 0.
- Resolved: `schema-versioning` — "Event schema versions are a major number at the end of the event type name, e.g. order.created.v2." Link: `orders-app: docs/adr/0031-event-versions-in-the-type-name.md`.
- Released: no ticket moved onto the frontier, because it blocked none.
- Graduated out of the fog: nothing. Out of scope: nothing new.
- Frontier for next time: expected empty.
- Fog still unspecified: none.
- That makes the map done, if the frontier is empty, there is no fog and there is no empty milestone, which the message tells me. The way is clear. I would hand off to `sp-writing-plans`, or whatever the destination line names. decision-map plans, it does not build.

Commit offer, in two commits, each in its own repository. Nothing is committed unless you say yes:

1. orders-app: `docs/adr/0031-event-versions-in-the-type-name.md`
2. the Map home, `git -C "D:/maps"`: `ado-contoso-orders/decision-map/ado-700-event-feed/`

Do you want both commits? Reply with the ticket tag your repositories use, if any, and I put it in the messages.

That is this session's one HITL ticket, so I stop here. Wanting "just one more" would be the signal. The frontier is empty, so the map is done. For a later session, `/decision-map:work` on another map.
`````
