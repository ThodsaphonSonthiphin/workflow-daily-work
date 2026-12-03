# Send back posts one review: inline comments on lines in the diff, everything else in its body

```mermaid
flowchart TD
    Q{"option (a) send back: how do the<br/>findings reach the PR author?"} -->|chosen| A["one review (POST .../pulls/n/reviews): a finding on a<br/>line inside the diff is an inline comment there; the<br/>rest go in the body with file:line; a fix of a few<br/>lines is a suggestion block. Re-review: reply in each<br/>thread; resolve only the reviewer's own ADDRESSED ones"]
    Q -->|rejected| B["the body only, as now: the author has to find<br/>every file:line by hand, and nothing can be<br/>resolved thread by thread"]
    Q -->|rejected| C["one comment per finding, posted one by one:<br/>one notification per finding, and a half-posted<br/>review if a call fails"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Proposed by Claude and confirmed by the user in the design recap, 2026-12-03 ("ok").

**One call.** `POST repos/<o>/<r>/pulls/<n>/reviews` with `event` `REQUEST_CHANGES` (or
`COMMENT` when there are only nits), `body`, `commit_id` = the head reviewed, and `comments[]`. Each
inline comment has `path`, `line`, `side: RIGHT` (`LEFT` for a removed line), and `start_line` /
`start_side` for a range. One call means one notification for the author, and either the whole
review is posted or none of it is.

**Inline or body.** An inline comment needs a place in the diff: GitHub's "Create a review"
page says "To comment on a specific line in a file, you need to first determine the position of
that line in the diff", and lists only a generic "422 - Validation failed" (read 2026-12-03; it
names no error for a line outside the diff). A finding whose line is inside a hunk of the diff
goes inline; any other finding (a caller the PR did not touch, a missing test file, a seam between
areas) goes in the body with its `file:line`. If GitHub still answers 422, nothing was posted
(one call), so review-pr moves the inline comments it cannot place into the body and posts once
more, and says so. A fix of a few lines goes in a ` ```suggestion ` block, which the author can
commit from the PR page.

**Language.** The review is written in the language the PR is written in.

**Re-review (ADR 0416).** Each open thread gets its verdict as a reply in that thread. review-pr
resolves a thread (GraphQL `resolveReviewThread`) only when it is the reviewer's own thread and
its verdict is ADDRESSED; another reviewer's thread gets the reply and is left open for them.
Measured 2026-12-03: PR #62 has 11 review threads, all unresolved, all opened by kim.

The reviewer still sees the whole draft, inline comments included, before anything is posted.

**Amendment (2026-12-03, final review).** Each inline comment carries its weight (blocker, major or
nit), like a body finding, so the author can tell a blocker from a nit on the diff itself. When a
re-review finds nothing and the reviewer approves instead of sending back, the approval does the
same thread work as send back: it replies in each open thread with its verdict and resolves only
the reviewer's own ADDRESSED threads, so the thread check's verdicts reach the author whichever way
the review ends. The whole draft, replies and resolves included, is shown before anything is posted.
