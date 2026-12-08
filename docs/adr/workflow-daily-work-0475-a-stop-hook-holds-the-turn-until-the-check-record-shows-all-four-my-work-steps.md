# A Stop hook holds the turn until the check record shows all four my-work steps

```mermaid
flowchart TD
    Q{"what makes the agent do all four
    steps of my-work every time?"} -->|chosen| A["each step leaves evidence in the day folder;
    a checker compares the check record with the
    board and the knowledge base; a Stop hook runs
    the checker and blocks the end of the turn"]
    Q -->|rejected| B["the hook only warns: a skipped step
    is still skipped"]
    Q -->|rejected| C["the hook looks for headings in the reply:
    it sees the shape of the text, not whether a
    ticket or a source file exists"]
    Q -->|rejected| D["the skill's wording alone: the rule this
    design answers was already written down"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Builds on:** ADR 0474 (the four steps), ADR 0477 (the day folder), ADR 0473 (a gate that runs a checker)

Decided 2026-12-08 by Pon: "hook ต้องเช็คว่า ai เช็คทำเรื่องพวกนี้แล้ว", then "a".

## What the hook checks

The hook acts only on a turn whose transcript holds a `my-work.cs --full` run. It runs `check_my_work.py` on the day folder:

| step | evidence |
|---|---|
| 1 tracker first | `raw/board.json` of this run exists and is newer than the turn's start |
| 2 knowledge base | `findings.json` names the knowledge base's commit (or newest file time); the transcript holds a read under that folder after the board run, or the commit equals the one of an earlier run today whose findings are reused |
| 3 match | every work deadline has a ticket id that is on the board, or `no ticket` with a draft; every source file exists in the knowledge base and has a date |
| 4 blocks and pick | every ticket in the board's Blocked block has a verdict row; exactly one pick, with a reason and its rule number of the pick order: a ticket in Pick up next or Waiting for review, a pull request in the GitHub "waiting on me" list (rule 2) or the person's own (rule 3), a work deadline with no ticket yet and its draft (rule 1), or none when there is no pick-up work and no review waiting on the person |

A failed check blocks the end of the turn; the reason names the step and the rows.

With no knowledge base (no line, or unreadable), steps 2 and 3 pass when `findings.json` records that reason.

## Limits, stated

- The hook proves each step was done and each claim points at a real ticket and a real file. It does not prove the reading of a note is right; every row carries its source and date so the person can check.
- After three blocks in one turn the hook lets the turn end and prints the missing steps as a warning, so a broken checker cannot hold a session for ever (D-021).

## Consequences

- New: `plugins/ado-backlog/hooks/my-work-gate.py`, `plugins/ado-backlog/scripts/check_my_work.py`, `scripts/install-my-work-gate.ps1` (called by `sync-personal-skills.ps1`), a self-check at the start of the skill as the tracker gate has (ADR 0459).
- A bare `/daily` runs the board without `--full` and is not checked (D-019).
