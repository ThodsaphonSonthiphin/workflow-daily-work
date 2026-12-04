# chart-map picks a new map's tracker-project folder from the ticket, then the git remote, then `no-tracker-<project folder>`, and shows the full path at the gate

> **Partly superseded by ADR 0448 (2026-12-04).** This ADR uses the git remote as step (2). Now the remote is not used: a remote names where the code is hosted, not the tracker project (a client's code is on GitHub, its tickets in Azure DevOps). With no ticket URL the person picks the folder at the gate from the map home's folders plus `no-tracker-<project folder>`. Step (1), the ticket URL, and the full path at the gate are unchanged.

```mermaid
flowchart TD
    Q{"how does chart-map choose the tracker-project
    folder of a new map in the map home?"} -->|chosen| A["first found: (1) the ticket URL the map is for,
    (2) the repository's git remote, (3) no-tracker-&lt;project folder&gt;;
    the dry run shows the full path, and the person
    corrects it at the gate before --real"]
    Q -->|rejected| B["always ask at Step 0: one more question
    for every new map, even when the ticket
    already names the tracker project"]
    Q -->|rejected| C["a 'Tracker project:' line in each project's
    CLAUDE.md: a setting to add to every project
    with no ticket and no remote, for a choice
    the gate already shows"]
```

- **Status:** Accepted; step (2) superseded by ADR 0448
- **Date:** 2026-12-04
- **Builds on:** ADR 0443 (`<home>/<tracker project>/decision-map/<slug>/`)

Decided 2026-12-04 by Pon: "เอา A".

The case that shaped it: a client's work-log repository, where the client's maps are charted, has no git remote. With no ticket, steps (1) and (2) find nothing and the folder comes out as `no-tracker-<work-log folder>`, while the runbooks of the same work are in the client's `ado-<org>-<project>` folder. The gate shows that path, so the person catches it there; no write happens before approval.

Not a contradiction of "never infer `--repo` from the git remote" (chart-map, work-map): that rule guards which GitHub repository gets issues written to it. Step (2) only proposes a folder name, and the person approves the full path at the gate before anything is written.
