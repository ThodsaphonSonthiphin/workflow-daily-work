# The six existing maps move to the map home now; each project's CLAUDE.md gets one line saying where, and the projects' ADRs keep the old paths

```mermaid
flowchart TD
    Q{"what happens to the maps that exist
    before the map home (ADRs 0442-0446)?"} -->|chosen| A["move all six now, as the runbooks were moved:
    copy, compare SHA-256, rewrite Detail: lines to the
    ADR 0446 shape, commit in C:\runbook, remove from each
    project in one commit; one CLAUDE.md line per project
    says where its maps are; project ADRs not edited"]
    Q -->|rejected| B["move each map when the next session uses it:
    two places to look for a while, and every such
    session carries a move as well as its own work"]
    Q -->|rejected| C["leave the old maps where they are:
    two places to look for good"]
    A -.->|rejected sub-option| R["rewrite the 43 client ADRs that name
    the old map path: an ADR records what was true
    on its date; the CLAUDE.md line, read every
    session, answers every one of those lookups"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Builds on:** ADRs 0442-0446

Decided 2026-12-04 by Pon: "เอา A", with the machine-setup map in the client's tracker-project folder.

Checked before the decision: no open ticket on any of the six maps holds a claim, so no session is working one.

| map (client names left out; this repository is public) | tickets | to `C:\runbook\<folder>\decision-map\<slug>\` |
|---|---|---|
| a client Feature's map, in the client work-log repository | 47 | the client's `ado-<org>-<project>` |
| the client project's overall map, same repository | 14 | the client's `ado-<org>-<project>` |
| a client data-dump map, in a folder that is not git | 11 | the client's `ado-<org>-<project>`, where its runbook moved |
| `dev-machine-setup`, in a folder that is not git | 8 | the client's `ado-<org>-<project>` (the PC is set up for that client's work) |
| `todoist-gtd-hub` | 22 | `no-tracker-todoist-sync` |
| `pkb-feed` | 9 | `no-tracker-feed-to-pkb` |

The machine steps, with the real paths, are a runbook in Pon's runbook home, not in this repository. workflow-daily-work's three maps stay in `docs/decision-map/` (ADR 0442). The two folders that are not git repositories have no history to remove: the move gives their maps a history for the first time. The `Detail:` lines that already point at nothing (a runbook that moved on 2026-12-04, three tickets) are rewritten to the runbook's path in the home.
