# my-work keeps a day folder in temp: readings, raw answers and findings; a second run the same day reads only what moved

```mermaid
flowchart TD
    Q{"what does a second my-work run
    on the same day start from?"} -->|chosen| A["a day folder in temp: every read is logged with
    its query, raw answers are kept, findings carry
    their sources; a re-run compares fingerprints
    and reads only tickets, pull requests and
    knowledge-base pages that changed"]
    Q -->|rejected| B["reuse everything until asked to refresh:
    the afternoon board shows a pull request
    merged at noon as open"]
    Q -->|rejected| C["read everything again and keep the file as
    a log: the slow part runs every time"]
    Q -->|rejected| D["keep it beside the runbooks, as guide-and-verify
    keeps snapshots: this data lives one day and
    can be read again in full"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Builds on:** ADR 0474; the measuring rules of guide-and-verify (record each reading when taken, keep the full before-state, check the target did not move, mark what was not measured)

Decided 2026-12-08 by Pon: "ควรมีไฟล์ผลลัพท์ที่รันแล้วสำหรับวันนี้ … เขียนลงใน temp", then "ใช้โครงนี้ได้".

## The folder

`<temp>/my-work/<org>/<yyyy-MM-dd>/` (`<temp>` is the system temp folder):

| file | written by | holds |
|---|---|---|
| `readings.jsonl` | `my-work.cs`, one line per read, at the read | time, source (ado / github / knowledge base), the query (WIQL, `gh` arguments, search terms and files), result count, fingerprint |
| `raw/` | `my-work.cs` | the raw answer of each query, and `board.json` (the classified board) of the latest run; the previous run's `board.json` is kept as `board.prev.json` |
| `findings.json` | the agent | the check record: dated items, block verdicts, the pick, drafts and the person's answer to each; every row marked `measured` (tracker, GitHub) or `reported` (knowledge base) with source file and date |
| `board.md` | the agent | the board as last shown |

## A second run

| source | fingerprint | read again |
|---|---|---|
| tracker | `System.Rev` per ticket | always the list and the one full ticket batch (one request); the revision decides whether a ticket's updates and comments are read again |
| GitHub | `updatedAt` per pull request | always the searches; `gh pr view` only for pull requests whose `updatedAt` changed; a pull request whose checks were still running is viewed again |
| knowledge base | its git commit (no git: newest file time) | only the pages that differ between the recorded commit and the current one |

- The board prints "since <time>: …" from the difference between `board.prev.json` and `board.json`.
- A block verdict is worked out again only when the ticket's revision or a page it cites changed.
- A draft the person answered is not shown again unless its evidence changed.

## Consequences

- A missing folder (first run of the day, a restart, a cleaned temp) is a normal first run.
- `my-work.cs` deletes day folders older than 7 days.
- No secret and no token is written; raw answers are the same data the board prints. Nothing from the folder is committed anywhere.
- The checker (ADR 0475) accepts reused knowledge-base findings when the recorded commit equals the current one.
