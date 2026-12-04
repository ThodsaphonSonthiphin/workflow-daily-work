# A map goes in its tracker project's folder of the map home, `<home>/<tracker project>/decision-map/<slug>/`; Pon's map home is the runbook home, C:\runbook

```mermaid
flowchart TD
    Q{"where in the map home does a map go,
    and which folder is Pon's map home?"} -->|chosen| B["home = C:\runbook, the runbook home;
    the map in &lt;home&gt;/&lt;tracker project&gt;/decision-map/&lt;slug&gt;/,
    beside that tracker project's runbooks: closing a ticket
    and writing its decision-log row is one commit in one repository"]
    Q -->|rejected| A["home = C:\decision-map, a second git repository:
    the decision-log row (in a runbook, C:\runbook) and the
    ticket that names it are committed in two repositories,
    and the ticket's link to the row crosses them"]
    Q -->|rejected| S["a folder name with a space (C:\decision map): Windows
    PowerShell 5.1 drops quotes in native-command arguments"]
    Q -->|rejected| R["nest a relative home too: moves this repo's maps and breaks the ADRs that cite their paths"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Builds on:** ADR 0442 (maps live in a map home), ADR 0441 (runbook home, folder per tracker project)

Decided 2026-12-04 by Pon: "เอา B".

Found before the decision: a client project's decision log is already in the runbook home (its CLAUDE.md places its decision-log rows in a runbook under `C:\runbook\ado-<org>-<project>\`), and since ADR 0440 a closed Decision ticket names an ADR or a decision-log row.

In an absolute map home the layout is `<home>/<tracker project>/decision-map/<slug>/`, the tracker-project folder named as for runbooks (`ado-<org>-<project>`, `gh-<owner>-<repo>`, `no-tracker-<project folder>`, lowercase). A relative home (a folder of the project, such as `docs/decision-map`) is itself the map root: `<folder>/<slug>/`, so a repository that keeps its maps in the repo keeps today's paths. So a home that is also the runbook home puts a project's maps beside its runbooks, and a home of its own has the same shape. Slugs only need to be unique inside one tracker project.

Cost accepted: the folder is called "runbook" and holds maps too; a project with no runbook still gets `C:\runbook\no-tracker-<project folder>\decision-map\`. The value is only the setting line, so it can change later without a change to the skills.
