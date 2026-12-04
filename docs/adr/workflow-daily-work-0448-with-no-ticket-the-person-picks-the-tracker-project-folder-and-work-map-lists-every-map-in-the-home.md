# With no ticket URL, the person picks the tracker-project folder from the map home's folders at the gate, and work-map lists every map in the home by folder; the git remote is not used

```mermaid
flowchart TD
    Q{"with no ticket URL, how do chart-map and
    work-map find the tracker-project folder?"} -->|chosen| A["chart-map: show the folders that exist in the
    map home plus no-tracker-&lt;project folder&gt;; the person
    picks at the gate. work-map with no map named: list
    every map in the home, grouped by folder"]
    Q -->|rejected| B["keep the git remote, and a 'Tracker project:' line
    in each project's CLAUDE.md where the remote is wrong:
    the client code repository's CLAUDE.md is shared with
    the client's team; a personal path setting does not go there"]
    Q -->|rejected| C["no change: the gate catches a wrong folder, but the
    proposal is wrong on every chart without a ticket in the
    client code repository, and work-map looks in an empty
    folder first"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Supersedes:** step (2) of ADR 0444 (the git remote as the second source of the folder). Step (1), the ticket URL, stays first, and the full path is still shown at the gate.

Decided 2026-12-04 by Pon: "เอา A".

Found after ADR 0444: the client code repository's remote is on GitHub, while its tickets are in Azure DevOps. A remote names where the code is hosted, not the tracker project, so step (2) proposed a `gh-<owner>-<repo>` folder in every worktree of that repository, where the right one is the client's `ado-<org>-<project>`. A GitHub map is not affected: its folder comes from `--repo` (ADR 0445).

Listing every map is affordable: after the move (ADR 0447) Pon's map home holds six maps in three folders.
