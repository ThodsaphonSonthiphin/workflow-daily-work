# PLAYBOOK — the daily-work arc

One page: **what to reach for, when.** The only command you must remember is
**`/daily`** (installed as `/dev-workflows:daily` — typing `/daily` finds it via
autocomplete). Everything else is reachable from there or from this page.

## The daily circle

```mermaid
flowchart TD
    DAILY(["⌨ /daily"]) -.start.-> START
    DAILY -.work.-> WORK
    DAILY -.file.-> FILE
    DAILY -.report.-> REPORT
    DAILY -.wrap.-> WRAP

    subgraph CIRCLE [" the daily circle "]
        START["☀️ 1. START<br/><b>ado-backlog:my-work</b><br/>the board + knowledge base: one pick"]
        WORK["🔧 2. WORKING<br/><b>situational toolbox</b><br/>(see router below)"]
        FILE["📋 3. FILING<br/><b>findings-to-ado-backlog</b> (batch)<br/><b>ado-create-work-items</b> (direct)"]
        REPORT["📣 4. REPORTING<br/><b>management-talk</b>"]
        WRAP["🌙 5. WRAP-UP<br/><b>invoice-generator</b><br/>Tribletext from commits<br/>+ <b>reflect</b> (learn beat)"]

        START --> WORK
        WORK --> FILE
        FILE --> REPORT
        REPORT --> WRAP
        WRAP -- next day --> START
    end
```

| Station | Say | Skill that runs |
|---|---|---|
| 1. START | `/daily start` | `ado-backlog:my-work` — the board (your Azure DevOps tickets with their GitHub pull requests), your knowledge base laid over it, and one piece of work to do next (`github-my-work` for a GitHub-Issues project) |
| 2. WORKING | `/daily work` | the situational router below |
| 3. FILING | `/daily file` | `findings-to-ado-backlog` (batch) or `ado-create-work-items` (direct) — GitHub twins on request |
| 4. REPORTING | `/daily report` | `management-talk` |
| 5. WRAP-UP | `/daily wrap` | `invoice-generator` — run it every day; it builds from commits — then the optional `reflect` learn beat |

## WORKING — the situational router

```mermaid
flowchart TD
    WORK{"🔧 WORKING<br/>what's happening?"}

    WORK -- designing something --> GTP["grill-then-plan"]
    GTP -. no plan needed .-> SGWD["sp-grill-with-doc"]
    WORK -- too big for one session --> DMAP["chart-map<br/>(/decision-map:chart)"]
    WORK -- continuing a charted map --> DMW["work-map<br/>(/decision-map:work)"]
    DMAP -. next session .-> DMW
    WORK -- advising on a system --> SDV["study-design-verify"]
    WORK -- advising on cert / market / vendor facts --> VTA["verify-then-advise"]
    WORK -- what do people usually do? before I answer --> UP["usual-practice<br/>(/std)"]
    WORK -- auditing names/mappings --> NA["naming-audit /<br/>fit-gap-analysis"]
    WORK -- what is this? / too long, can't read --> FE["feynman-explain"]
    WORK -- what does this one condition mean? --> EC["explain-condition"]
    WORK -- make flashcards to remember this --> LWF["learn-with-flashcard"]
    WORK -- I own this but do not understand it --> ATU["asking-to-understand<br/>(/ask)"]
    WORK -- I can build it but cannot say why the business needs it --> LTB["learn-the-business"]
    LTB -. make review cards from the note .-> LWF
    WORK -- my own English is wrong --> PEW["practice-english-writing"]
    ATU -. want it explained instead .-> FE
    FE -. want it clickable .-> PD
    WORK -- explaining a problem --> PD["problem-description"]
    WORK -- why does this exist? --> TT["ticket-trace"]
    WORK -- is this logic / value right? --> WTL["why-this-logic"]
    TT -. per-row, with a verdict .-> WTL
    WORK -- working a ticket, start to resolve --> RTT["resolve-the-ticket"]
    WORK -- second opinion --> SC["scrutinize /<br/>dual-verifier"]
    WORK -- new legacy codebase --> DTL["drive-to-legacy"]
    WORK -- new CRM / D365 org --> CA["crm-archaeology"]
    WORK -- need a full SA/design document --> SAD["sa-doc"]
    WORK -- publish a page outsiders will read --> DWS["document-what-shipped<br/>(/dev-workflows:document-what-shipped)"]
    WORK -- planning my own growth --> CG["career-growth"]

    WORK -- 💥 something broke --> DM["debug-mantra<br/>(diagnose)"]
    WORK -- hand-work in a console I cannot write to --> GAV["guide-and-verify"]
    GAV -. after-check fails .-> DM
    WORK -- bringing up a new system beside an old one --> AAV["architect-and-verify"]
    AAV -. a test fails with everything done .-> DM
    DM --> Q{"fix involves a<br/>design choice?"}
    Q -- no, mechanical --> FIX["fix it"]
    Q -- yes --> GTP2["grill-then-plan<br/>(capture decision first)"]
    GTP2 --> FIX
    FIX --> PM["post-mortem"]
    PM --> MT["management-talk"]
    WORK -- need a test-case suite --> GTC["generating-test-cases"]
    PM -. regression case .-> GTC
    GTC -. fails/TBD .-> FILEHINT["findings-to-ado-backlog"]
```

| When… | Reach for |
|---|---|
| designing something new | `grill-then-plan` |
| designing something new, but you do NOT need a written plan afterward | `sp-grill-with-doc` — the same domain-aware grilling (terminology challenged, contradictions with the real code surfaced, `CONTEXT.md` and ADRs kept current as decisions land), stopping before the plan hand-off. Despite the prefix it is **not** a vendored superpowers copy |
| an effort too big for one session (foggy, multi-session) | `chart-map` (`/decision-map:chart`) — chart the destination, the decision tickets and the fog, then sweep the ten areas you did not raise (security, identity, data, deploy, operations, …); the map lands in the Map home a `Decision maps: <folder>` line in CLAUDE.md names (default `docs/decision-map/`), or on GitHub Issues as an issue + sub-issues. Re-run it on an existing map to sweep it |
| continuing a decision map already charted | `work-map` (`/decision-map:work`) — claim and resolve exactly one decision, then stop |
| something broke | `debug-mantra`, then the debug chain below |
| advising on how a system should work | `study-design-verify` |
| advising on cert / market / vendor facts (outside the codebase) | `verify-then-advise` |
| you must answer a design question and want to know what people usually do first - "ปกติเขาทำยังไง", "industry standard", "search on web", "any design pattern?" | `usual-practice` (`/std`, `/std deep`) - searches the platform owner's own documentation (Microsoft Learn for a Microsoft product), formal standards, accepted practice and named design patterns, chosen by the question, and shows one **Practice card**: the short answer, one row per option a/b/c with its link and kind of source, whether the earlier recommendation stands, where the practice does not fit the project, what was searched and skipped. Only on your ask; it never chooses for you; 6 pages, 20 with `deep`. A Stop hook holds the turn until every link on the card was opened in that turn. Not `verify-then-advise` (is this product still current?) (ADR 0483, D-046 to D-055) |
| auditing names / labels / mappings | `naming-audit` / `fit-gap-analysis` |
| "what is this / how does it work?" — or an answer came back too long to read | `feynman-explain` (`/feynman`) — fixed short card: plain explanation, the fuzzy parts named, gaps filled from real evidence, 30-second line |
| "what does this condition / branch / node mean?" — one check in a flowchart, an if, a filter, an expression term ("X หมายความว่าไง", "คือยังไงนะ") | `explain-condition` (`/dev-workflows:explain-condition`) — the same five parts every time: the meaning in one bold line, how it works step by step on the real expression, a table of real test rows that pass and fail, the reasons with their source, the `file:line`. Not `feynman-explain` (a whole concept) or `why-this-logic` (is it right, with a verdict per row) (ADR 0289) |
| turn what you just asked and learned into long-term memory - "ทำ flashcard", "ทบทวน", "เปลี่ยน short term memory เป็น long term memory", "quiz me with cards" | `learn-with-flashcard` (`/dev-workflows:learn-with-flashcard`) - a flashcard page with spaced review: programmer-level cards (each flow's name, inputs with keys, outputs, tables, choice values, logic), every logic answer a Mermaid flowchart + a real example + its source; built from one template and checked by a script before it is published. Not `asking-to-understand` (questions one at a time) or `problem-description` (one walkthrough) (ADR 0334) |
| work you OWN but do not understand — a map/plan/pipeline an AI built for you, or "ถามให้คิดหน่อย" / "grill me" | `asking-to-understand` (`/ask`) — the Socratic side of `/feynman`: one evidence-grounded question per turn, symptom pushed to mechanism, stops when you state the rule |
| you can build a part but cannot say why the business needs it - "ถามเรื่อง business", "ถามธุรกิจของงานนี้", "ask me about the business behind this" | `learn-the-business` (`/dev-workflows:learn-the-business`) - first the business flow as it is now around the part you are touching (a table, field, flow, rule, role, report or integration): three to seven lines of who does what and hands the work to whom, each with its source. Then one business question per turn that the flow gives the facts for but not the answer, then one step backward at a time until a business origin - a person, money, a law or a contract - or five questions. You answer first; the card then gives the business reason, the technical choice it leads to, the ADR's own sentence and a named thinking trick with the step your answer stopped at. Every line is marked cited / told / general knowledge / assumed, and an assumed line becomes a question for the client. The note of what was asked lives at `~/.claude/learn-the-business/<project>.md`, never in git. Not `asking-to-understand` (the mechanism, no reveal) or `why-this-logic` (one value, with a verdict). Where the harness can publish a page, the sitting is shown on a private Sitting page - UML pictures, every fact numbered and marked - checked by a bundled script and, in Claude Code, by a publish hook; you still answer in the chat (ADRs 0368-0377, 0389-0391, 0410, 0463-0473) |
| the agent's *last message* lost you — "wait", "หา?", "งง", "say that again" | `wait-what` (`/wait-what`) — re-pitches that one message with a little context, in ASD-STE100 Simplified Technical English, using `CONTEXT.md`'s ubiquitous language. Vendored verbatim from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT); manual invocation only |
| the work has to TRAVEL — another harness, another machine or repo, a colleague, a forked side task, or a Claude Code cloud session | `handoff` (`/dev-workflows:handoff [cloud] "<what next>"`) — compacts the live thread into one handoff document (refs, not copies; secrets redacted; suggested skills named); default lands in temp, `cloud` commits and pushes it into `docs/superpowers/handoffs/` because a cloud session clones from GitHub. Usable at any moment; the 🚀 footer of `/daily` reminds you. Vendored from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT) and MODIFIED (ADRs 0227–0229); manual invocation only |
| your own English is the problem — you are writing a message, commit or PR and the English is wrong or does not sound right ("แก้อังกฤษให้หน่อย", "is my English right", "make this sound natural") | `practice-english-writing` (`/practice-english-writing`) — Thai or broken English in; the smallest correction with every change labelled by error class and explained in Thai, then the natural version. Detects the register, so a subjectless commit subject is not "corrected" into prose. `practice` drills you on your own recorded mistakes, hardest on the classes you have not learned yet. Writing only — for English you are trying to UNDERSTAND, use `/feynman` |
| explaining a complex problem | `problem-description` |
| "why does this code/ticket exist?" | `ticket-trace` |
| "is this condition / value right, and where does it come from?" — a filter, a threshold, a mapping, a default you did not write | `why-this-logic` (`/dev-workflows:why-this-logic`) — one row per decision point, each with its source and one proof mark (cited / told / measured) and one verdict (matches / contradicts / no source / cannot check); searches git, the ticket and its images, your folder, specs, scripts and tests before asking; never opens a live system without a yes; explains every row in plain words, then asks one question until you can state the rule; writes `docs/why/<thing>.md`. Pointed at a requirement instead — a spec section, acceptance criteria, a sentence, an R-ID — it runs forward: each statement gets an ID, is traced to the decision points that implement it and the tests that assert it, and lands in `docs/why/requirements.md`, the register that is the traceability matrix (implemented / untested / not found / source changed). Not `ticket-trace` — that answers why for one line and stops (ADRs 0261–0281) |
| working a ticket, from the first read to Resolved - "resolve the ticket", "work on this ticket", "what is next on this ticket", "is this ticket ready to resolve", "ticket นี้ resolve ได้ยัง", "brief me on this ticket" | `resolve-the-ticket` (`/dev-workflows:resolve-the-ticket`) - the one door for a ticket (Azure DevOps or GitHub Issues). Give it the URL: it reads the ticket, its parent and children and the files, says which of four stages comes next and asks once. Briefing: the family, the files, the open points sorted by what they do to the work. Plan: groups 1 and 2 of those points on one Decision map per Feature, by loading `chart-map` / `work-map`, one call at a time. Do and verify: `guide-and-verify` for click work, `sp-writing-plans` for code work, each handed the row list. Check: one row per AC line, logic rule and child - pass (cited / measured / told), no test, fail, stale, differs, open - a test counts only when its Given / When / Then match the row; READY or NOT READY; on READY a closing comment to paste, on NOT READY the skill for each gap, offered. A Feature's URL walks its children one at a time. It does no work itself, loads a skill only on a yes, and never writes to the tracker. Not `dual-verifier` (one diff). It holds a ticket NOT READY while a runbook step that must be done again in another environment has no Task on the board (ADRs 0316-0333, 0335-0355, 0430) |
| a picture that has to be read - a screenshot, a ticket attachment, an exported image - and a specific question about it | `read-picture` — answers one named question per picture and records it in the project's `picture-record.jsonl`, so no later run and no other skill re-reads the same image for the same question. Called by `document-what-shipped` and `ticket-trace`; usable directly |
| second opinion on a plan or a local diff | `scrutinize` (plans / local diffs) / `dual-verifier` (completed work) |
| reviewing a GitHub pull request (by number or URL), also a re-review, a big PR or a PR of another repo | `review-pr` — reads the PR's GitHub issues and Azure DevOps tickets (AB#) as its criteria and shows a **Criteria table** (every line of the ticket the PR fixes, with a result; a hook holds the review until it is complete), gets the code without touching anyone's work (another repo through an existing clone's temporary worktree), shows a UML **PR picture** of what it changes before any finding and never waits on it, checks every open review thread (ADDRESSED / NOT ADDRESSED / DISPUTED), starts a **re-review** from the last reviewed commit, splits a PR over 1,000 lines into at most five **areas** reviewed in parallel by `scrutinize` with a seam check, reports a branch behind its base as a finding and never rebases, then send back (one review, inline comments on diff lines) / fix it (the option names whose branch and which approvals the push drops) / chat only. A local uncommitted diff goes to `scrutinize` directly (ADRs 0414-0423) |
| a review that the AI Driver already wrote and that waits as a Draft ("review from ai drive", "ai drive มีแจ้งเตือน", "Draft ready") | `review-from-ai-drive` — compares every waiting Draft with GitHub first (already posted, new commits, closed), tests the findings against the code, shows one table of what is incomplete, too strong, wrong or missed, changes the Draft by one edit order on your yes, and sends only through the Driver. For a PR the Driver has not reviewed: `review-pr` |
| opening a pull request for your own branch, or updating the text of the one it has | `open-pr` — checks the branch (rebased on its base, ticket tag on every commit, no secret in the diff, no attribution line), writes the title and description in the review format (Work item, Depends on, quoted Done when, Tests with Not tested, What needs your approval), shows the draft, and opens only on your yes; never says a tool wrote it, never rebases, never a State-changing keyword; the PR gate checks every `gh pr create` and `gh pr edit` before it runs (ADRs 0481, 0482) |
| unfamiliar legacy codebase | `drive-to-legacy` |
| unfamiliar Dynamics 365 / Dataverse org | `crm-archaeology` |
| need a full SA&D document (use cases, diagrams, data dictionary) | `sa-doc` |
| a page outsiders will read is about to be written or corrected - a user manual, a process and flow page, a release note, a runbook, a rules page | `document-what-shipped` (`/dev-workflows:document-what-shipped`) - one page per run, every fact measured in three places (code, platform automation, live record), a numbered shot list before drafting, and it stops at the draft until you say publish. Publishes to an Azure DevOps wiki, a GitHub wiki, a repo `docs/` folder or a plain markdown folder. Manual invocation only |
| a change only a human can make by hand, in a console you cannot write to (CRM, cloud portal, DNS, SaaS admin, CI settings, a database GUI) | `guide-and-verify` — measure the live baseline first, hand over Go to / Do / Do not / verify-yourself steps one at a time, then prove it landed read-only in a channel other than the one they edited in — and when an after-check fails, it hands off to `debug-mantra` (Freeze line first, saved-is-not-applied as hypothesis #1) and returns with a Corrected step, never "try again"; every step ends with an Other-environments line (travels / do again / this environment only), and when the runbook is done the next environment's work goes on the board as an Environment Story with one Task per ticket - drafted, approved, then created through `ado-create-work-items` (ADRs 0214–0220, 0424–0431) |
| bringing up a new system that must work with an old one — it needs the old system's data or logins, firewall rules, software on a server | `architect-and-verify` — the architecture document, proven row by row: three questions about the new system first, then a needs table (what it must get from the old system), a connection table and a prerequisite table whose rows are the source of every arrow and every test; five UML views drawn in Mermaid; every fact marked measured or told; every change guided in the same eight steps; a test that fails with everything done hands off to `debug-mantra`. One document per environment, to-be until every row has passed, then as-built. Not `guide-and-verify` — that is one hand-made change in a console, with no architecture to write. At as-built it drafts one Task for the next environment's document (ADRs 0231–0259, 0432) |
| need a repeatable test-case suite (feature / change / fixed bug) | `generating-test-cases` |
| planning my own growth / quarterly career review | `career-growth` |
| "what did we learn?" — after a painful session or a debugging round | `reflect` — captures the DELTA (what went wrong, what was slow, what got corrected) and routes each lesson to where it will fire again: an owned skill, a project `CLAUDE.md`, a cross-project `GOTCHAS.md`, or memory. Not a what-was-done summary (that is `invoice-generator`), not one bug's root cause (that is `post-mortem`) |
| confirm an edit actually went live everywhere, check the plugin cache, or a skill still behaves like the old version | `copy-audit` — find every copy of a plugin or skill on this machine and prove which are stale by content hash, never by name or version number alone; reports and repairs nothing itself |

### Vendored superpowers skills (ADRs 0071, 0074, 0084)

Six upstream `superpowers` skills are vendored here under an `sp-` prefix so their
reviewer dispatches reach this repo's reviewer instead of the built-in one. Prefer the
`sp-` copy over the upstream skill of the same name; every *other* superpowers skill is
unchanged and used as normal.

| When… | Reach for |
|---|---|
| a dispatched reviewer subagent needs to run a review | `scrutinize-dispatch` — the scoped counterpart to `scrutinize`; emits `Critical/Important/Minor` and a spec-compliance verdict. Not for human-facing review — that is `scrutinize` |
| brainstorming a feature before implementation | `sp-brainstorming` — displaces `superpowers:brainstorming` |
| writing an implementation plan from a spec | `sp-writing-plans` — displaces `superpowers:writing-plans` |
| executing a written plan in a separate session | `sp-executing-plans` — displaces `superpowers:executing-plans` |
| executing a plan task-by-task with dispatched subagents | `sp-subagent-driven-development` — displaces `superpowers:subagent-driven-development`; its reviewer dispatches route to `scrutinize-dispatch`, except the re-review, which is deliberately left unrouted (ADR 0084) |
| requesting a code review before merge | `sp-requesting-code-review` — displaces `superpowers:requesting-code-review` |
| receiving and triaging review feedback | `sp-receiving-code-review` — displaces `superpowers:receiving-code-review` |

### The debug chain (ADRs 0003 + 0011)

```
something broke → debug-mantra (diagnose)
   ├─ fix is mechanical/obvious   → fix → post-mortem → generating-test-cases → management-talk
   └─ fix involves a design choice → grill-then-plan (document the decision FIRST)
                                     → fix → post-mortem → generating-test-cases → management-talk
```

The chain flows into REPORTING by itself: post-mortem's output is what
management-talk reshapes for the channel.

**It runs both ways.** If you enter `grill-then-plan` directly to design a fix
for something that misbehaves but the cause isn't verified yet, it hands off to
`debug-mantra` first, then grills against the confirmed cause (ADR 0011). One
invariant guards both entry points: **never plan a fix on an unverified cause.**

## Outside the daily arc

Skills that are not part of a working day. They live in their own opt-in plugins
and are reached by name, never through `/daily` (ADR 0307).

| When… | Reach for |
|---|---|
| a day of phone footage in Meta's Edits app should become a vlog cut on the beat of a song — or a vlog it cut needs a correction ("make the beach shot longer") | `cut-vlog` (`/media-workflows:cut-vlog <edits project name>`) — your style rules first (`~/Movies/cut-vlog/style.md`), then a song list to pick from, a shot plan sheet to approve, every edit read back and compared with the plan by tested scripts, and every export a new numbered file checked with ffprobe. Mac + Edits only; stops if the Edits tools do not load (ADRs 0290–0314) |
| a trip's footage sits in a trip folder (one subfolder per device) and should become the day-by-day vlogs, or one day of it should be made again | `trip-vlog` (`/media-workflows:trip-vlog <trip folder>`) — SPAutoCut stitches the 360 clips, cuts one 9:16 and one 16:9 video per day into `<trip>/_vlog/`, reads AutoCut's QA and fixes a video with an error, keeps `run.log`, and sends one push when the run ends; you watch and upload by hand. Mac + an SPAutoCut checkout (ADR 0478) |

## /daily usage

- **`/daily`** — shows the 5-station menu. Pick a number. If a `daily-state.md`
  exists at the repo root, `/daily` first prints a one-line **welcome-back** (where
  you left off + the suggested next step) before the menu.
- **`/daily <station>`** — jumps straight there: `start` · `work` · `file` ·
  `report` · `wrap` (synonyms accepted: `morning`, `stuck`, `findings`, `status`,
  `done`). An unrecognized word falls back to the menu — never an error.
- **`/daily save "<note>"`** (synonyms `pause` · `checkpoint`) — the resume
  accelerator, NOT a sixth station. Captures your circle position + the explicit
  next step into `daily-state.md` (one per repo, at the git root) and offers to
  commit. `/daily wrap` writes the same snapshot at end of day. The next session's
  `/daily start` reads it back. Helper: `scripts/daily-state.py` owns the YAML;
  git stays in the skill, assisted and never automatic (ADR 0014). Its twin for when the work leaves this machine is `/dev-workflows:handoff` (ADR 0229).

## Maintenance rule

**Every new skill adds one row to this file, in the same commit.** A skill missing
from the playbook is invisible (see the convention in [CLAUDE.md](CLAUDE.md), and
ADR [0001](docs/adr/0001-playbook-plus-daily-router.md)).
