# A hook ends a PR review only when every line of the ticket it fixes has a result

```mermaid
flowchart TD
    Q{"what must a review-pr run show about the
    ticket before it may end?"} -->|chosen| A["which ticket the PR fixes, and a table that
    compares it with the PR: one row per AC line
    and per logic rule, each row with a result"]
    Q -->|rejected| B["only that the ticket was opened: it already
    happened in every measured run, and a report
    that skips two of five criteria would pass"]
```

- **Status:** Accepted; the details: ADR 0492, D-065 to D-090
- **Date:** 2026-12-25
- **Builds on:** ADR 0420 (the tickets are the criteria), ADR 0488 (the scrutinize hook, which does
  not know tickets), ADRs 0316 and 0319 (the resolve check and its rows)

Decided 2026-12-25 by Pon: "ต้องดูว่า pr แก้ ticket ไหน แล้วแก้ครบ ac กับ logic ไหม ดูตัวอย่างการเช็คได้ที่
resolve ticket skill" (find which ticket the PR fixes, then whether it covers every AC and the logic;
the resolve-the-ticket skill shows the check), and then: the part that makes the comparison table.

## Context

Measured on the local transcripts, 3 to 25 December 2026: 142 finished `review-pr` runs on pull
requests that name an Azure DevOps ticket. The counts come from commands and words, so they are
approximate.

| what | count |
|---|---|
| runs that read no ticket at all | 0 |
| tickets named in the title or a commit that were read (110 runs whose whole PR text was visible) | 121 of 121 |
| tickets named only in the body that were never opened; most were named as work outside the PR | 35 of 134 |
| reports, of 33 read by eye, that do not give a result for every criterion | 7 (5 of them re-reviews) |

One first review covered criteria 2, 3 and 5 of a ticket that has five. Nothing told the reader
whether 1 and 4 held or were forgotten.

## What the review shows

The **Criteria table** has the rows of `resolve-the-ticket` section 4.1 (`AC-1`, `L-1`), quoted from
the ticket, with one more column: what the PR does. The hook does not let the review end when:

- the ticket the PR fixes is not named, or was not really opened;
- the table is missing, or a row has no result;
- a row cites evidence that was not opened or run in the conversation.

## Consequences

- About one review in five would have been held, going by the 33 reports.
- The criteria often sit in the ticket's description ("Done when"), with the Acceptance Criteria
  field empty, so the rows cannot be read from that field alone.
- Agents fetch tickets in loops and through script files, so the ticket's number is often not in the
  command that fetched it. A hook that looks for it there would hold good reviews.
- The hook can prove that a row has a result. It cannot prove that the result is right.
- What the two scripts print, their files read back, and the run that writes the table are not
  evidence: they name every file that the rows cite, so the table would prove itself. Agents nearly
  always run a script after a `cd` or with other commands (16 of 17 measured runs), so the hook takes
  that part out of the command. The run that read the tickets is evidence, and so is a link to one of
  them: a row can be about a ticket ("#815 is still New").
- Tried on 2026-12-25 on the 169 measured runs, reading only: it starts to check in 155 that gave
  a verdict and in one that only asked the closing question, in none of the 13 that did not finish, and it
  finds 2,017 of the 2,018 `file:line` places that the reports cite. Nine real review records, all from the
  scrutinize skill or a practice review: it finds each of their 426 pieces of evidence. Two real reviews with their rows written by hand: the
  one that covered all five criteria ends, the one that covered 2, 3 and 5 is held for 1 and 4.
- What it does not see: a second look, or a second pull request, whose tickets were not read with the
  script (D-085); that the rows of a second look in the same review cite what was opened for the first; and
  a report with neither the word "verdict" nor the closing question (all 14 finished Thai reports had it).
  Nor a ticket that only Azure DevOps links to the pull request, or that only a commit after the first 250
  names: GitHub lists no more of them (the largest of 165 real ones has 79).
- A review by a subagent also meets the scrutinize hook. Claude Code asks for a refused hand-back three times;
  when the two hooks refuse one after the other, and not together, the report could be lost. Not seen, and not tried.
