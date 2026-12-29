# workflow-daily-work

The glossary for this Claude Code plugin **marketplace** — the words its plugins, skills
and documents use, and what each one means *here*. Marketplace-wide terms come first;
per-plugin sections follow.

## Language

**Organization**:
An Azure DevOps organization, referenced everywhere by its **bare name** (e.g.
`Cartagena365`) — the single segment after `dev.azure.com/`. It is **not** a URL, and
**not** the Azure subscription or Entra tenant the account signs into (`az account show`
returns the latter, which is a different thing). Carried as `AZDO_ORG`.
_Avoid_: org URL, Azure subscription, tenant, account.

**Project**:
A project inside an Organization (e.g. `GlassHull`), referenced by name (exact casing).
A work item type is only valid relative to the project's **process** (Agile, Scrum,
Basic, CMMI). Carried as `AZDO_PROJECT`.
_Avoid_: team project, board, repo.

## Repo architecture terms

**Marketplace**:
The repo as a whole — a Claude Code plugin marketplace declared in
`.claude-plugin/marketplace.json`. It _lists_ plugins; it is not a plugin itself.
_Avoid_: repo (ambiguous), package.

**Front page**:
`README.md` at the marketplace root — the entry document for someone who has not used this
repo before. An **index**, not a catalogue: it names plugins, their entry commands and
their prerequisites and then links onward, and it never names or counts individual skills,
because those churn and this is the page nobody remembers to update (ADR 0090).
_Avoid_: landing page, overview, docs.

**Playbook**:
`PLAYBOOK.md` at the marketplace root — the map of the daily arc, one row per skill,
answering *what do I reach for now*. The maintained skill index, which is why the **Front
page** points here rather than restating it.
_Avoid_: README, index, guide.

**Plugin**:
A self-contained unit a colleague installs (e.g. `ado-backlog`), defined by its own
`.claude-plugin/plugin.json`. Bundles skills, commands, scripts, and references.

**Skill**:
A single reusable capability under `skills/<name>/SKILL.md`, model-invoked by its
`description` triggers. One pipeline step = one skill.
_Avoid_: command (a command is a thin user-typed entry point, not the capability).

**Command**:
A user-typed `/ado-backlog:<name>` entry point under `commands/<name>.md`; a thin
wrapper that hands off to a skill. Not where logic lives.

**Install channel**:
One of the two supported ways a colleague gets these skills onto their machine. The
**plugin channel** is `/plugin install <plugin>@workflow-daily-work`, which installs a
whole Plugin — skills, commands and hooks — and updates as a managed bundle. The **npx
channel** is `npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work`, the
skills.sh CLI, which installs individual Skills as files the user owns and may edit, and
carries no commands and no hooks. Neither is a fallback for the other; each has a
different unit and a different owner of the installed files.
_Avoid_: install method, install path (that is a filesystem location).

**Generated tree**:
`skills/` at the marketplace root — one directory per Skill, produced by the generator
from the sources under `plugins/*/skills/` and **never hand-edited**. It exists because
the npx channel copies a skill directory and nothing above it, so every plugin-level
reference has to be resolved into the skill before it ships. The skills.sh CLI takes the
root copy in preference to the plugin one of the same name, which is what makes the tree
authoritative for that channel while `plugins/` stays authoritative for the plugin
channel (ADR 0154).
_Avoid_: dist, build output, mirror (`docs/personal-skills-mirror.md` is a different
thing).

**Orchestrator**:
The one skill (`findings-to-ado-backlog`) that sequences the other skills end-to-end
and enforces the safety gates. A skill, but the conductor — not a peer step.

**Data contract**:
One of the three JSON files (`findings.json`, `backlog_input.json`,
`backlog_result.json`) that carry state between steps, joined by a stable `key`.
Canonical shapes live in `references/data-contracts.md` — that file is the source of
truth; nothing else redefines them.

**Safety gate**:
A deliberate stop before an irreversible action: dry-run before real create, explicit
user approval before any write, back up the source before write-back.

**Document skill**:
A skill whose output is a durable Markdown artifact (ARCHITECTURE.md, post-mortem,
design spec, audit, trace). Always includes Mermaid diagrams (ADR 0005/0006).
_Avoid_: study skill (narrower), doc generator.

**Channel output**:
Skill output shaped for a delivery channel (Slack, JIRA comment, email, standup line,
Tribletext) rather than a repo document. Exempt from the diagram convention; a document
skill posting to a channel asks before stripping diagrams (ADR 0006).
_Avoid_: chat output, message.

**Diagram convention**:
The rule that every skill-generated Markdown document opens with one overview Mermaid
diagram, adds type-matched diagrams per section (sequence = flow, er = data,
flowchart = decision, graph = hierarchy), and that ADRs carry a small decision diagram
(ADRs 0005–0009). Governs **Markdown-document** output only; an interactive skill whose
output is a live terminal session follows the sibling **Terminal diagram** rule instead
(ADR 0010). Canonical wording: `plugins/dev-workflows/references/diagram-convention.md`.
_Avoid_: UML rule (it's the Mermaid family, not strict UML class diagrams).

**Terminal diagram**:
A text / box-drawing diagram authored to read in a monospace **terminal** session, used by
an **interactive skill** whose output is a live chat session rather than a `.md` document
(e.g. debug-mantra's four-step process diagram). Unicode box-drawing, vertical layout,
emitted inside a fenced code block. The terminal sibling of the **Diagram convention** —
introduced because Mermaid fences don't render in a terminal (ADR 0010). Canonical wording
lives alongside the Mermaid rules in
`plugins/dev-workflows/references/diagram-convention.md`.
_Avoid_: ASCII art (too generic), UML diagram (not class-diagram UML), Mermaid diagram.

**Term drill-down**:
A mechanism in a `problem-description` walkthrough by which the reader clicks an
unfamiliar term in the narration to open a **side drawer** showing a short definition —
sourced from this repo's `CONTEXT.md` glossary and inlined into the self-contained HTML
at authoring time (ADR 0017) — with **see-also** links that hop to related terms,
swapping the drawer per hop. Cross-cutting: it applies to every walkthrough mode, not a
mode of its own (ADRs 0016, 0018). The drawer code is kept DRY in one reference file
(`references/term-drilldown.html`) and inlined at generation (ADR 0019). Makes a
walkthrough *glossary-aware*.
_Avoid_: tooltip (narrower — can't hop), glossary popup, nested sub-walkthrough.

**Mode pack**:
One `references/mode-<name>.html` file of the `problem-description` skill: the CSS, the
HTML and the one renderer for one kind of **Main diagram**. A walkthrough is assembled from
the engine and exactly one mode pack (ADR 0020). The packs are `diagram`, `tables`,
`state-machine` and `sequence` (ADR 0360).
_Avoid_: template (the pre-engine name), mode file, plugin.

**Main diagram**:
The one diagram of a `problem-description` walkthrough that changes at every step. Its
**Mode pack** draws it and the scenes set its states. A walkthrough has exactly one.
_Avoid_: stage (taken: the four stages of resolve-the-ticket), canvas, the animation.

**Supporting diagram**:
A fixed UML picture inside a walkthrough panel, shown beside the **Main diagram** to answer
one question the main diagram cannot. It has no states: a scene only shows or hides its
panel (ADR 0362). Drawn from the **UML kit**.
_Avoid_: side diagram, mini diagram, UML panel.

**UML kit**:
`references/uml-kit.html` in the `problem-description` skill: the CSS of the UML parts and
the copy-ready skeletons (class diagram, activity diagram) that every **Supporting diagram**
is drawn from (ADR 0361).
_Avoid_: UML library, diagram templates.

## Decision-map terms (decision-map plugin)

**Decision map**:
The fourth plugin (ADR 0033/0034) and its canonical artifact: one map item that
indexes a multi-session planning effort — the destination, decisions so far, open
fog, and out-of-scope list. In v1 that item is `map.md` in the map's folder of the
**Map home** (`docs/decision-map/<slug>/` in the repo when no line names one); the
tracker form (a work item / issue tagged or labelled
`decision-map:map`) is specified but deferred to phase 2 (ADR 0059). An **index,
not a store**: each decision's detail lives in its Decision ticket; the map only
gists and links.
_Avoid_: wayfinder (the upstream skill it adapts), roadmap, epic.

**Decision ticket**:
A child item of a Decision map (in v1 a file under its `tickets/` folder, in phase
2 a child work item / sub-issue) whose resolution is a **decision** — a question
to settle, sized to one agent session — not a slice of a build to execute. Closed
with the answer recorded on the ticket; the map gets a one-line gist + link. When a
repo ADR exists for the decision, the ticket only gists and links it — the ADR stays
canonical (ADR 0036). Typed `research`, `prototype`, `grilling`, or `task`
(ADR 0038).
_Avoid_: implementation ticket, task (an ADO/GitHub work item type, not this),
user story.

**Milestone**:
A named, **ordered**, shippable increment on the way to a Decision map's
destination — the group of Decision tickets that must all close before building
that increment can begin. The ordering intent is declared once (at chart time or
when it becomes clear) and stored on the map, so no session re-derives "what
ships first" (ADR 0094). First-class map structure, not a ticket (ADR 0095).
Distinct from GitHub's native milestone object and from an ADO iteration — those
are backend furniture, not this term.
_Avoid_: sprint, iteration, phase, epic, release.

**Frontier sweep**:
The coverage pass chart-map runs *after* the human-led breadth-first grill: a
fixed reference list of software-engineering areas (functional gaps, performance,
reliability and recovery, security, identity and authorization, data and privacy,
deploy and change safety, operations, dependencies/cost/compliance) is walked once,
and every area ends as a Decision ticket, a fog line, an out-of-scope line, or a
recorded **none** on the map — so a later session can tell "swept and empty" from
"never asked" (ADR 0222). A map charted before the sweep existed is swept by an
additive re-chart, and `lint` flags it as `map-never-swept` until then (ADR 0223).
_Avoid_: checklist, questionnaire, NFR review.

**Empty milestone**:
A Milestone declared with no member tickets yet — a placeholder for an increment
whose decisions are not yet stated, i.e. fog at increment level. Legal and never
complete; it holds the map open until it gains a ticket or is removed by hand
(ADR 0210, ADR 0212).
_Avoid_: placeholder milestone, stub milestone, TBD phase.

**Map pointer**:
The file `map.md` that a **GitHub-backed** Decision map leaves in its folder of the
**Map home**, where a local map of the same slug would be: YAML frontmatter naming the
backend, the repo and the map issue, plus one paragraph, and nothing else — no tickets,
no status. Written by `chart --real` and committed like a local map, so the Map home
lists every map whichever backend holds it; `work-map` reads the repo and issue from it,
and the local ops script refuses it loudly rather than read it as an empty map (ADRs
0173, 0445).
_Avoid_: stub map, mirror (nothing is mirrored — the map's content is only on GitHub),
link file.

**Map home**:
The folder where a project's Decision maps live, named by a `Decision maps: <folder>` line
in the project's CLAUDE.md / AGENTS.md or, failing that, in the user's global CLAUDE.md
(the project's line wins). A folder outside the project keeps maps out of its history and
lets every worktree read the same map; with no line, it is `docs/decision-map/` in the
repo (ADR 0442).
_Avoid_: decision-map repo, map folder, runbook home (that holds runbooks, ADR 0441).

**HITL / AFK ticket**:
Every Decision ticket is one or the other. **HITL** (human-in-the-loop) resolves
only through live exchange with the human — the agent never answers its own
questions (grilling, prototype). **AFK** is agent-driven without the human
(research, some tasks). The mode determines who speaks, not who types.
_Avoid_: manual/automated (it's about who decides, not who executes).

## Career-growth terms (dev-workflows plugin)

**Moat**:
A skill combination that passes **all four tests**: (1) *rare* — few people in the
same target market hold it; (2) *evidenced* — backed by tangible public proof
(shipped repo, certificate, delivered work); (3) *paid* — demand verified by real
market signals **and broad**: a floor of distinct employers across at least two
rings, not one employer or one country (ADR 0174); (4) *durable* — expected to
survive ≥3 years against AI/automation absorption (ADR 0044). Every recommendation
the career-growth skill emits must state how it passes each test. A moat is shaped
as a **broad core** (hired for on its own, at scale) plus a **rare edge** (what makes
the combination scarce) — rarity is an add-on to employability, never a replacement
(ADR 0174).
_Avoid_: strength, unique selling point (marketing term), specialty (implies depth
only — a moat is a combination).

## my-work terms (ado-backlog plugin)

**Pick-up work**:
A ticket assigned to the person that has no child ticket, is not Blocked, and sits in the
current sprint or is already Active. The first block of the my-work board (ADR 0452).
_Avoid_: open work, my tasks (a container the person owns is open too, and is not pick-up).

**Container**:
A ticket assigned to the person that has at least one child ticket (an Epic, a Feature, a
Story with Tasks). Owned, not worked: my-work lists it by id in its own block.
_Avoid_: parent (that is the link, not the ticket's role on the board), epic (one type only).

**Blocked ticket**:
A leaf ticket whose tags contain `Blocked`, or that has a Predecessor link to a ticket not yet
in a Completed state. my-work shows it apart, with the tag text and the blocker.
_Avoid_: waiting (the tag's free text, "Waiting on Lead", is shown, not used as the rule).

**Waiting for review**:
A leaf ticket whose matched pull request is open, not a draft, and either awaits a review or is
approved and not yet merged. Its own block of the my-work board, with whom it waits on (ADR 0452,
amendment 1). Changes requested or merged sends the ticket back to Pick-up work.
_Avoid_: in review (says nothing about who must act), blocked (that block is a tag or a predecessor).

**Later sprint**:
A leaf ticket in a future iteration that is not yet Active. Listed by id only.
_Avoid_: backlog (a ticket with no iteration is the backlog; it is pick-up when Active).

**Knowledge base**:
The folder where the person keeps copied emails, chats and meeting notes and the pages written
from them, named by a `Knowledge base: <folder>` line in CLAUDE.md. my-work reads it and never
writes to it (ADR 0474, D-018).
_Avoid_: PKB, wiki (one person's name for it; one part of it).

**Work deadline**:
A dated item in the knowledge base about something the person must build, change in a system or
deliver. It needs a ticket; with none, the board warns and shows a draft (D-012).
_Avoid_: deadline alone (a reminder has a date too).

**Reminder**:
A dated item in the knowledge base that is a team routine or an HR item (a weekly update, a
timesheet, leave, training). One line under the board; never a ticket (D-012).
_Avoid_: task, to-do.

**Pick**:
The one piece of work the board names to do next, with its reason and the rule of the pick order
that chose it (D-014). It is one of: a ticket; a pull request waiting on the person's review, or
the person's own pull request that needs work; a work deadline with no ticket yet (its draft); or
none, when no rule has a candidate.
_Avoid_: do-next (the old name for the first row of Pick up next, which is no longer the rule).

**Day folder**:
`<temp>/my-work/<org>/<date>/`: the readings, raw answers and findings of that day's board runs.
A second run the same day reads only what moved (ADR 0477).
_Avoid_: cache (it also holds the check record), snapshot (guide-and-verify's durable copy).

**Check record**:
`findings.json` in the day folder: what the four steps of my-work found, each row with its source
and marked measured or reported. The my-work gate checks it before the turn may end (ADR 0475).
_Avoid_: log (that is `readings.jsonl`), report.

## GitHub terms (github-backlog plugin)

**GitHub Owner**:
The org or user name segment of a GitHub repo URL (e.g. `Cartagena365`). Carried as
`GH_OWNER`. It is **not** a URL. Mirrors `AZDO_ORG` from the ADO side.
_Avoid_: org URL, full repo path.

**GitHub Repo**:
The repository name (e.g. `GlassHull`). Carried as `GH_REPO`. Mirrors `AZDO_PROJECT`.
_Avoid_: repo URL, full path.

**Tracking Issue**:
A GitHub Issue whose body contains a task list (`- [ ] #N title`) linking all issues
created in a batch. GitHub renders it as a progress bar. The GitHub equivalent of an
ADO Feature/Epic parent item.
_Avoid_: epic issue (ambiguous), parent issue (not a GitHub term).

**Size label**:
A `size:XS` / `size:S` / `size:M` / `size:L` / `size:XL` label on a GitHub Issue
encoding the effort estimate for that item. Maps from raw hours during classification.
_Avoid_: story points (different concept), estimate label.

## Vendored-skill terms (superpowers copies)

**Vendored Skill**:
A copy of an upstream `superpowers` **Skill** inside this **Marketplace**, taken so that
**where a review step dispatches, it routes to** `scrutinize-dispatch` - a dispatch-tuned
copy of the frozen `scrutinize` - instead of to the built-in reviewer (ADR 0084). Two of
the six dispatch: `sp-requesting-code-review` and `sp-subagent-driven-development`. The
other four are copied for **chain integrity**, not for a review step of their own -
`sp-brainstorming` and `sp-writing-plans` review inline (their document-reviewer prompts
are dead files, ADR 0074), `sp-receiving-code-review` teaches how to *take* feedback
(ADR 0078), and `sp-executing-plans` reviews the plan itself. Leave any of the four
upstream and the arc re-enters the originals one handoff later. Six exist by decision
(ADR 0071) - the review-carrying half of upstream's 14. A Vendored Skill takes the
**`sp-` prefix** and references its siblings by short name; the upstream original stays
live and is never edited (ADR 0070).
_Avoid_: fork (nothing goes back upstream - that is out of scope), shim, override
(`skillOverrides` was measured inert against plugin skills).

**`sp-` prefix**:
The marker on every Skill in this Marketplace that belongs with `superpowers` - both a
**Vendored Skill** (`sp-writing-plans`) and this Marketplace's own superpowers-based
Skills (`sp-grill-with-doc`, which is *not* a copy). It means "belongs with
superpowers", not "is a copy of superpowers", so a search for `sp-` is not by itself a
list of Vendored Skills. No upstream Skill name begins with `sp-`, which is what makes a
short reference unambiguous in both harnesses (ADR 0071).
_Avoid_: namespace (the Plugin prefix is the namespace), superpowers prefix.

**Reviewer prompt**:
One of **three** files in a **Vendored Skill** that dispatch a reviewer subagent -
`code-reviewer.md`, `task-reviewer-prompt.md`, `re-review-prompt.md` - but only the first
two are routed. `re-review-prompt.md` is deliberately left unrouted: a re-review verdicts
prior findings as ADDRESSED / NOT ADDRESSED, a concept `scrutinize-dispatch` has no notion
of (ADR 0074, amendment of 2026-08-16). For the two that are routed, the file is the
*harness*: it supplies the per-touchpoint context (base/head sha, brief file, findings)
and states the operating rules a dispatched agent needs. It does **not** carry the output
contract - both `## Output Format` sections were deleted from the routed prompts, and the
contract now lives only in `scrutinize-dispatch/SKILL.md:79-115`. The review *method* and
the report shape are both delegated to `scrutinize-dispatch`, the *engine*, which emits
`Critical`/`Important`/`Minor` natively, with no translation at the boundary (ADR 0084,
superseding ADR 0076).
_Avoid_: reviewer skill (it is a file, not a Skill), review template (the three differ by
touchpoint, they are not one template).

**Resync checker**:
The program `plugins/dev-workflows/scripts/check_vendored_superpowers.py`. It reads the
**Vendoring manifest**, reports, and changes nothing - a person makes the repairs it names
and re-runs it until it exits `0` (ADR 0075). It has two modes: **local** (default, no
network) asks whether *our* copies changed since they were vendored; **`--upstream-dir`**
asks which of the 21 files upstream changed, by comparing against an upstream tree the
runner supplies. Every hash and every comparison is CR-normalized first (ADR 0086).
_Avoid_: resync script (it re-applies nothing - a rewriter was rejected in ADR 0075),
linter, validator (`validate_model.py` is a different thing), CI check (there is no CI).

**Vendoring manifest**:
The JSON file `plugins/dev-workflows/references/vendored-superpowers.json`, read only by
the **Resync checker**. It holds one upstream sha for the whole copy set - never per-file -
the 21 copied files each marked `verbatim` or `edited` with a CR-normalized hash, the
**Permit list**, and the frozen set (ADR 0075, ADR 0085, ADR 0088). It carries *data*; the
rules that read it live in the checker.
_Avoid_: lockfile (nothing resolves or installs from it), inventory, provenance header
(per-file headers were rejected in ADR 0075 - they would destroy the per-file diff).

**Permit list**:
The entry in the **Vendoring manifest** naming every line that may legitimately hold a bare
upstream Skill name. Each entry stores the line's **exact text**, matched
anywhere in its file, with no line number, so upstream may move it (ADR 0087). It exists
because ADR 0071's check - *a search for any of the six upstream short names, unprefixed,
must return nothing* - has true exceptions. How many is a property of the manifest, which
grows whenever a rewrite adds a permitted line; read it there rather than from this page.
A bare name on an unlisted line is a **NEW**
finding; a listed line that has moved or been reworded is a **STALE** finding.
_Avoid_: allowlist/whitelist (this repo says permit list), exclusions, ignore list (an
ignored line is never re-read; a permitted one is re-confirmed at every resync).

**Frozen file**:
A file that must not be edited, for a reason that no compile step or test can see. Two
exist: `skills/scrutinize/SKILL.md`, frozen by the owner's constraint so the declared fork
`scrutinize-dispatch` cannot drift from something that moved underneath it (ADR 0084); and
`skills/sp-subagent-driven-development/re-review-prompt.md`, deliberately unrouted and
byte-identical to upstream (ADR 0084 amendment). The **Resync checker** reports a change to
either (ADR 0088). Reporting is all it does - it does not judge whether the change was
good.
_Avoid_: read-only (nothing on disk enforces it), immutable, locked, deprecated.

## document-what-shipped terms (dev-workflows plugin)

**Destination**:
The place a published page lands. Two families, keyed on how a page is written: an
**API page store** (one HTTP call per page, version token = an `ETag`) and a **git file
store** (write the file, commit, push; version token = the commit). A plain local folder
is the git family with the push left out. Every destination carries its own Mermaid fence
— Azure DevOps wiki uses `::: mermaid`, GitHub a triple-backtick fence — so the fence
belongs to the destination, not to the writer (ADR 0119).
_Avoid_: target, wiki (one destination among several), channel (a **Channel output** is a
message, not a page).

**Destination adapter**:
The measured recipe for one destination: how a page is addressed, read, written with a
version token, listed, given attachments, linked to, and renamed. An adapter is
**measured or it does not exist** — a recipe written from vendor documentation is a guess
that fails at publish time, after the draft is finished (ADR 0118).
_Avoid_: connector, driver, provider, integration.

**Shot list**:
The numbered list of pictures a page intends to show, one row per step, saying what each
picture must contain. Handed to the owner **before** the draft, not after. It opens the
**visual gate** only on an explicit answer — files, or a plain "no images" / "the diagram
is enough"; silence leaves the gate closed (ADRs 0121, 0122).
_Avoid_: screenshot request, attachment map (that is the later mapping of source file to
uploaded attachment name).

**Fact ledger**:
One row for every fact on the page: the fact, the places that answered it — authored
code, the platform's own automation, a live observation — and the date. It is the artifact
that proves the fact gate ran, and it is what makes a page auditable without re-reading
the system (ADR 0127).
_Avoid_: evidence list, citation table, sources.

**Provenance line**:
The one status sentence the reader sees, naming which environment the page describes, since
when, and whether it is proven on a real record. The ref, the build number and the queries
stay in the record, because a branch name tells a management reader nothing and goes stale
one deploy later (ADR 0126).
_Avoid_: version banner, build stamp, footer.

**Before-snapshot**:
The live page's content plus its version token, fetched immediately before a write. It is
both the generator's input and the one artifact that makes a bad publish a one-command
restore (ADR 0129).
_Avoid_: backup (suggests a separate copy nobody reads), cache, previous version.

**Publish record**:
The file written after a publish: version token before and after, the size change, the
probes checked, and the link-check result. It also names the page's **origin** — a
generator script, or a person — which decides how the next edit is made (ADRs 0129, 0130).
_Avoid_: changelog, publish log, release note (that is one of the five document types).

**Spine**:
The section list of one document type, chosen by the reader's question — "how do I do
this?" for a user manual, "what happens, in what order?" for a process page. Five spines
exist; three have never been through a real publish and are marked unproven (ADRs 0124,
0125).
_Avoid_: template (a template is filled in; a spine is chosen), skeleton, outline.

## read-picture terms (dev-workflows plugin)

**Picture record**:
One file per project, at the **git root of the repo you run in**, holding what has already
been read out of pictures — never in this marketplace repo, which ships to other people's
machines (ADR 0142). Its path resolves at runtime the same way `daily-state.md` does. Each
row is keyed by the image's **content hash** *and* the **Question kind** it answers, and
carries the source it was read from plus a flag when it could not be re-checked against
current bytes (ADRs 0136, 0139). It records only what its question asked, which is what
makes it safe to commit (ADR 0137).
_Avoid_: image ledger (one word from **Fact ledger**, and the two share no content —
the collision `naming-audit` exists to catch, ADR 0141), screenshot cache, image metadata.

**Question kind**:
The named half of a **Picture record** row's key — a small enumerated set (`on-screen-text`,
`requirement`, and siblings) that a caller picks from, adding its own detail underneath the
name. Free text was rejected because two skills needing the same answer phrase it
differently, so the second never gets a hit and nothing reports the miss (ADR 0138). `other`
is allowed and obliges the run to write the new kind back into the reference file, the way
`document-what-shipped` writes back a **Spine** its five did not cover.
_Avoid_: prompt, brief, query (all suggest free text — the point is that it is a set).

**read-picture**:
The Skill that opens a picture, extracts only the answer to the **Question kind** it was
handed, appends the row to the **Picture record**, and returns rows to its caller — a
*reader*, not a record format (ADR 0135). Dispatchable as a subagent, so the calling
conversation never holds the images. Unlike `document-what-shipped` it must stay
**model-invocable**: `disable-model-invocation: true` would make it slash-only and
therefore unloadable by another Skill (ADR 0141).
_Avoid_: image reader (too generic), OCR step (it answers a question, it does not
transcribe), vision tool.

## practice-english-writing terms (dev-workflows plugin)

**Minimal fix**:
The first of the two outputs the rewrite always returns — the smallest correction that
makes the message right, where every change is attributable to one **Error class** and
is shown that way. The user's frame, vocabulary and length survive it, which is what
makes it learnable (ADR 0175).
_Avoid_: correction, level 1, the fix (all lose the *minimal* constraint, which is the
whole content of the term).

**Natural version**:
The second output — how a fluent writer would actually put the same message, in the
detected **Register**. It may reorder, shorten or reframe freely. The distance between
it and the **Minimal fix** is the lesson, not a byproduct: it carries the L1 shape
difference that no **Error class** can name, because it is not an error (ADR 0175).
_Avoid_: the rewrite (ambiguous — both levels are rewrites), polished version, native
version (it is a register match, not a claim about who wrote it).

**Error class**:
One named, frozen category of mistake — `article`, `sv-agreement`, `preposition`,
`plural`, `word-choice`, `verb-tense`, `copula`, `existential`, `capitalisation` —
carrying an English label for the card and a Thai label for the explanation. Eight were
recommended by the research; `capitalisation` was added as the ninth on the first rendered
card, which is the open-set rule working as designed (ADR 0180). The set is deliberately
**open**:
`other` is reserved, and observed frequency overrides the published ranking, because the
evidence is drawn from a register nobody has sampled. Slugs are frozen on first use since
they key the mistake memory.
_Avoid_: error type, category, tag (the set is closed-ish and named — these suggest free
labelling).

**Protected span**:
Text the rewrite copies through byte for byte. Delimited spans — backticks, fenced
blocks, quotes — are protected mechanically and absolutely; bare tokens recognised as
identifiers are protected best-effort and **flagged**, because the user who most needs
this skill is the one least likely to have added the backticks (ADR 0176).
_Avoid_: code block (only one of the shapes), literal, escaped text.

**Guess flag**:
The visible mark saying the skill decided something the message did not encode — most
often noun number, which Thai leaves unmarked. Distinct from an **Error class** label,
and never rendered alike: a guess flag says *I decided something you did not say*, an
error label says *you got this wrong*. Where the guess would change the **scope of an
instruction**, the skill asks instead of flagging (ADR 0177).
_Avoid_: warning, assumption, note (none of them carry the contrast with an error label,
which is the point of the term).

**Register correction**:
The user saying, in plain words, that the detected **Register** was wrong. It re-runs the
whole correction rather than relabelling it — the register decides which **Error class**es
apply at all, so a wrong read produces wrong labels and not merely wrong style — and the
re-run replaces the **Mistake profile** entry the first run wrote, deleting counts that
were never errors (ADRs 0191–0193). Possible only while that write is still in the
conversation; afterwards the remedy is editing the profile by hand.
_Avoid_: override, force, flag (all imply a syntax — it is plain language, deliberately).

**Mistake profile**:
The single store of the user's recurring errors — one file the skill owns at a fixed path
outside every project, holding per **Error class** a count, a last-seen date, a breakdown
by **Register**, a tally of the distinct days it has fired, and a capped FIFO sample of
real before/after pairs. Deliberately *not*
in Claude's per-project memory directory: that store is scoped to one repo, and four
partial histories measure nothing (ADR 0181). Markdown, because its reader is a model
rather than a parser, so the user can open and correct it (ADR 0183).
_Avoid_: memory, history, log (it is an aggregate with a bounded sample, never a log —
ADR 0182), stats.

**Quiet list**:
The progress signal — the **Error class**es that have not fired in a long time, read off
`lastSeen`, shown beside the ones still firing, and only when asked. A class is listed only
if the user is still active in the registers where it used to fire, so silence caused by
having stopped writing that kind of text is not reported as progress (ADRs 0201–0202). It
reports what the skill saw, never that the user's English improved — no score, no trend, no
comparison (ADR 0203).
_Avoid_: progress report, improvement, streak, score (each implies a denominator the
**Mistake profile** does not have).

**Drill item**:
One unit of practice — a real sentence the user wrote wrong, shown back for them to correct,
compared against the correction already made. Production, not recognition: a multiple choice
tests picking the right answer, not writing it unprompted. Five to a sitting, oldest samples
in the **Mistake profile** first so the user is less likely to recall rather than know
(ADR 0197).
_Avoid_: exercise, question, quiz item (all admit the invented items ticket #16 ruled out).

**Verdict**:
The outcome of one **Error class** inside one **Drill item** — never a single pass/fail for
the sentence. An answer passes a class when it repairs that class in correct English, whether
or not it matches the stored correction; a divergent correct answer passes and the difference
between the two is shown as a lesson, not a correction. Each verdict moves that class's
**Hint level** on its own evidence (ADRs 0206–0207).
_Avoid_: score, mark, grade (they suggest a tally; nothing is tallied and nothing is stored).

**Hint level**:
How much a **Drill item** withholds — `named` (the **Error class** is stated), `unnamed`
(only that there is one error), or `open` (the sentence alone, not even a count). Each level
removes a hint the stored pair already knows; none adds content, which is what separates the
ladder from inventing items. Raised within a sitting after a correct answer and lowered after
a wrong one, never persisted (ADRs 0204–0205).
_Avoid_: difficulty level, tier, stage (they suggest a stored rating; nothing is stored).

**Documented error**:
A real Thai-learner sentence from #16's cited research, used as a **Drill item** when the
**Mistake profile** has no sample of the user's own — on day one, or for a class whose
samples were deleted. Documented and attributed, never invented, and always labelled as not
the user's own. Falls away on its own as real samples accumulate (ADR 0199).
_Avoid_: sample sentence, example, seed data (none of them carry the citation, which is the
whole point).

**Compact card**:
The second of the card's two fixed forms, used when its predicted length would exceed about
forty lines. It drops the echo of the original, shows the **Minimal fix** as its changed
lines only, and replaces per-instance **Error class** labels with per-class counts — keeping
both levels, the whole **Natural version** as the copy target, and the lesson-first ordering
(ADRs 0194–0195). Selected by arithmetic on the card, never by **Register**.
_Avoid_: short card (collides with **Short form**, which is a per-class state, not a card
form), summary mode, truncated (nothing is truncated — redundancy is removed).

**Short form**:
The collapsed state of one **Error class** on the card — the fix and the class label, with
the Thai mechanism explanation withheld. A class enters it after ten distinct days of
exposure and leaves it on **relapse**, or for one message when the user asks (ADRs
0184–0186). It is a judgement about what is needed by default, never about what may be
seen.
_Avoid_: collapsed, hidden, summary (the fix and label are still fully shown — only the
mechanism text is withheld).

**Relapse**:
An **Error class** firing again after a quiet stretch — the signal that the rule did not
hold, and the trigger that restores its full explanation. Distinct from asking, which
expands one message without changing the class's **Short form** state (ADR 0186).
_Avoid_: regression, backslide, repeat.

**Explanation**:
The two-line Thai text for one **Error class** — line 1 the fact about Thai, line 2 what
English does instead. Plain Thai, no particles, hard two-line ceiling. All nine are
canonical in `plugins/dev-workflows/references/english-error-explanations.md` and nowhere
else (ADRs 0187–0188). Withheld in the **Short form**, restored on **Relapse** or on
request.
_Avoid_: description, note, tip (it states a mechanism, not advice).

**Caveat**:
The precise version of an **Explanation**, kept below it and shown only on request. Exists
only where the two-line version is knowingly coarser than the truth — its absence means
the explanation is accurate as written. Carries its source, because the **user** is
authoritative on whether the Thai reads naturally while the cited source is authoritative
on whether the claim about Thai is true (ADR 0189).
_Avoid_: footnote, disclaimer, exception (it is the accurate version, not an edge case).

**Register**:
The kind of text a message is — commit subject, prompt, chat to a person, PR description
— inferred per message rather than fixed, and named in the output so a wrong read costs
one line. Natural everyday English is the **default**, not the only setting: a subjectless
imperative commit line is correct, and correcting it would teach a false rule (ADR 0178).
_Avoid_: tone, style, formality (all narrower — register decides grammar norms here, not
just wording).

## handoff terms (dev-workflows plugin)

**Handoff document**:
One Markdown file that compacts the live thread of a conversation — what is in
flight, why, what is next, decisions no artifact records yet, a *Suggested
skills* section — so a fresh agent somewhere else can continue the work. It
references specs, plans, ADRs, issues and diffs by path or URL and never copies
them; secrets are redacted; unverified beliefs are marked *assumed*. Written to
the OS temp directory by default (a transit document), or — for the `cloud`
destination — into `docs/superpowers/handoffs/<date>-<slug>.md`, committed and
pushed, because a Claude Code cloud session clones the branch from GitHub
(ADRs 0227, 0228). Vendored from mattpocock/skills, MODIFIED.
_Avoid_: summary, /compact (that compresses *this* session and stays here),
save state (below), the routing sense of "hand off" used inside `daily` (a
station handing you to a skill).

**Save state vs Handoff**:
`/daily save` captures *your own* resume-point in *this* repo on *this* machine —
a footer accelerator, not a station (ADR 0004). `handoff` is its twin for when the
*work* travels — another harness, machine, colleague, or a cloud session — and
is reachable the same way, at any moment, from a second `/daily` footer line
(ADR 0229). Same shape, opposite direction: save keeps you here; handoff sends
the work away.

## guide-and-verify terms (dev-workflows plugin)

**Freeze line**:
The one line a person reads first when an after-check fails: the measured numbers
(expected X, got Y) and *do not redo the step or change anything in the console — I am finding out why
first*, in the runbook's own `Do not … — because …` shape. It goes out before the mantra
recital, because a redo destroys the half-applied state that tells *not saved* from *not
applied* from *wrong object* (ADR 0215). A read-only look is not a redo (ADR 0221).
_Avoid_: warning, stop message, banner.

**Corrected step**:
The step `guide-and-verify` writes after `debug-mantra` has confirmed why a step failed —
the same Go to / Do / Do not / verify shape, with the missing action (an apply, a publish)
as its own numbered line, asserted against the failed step's after-measurement as its
baseline. It is never a redo of the unchanged step; when the cause was the agent's — a
wrong count, a wrong prediction — the corrected thing is the runbook (ADR 0220).
_Avoid_: retry, redo, try again, fix (that is the ADR 0003 chain's word for a code defect).

**Other-environments line**:
The one line every runbook step carries that says what the step means for the environments
after this one: *travels with the release* (with its source), *do again in <environment>* (with
that environment's value), or *this environment only*. A "travels" without a doc link or a
measurement is written as *do again, unproven* (ADR 0427).
_Avoid_: redo (an avoided word; see Corrected step), Prod note, deploy flag.

**Environment Story**:
The tracker Story that carries the work one target environment needs for one area, such as
"Run the nightly order sync in Production"; under it, one Task per source ticket lists that ticket's
do-again, check and Do not lines, each linked to its runbook step (ADRs 0424-0426).
_Avoid_: deploy checklist, Prod file, release ticket.

## architect-and-verify terms (dev-workflows plugin)

**Measured fact**:
A fact in the architecture document that comes from the output of a command that was run
against the live system — by the agent, or by the user when the agent cannot access the
system (ADR 0233).
_Avoid_: verified, confirmed.

**Told fact**:
A fact that comes from the user's own words or an old document; nobody ran a command for
it. Every told fact's row carries its test, so it is tested before go-live (ADR 0233).
_Avoid_: assumed, unverified.

**UML view**:
One of the five named views the architecture document carries — context view, deployment
view as-is, deployment view to-be, component view, sequence diagram — drawn as a Mermaid
diagram under the **Diagram convention**. The name is UML's; the notation is Mermaid's
(ADRs 0235, 0236).
_Avoid_: UML diagram (implies strict UML notation, which the document does not use).

**Connection table**:
The table in the architecture document with one row per connection between two parts — an
ID (`C-01`), the two ends, the port, the **Need** it serves (or its reason, when it
serves none — ADR 0259), and its mark. A row is the source: the arrow in the deployment
view to-be and the test are made from it and carry its ID (ADR 0237).
_Avoid_: connectivity table, port list, firewall matrix.

**Parts table**:
The table in the architecture document with one row per server, database, firewall, user
device or external service the needs touch — an ID (`S-01`), its kind, old or new, its
zone, its facts and their mark. Its rows are the boxes of the two deployment views. A
zone is a label on a part, not a row; a part with no fact a command can read carries
dashes and is never open (ADRs 0252, 0258).
_Avoid_: inventory, asset list, server list.

**Prerequisite table**:
The table in the architecture document with one row per piece of software or setting a
server must have before the new system can run — an ID (`P-01`), the server, what is
necessary, what is installed now and its mark. A row is the source of its test and its
change, as a **Connection table** row is (ADR 0247).
_Avoid_: checklist, requirements list.

**Need**:
One thing the new system must get from the old system — data, a login, a function —
recorded as a row of the needs table (`N-01`): what is needed, where it lives in the old
system, its mark, the way it is obtained, and the connections that carry it. Proven at
two levels: the connection answers, and one real item arrives with the real account
(ADRs 0239, 0241).
_Avoid_: reuse, dependency, requirement.

**As-built**:
The status of an architecture document once the test of every row has passed — it then
describes a system that was measured, not one that was designed. Until then the status is
**to-be**; results are written into the rows of the same document, never a second file
(ADR 0242).
_Avoid_: final, done, verified.

**Change**:
One thing a person must do before a row can pass — install software, open a firewall
rule, create an account. The skill lists it, guides the person through it in the same
eight steps every time, and checks it (ADRs 0234, 0243).
_Avoid_: task, fix, action item.

**Problem**:
A test that fails when every change it needs is recorded as done — the one moment the
skill hands off to `debug-mantra`. A told fact that its first measurement contradicts is
not a problem: it becomes a measured fact and a change (ADRs 0232, 0244).
_Avoid_: failure, error, issue (each also covers the wrong-told-fact case).

## why-this-logic terms (dev-workflows plugin)

**Decision point**:
One place where logic chooses or a value is fixed — one comparison, one term of an
`and`/`or`, one literal (`30`, `"Vehicles"`, `914120001`), one default. The unit the skill
traces: each decision point is one row of the Why file, with its own source and its own
verdict, whether it sits in code, in a ticket, in a document or in pasted text (ADR 0261).
_Avoid_: function, rule, condition (too coarse — one condition can hold several points).

**Proof mark**:
The one word on a closed row that says what kind of proof closed it — **cited** (a file and
line, or a commit), **told** (a person and a date), or **measured** (a read-only query run
against the live system). Two of the marks are the architecture document's **Measured fact** / **Told fact**, with one difference said out loud: there an old document is *told*; here a document or commit is *cited* and *told* is only a person's word. A query output the user ran and pasted is *measured* in both. A row with no mark is not closed (ADRs 0263, 0266, 0272).
_Avoid_: source type, confidence, evidence level.

**Verdict**:
What the row says once traced — *matches* (a source exists and the logic agrees with it),
*contradicts* (a source exists and the logic disagrees), *no source* (nothing found and no
one asked could say), or *cannot check from the document* (the source names the thing by a
different handle — a label where the logic has a number — and only the live system maps
them). The last two are the open rows a later run starts from (ADRs 0263, 0268).
_Avoid_: status, result, pass/fail.

**Why file**:
`docs/why/<thing>.md` in the project being traced — one Mermaid overview, then one
fixed-shape block per decision point, in the manner of a `guide-and-verify` runbook step.
Its skeleton is written as soon as the rows are listed, filled as sources are found, completed when the rows are explained and updated by the close; the next run on the same thing opens it first and asks only about the rows still open (ADRs 0268, 0274).
_Avoid_: trace report, provenance doc, notes.

**Requirement**:
One statement that binds behaviour — "older than 7 days", "not yet actioned", one
acceptance-criteria bullet — carrying one ID: the source's own (`FR-12`) when it has one,
otherwise `R-001`, `R-002` … minted by the skill. The unit of the forward trace, as the
**Decision point** is the unit of the backward trace (ADR 0278).
_Avoid_: ticket, story, spec section (each holds several).

**Register**:
`docs/why/requirements.md` in the project — one line per **Requirement**: ID, the statement,
its source locator, the **Decision points** that implement it, the tests that cover it, and
its **Coverage status**. It grows from every run in either direction: a row cited against a
document mints or reuses the statement's ID (ADR 0280). The traceability matrix *is* this
file read column-wise.
_Avoid_: RTM (as a separate artefact), requirements doc, backlog; not practice-english-writing's **Register** (the language level).

**Forward trace**:
A run that starts from a **Requirement** — a spec section, a ticket's acceptance criteria, a
typed sentence or an ID — and finds the **Decision points** that implement it and the tests
that assert it (ADR 0279). The backward trace starts from a decision point and finds its
source; the same skill runs both, and what the user points at picks the direction.
_Avoid_: impact analysis, coverage report.

**Coverage status**:
What the **Register** says of one **Requirement**: *implemented* (decision points found and
at least one test asserts the value), *untested* (decision points found, no test), *not
found* (no decision point — a gap only the forward trace can see), or *source changed* (the
statement at the locator no longer reads as recorded) (ADR 0279).
_Avoid_: done, passed, verified.

## resolve-the-ticket terms (dev-workflows plugin)

**Ticket**:
One item on a tracker - an Azure DevOps work item or a GitHub issue - named by its URL.
Not a **Decision ticket**, which is a question on a Decision map (ADRs 0317, 0328, 0329).
_Avoid_: task, story, card (each is one type of ticket).

**Stage**:
One of the four parts of a ticket's line, in order: **briefing**, **plan**, **do and
verify**, **check**. The skill reads the files, proposes the next stage with one line of
evidence and asks once; the person may name another (ADR 0337).
_Avoid_: moment, phase, step (a step is one unit inside do and verify).

**Stage block**:
The dated `## Stage - … - briefing done` block the skill appends to a runbook after a
briefing, with the ticket's revision and the open-point counts. Written only when the
runbook exists (ADRs 0337, 0341).
_Avoid_: progress file, status line.

**Family walk**:
How the stages run when the URL is a Feature or Epic with children: briefing and plan
once for the family, then do and verify and the check per child, one at a time
(ADRs 0351, 0352).
_Avoid_: batch run, parent run.

**Briefing**:
The first stage, before the work starts: what the ticket asks, its parent and children,
its linked tickets, the runbook and the files to open, and the open points in four groups.
Read-only (ADRs 0316, 0336).
_Avoid_: summary, kickoff.

**Task table**:
The table the briefing shows and the plan completes: one line per AC line, logic rule and spec
item of the ticket, each with the Task that does it, or the open Decision ticket it waits on.
Tracker items for the ticket's work are created only when every line has a Task (ADR 0454).
Its file also holds the **Enabling work** lines, the **First run** line and the `## Tasks`
table: one row per Task with the Tasks it comes after - the plan, before the Tasks exist
(ADRs 0495, 0496, 0500).
_Avoid_: task list, coverage matrix, row list (that is the check's input).

**Enabling work**:
Work that must exist before a Task can be done or tested, and that no line of the ticket
states: a shared table, a migration, a pipeline, an access request. A line `En-n` of the
Task table with its own Task; a ticket with none says `En: none` (ADR 0495).
_Avoid_: setup, prerequisite (that is `architect-and-verify`'s table), tech task.

**Ready Task**:
A Task that is not done, not in progress, and whose every Predecessor is done. Only ready
Tasks are ranked (ADR 0499).
_Avoid_: unblocked task, available task.

**Task order**:
The rank `task_order.py` gives the ready Tasks: someone else must act, on the first path
that runs, how many Tasks come after it, how long the chain after it is, risk, id. A
proposal, never enforced; what is enforced is that a Task does not start before its
Predecessor is done (ADRs 0493, 0499).
_Avoid_: priority (that is a field of the tracker), backlog order.

**First run**:
The thin path of Tasks that must be done before the thing runs, or can be looked at, for the
first time. Its Tasks carry the Tag `order:first-run` and come before the rest (ADR 0500).
_Avoid_: walking skeleton, MVP, tracer bullet.

**Resolve check**:
The last stage, before a person sets the ticket to its done State: one row per AC line,
logic rule and child, each with its test, its result and its **Proof mark**, then a
**Ready verdict**. Appended to the ticket's runbook as a dated block (ADRs 0316, 0325).
_Avoid_: review, sign-off, verification (the skill signs nothing off).

**Ready verdict**:
The one line that ends a Resolve check: READY or NOT READY, with the count of rows that
rest on a person's word. The skill never acts on it - the State change is a person's
click (ADRs 0318, 0319).
_Avoid_: approval, pass, done.

**Stale pass**:
A test result older than the last change to the thing it tested. It counts as no pass
until the test is run again or the user says the change does not touch that row
(ADR 0320).
_Avoid_: old result, outdated test.

**Frame line**:
The fixed first line of every message the plan stage sends the person — the frontier, a gate, a question, a close report: the tracker ticket
and the AC line the Decision ticket touches, the Decision ticket's key, question N (of M
when known) and the stage - `#196 AC-2 · 196-match-key · question 1 of 2 · plan (2/4)`.
It says what the answer fixes, before the question is read (ADR 0392).
_Avoid_: header, context line, breadcrumb.

## Video-editing terms (media-workflows plugin)

`cut-vlog` cuts a day's footage into a vlog in Meta's Edits app on a Mac, through the
app's own MCP server. It ships in its own opt-in plugin, `media-workflows` (ADRs 0290,
0299).

**Style file**:
The user's own rules for cutting their videos — the frame shape, whether text appears,
the kind of music, who may be shown and how — kept at `~/Movies/cut-vlog/style.md`,
never in this repo. The skill reads it at the start, writes it on a first run,
and adds each correction the user makes. Every other file the skill keeps about the user
lives in the per-project **Edit record** folders, also in `~/Movies/` (ADRs 0291, 0314).
_Avoid_: profile (that is practice-english-writing's **Mistake profile**), preferences,
settings, config.

**Shot plan sheet**:
One image the user approves before the cut: one frame per planned shot, in order, each
with its length and its place in the song — the slow part, the drop, or the fast part.
It is the second and last stop before export; the first is the song pick (ADRs 0294,
0295).
_Avoid_: storyboard, contact sheet (that is the per-clip footage review), preview.

**Edit record**:
One folder per Edits project, named by the project's name (`~/Movies/<project>/`; the Edits project id is stored inside `plan.json`): the footage review,
the song with its BPM and drop, the **Shot plan sheet**'s plan, the check of every edit
step, every export (`<project>-v<N>.mp4`, in the same folder) and every correction the user made.
A correction re-reads it and re-cuts only what moved (ADRs 0297, 0308, 0314).
_Avoid_: log, history, state file.

**Second-channel check**:
The check after every edit step: read the timeline back and compare it with the value the
plan set before the step, and before export render frames and audio and look at them. An
Edits tool's own "ok" is never the check (ADR 0296).
_Avoid_: verification (too broad), confirmation.

## learn-the-business terms (dev-workflows plugin)

**Business part**:
One part of a program that has a business decision behind it - of six kinds: data, process,
rule, people, output, connection. The unit `learn-the-business` asks about. A part the
platform made is not one, and is skipped (ADR 0370).
_Avoid_: component, feature, **Decision point** (that is one comparison or literal).

**Business flow**:
The work as it runs today around a Business part, shown before the first question of a
sitting: three to seven plain lines, each a person, one action and whom the work goes to,
each with a Source mark, the part's own line marked "you are here". It says what happens and
never why (ADRs 0389, 0390). A question takes its facts from it (ADR 0391).
_Avoid_: process map, diagram (it is text lines), as-is model, the flow (that is a program's
flow, a Business part of kind process).

**Backward chain**:
The line of questions in one sitting: it starts at the Business part the person is touching,
and each next question is the part that one reads, depends on or exists because of
(ADR 0371).
_Avoid_: trace (that is `why-this-logic`'s search), drill-down, path.

**Business origin**:
The end of a Backward chain - a person, money, a law or a contract, with nothing in the
program behind it (ADR 0372).
_Avoid_: root cause (nothing is broken), requirement.

**Reveal card**:
What the skill shows after the person answers, always in this order: the business reason,
the technical choice it leads to, the ADR text, the Thinking trick (ADR 0369).
_Avoid_: answer, explanation card (that is `feynman-explain`'s).

**Source mark**:
The one word on each line of a Reveal card and of a Business flow: *cited*, *told*, *general knowledge* or
*assumed*. Not the **Proof mark**, which has *measured* and has no word for a guess; an
*assumed* line becomes a question for the client (ADR 0373).
_Avoid_: confidence, evidence level.

**Thinking trick**:
A named way of thinking with three steps and a "use it again when" line, kept in the skill's
one reference file, an open list (ADR 0374).
_Avoid_: lens, heuristic, tip.

**Business note**:
`~/.claude/learn-the-business/<project>.md` - one row per Business part asked, with the link
to its Sitting page, plus the branches not yet asked and the questions for the client. Never in
a repo (ADRs 0375, 0376, 0466).
_Avoid_: profile (the **Mistake profile**), log, memory.

**Sitting page**:
The one published page of one `learn-the-business` sitting: its Business flow, then each
question and Reveal card in order, republished to the same link as the sitting goes on. The
person answers in the chat, which carries the link, the question and a one-line verdict. Where
the harness cannot publish a page, there is none and the chat carries everything (ADRs
0463-0465).
_Avoid_: quiz page (the person does not answer on it), artifact (the harness's word for any
page), board.

## ER diagram skill terms (dev-workflows plugin)

**ER model**:
The one JSON data block the agent writes for a tiered ER page: its tiers, tables, columns (type,
key, short description), the row meaning and purpose of each table, and every relationship.
The skill's script draws, lays out and checks the page from it; the agent never writes
coordinates. It is kept inside the published page itself, so the page and its model are one
copy (ADRs 0398, 0399).
_Avoid_: schema file (the database's own schema), spec, layout file.

## review-pr terms (dev-workflows plugin)

**PR picture**:
The UML pictures `review-pr` shows the reviewer before its findings: what the PR does and what
it changes. It teaches by showing; it asks nothing and the review never waits on it - the
reviewer asks when they want to (ADRs 0414, 0415).
_Avoid_: walkthrough (that is `problem-description`'s page), lesson, quiz.

**Re-review**:
A `review-pr` run on a PR where the person running it has already submitted a review. It starts
from the commit that review was on, and gives every open review thread one verdict - ADDRESSED,
NOT ADDRESSED or DISPUTED (ADR 0416).
_Avoid_: second review, follow-up review.

**Area**:
One part of a big PR that gets its own subagent review: a project or top folder, with a test
project counted in the area of the code it tests; at most five per PR (ADR 0417).
_Avoid_: chunk, slice, module.

**Criteria table**:
The table in a `review-pr` report that compares the ticket the PR fixes with the PR: one row per
AC line and logic rule of the ticket, with what the PR does and a result (ADR 0491).
_Avoid_: **Resolve check** (that judges the whole ticket before it is resolved), **Task table**.

## open-pr terms (dev-workflows plugin)

**PR check record**:
What `open-pr` found when it checked a branch, written for one head commit: the findings with
their weights and the draft it showed. The hook reads it before a pull request may be opened
(ADR 0482).
_Avoid_: check record (that is `my-work`'s `findings.json`), readiness report, checklist.

**Parent pull request**:
The open pull request whose branch a stacked branch was cut from. It is the base of the new
pull request and merges first (D-037).
_Avoid_: upstream PR, base PR, dependency.

## usual-practice terms (dev-workflows plugin)

**Usual practice**:
What people outside the project do about one design question: a formal standard, the
platform owner's documentation, a practice the field accepts, or a named design pattern.
The person asks for it before answering a question; it supports the decision and never
makes it (D-046, D-048).
_Avoid_: industry standard (one of the four kinds only), best practice (says one option is
best for everyone).

**Source kind**:
The label on each row of a Practice card that says which of the four kinds of source the row
rests on: formal standard, platform documentation, accepted practice, named pattern (D-048).
_Avoid_: grade (that is `verify-then-advise`'s strength of evidence), **Source mark**,
**Proof mark**.

**Practice card**:
What `usual-practice` shows: the short answer, one row per option on the table with its link
and Source kind, whether the earlier recommendation stands, where the practice does not fit
the project, and the kinds searched and skipped. Always the same five parts (D-049).
_Avoid_: report, research findings (a `research` Decision ticket's output), **Reveal card**.

## debug-mantra terms (dev-workflows plugin)

**Debug session**:
The turns from the moment `debug-mantra` is loaded until the cause is found with all four steps
done, or until the person says stop or changes the subject. It can be shorter than the
conversation, and one conversation can hold more than one (ADR 0487).
_Avoid_: session (that is the whole conversation), debug run.

**Debug record**:
What the agent did for each of the four steps in a Debug session, with a ledger: one row per run,
its proof, its result and whether it fits the cause. The debug-mantra gate checks it before an
answer may end (ADRs 0484, 0486).
_Avoid_: check record (that is `my-work`'s `findings.json`), ledger (one part of it), post-mortem.

## scrutinize terms (dev-workflows plugin)

**Review record**:
What one `scrutinize` run writes down before its report: the goal and the simpler way it weighed,
the paths it traced, each claim as holds, does not hold or not checked, the findings and the
verdict. The hook compares it with what was really opened and run (ADRs 0488 to 0490, D-059).
_Avoid_: check record (that is `my-work`'s), **PR check record** (`open-pr`'s), report (what the
person reads).
