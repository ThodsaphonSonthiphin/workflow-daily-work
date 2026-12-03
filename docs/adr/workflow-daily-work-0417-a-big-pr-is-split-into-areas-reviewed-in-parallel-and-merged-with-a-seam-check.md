# A big PR is split into areas, each area is reviewed by its own subagent in parallel, and review-pr merges the results and checks the seams

```mermaid
flowchart TD
    Q{"a PR of thousands of lines across several<br/>projects (PR #64: 100 files, +26,637).<br/>how does review-pr review it?"} -->|chosen| A["split into areas (project / top folder, tests<br/>with the code they test, at most 5); one subagent<br/>per area runs scrutinize at the same time;<br/>review-pr merges, removes duplicates and<br/>traces the seams between areas itself"]
    Q -->|rejected| B["one scrutinize over the whole PR, area by area:<br/>cheaper, but on a 26k-line PR the last areas<br/>get a thin look"]
    Q -->|rejected| C["the reviewer picks which areas to review:<br/>fast and focused, but it stops the review to<br/>wait for an answer - against ADR 0415"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Ruled 2026-12-03 by the user, on Claude's recommendation ("แบ่งส่วน + รีวิวพร้อมกัน").

Big PRs are the usual case here, not the exception. Measured 2026-12-03 on
a client repository (shown here as `contoso/shop`): PR #48 +35 −10 (5 files), #50 +2,702 (35), #62 +3,173 −22 (17),
#49 +17,713 −116 (25), #64 +26,637 −27 (100).

**When to split.** The PR changes more than 1,000 lines (additions plus deletions) and touches
more than one area. Otherwise the review runs as one pass, as before.

**What an area is.** A project or top folder. A test project joins the code it tests
(`shop-sync.Tests` belongs with `shop-sync`), because scrutinize asks whether
the tests can fail, and that question needs the code and its tests together. Small areas are
merged together until there are at most five, which caps the cost at five subagents.

**How it runs.** Each area's subagent is dispatched through the harness's own mechanism; on a
harness with no subagents the areas run one after another in the same session. Each subagent
loads scrutinize with its area's diff as the entry point and the PR's claims and ticket criteria
for that area as the claims to verify. scrutinize's rule still holds: the trace may follow the
code outside the area. The fork rule binds every subagent the same way: a fork's code is read,
never run.

**Merging.** review-pr merges the areas' findings, removes duplicates (same root cause, same
`file:line`), and traces the seams between areas itself: every interface the PR changes that more
than one area uses, for example a type shared by `shop-server` and `shop-sync`.
The overall verdict is the worst area's verdict or the seam check's, whichever is worse.

The subagents run the human-facing `scrutinize`, not `scrutinize-dispatch`: review-pr is not a
controller that gates on `Critical`/`Important`, it reads the findings and shows them to a person,
so scrutinize's own report shape (blocker / major / nit) is what it needs.

**Amendment (2026-12-03, task review and final review).** Lines per file come from
`git diff --numstat` (a binary file counts 0); on a re-review of a rebased branch, or one the base
was merged into, the whole PR is counted. Keys: a file directly in a split folder takes that folder
as its key; a first folder named `tests` or `test` always keys by two folders, and a test key under
it joins the code key with the same last name; a test key that names no other key joins the only
non-test key when there is exactly one. Merging to five areas breaks a tie by the sort order of the
areas' first keys. Each area's brief carries the head ref and its SHA and the full fork rule (never
check out, no git hooks), and says that nobody answers questions. Without these rules a split can
send code and its tests to different subagents, or an area reviewer can read the wrong commit.
