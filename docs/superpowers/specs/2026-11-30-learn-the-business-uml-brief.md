# Brief — learn-the-business: add the UML diagrams that fit each Business part

> **Settled 2026-12-06** by ADRs 0467-0473 and
> [the Sitting page spec](2026-12-06-learn-the-business-sitting-page-design.md). Kept as the
> input it was.

> Input for a `grill-then-plan` session. This is a brief, not a spec: it says what was asked,
> what stands in the way today, and which questions the grill has to settle. Nothing here is
> decided yet. The spec, the ADRs and the plan come out of the grill.

```mermaid
flowchart TD
    REQ["Request (Pon, 2026-11-30):<br/>add the UML that fits to learn-the-business"] --> NOW["Today: the Business flow is<br/>3-7 plain text lines (ADR 0390)<br/>Mermaid and BPMN were rejected"]
    NOW --> MAP["Candidate: one UML diagram per<br/>Business part kind (section 3)"]
    MAP --> WHERE{"Where does the UML go?<br/>(Q1, Q3)"}
    WHERE --> W1["before the question:<br/>replaces or sits beside the flow"]
    WHERE --> W2["in the reveal card:<br/>teaches how to model the answer"]
    WHERE --> W3["in the Business note or a page:<br/>a lasting picture of the domain"]
    W1 & W2 & W3 --> RULES["Rules that still apply:<br/>Source marks (0373), what not why (0390),<br/>facts but not the answer (0391), UML subset + legend (0363, 0386),<br/>harness-neutral, Beginner level"]
    RULES --> OUT["Grill output: spec, ADRs, plan"]
```

## 1. The request

> ปรับแก้ learn business skill ใส่ uml ที่เกี่ยวข้อง ทำเป็น md file เพื่อถาม /grill-then-plan

Change the `learn-the-business` skill so that it uses the UML diagrams that fit the part being
asked about. "The UML that fits" is not yet defined: section 3 proposes a mapping.

## 2. What the skill does today

Files: [SKILL.md](../../../plugins/dev-workflows/skills/learn-the-business/SKILL.md),
[thinking-tricks.md](../../../plugins/dev-workflows/skills/learn-the-business/references/thinking-tricks.md).
Decisions: ADRs 0368-0377 and 0389-0391.

- **② Show** prints the **Business flow**: three to seven numbered lines, each "who - does
  what - hands to whom", with one Source mark per line and `▶ ... ← คุณอยู่ตรงนี้` on the
  part's own line. Shown once per sitting.
- **③ Ask** asks one question whose facts are on the flow and whose answer is not (ADR 0391).
- **⑤ Reveal** prints the card: ① business, ② technical, ③ ADR, ④ thinking trick. No picture.
- **⑥ Note** writes one row to `~/.claude/learn-the-business/<project>.md`.

**The rule this request runs into directly.** SKILL.md says: "Plain text lines, as above -
not a diagram language. The flow is read in the chat, and it must look the same in every
harness." ADR 0390 rejected two diagram options:

| rejected in ADR 0390 | the reason given |
|---|---|
| a Mermaid diagram | "the flow is read in the chat, where a diagram language may show as source text" |
| a BPMN diagram | "BPMN's symbols must be learned first" |

Both reasons apply to UML as well. So this work either amends ADR 0390 (plain lines stay the
default and UML is added somewhere else) or supersedes it (UML replaces the plain lines). In
both cases the change needs a new ADR, and ADR 0390 gets a supersession banner in the same
commit (CLAUDE.md: "A superseded design doc gets its banner in the same change").

## 3. Candidate mapping — Business part kind to UML diagram

The six kinds come from the skill's own table. For each kind, the UML diagram that answers the
same business question:

| kind | business question (from SKILL.md) | candidate UML | why it fits | risk |
|---|---|---|---|---|
| process | how does the real work move, who hands to whom | **Activity diagram with partitions (swimlanes)** - one lane per role | a Business flow line (person, action, handoff) maps to lane, action and an arrow that crosses lanes | wide in a terminal; decisions and guards may show the "why" |
| process (messages, timing) | who sends what to whom, in what order | **Sequence diagram** - one lifeline per role | the right picture when an email, report or phone call is the handoff | turns into a mechanism picture if lifelines are systems, not people |
| data | what real thing does this stand for | **Class diagram as a domain model** - business names and multiplicities, no columns and no types | shows "one case has many creditors" without a table name | overlaps `er-diagram` (ADR 0408: tables and columns of a real system) |
| rule (a status or lifecycle) | who set it, and what happens if it is wrong | **State machine diagram** - the states of one business thing | a status choice value is a state; a rule is a guard on a transition | `problem-description`'s state-machine pack is explicitly **not** called UML (ADR 0386) |
| people | who may do what, and why not the others | **Use case diagram** - actors, use cases, system boundary | shows who may and who may not on one picture | a use case diagram says little on its own; it needs the flow beside it |
| output | who reads it, and what do they do next | activity (the reader's lane) or sequence | the reader and their next action are the point | — |
| connection | why must the program talk to that system | **Sequence diagram** across the organisation boundary | lifelines are the two organisations or their people | component and deployment diagrams were left out: they show the mechanism |

Question for the grill: is this the right set, and which of these are in the first version?

## 4. Rules that already stand and still bind any diagram

| rule | source | what it means for a diagram |
|---|---|---|
| Every line carries a Source mark | ADR 0373 | every node and every arrow needs a mark - on the shape, or as a number keyed to a list under the picture |
| A step no source states is `?` and *assumed*, and goes to the client questions | ADR 0390 | an *assumed* node must look different (a dashed outline or `?`) and still reach the note |
| What happens, never why | ADR 0390 | no UML note, guard or label that states a reason |
| The question's facts are on the picture, the answer is not | ADR 0391 | the diagram must carry every fact the question names, by step or node number |
| A picture called UML follows a small correct subset and carries a legend | ADRs 0363, 0386 | either the skill keeps a UML rule set for each diagram it draws, or it does not call the picture UML |
| Beginner level: a gloss on first use | SKILL.md | the UML symbols need a gloss too - the reason ADR 0390 gave against BPMN |
| Harness-neutral (Claude Code and Antigravity) | CLAUDE.md conventions | no Claude-Code-only tool (Artifact) on the required path |
| Terminal diagrams use Unicode box drawing | ADR 0010 | the existing answer for a picture in a live terminal session |
| Every skill-generated Markdown document opens with a Mermaid overview | ADRs 0005-0009 | applies only if the diagram goes to a file; the chat flow was ruled outside it (ADR 0390) |
| The note is one file per project, outside every repo | ADR 0375 | a diagram saved to the note stays out of git too |

## 5. Neighbours and boundaries

| skill | what it draws | overlap to settle |
|---|---|---|
| `er-diagram` (designed 2026-11-27, ADRs 0398-0409) | tables, columns and relationships of a real system, on a published page | a domain class diagram for a data part - draw it in learn-the-business, or hand off? |
| `problem-description` | step-by-step walkthroughs; a sequence mode and a UML kit with class and activity skeletons (ADRs 0360-0366, 0382, 0386) | reuse its UML rule set (ADR 0363) or its kit? The kit is HTML for a published page, not chat |
| `sa-doc` | a full SA&D document with its own use case and ER diagrams | a use case diagram for a people part |
| `architect-and-verify` | architecture documents with UML views in Mermaid (ADR 0235) | none expected: that is the system's structure, not the business |
| `asking-to-understand` | the mechanism | a diagram of the code's flow belongs there, not here |

## 6. Questions for the grill

In the order they block each other. "Leaning" is where I would start; it is not a decision.

1. **What is the UML for?** (a) the picture before the question, in place of or beside the
   Business flow; (b) part of the reveal - the card shows how the answer is modelled in UML,
   so the person learns the notation from their own answer; (c) a lasting domain picture
   that grows in the note across sittings. *Leaning: (b) first, because it keeps ADR 0391's
   "facts but not the answer" intact - a diagram before the question risks showing the
   answer.*
2. **Which diagram types, and is the choice by kind fixed or judged per part?** Section 3 is
   the starting point. One diagram per question, or more?
3. **Where is it drawn?** (a) in the chat, as a Unicode box-drawing terminal diagram (ADR
   0010); (b) Mermaid in the chat (rejected once by ADR 0390); (c) a published page (like
   `er-diagram`, but not harness-neutral); (d) Mermaid in the Business note, which the person
   opens in an editor preview; (e) plain lines in the chat plus UML in the note.
   *Known trap for (a): Thai vowel and tone marks have zero width, so a box drawn around Thai
   text in a monospace terminal comes out misaligned.*
4. **What happens to ADR 0390?** Amend it (plain lines stay the default) or supersede it.
5. **How does a Source mark sit on a diagram?** On each shape, or as numbers keyed to a list
   under the picture. How does an *assumed* shape look?
6. **How correct must the UML be?** A rule set and a legend per diagram type (ADR 0363), in a
   new `references/uml-for-business.md`; or reuse `problem-description`'s rules; or do not
   call it UML (ADR 0386).
7. **Size limits.** The flow is three to seven lines. What are the limits in lanes, nodes,
   lifelines and states?
8. **The question rule.** Which UML elements can leak the answer - a guard, a note, a
   decision label - and how does the skill keep them off the picture?
9. **New thinking tricks?** For example "find the actor" (use case) or "follow the state"
   (state machine) for `references/thinking-tricks.md`.
10. **The note.** Does the diagram go into the note? In what shape, and does it grow across
    sittings?
11. **Boundaries.** One "not for" line each way with `er-diagram`, `problem-description` and
    `sa-doc`?
12. **Tests.** What eval or fixture proves the skill draws the right diagram for each kind,
    with marks and a legend?

## 7. What the change will touch (to check in the plan)

- `plugins/dev-workflows/skills/learn-the-business/SKILL.md` - steps ②, ③ or ⑤, the worked
  example, the red flags, the handoffs.
- A new reference file for the UML rules, if Q6 says so.
- `references/thinking-tricks.md`, if Q9 adds tricks.
- New ADRs in the repo-root `docs/adr/`, numbered from the global maximum across every ref
  and worktree (ADR 0056), with the `workflow-daily-work-` prefix (ADR 0093). The highest
  number seen on `main` today is 0409; check again before merging.
- A supersession banner on ADR 0390, and possibly on the 2026-11-21 learn-the-business
  design spec.
- `CONTEXT.md` - the **Business flow** entry, and a new term if a new picture gets a name.
- `PLAYBOOK.md` - the `learn-the-business` row.
- The description of any neighbour skill that gains a "not for" clause.
- `plugins/dev-workflows/.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`
  versions, bumped from the global maximum.
- The generated repo-root `skills/` tree, regenerated.

## 8. Out of scope

- UML for the mechanism of a part (trigger, filter, action) - `asking-to-understand`.
- Component and deployment diagrams.
- Bringing `problem-description`'s state-machine pack up to UML (ADR 0386 left that open).
