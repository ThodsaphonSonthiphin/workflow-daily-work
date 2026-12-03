# A PR behind its base or in conflict with it is a finding; review-pr never rebases it

```mermaid
flowchart TD
    Q{"the PR branch is behind its base,<br/>or conflicts with it"} -->|chosen| A["measure it (compare behind_by, mergeable);<br/>report it as one finding with the count and<br/>the rebase the author should run;<br/>never rebase, never merge the base in"]
    Q -->|rejected| B["rebase or merge the base into the PR<br/>branch for the author: rewrites someone<br/>else's history and drops approvals"]
    Q -->|rejected| C["say nothing: the review is of the diff, but a<br/>stale base can hide a conflict or a break"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Proposed by Claude and confirmed by the user in the design recap, 2026-12-03 ("ok"). It is
the user's own standing rule for branches (the rebase is done by the person who owns the
branch, never by Claude) applied to a PR under review.

**Measure behind with compare, not with `mergeStateStatus`.**
`gh api repos/<o>/<r>/compare/<base>...<head>` gives `behind_by`. `mergeStateStatus` is not
enough: it shows one state, and `BLOCKED` (a required review is missing) hides `BEHIND`.
Measured 2026-12-03 on a client repository (shown here as `contoso/shop`): PR #64 says `BLOCKED` / `MERGEABLE` while
compare gives `behind_by: 5`; PR #62 says `DIRTY` / `CONFLICTING`, also `behind_by: 5`.

**Conflict** is `mergeable: CONFLICTING` (`mergeStateStatus: DIRTY`).

**The finding** says how many commits behind, whether it conflicts, and the commands the author
runs to rebase. It is a finding like any other: it goes into the send-back review and counts
toward the verdict. Being behind with no conflict is a nit; a conflict blocks merge, so it is a blocker (scrutinize's weights: blocker / major / nit). Option (b) fix it never rebases to clear it (ADR 0419).
