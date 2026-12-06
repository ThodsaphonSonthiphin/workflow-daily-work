# learn-the-business: the Sitting page - design

Date: 2026-12-06. Decided by Pon in a grill-then-plan session. ADRs 0463-0473.
Mockup (design baseline, ADR 0472): https://claude.ai/artifact/XbyQXmLVYbCQyAR53Gz45F
(version `1796525472-b602`).

```mermaid
flowchart TD
    G["① ground search"] --> S["save each source that is not on disk<br/>as text under the note's folder"]
    S --> B["fill references/sitting-page.html:<br/>Mermaid picture + JSON block + source list + legend + question"]
    B --> C{"scripts/check-sitting-page.py"}
    C -->|fail| F["read the source again,<br/>or lower the mark to assumed"] --> B
    C -->|pass| P["publish the whole page<br/>(same link all sitting)"]
    P --> H{"PreToolUse hook<br/>(Claude Code)"}
    H -->|"check fails"| D["denied - no override"] --> F
    H -->|pass| L["chat: link + bold question"]
    L --> A["person answers in the chat"]
    A --> V["chat: one-line verdict (+ one push)"]
    V --> R["page: card with the redrawn picture<br/>+ next question; check, publish again"]
    R --> N["note row, with the page link"]
    N -->|"next step backward, up to 5"| B
```

## 1. What changes and why

Today the sitting runs only in the chat: the Business flow is 3-7 plain lines (ADR 0390), and
the card is text. Pon asked for an artifact page to ask from. The page becomes the **Sitting
page** (CONTEXT.md): the sitting's board, drawn in UML. The person still answers in the chat.
Every fact on the page carries a Source mark, and a check stops a page whose sources do not
check out.

| ADR | Decision |
|---|---|
| 0463 | The page shows the sitting; the person answers in the chat. No `db`, no `sample`. The page is optional: with no page, the chat carries everything, as today. |
| 0464 | With a page, the chat carries the link, the bold question, a one-line verdict, the push and the next question. The flow, the card and the source list are on the page only. |
| 0465 | One page per sitting. "continue" adds to the same page (same slug, republished). |
| 0466 | The note's *Asked* table gets a `page` column; `-` when there was no page. |
| 0467 | UML: an activity diagram (one partition per person) or a sequence diagram (one lifeline per person). Other UML only when neither carries the fact, with a one-line reason on the page. Accepts ADR 0410. |
| 0468 | The card redraws the same picture: the reason's path highlighted, the rest faded. |
| 0469 | A line style per mark (cited solid, told dotted, general knowledge grey, assumed red dashed with `?`); the weakest mark wins. Every node has a number; an arrow has one when it carries its own fact. A numbered source list under the picture. |
| 0470 | Mermaid, pinned, from one template the skill ships: `references/sitting-page.html`. Mermaid text shown plainly if it cannot load. |
| 0471 | svg-pan-zoom on every picture; Ctrl+wheel and pinch zoom; text ≥ 14px at load. |
| 0472 | The template follows the confirmed mockup. |
| 0473 | A JSON block of the sitting + `scripts/check-sitting-page.py` + a PreToolUse hook on the publish tools that denies a failing page, with no override. |

Defaults Pon confirmed with the recap:

- The page is private; the skill never shares it.
- A publish that fails mid-sitting: the sitting goes on in the chat, and that row's `page` is `-`.
- The flow stays 3-7 steps (ADR 0390), with at most 7 partitions or lifelines.
- No page possible (Antigravity, or no publishing tool): the chat runs as today.
- ADR 0410 and the 30 Nov brief are committed in this change; the brief gets a banner saying
  ADRs 0467-0472 settled it.

## 2. One sitting, with a page

```mermaid
sequenceDiagram
    actor P as Person
    participant A as Agent
    participant K as check-sitting-page.py
    participant H as publish hook
    participant G as Sitting page
    P->>A: /learn-the-business
    A->>A: ground search, read the note
    A->>K: check the filled page
    K-->>A: pass (or the list of failures)
    A->>H: publish the whole page
    H->>K: check again
    K-->>H: pass
    H-->>G: published
    A-->>P: link + bold question
    P->>A: answer (chat)
    A-->>P: one-line verdict (push once if it is a system answer)
    A->>H: page + card + next question
    H-->>G: republished, same link
    A->>A: note row with the page link
```

## 3. The page

`references/sitting-page.html` is the mockup turned into a template (ADR 0472): navy ground,
pictures on white paper, Red Hat Display / Red Hat Text with IBM Plex Sans Thai, one column.
The blocks, in this order:

1. header: the part, its kind, where the start was read from;
2. the flow picture (`.fig` with + / − / fit / full screen, `.stage`), its numbered source list,
   its legend, and a `details` "UML ในภาพนี้" naming where the picture departs from UML (a
   partition is a framed group, not a lane);
3. per question: the question block; after the answer, the card (① ธุรกิจ with the redrawn
   picture, ② เทคนิค, ③ ADR, ④ วิธีคิด, 📝);
4. the JSON block of the sitting (not shown).

Mermaid 11.4.1 and svg-pan-zoom 3.6.1 from cdn.jsdelivr.net, pinned. Two lessons from the
mockup bind the template: draw only after `document.fonts.load('16px "IBM Plex Sans Thai"')`
and `document.fonts.ready`; the first view zooms around the picture's left edge (fit, then up to
14px text, then `panBy` to the left edge). If Mermaid has not drawn after 10 s, show the Mermaid
text in a `pre`.

The shipped template carries a made-up example sitting, not the client's #197 data (as ADR 0409
did for er-diagram).

### The JSON block

```html
<script type="application/json" id="sitting">
{
  "schema": 1,
  "project": "<main git root folder name>",
  "repo": "<absolute path of the repo root the cited paths are relative to>",
  "note": "<absolute path of the Business note>",
  "pictures": [
    { "id": "f1", "role": "flow", "kind": "activity",
      "mermaid": "m-flow", "legend": "legend-f1",
      "items": [
        { "n": 4, "node": "s4",
          "marks": [
            { "mark": "cited", "place": "flows/overduereport.json:3",
              "evidence": { "path": "flows/overduereport.json", "lines": "3",
                            "quote": "\"frequency\": \"Day\"" } }
          ] },
        { "n": 6, "edge": "s4->s5",
          "marks": [
            { "mark": "assumed", "text": "the case owner calls the creditor back the same day",
              "client_question": "what does the case owner do with the overdue list" } ] }
      ] }
  ]
}
</script>
```

- `mark` is one of `cited`, `told`, `general knowledge`, `assumed`. A `told` mark has `who` and
  `date`.
- `evidence.path` is relative to `repo`, or absolute under the note's folder for a saved copy.
- The card's picture (`role: "card"`) lists the same numbers; its highlight classes do not change
  the mark rules.

### Sources that are not on disk

A ticket read through an API, a comment, or what a person said is saved as text first, under
`~/.claude/learn-the-business/sources/<project>/<name>.txt`, and cited from there:
`place` keeps the human name (`#197 comment 3`), and `evidence` points at the saved copy. A source
that cannot be saved has no `evidence`; the check warns about it and does not stop.

## 4. The check: `scripts/check-sitting-page.py`

```
python scripts/check-sitting-page.py <page.html>        exit 0 pass, 1 fail, 2 unreadable
```

| Check | Fails when |
|---|---|
| block | no `#sitting` block, or it does not parse, or `schema` is unknown |
| numbering | a Mermaid node with no item, an item not drawn, a numbered edge label with no item, numbers with gaps or repeats |
| line style | a shape's class is not the class of its weakest mark (`cited` / `told` / `gk` / `assumed`) |
| cited | the evidence file is missing, the lines are past its end, or the quote (whitespace collapsed) is not within the lines |
| assumed | its `client_question` is not under the note's *Questions for the client or BA* |
| legend | a picture with no legend element, or an empty one |
| reason words | (warning only) a flow label with เพราะ, เพื่อ, because, so that, in order to |
| no evidence | (warning only) a `cited` mark with no `evidence` |

Every failure names the item number and what to fix. The check runs on the Mermaid text, so a
page whose Mermaid could not load is checked the same way.

## 5. The hook: `hooks/sitting-page-gate.py`

PreToolUse, Claude Code only. Matcher:
`mcp__.*__(publish_version|publish_files|edit_version)`.

| Call | What the hook does |
|---|---|
| `publish_version` | reads `tool_input.content`; no `id="sitting"` block → allow, silent; else runs the check; a failure → deny with the check's list |
| `publish_files` | reads the file given `as: index.html`; same as above |
| `edit_version` | denies when `tool_input.slug` is in the `page` column of any note under `~/.claude/learn-the-business/` |
| the check script cannot be found or crashes | deny (fail closed), naming the install command |

The hook finds the check beside itself (the `--install` copy in `~/.claude/hooks/`), then at
`../skills/learn-the-business/scripts/` from its own folder (plugin install).

Install, the same way the tracker gate does it on `main` (ADR 0459):

- a second PreToolUse entry in the plugin's `hooks.json`, beside the tracker gate's;
- `sitting-page-gate.py --install` copies the hook, and the check it needs, to `~/.claude/hooks/`
  and registers it once in `~/.claude/settings.json`; running it twice leaves one entry;
- `scripts/install-sitting-page-gate.ps1` calls that, as `install-tracker-gate.ps1` does;
- `scripts/sync-personal-skills.ps1` gets a step after the tracker gate's that runs it, with the
  same dry-run line and warning on failure.

Self-check: in Claude Code, before the first publish of a sitting, the skill reads
`~/.claude/settings.json` (and whether the plugin is enabled). With no hook registered, it says so
in one line with the install command and runs the sitting in the chat with no page.

What it cannot catch: a real quote that does not mean what the line says, a wrong verdict, a
made-up general-knowledge line. The page does not claim more.

## 6. The Business note

`| date | part | kind | result | trick | answer (one line) | mark | page |`. `page` is the artifact
link, or `-`. An old note gets the column and `-` on its old rows when its next row is written
(ADR 0466). ADR 0376 gets an amendment note.

## 7. SKILL.md changes (plugin source only)

- Frontmatter description: the flow is shown on a page where the harness can publish one.
- *Never do these*: never publish a Sitting page the check has not passed; never `edit_version` a
  Sitting page; never share it.
- *The session*: a PAGE step between ② and ③; the check before every publish.
- ② Show: with a page, the flow is the UML picture of ADRs 0467-0469; with no page, the plain
  lines of today. ADR 0390 gets an amendment note: "read in the chat" holds only with no page.
- ③ Ask / ④ Receive: what the chat carries (ADR 0464).
- ⑤ Reveal: the card on the page, with the redrawn picture (ADR 0468).
- ⑥ Note: the `page` column.
- New section *The Sitting page*: the template, the JSON block, saving sources, the check, the
  publish (whole page, same slug, `publish_version`), the fallback on a failed publish, the hook
  self-check.
- Red flags: a page published unchecked, a cited mark with no evidence, a page shared.
- Harness-neutral wording: "your harness's page-publishing tool"; `claude-artifacts`
  `publish_version` named as the Claude Code case.
- The worked example gains the chat side with a page: link, bold question, verdict line.

`references/thinking-tricks.md` is unchanged.

## 8. The rest of the change

- Commit ADRs 0410 and 0463-0473; 0410 gets status accepted by ADR 0467.
- `docs/superpowers/specs/2026-11-30-learn-the-business-uml-brief.md`: commit with a banner
  pointing to ADRs 0467-0472 and this spec.
- CONTEXT.md: only the *Business note* and *Sitting page* hunks (the file has other uncommitted
  changes that are not this work).
- PLAYBOOK.md: amend the learn-the-business row (page, check, ADRs 0463-0473). No new skill, so
  no new row.
- marketplace.json: amend the dev-workflows description's learn-the-business part.
- Bump dev-workflows in `plugin.json` and `marketplace.json` together, from the highest version
  across every ref and worktree.
- Regenerate the root `skills/` tree with `scripts/generate_skills_tree.py`; never edit it by
  hand. Run `check_skills_tree.py` and `check_vendored_superpowers.py --strict`.
- Deploy to `~/.claude/skills/learn-the-business` (copies on this PC) and run the install step
  only on Pon's yes: both write outside the repo.

## 9. Tests

- `plugins/dev-workflows/scripts/test_sitting_page.py` (same place and style as
  `test_walkthrough_scripts.py`), fixtures under `scripts/fixtures/sitting-page/`:
  - the template's example page passes;
  - one failing fixture per row of the check table, each giving exit 1 and naming the item;
  - the two warnings give exit 0 with a warning line;
  - the hook: allow a page with no block; deny a failing `publish_version`; deny a failing
    `publish_files`; deny `edit_version` on a slug a fixture note names; allow `edit_version` on
    another slug; deny when the check script is missing.
- The template renders in a browser (Playwright, as for the mockup): Thai labels not cut,
  first view at step ①, zoom buttons work, the plain-text fallback shows when Mermaid is blocked.

## 10. Where the work is done

The main checkout is on `my-work-board` with about 132 unrelated changes, and it is behind
`main` (dev-workflows 0.77.0 there, 0.81.0 on `main`, which already has the tracker gate). This
work goes on its own branch in its own worktree from `main`. The ADRs, CONTEXT.md hunks and this
spec, written in the main checkout, move to that worktree. The learn-the-business skill is the
same on both branches. Per Pon's rules, the plan is followed by
a ticket drafted for this work, created only on Pon's yes.

## Out of scope

- An answer box on the page, or judging answers on the page (ADR 0463 rejected B and C).
- A drawing script in place of Mermaid (ADR 0470 option c, kept for later).
- Moving this PC from copied skills to the plugin install (ADR 0459's own follow-up).
- The paused #197 sitting: it resumes after this ships.
