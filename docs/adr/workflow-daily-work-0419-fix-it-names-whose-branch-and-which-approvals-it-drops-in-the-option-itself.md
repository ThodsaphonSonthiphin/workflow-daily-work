# "Fix it" names whose branch it pushes to and which approvals the push drops, in the option itself; it never rebases or force-pushes

```mermaid
flowchart TD
    Q{"fix it on a PR the reviewer does not own<br/>(PR #62 is dana's):<br/>a push can drop approvals, and the branch<br/>is someone's work in progress"} -->|chosen| A["push to the PR branch, but measure first and<br/>write the result into option (b): whose branch,<br/>how many commits, which approvals the push<br/>drops. Still one question. Never rebase,<br/>never force-push"]
    Q -->|rejected| B["fix on a new branch and open a PR into<br/>the author's branch: the author stays in<br/>control and no approval drops until they<br/>merge, but it is one more PR to run"]
    Q -->|rejected| C["no fix it on someone else's PR - only<br/>send back or chat only: safest, but breaks<br/>the always-three-options rule of review-pr"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Ruled 2026-12-03 by the user, on Claude's recommendation ("push แต่บอกผลในตัวเลือก").

Before review-pr asks its disposition question, it measures what option (b) would do and writes
it into the option, so the reviewer chooses with the consequence in front of them and no second
question is needed:

- **Whose branch:** the PR author and the head branch, compared with the person running the
  review. When they differ, the option says so by name.
- **Which approvals drop:** the approvals the PR has now, and whether the base branch dismisses
  stale approvals on a push. Read the rules that apply to the branch
  (`gh api repos/<o>/<r>/rules/branches/<base>`, rule `pull_request`, parameter
  `dismiss_stale_reviews_on_push`) as well as classic branch protection. A 404 from the protection
  endpoint does not mean "no rules": on a client repository (shown here as `contoso/shop`) `develop` a ruleset dismissed an approval after
  a push to PR #50. When the rules cannot be read, the option says the push *may* drop approvals.
- **How many commits**, and the ticket tag they will carry, following the repo's own commit rules
  (its CLAUDE.md / AGENTS.md).

The push is a plain fast-forward push to the PR's head branch. review-pr never rebases the PR
branch and never force-pushes it, even when the PR is behind its base; that is reported as a
finding instead. A fork PR still allows fix it only when "maintainers can edit" is on.

**Amendment (2026-12-03, final review).** A 404 from the classic protection endpoint does not even
mean "no classic protection": GitHub answers 404 to a reader without admin rights. review-pr then
reads `gh api repos/<o>/<r>/branches/<base> --jq .protection.enabled` (read access is enough);
`true` means protection exists but cannot be read, so unless the rules already say approvals drop,
the option says the push *may* drop them. A fork PR's fix (only with "maintainers can edit") commits
and pushes with git hooks off (`-c core.hooksPath=<an empty temp folder>`) and pushes by URL to the
fork's head repository (`https://github.com/<headRepositoryOwner>/<headRepository>.git`), never to a
remote of the base repo and without adding a remote: the fork rule forbids running the fork's code,
and a hook is code.
