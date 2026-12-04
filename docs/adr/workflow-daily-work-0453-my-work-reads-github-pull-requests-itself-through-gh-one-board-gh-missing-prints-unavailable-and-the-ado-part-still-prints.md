# my-work reads GitHub pull requests itself through `gh`, so the board is one table with a GitHub column per ticket; a missing or logged-out `gh` prints "GitHub: unavailable" and the Azure DevOps part still prints

```mermaid
flowchart TD
    Q{"who reads the pull requests for the
    morning board?"} -->|chosen| A["my-work.cs shells out to gh as it shells out
    to az: one board, a GitHub column on each
    ticket row and a GitHub block at the end;
    gh absent or not logged in: one line
    'GitHub: unavailable (reason)', ADO part unchanged"]
    Q -->|rejected| B["a new github-my-prs skill in github-backlog,
    and /daily start runs both: two tables, and the
    ticket-to-PR join ('394: branch, no PR') needs
    the ADO list a second time"]
    Q -->|rejected| C["a pull-request mode on github-my-work: the same
    two tables, and 'my-work' on GitHub would mean
    issues in one mode and pull requests in the other"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Builds on:** ADR 0452 (the board's blocks); ADR 0040 (my-work lists the person's own work: a pull request waiting on the person's review is theirs)

Decided 2026-12-04 by Pon: "a".

## Context

On the client project the tickets are in Azure DevOps and the code review is on GitHub, with no Boards-GitHub connection: a work item carries no link to its pull request (read 2026-12-04, `$expand=relations` on #394, #405, #406). The only join is the convention the project keeps: the branch is named `<ticket>-<what>` and the pull request title and commits carry `AB#<ticket>`. `github-my-work` lists issues assigned to the person; this project assigns none.

## Consequences

- `ado-backlog` gains an optional dependency on the GitHub CLI. The SKILL names it as optional: the board is complete without it, minus the GitHub column and block.
- The ticket-to-pull-request join lives in one program, so a row can say "branch exists, no pull request yet" or "PR #64 merged 3 Dec".
- What the GitHub column and block contain, and which repositories are read, are decided separately.
