# A re-review checks every open thread and starts from what changed since the reviewer's last review

```mermaid
flowchart TD
    Q{"the PR has new commits after the reviewer's<br/>last review. what does review-pr look at?"} -->|chosen| A["(1) every open review thread, any reviewer:<br/>ADDRESSED / NOT ADDRESSED / DISPUTED, each<br/>with file:line or the reply it rests on<br/>(2) the UML picture and scrutinize start from the<br/>diff since the last reviewed head; the trace<br/>may still follow the code anywhere"]
    Q -->|rejected| B["the whole PR again, plus the thread check:<br/>safer when a fix breaks another part, but as<br/>slow as the first review every round<br/>(PR #64: 72 commits for 6 fix commits)"]
    Q -->|rejected| C["the thread check only: fastest, but a new bug<br/>inside the fix commits is never looked for"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Ruled 2026-12-03 by the user, on Claude's recommendation ("เฉพาะที่เปลี่ยน + เช็ค thread").

A **re-review** is a review of a PR on which the person running review-pr has already submitted a
review. Its starting point is the commit that review was submitted on (the review's `commit_id`).
A reply inside a thread is not a review for this purpose, although GitHub stores it as one: a
`COMMENTED` review with an empty body (measured 2026-12-03, PR #64: four such reviews by the PR's
author, one per reply). So the last review is the newest one by the reviewer that is `APPROVED`,
`CHANGES_REQUESTED`, or `COMMENTED` with a body. A PR the reviewer opened themselves always gets
a first review. review-pr then does two things:

1. **Thread check.** Every review thread that is not resolved, whoever opened it, gets one verdict
   from the code as it is now: **ADDRESSED** (the code at that place now does what the thread
   asked; cite `file:line` and the commit), **NOT ADDRESSED**, or **DISPUTED** (the author
   replied with a reason instead of a change; the reviewer decides, review-pr does not). The words
   ADDRESSED / NOT ADDRESSED are the ones `sp-subagent-driven-development/re-review-prompt.md`
   already uses.
2. **Start from what changed.** The UML picture (ADR 0415) and scrutinize take the diff from the
   last reviewed commit to the head as their entry point. scrutinize's own rule still holds: the
   diff is the entry point, not the scope, so the trace may follow the code anywhere.

If the last reviewed commit is not an ancestor of the head (the branch was rebased or
force-pushed), a plain diff would also carry every change on the base. review-pr says so and
compares the PR's own commits before and after (`git range-diff`); if that cannot be read, it
reviews the whole PR and says why.

A first review (the reviewer has no review on the PR yet) covers the whole PR, but the thread
check still runs when other reviewers have open threads. Example: on PR #62, kim's 11
inline comments on `7d1e0b2` would be checked before Pon's first review of it.

**Amendment (2026-12-03, task review).** A `DISMISSED` review also counts as the reviewer's
last review: it keeps its commit, and a ruleset with `dismiss_stale_reviews_on_push` turns an
approval into `DISMISSED` at the author's next push. A merge of the base into the branch (for
example GitHub's "Update branch") is read like a rebase: a plain diff from the last reviewed
commit would carry the base's own changes, so the re-review compares with `git range-diff`.
