# A Decision ticket in the map home names a project's document as `<project folder>: <path in the repository>`, and a document in the home by its path from the home

```mermaid
flowchart TD
    Q{"what does resolve --link write in Detail:
    when the ticket is in the map home and
    the ADR is in a project's repository?"} -->|chosen| A["a project's document: '&lt;project folder&gt;: &lt;path in the repository&gt;'
    (orders-app: docs/adr/0012-retry-shape.md);
    a document in the map home (a decision-log row in a runbook):
    its path from the home; correct after a folder moves,
    not clickable"]
    Q -->|rejected| B["the full path (C:\Repo\...\docs\adr\....md):
    clickable in VS Code, but wrong when a folder moves;
    a client code repository has five worktrees that are
    deleted after use"]
    Q -->|rejected| C["no change, docs/adr/...: the reader must guess
    the repository; a client project has a work-log
    repository and a code repository, each with docs/"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Builds on:** ADRs 0442-0444 (maps in the map home); ADR 0440 (a closed ticket names an ADR or a decision-log row)

Decided 2026-12-04 by Pon: "เอา A".

The fault is already there before any map moves: three tickets of a client map say `Detail: documents/runbook-<ticket>.md`, a runbook that moved to `C:\runbook` on 2026-12-04 (ADR 0441).

Recorded as an ADR and not as a decision-log row because it is the shape of an interface: `work-map` writes it through `resolve --link`, and `lint`'s "names a durable artifact" check reads the ticket for it (`map_core._names_an_artifact` accepts any `Detail:` line, so the new shape passes unchanged). Where the map home is `docs/decision-map` in the repository (workflow-daily-work), ticket and ADR are in one repository and the plain repository path stays correct.

Scope (2026-12-04, review): the `<project folder>: <path>` shape is for a local map in an absolute map home. A GitHub map keeps a repo-relative path or a URL, because its tickets are issues in the repository the link points into; only its pointer is in the home. `<project folder>` is the folder name of the project's main checkout, not a worktree's. A document that lives in the map home itself (a runbook's decision-log row) is committed with the map, in the home's repository.
