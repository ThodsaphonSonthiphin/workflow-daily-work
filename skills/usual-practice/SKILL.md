---
name: usual-practice
description: Use when the person must answer a design question and asks what people usually do about it before choosing - "ปกติเขาทำยังไง", "ปกติเขาทำกันยังไง", "เขาทำกันยังไง", "industry standard", "industry standard ทำไง", "how do they do it in the industry", "what is the usual practice", "best practice", "search on web", "ค้นบนเว็บ", "เอกสารว่าไง", "any design pattern?" - most often in the middle of a grilling or a Decision map question with options a, b, c on the table, and also when the person questions a design nobody asked about. Searches the platform owner's own documentation (Microsoft Learn for a Microsoft product), formal standards, practice the field accepts and named design patterns, chosen by the question, and shows one Practice card - the short answer, one row per option with its link and kind of source, whether the earlier recommendation stands, where the practice does not fit this project, what was searched and skipped. It never chooses for the person. Trigger on /std; `/std deep` searches further. Run it only when the person asks - never before a question by yourself. Not for "is this product, exam or price still current?" (verify-then-advise), not for how the person's own system works (study-design-verify), and not for a research Decision ticket, which runs without the person.
argument-hint: "[deep] [pattern|standard|practice|docs] [the question, when it is not the one just asked]"
effort: high
---

# usual-practice

The person is about to answer a design question and wants to know what people outside this
project do. You search, and you show one **Practice card**. The card supports the decision;
the person makes it.

```
USUAL PRACTICE - one question, one card
───────────────────────────────────────
  ① the question and the options on the table
  ▼
  ② choose the kinds of source   (platform documentation: always)
  ▼
  ③ search and OPEN the pages    (6 pages; `deep`: 20)
  ▼
  ④ write the card record        (a hook checks it)
  ▼
  ⑤ show the Practice card       (five parts, always)
  ▼
  ■ the person answers - you do not
```

## Rules that always hold

- **Only on the person's ask** (D-046). Never run this before a question by yourself, and
  never because a question "looks important". Another skill's step does not start it.
- **You never choose.** The card says what the practice is and how each option stands
  against it. The answer is the person's; silence is not an answer.
- **A link on the card is a page you opened in this turn.** Not a page you remember, not a
  page a search only listed. What you did not open, you mark as it was read (step 3).
- **Short.** The card is in the language the person writes in, short sentences, identifiers
  in English. The person is waiting in the middle of a question.

## Before anything - the Practice card gate must be installed (ADR 0483)

Run this once at the start of every call:

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('practice-card-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: say "The Practice card gate is not installed: run
`scripts/install-practice-card-gate.ps1` from the workflow-daily-work repository, then restart
Claude Code", and go on - but put one line under the card: `not checked by the gate`. The gate
is the hook that holds the end of the turn until the card's links were really opened; without
it that rule is only a request. On a harness with no hooks, the same line goes under the card.

## Step 1 - The question and the options

Take the question in hand: the last question the agent asked the person, with its options as
they were labelled (`a`, `b`, `c`) and the recommendation that was given with it. Keep the
labels exactly - the person will answer with one.

- The person typed a question of their own after `/std`: that is the question.
- No agent question is open and the person questions a design ("is it practical? what do
  people do?"): the options are the design as it is and what the person proposes instead.
- You cannot tell which question is meant, or it has no options yet: ask one short question,
  write a no-card record (step 4) and end the turn.

An argument names how to search, not what to ask: `deep` (step 3), or a kind to add -
`pattern`, `standard`, `practice`, `docs`.

## Step 2 - Choose the kinds of source (D-048)

"Industry standard" covers four **Source kinds**. They do not weigh the same, and the card
labels each row with its kind.

| kind | what it is | search it when |
|---|---|---|
| `platform-doc` | the documentation of the owner of the platform the question is about | **every time** the question names or implies a platform |
| `formal-standard` | a standard a body publishes (OWASP, NIST, an RFC, ISO) | the question is about security, permissions, personal data or audit |
| `accepted-practice` | a practice the field accepts, from a source people cite (a well-known book, an engineering handbook, a cloud provider's architecture guidance) | the question is about build, deploy, test or configuration |
| `named-pattern` | a design pattern with a name | the question is about the structure of code or of a flow |

A question can be of more than one kind. A kind the person named in the argument is searched
whatever the question is.

**Platform documentation comes from the owner's own source:**

| the question is about | search |
|---|---|
| a Microsoft product (Azure, Power Platform, Dataverse, .NET, Entra, Microsoft 365) | Microsoft Learn - through your harness's Microsoft documentation tool when it has one, before a general web search |
| another owner's product (GitHub, PostgreSQL, React, …) | that owner's official documentation |
| no platform | skip this kind, and say so on the card |

You learn whose platform it is from the question and its options; when they do not say, from
the repository you are working in.

The owner's documentation says what **can** be done and what the owner advises - and an owner
advises its own product. When the choice is between the owner's product and someone else's,
the card carries at least one source that is not the owner, or says `no independent source
found`.

## Step 3 - Search, and open the pages (D-052)

Search for each chosen kind. **Open** a page before it goes on the card: a search result's
title is not a reading.

Stop when every option has at least one row from an opened page, or when you have opened
**6 pages**, whichever comes first. With `deep`: up to **20 pages**, and look for a source
that **disagrees** with the practice you found; when you find none, the card says `looked for
a source that disagrees: none found`.

Every row records how it was read:

| read | means | the card shows |
|---|---|---|
| `page` | you opened the page in this turn | the link |
| `excerpt` | you read only the excerpt a search returned | the link and `(excerpt only)` |
| `memory` | you know it and opened nothing | `from memory, source not opened` |
| `not-found` | nothing found for this option within the page limit | `not found in 6 pages` |

Prefer the source itself to a page about it: the standard, the vendor's documentation page,
the book or handbook - not a blog that retells them. When a blog is all you found, the row
says whose blog it is (a vendor's blog sells the vendor's product).

Then read the project for the **fit**: the ADRs and the decision log of the repository, and
what the session already knows of the system. Name where the project differs from what the
practice assumes ("the practice assumes a managed identity; Power Automate cannot use one"),
and any ADR or decision the practice goes against. Nothing found: say so.

## Step 4 - Write the card record

Write the card as JSON to a file in your scratch folder, then:

```
python -I "${CLAUDE_SKILL_DIR}/scripts/practice_card_record.py" --input <card.json>
```

```json
{
  "question": "Build the image on every branch, or once?",
  "options": [{"key": "a", "text": "build on every branch"}, {"key": "p", "text": "build once, promote by digest"}],
  "shortAnswer": "People build once and promote the same image to every environment.",
  "rows": [
    {"option": "a", "says": "not advised: one commit can give two different images",
     "source": "https://…", "kind": "accepted-practice", "read": "page"},
    {"option": "p", "says": "the usual practice",
     "source": "https://…", "kind": "accepted-practice", "read": "page"},
    {"option": "p", "says": "the platform can deploy an image by its digest",
     "source": "https://learn.microsoft.com/…", "kind": "platform-doc", "read": "page"}
  ],
  "recommendation": {"state": "changes", "from": "a", "to": "p"},
  "notFit": "none found",
  "platform": {"owner": "Microsoft", "docsHost": "learn.microsoft.com"},
  "searched": ["platform-doc", "accepted-practice"],
  "skipped": [{"kind": "formal-standard", "reason": "not a security question"},
              {"kind": "named-pattern", "reason": "not about the structure of code"}],
  "deep": false
}
```

- `rows`: at least one per option. A finding that belongs to no single option carries
  `"option": ""`. A `not-found` row needs no source and no kind.
- `recommendation.state`: `stands`, `changes` (with `to`), or `none` when no recommendation
  was given before the search. You recommended before you searched (D-046): say honestly
  whether what you found still supports it.
- `platform`: the owner and the host of its documentation, or
  `{"owner": null, "skipReason": "…"}` with `platform-doc` under `skipped`.
- Each of the four kinds is under `searched` or under `skipped` with its reason.

The script prints `card record: <path>` and one line `the gate will refuse: …` for each thing
wrong with the record. Fix those and write it again.

No card this turn (you had to ask which question is meant): 

```
python -I "${CLAUDE_SKILL_DIR}/scripts/practice_card_record.py" --no-card "<why>"
```

When the turn ends, the gate compares the record with the turn's own tool calls: a `page` row
whose link no call opened, an `excerpt` row whose link is in no search result, an option with
no row, an owner whose documentation was never searched, a missing part, or a link in your
reply that no call of the turn touched holds the turn. The reason names the row. Correct the
card - open the page, or mark the row as it was really read - and write the record again.
Never change a row's `read` to pass the check without changing what the card says.

## Step 5 - Show the Practice card (D-049)

Five parts, in this order, every time. When a caller gave you a first line for every message
(work-map's Frame line), it goes above the card.

```
Short answer: People build the image once and promote the same image to every environment.

| Option | What the practice says | Source | Kind |
|---|---|---|---|
| a build on every branch | not advised: one commit can give two different images | [title](link) | accepted practice |
| p build once, promote by digest | the usual practice | [title](link) | accepted practice |
|   | the platform can deploy an image by its digest | [title](link) | platform documentation |

Earlier recommendation: a → changes to p
Does not fit us: none found
Searched: platform documentation, accepted practice · Skipped: formal standard, named pattern (not this kind of question)
```

1. **Short answer** - one line. The field has no single practice: `two schools: …`. Nothing
   found: `not found`. Never a practice you did not find.
2. **The table** - one row per option on the table, with the labels the question used; the
   link, and the kind of source.
3. **Earlier recommendation** - `stands` or `changes to <option>`; `none given` when there was
   none.
4. **Does not fit us** - where the project differs from what the practice assumes, or the ADR
   or decision it goes against.
5. **Searched / skipped** - the kinds, with the reason for a skip. The person can ask for a
   skipped kind: `/std pattern`.

Then stop. Do not repeat the question at length, do not add a recommendation beyond part 3,
and do not answer for the person.

## After the person answers (D-050)

This skill keeps no file of its own. The decision's own record carries the sources: when the
person has answered, the ADR or the decision-log row of that decision - written by whichever
skill asked the question - cites the card's sources by title and link and says the person asked
for the usual practice first. A card asked for with no decision open stays in the chat.

## Red flags

| Thought | Reality |
|---|---|
| "I know what the practice is" | Then the row says `from memory`. A link means you opened the page this turn. |
| "This question is important, I will search before asking" | Only on the person's ask (D-046). |
| "The search result's title says it all" | A title is not a reading. Open it, or mark the row `excerpt`. |
| "The vendor says its own product is the standard" | An owner advises its own product. Find one source that is not the owner. |
| "Nothing found for option c, leave it out" | Every option has a row. `not found in 6 pages` is a row. |
| "The practice is clear, so the answer is b" | You never choose. The project may differ; part 4 says where. |
| "The gate refused, I will mark the row memory" | Mark a row as it was really read, and change what the card says to match. |

## Neighbouring skills

- **`verify-then-advise`** - "does this product, exam or price still exist, is it sold, is it
  supported?" This skill answers "how do people do this?". A card that names a product whose
  status matters says so and leaves the status to that skill.
- **`study-design-verify`** - how the person's own system works, from the live system.
- **a `research` Decision ticket** - runs without the person and is its own ticket; this runs
  while the person waits, for the question in hand.
- **`sp-grill-with-doc` / `grill-then-plan` / `work-map`** - the skills that ask the questions
  this one supports. They do not call it; the person does.
