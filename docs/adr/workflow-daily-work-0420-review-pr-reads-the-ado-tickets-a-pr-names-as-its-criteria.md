# review-pr reads the Azure DevOps tickets a PR names, with their family, as the criteria to check

> **Extended 2026-12-25 by ADR 0491.** The criteria of the ticket the PR fixes are checked row by row in a Criteria table, and a hook holds the review until every row has a result (not built yet).

```mermaid
flowchart TD
    Q{"the PR names its ticket as AB#812 or a<br/>dev.azure.com link, not a GitHub issue.<br/>where do the acceptance criteria come from?"} -->|chosen| A["find every AB#n and dev.azure.com link in the title,<br/>body and commits; fetch each through ticket-trace<br/>Operation B steps 4-5 (images through read-picture);<br/>read the ticket, its parent and its children in full<br/>as resolve-the-ticket does"]
    Q -->|rejected| B["GitHub issues only, as now: AB# PRs are<br/>reviewed against the PR's own claims and the<br/>ticket's criteria are never checked"]
    Q -->|rejected| C["the ticket alone, no family: cheaper, but the<br/>criteria often sit on the parent story"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Proposed by Claude from existing precedent and confirmed by the user in the design recap,
2026-12-03 ("ok").

**Finding the references.** `AB#<n>` and `https://dev.azure.com/<org>/<project>/_workitems/edit/<n>`
in the PR title, body and commit messages. GitHub issue references (`#<n>`, `Fixes #<n>`) keep
the existing `gh issue view` path. Measured 2026-12-03 on a client repository (shown here as `contoso/shop`): PR #62's
body is only `AB#812` and its rendered body carries no link, while PR #64's body links
`.../Contoso/Shop/_workitems/edit/815` and `/790`.

**Finding the org and project** for a bare `AB#<n>`, first hit wins:

1. a `dev.azure.com` link in this PR;
2. a `dev.azure.com` link in another PR or a commit of the same repo (for PR #62, PR #64 gives
   `Contoso/Shop`);
3. the repo's CLAUDE.md / AGENTS.md;
4. ask the reviewer once.

**Reading.** Each ticket is fetched the way `ticket-trace` Operation B steps 4-5 fetch it
(`references/ado.md`; attached images through `read-picture`, comments too), and its family is
read as `resolve-the-ticket`'s `references/ticket-family.md` reads it: the ticket, its parent and
every child, in full. The acceptance criteria join the PR's own claims as the claims scrutinize
verifies.

**When it cannot be read.** A 401 or 403 loads `ado-auth`. If the ticket still cannot be read,
the review goes on, and the verdict says so in one line: "criteria not read: <why>". It never
reviews silently without them.
