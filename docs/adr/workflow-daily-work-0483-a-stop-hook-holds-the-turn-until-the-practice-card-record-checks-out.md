# A Stop hook holds the turn until the Practice card's record checks out

```mermaid
flowchart TD
    Q{"what makes a Practice card rest on
    sources that were read?"} -->|chosen| A["the skill writes a card record for each run;
    a checker compares it with the turn's tool calls;
    a Stop hook runs the checker and blocks the end
    of the turn"]
    Q -->|rejected| B["the skill's wording alone: a link that was
    never opened looks the same on the card as one
    that was"]
    Q -->|rejected| C["the hook reads the card's text in the reply:
    it sees the shape of the text, not whether a
    page was opened (rejected the same way in ADR 0475)"]
    Q -->|rejected| D["the hook only warns: the card is already
    in front of the person, who answers from it"]
```

- **Status:** Accepted
- **Date:** 2026-12-22
- **Builds on:** ADR 0475 (a Stop hook that runs a checker on a check record), ADR 0459 (a gate installs with the skills and the skill checks it is installed), D-046 to D-052 (the design of `usual-practice`)

Decided 2026-12-22 by Pon: "สกิลต้องมี hook สำหรับส่วนสำคัญ" (the skill must have a hook for its important parts), then "ok" to the four checks below.

## Context

`usual-practice` shows a Practice card while the person waits to answer a design question (D-046). The person answers from the card. What can go wrong without a sign on the card: a link the agent never opened, an option that is missing, the platform owner's documentation not searched, a missing part.

## What the hook checks

The skill writes one **card record** (JSON) per run to the system temp folder. The record is for the check only; the result of a search is still kept nowhere but the decision's own ADR or decision-log row (D-050). The hook acts only on a turn that holds a `usual-practice` run - the skill was loaded, `/std` was typed, or a record was written - and checks that turn's last record; a run with no record fails. A turn that shows no card (the skill had to ask which question is meant) writes a no-card record with its reason:

| # | check | evidence |
|---|---|---|
| 1 | every link on the card was opened in this turn; a row with no opened page is marked as it was read - "excerpt" (only the text a search returned) or "from memory" (D-055); a link in the reply that no tool call of the turn touched is refused | a "page" row: the link is in the input of a page-read tool call of the turn; an "excerpt" row: the link is in a search or read result of the turn |
| 2 | every option on the table has a row, or says "not found" | the record's options against its rows |
| 3 | the platform owner's documentation was searched, or the card says it was skipped and why (D-048) | a search or read on the owner's documentation in the transcript, or the skip reason in the record |
| 4 | the card has its "earlier recommendation" line and its "searched / skipped" line (D-049) | the record's fields |

A failed check blocks the end of the turn; the reason names the check and the rows.

## Limits, stated

- The hook proves that a page was opened and that the card is complete. It does not prove that the card says what the page says; every row carries its link so the person can open it.
- After three blocks in one turn the hook lets the turn end and prints the failed checks as a warning, so a broken checker cannot hold a session for ever (the rule of D-021).
- A harness with no hooks runs the skill without the check; the skill says so on the card.

## Consequences

- New in the dev-workflows plugin: `hooks/practice-card-gate.py` (the hook and its checks in one file), `scripts/practice_card_record.py` (the skill writes the record through it, so the code that writes is the code that reads), `scripts/test_practice_card_gate.py`, `scripts/install-practice-card-gate.ps1` at the repository root (called by `sync-personal-skills.ps1`); one Stop entry in the plugin's `hooks.json`; the install path of ADR 0459; a self-check at the start of the skill.
- The checker knows which tool calls open a page by name (a fetch, a browser navigation, a subagent, a shell `curl`); a link read through a tool it does not know fails check 1 and the reason names the link. A page a subagent opened is taken on the subagent call's word: its own reads are not in the turn's transcript.
- The install also writes `/std` as a user command, for skills used as copies (D-054).
