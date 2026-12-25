# One script reads the ticket, and the hook compares its criteria with the table

```mermaid
flowchart TD
    Q{"how does the hook know that the Criteria
    table has every criterion of the ticket?"} -->|chosen| A["one script reads the ticket and keeps its text;
    the hook looks for each listed criterion
    in the table"]
    Q -->|rejected| B["the agent reads the ticket its own way and
    splits the rows: a table with four rows for
    five criteria passes"]
```

- **Status:** Accepted
- **Date:** 2026-12-25
- **Builds on:** ADR 0491 (every line of the ticket has a result), D-067 (which tickets count)

Decided 2026-12-25 by Pon ("a"), as the agent recommended.

## What it does

- `review-pr` reads each ticket the PR fixes through one script, which keeps the ticket's text for
  the hook. That kept text is also the proof that the ticket was opened.
- The hook takes the items listed under a heading such as "Acceptance Criteria" or "Done when", in
  the ticket's field or in its description, and holds the review when one has no row. It names the
  missing item.
- Whatever stands beside that list is not counted, but the script names it, so that nothing is left
  out in silence (D-079).

## Consequences

- The hook no longer has to recognise a fetch in the agent's commands. Measured in the runs of
  ADR 0491, agents fetched tickets in loops, with split URLs and through script files, and two
  detectors written for the measurement counted good runs as missing.
- Criteria written as a paragraph cannot be counted. The report then says that the agent split the
  rows itself.
- Logic rules sit in the prose, so those rows still rest on the agent.
- One more script to keep working when the tracker's interface changes.
- The script is Python, and the agent writes its table to the temp folder. The AI Driver runs
  `review-pr` behind a gate of its own; asked on 2026-12-25, that gate lets both through, but makes a
  `dotnet run` script wait for the turn on the ports and refuses a new file in the run folder.
