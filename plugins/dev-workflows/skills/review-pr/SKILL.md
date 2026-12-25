---
name: review-pr
description: Use when the user asks to review a pull request — "review PR #14", a GitHub PR URL, "รีวิว PR", "ดู PR ให้หน่อย", "re-review", "รีวิวรอบสอง", "เขาแก้แล้ว ดูอีกที", an outside contributor's fork PR, a PR of another repo, a big PR, or a pre-merge second opinion on a PR. Reads the GitHub issues and Azure DevOps tickets (AB#) the PR names as its criteria, shows the reviewer a UML picture of what the PR changes, checks every open review thread, splits a big PR into areas reviewed in parallel, and ends with send back / fix it / chat only. Trigger on /review-pr <number|url>. Not for reviewing a local uncommitted/working diff — invoke scrutinize directly for that.
effort: max
---

# review-pr

Review a GitHub pull request end-to-end: find its repo, gather what the PR claims and what its tickets ask, get its code into view without disturbing anything, show the reviewer a picture of what it changes, judge it with scrutinize, and close with an explicit disposition — send it back, fix it yourself, or keep it in chat.

**Fork PRs are read-only, no exceptions:** if `isCrossRepository` is true, the fork's code never gets checked out into the project working tree and never executes on this machine — regardless of how clean `git status` looks. A clean tree protects your WIP; it does nothing about untrusted code.

**A PR branch is never rebased, force-pushed, or merged with its base by review-pr.** Being behind or in conflict is a finding for the author (ADR 0422).

## Workflow

Run in order. Steps 4, 7 and 8 are not optional. Nothing in steps 0-6 waits for the reviewer: the only question is step 7's. Two questions may come earlier, each once and only as a last resort: step 0's PR URL when there is no repo to read a bare number against, and step 1's Azure DevOps organization when nothing else names it. One stop may also come early: step 2 stops and tells the reviewer when another repo's leftover worktree or temp clone holds work ([references/other-repo.md](references/other-repo.md)).

### 0. The repo and the reviewer

- A PR URL gives `<o>/<r>` and the number `<n>`. **Every `gh pr` and `gh issue` call below carries `-R <o>/<r>`; a `gh api` call that reads the PR's repo names it — `repos/<o>/<r>` in a REST path, `-f o=<o> -f r=<r>` for GraphQL — and never carries `-R`, which `gh api` rejects (`gh api user` reads the account, not a repo).**
- A bare number is read against the current directory's GitHub remote (`gh repo view --json nameWithOwner`). Only when there is none, ask once for the PR's URL.
- The reviewer, `<reviewer>`: `gh api user --jq .login`. Steps 1, 3 and 7 compare it with the PR's author and reviewers.
- `<remote>` is the git remote that points at `<o>/<r>`: in a clone of it, usually `origin` - but when `origin` is someone's own fork, the remote whose URL ends in `<o>/<r>`; in another repo's clone, the one [references/other-repo.md](references/other-repo.md) found.
- `<temp>` is the system temp folder (`${TMPDIR:-/tmp}` in a POSIX shell; in Git Bash on Windows `/tmp` is the user's temp folder). `<no-hooks>` is an empty folder you make in `<temp>`: for a fork PR, every git command that can fire a hook (`worktree add`, `switch`, `commit`, `push`) runs as `git -c core.hooksPath=<no-hooks> ...`, because a hook is code and the fork's files are where it would run.
- `<base>` is the PR's `baseRefName`. Diffs compare against `<remote>/<base>` after a `git fetch`, never against a local branch, which may be stale. `<head>` is the PR head as step 2 fetched it (`refs/review-pr/<n>`, or the branch `gh pr checkout` made); a temp ref always lives under `refs/review-pr/`, never as a branch, so it cannot overwrite or delete anyone's branch; its commit is `headRefOid`.

### 1. Context — what does the PR claim, and what do its tickets ask?

```bash
gh pr view <n> -R <o>/<r> --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks <n> -R <o>/<r>
gh pr view <n> -R <o>/<r> --comments
gh api repos/<o>/<r>/compare/<baseRefName>...<headRefOid> --jq '{behind_by, ahead_by}'
```

1. **Its tickets (ADRs 0420, 0492)** — `python -I "${CLAUDE_PLUGIN_ROOT}/scripts/pr_tickets.py" https://github.com/<o>/<r>/pull/<n>` reads every GitHub issue and Azure DevOps ticket that the title, the commits and the body name, or that is linked to the PR on GitHub, with parent, children and comments, and gives each listed criterion an id. Read all of what it prints; keep its `ticket file:` path. An unknown organization, a 401 or 403, and images: [references/criteria-table.md](references/criteria-table.md).
2. **Which of them the PR fixes (D-067, D-075)** — a ticket in the title or the first line of a commit always; for each one named only elsewhere, decide "fixes" or "only mentioned", with a reason.
3. **Review threads (ADR 0416)** — every unresolved thread, whoever opened it: [references/re-review.md](references/re-review.md) has the query.
4. **First review or re-review (ADR 0416)** — the reviewer's last review is the newest one by them that is `APPROVED`, `CHANGES_REQUESTED`, `DISMISSED`, or `COMMENTED` with a body; a `COMMENTED` review with an empty body is a reply inside a thread, not a review. None, or the reviewer opened the PR, means a **first review**; otherwise this is a **re-review** from that review's commit (`commit.oid`).
5. **Behind and conflict (ADR 0422)** — `behind_by` from `compare`, and `mergeable: CONFLICTING`. `mergeable: UNKNOWN` means GitHub has not computed it yet (often just after a push): read it once more, and if it is still unknown, report "conflict state unknown" — never read it as no conflict. Never `mergeStateStatus` alone: `BLOCKED` (a required review is missing) hides `BEHIND`.

### 2. Workspace — the fork gate comes first

Decide in this order. The first matching branch wins; do not read further, except where a branch sends you to another.

1. **Is `isCrossRepository: true`?** (from the step-1 `gh pr view` — check this BEFORE `git status`, a clean tree changes nothing here) → first, state in your reply, verbatim: **"Fork PR — read-only: `git show` only, no checkout."** — then act on it: `git fetch <remote> <base> +pull/<n>/head:refs/review-pr/<n>`, read via `git show refs/review-pr/<n>:<path>`; when you want Read/Grep-style browsing, mount a read-only throwaway worktree OUTSIDE the project with hooks off (`git -c core.hooksPath=<no-hooks> worktree add --detach "<temp>/review-pr-<n>" refs/review-pr/<n>` - without it, the clone's `post-checkout` hook runs inside the fork's files) and run nothing in it. Never `gh pr checkout`, never `git switch --detach FETCH_HEAD`, never `git checkout refs/review-pr/<n>`, never add the fork as a remote. When the current directory is not a clone of `<o>/<r>`, get the code as branch 2 says, and still run nothing. See the fork rule below.
2. **The current directory is not a clone of `<o>/<r>`** (ADR 0418) → [references/other-repo.md](references/other-repo.md): use an existing clone without ever checking out or stashing in it — a temporary ref and a worktree in the system temp folder — or, when none is found, a blobless clone in temp. Say which clone you used.
3. **Same-repo PR, clean tree** → `gh pr checkout <n> -R <o>/<r>` — note the branch you came from.
4. **Same-repo PR, dirty tree (any WIP at all)** → do NOT stash, do NOT checkout. `git fetch <remote> <base> +pull/<n>/head:refs/review-pr/<n>`, read full files via `git show refs/review-pr/<n>:<path>`, or mount a throwaway worktree (`git worktree add --detach "<temp>/review-pr-<n>" refs/review-pr/<n>`) to browse with file tools or run tests.

### 3. Scope — what is reviewed, in one pass or in areas

- **First review:** the merge-base diff, `git diff <remote>/<base>...<head>`.
- **Re-review:** from the last reviewed commit to the head — [references/re-review.md](references/re-review.md) has the ancestor test and the `git range-diff` for a rebased or force-pushed branch.
- **Big PR (ADR 0417):** when the scope changes more than 1,000 lines (additions plus deletions) in more than one **area**, split it into at most 5 areas — [references/big-pr.md](references/big-pr.md). Otherwise one pass.

### 4. PR picture — show it, then go on (ADRs 0414, 0415, 0423)

Before any finding, show the reviewer what the PR does and what it changes, as terminal UML pictures drawn by [references/pr-picture.md](references/pr-picture.md): the diagram type follows the kind of change, every changed part carries `[+]`, `[~]` or `[-]`, and its `file:line` stands under the picture. A re-review draws only what changed since the last reviewed commit; a big PR draws the overview of its areas here and each area's own picture in step 6.

Ask nothing after the picture and do not wait: go straight on to step 5 in the same reply. When the reviewer asks about the picture — now or later — answer from the code with `file:line`, then carry on.

### 5. Judge

1. **Thread check (ADR 0416)** — first review and re-review alike, every unresolved thread gets one verdict from the code as it is now: **ADDRESSED** (cite `file:line` and the commit), **NOT ADDRESSED**, or **DISPUTED** (the author replied with a reason instead of a change: the reviewer decides, review-pr does not). How: [references/re-review.md](references/re-review.md).
2. **REQUIRED SUB-SKILL: scrutinize** — invoke dev-workflows:scrutinize on the step-3 scope. The claims to verify = the PR body + the criteria of every ticket the PR fixes. Scrutinize owns the intent-questioning, the end-to-end trace, and the findings report — do not duplicate or dilute it here. The diff is its entry point, not its boundary.
3. **The Criteria table (ADR 0491)** — every criterion and every logic rule of the tickets the PR fixes gets one row with a result, checked against the newest code: `passes`, `does-not-pass`, `not-checked` or `not-in-this-pr`. On a re-review too, all of them (D-069). How to split a criterion or a rule: `${CLAUDE_PLUGIN_ROOT}/skills/why-this-logic/references/splitting-rules.md`. Write the rows as [references/criteria-table.md](references/criteria-table.md) says and run `python -I "${CLAUDE_PLUGIN_ROOT}/scripts/criteria_table.py" --input <criteria.json>`; it prints the table and the findings to add. A hook holds the end of the review until every listed criterion has a row and the evidence is real.
4. **Big PR** — instead of one scrutinize pass, one subagent per area at the same time, then the merge, the seam check and the one Criteria table: [references/big-pr.md](references/big-pr.md).
5. **Behind / conflict (ADR 0422)** — joins the findings: behind with no conflict is a nit, a conflict is a blocker (scrutinize's weights: blocker / major / nit). Say how many commits behind and give the commands the author runs:

   ```bash
   git fetch origin
   git rebase origin/<base>
   git push --force-with-lease
   ```

   These are for the author. review-pr never runs them on the PR branch.

### 6. Report

In this order:

1. the thread table — `| # | Thread (who, file:line) | Asked | Verdict | Evidence |`;
2. the Criteria table, whole, as `criteria_table.py` printed it, with the lines under it (`criteria not read: <why>`, `no ticket named`, the tickets that are only mentioned);
3. the findings — for a big PR area by area, each area's picture first, then the seam findings;
4. the verdict — for a big PR the worst of the areas and the seam check;
5. "CI has not run" when `gh pr checks` shows no completed run.

### 7. Disposition — REQUIRED closing step

The review is not finished when the verdict is delivered. Before asking, measure what option (b) would do (ADR 0419) and write it into the option:

- **Whose branch** — the PR's `author.login` and `headRefName`, against the reviewer. When they differ, name the author.
- **Which approvals drop** — the approvals the PR has now (per person, the newest review whose state is `APPROVED`, `CHANGES_REQUESTED` or `DISMISSED` — a `COMMENTED` review, a thread reply included, changes nothing; the person counts when that review is `APPROVED`), and whether a push dismisses them:

  ```bash
  gh api repos/<o>/<r>/rules/branches/<base> --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
  gh api repos/<o>/<r>/branches/<base>/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
  ```

  Either one `true` → the push dismisses them. A 404 from the protection endpoint never means "no rules", and not even "no classic protection": GitHub gives the same 404 to a reader without admin rights. On a 404, read `gh api repos/<o>/<r>/branches/<base> --jq .protection.enabled` (read access is enough): `false` → there is no classic protection, and the rules call alone decides; `true` → classic protection exists but cannot be read, so unless the rules call said `true`, the option says the push *may* dismiss them. Any other error on either call → the option says the push *may* dismiss them.
- **How many commits, with which ticket tag** — the repo's own commit rules (its CLAUDE.md / AGENTS.md), else the tag the PR's own commits carry.

Then, if there are findings, ask the user this three-option question — all three options every time, never skip it, never pick one silently. Ask it in the reply itself, under the report, and end the turn there: a question dialog can hide the report from the reader (D-083).

> **"What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: <the measured line, for example: I push 2 commits tagged AB#812 to dana's branch 812-seed-sync as a plain push, no rebase and no force-push; the push dismisses alice's approval>, or (c) chat only: nothing leaves this conversation?"**

- **(a) Send back** — one review, drafted, shown whole, and posted only on approval: [references/send-back.md](references/send-back.md). On a re-review it also replies in each thread and resolves only the reviewer's own ADDRESSED threads.
- **(b) Fix it** — in the step-2 workspace (a temp worktree for another repo), apply the fixes, commit as measured, and push to the PR head branch as a plain push: `git push <remote> HEAD:<headRefName>` (`<remote>` as step 0 defines it). Never `--force`, never `--force-with-lease`, never a rebase. A rejected push (the author pushed meanwhile) stops the fix: tell the reviewer and offer send back. Fork PRs: possible only when `maintainerCanModify` is true — otherwise offer send back. A fork's fix still runs nothing: every git command that can fire a hook (commit, push) runs with hooks off, `-c core.hooksPath=<no-hooks>` (step 0). Commit with `git -c core.hooksPath=<no-hooks> commit`, and push by URL to the fork — never to a remote of `<o>/<r>`, and without adding a remote: `git -c core.hooksPath=<no-hooks> push https://github.com/<headRepositoryOwner.login>/<headRepository.name>.git HEAD:<headRefName>`.
- **(c) Chat only** — nothing leaves the conversation.

Nothing is posted, pushed, approved, or merged before the user picks. If the user already signalled they intend to merge, confirm who merges as a separate question AFTER the disposition pick. If scrutinize and the thread check found nothing, report what was traced (no rubber-stamps) and offer: approve (`gh pr review <n> -R <o>/<r> --approve`) or chat only. On a re-review, approving also replies in each thread and resolves the reviewer's own ADDRESSED threads, as [references/send-back.md](references/send-back.md) says.

### 8. Teardown

If step 2 switched branches (`gh pr checkout`), switch back (`git switch -`); remove any worktree, delete the temp ref (`git update-ref -d refs/review-pr/<n>`). Leave `<temp>/criteria-table`: the hook reads it after your last message. For another repo, [references/other-repo.md](references/other-repo.md) says what to remove; the clone you used is left exactly as you found it. Leave every tree exactly as you found it.

## Fork rule — never execute fork code locally

You may fetch and READ fork code; you may never RUN it — no test run, no build, no dependency install, no git hooks. And never check it out into your working tree, even detached: watchers, build daemons, and editor tooling execute what lands there. Read via `git show`; if you need file-tool browsing, use a throwaway worktree outside the project — and still run nothing in it. A clean-looking diff is not clearance: anything the test runner imports executes, so scanning manifests or workflows proves nothing. CI (`gh pr checks`) is your only execution evidence; if CI hasn't run, that fact goes in the verdict — your machine is not the substitute.

There is no reviewing task that requires checking a fork out: `git show` plus an outside worktree cover every reading need. If you find yourself typing `checkout` on a fork PR, you are not reading — you are rationalizing.

| Excuse | Reality |
|---|---|
| "I scanned the manifests and workflows first" | Any imported source file executes under the test runner. A scan cannot clear it. |
| "Checkout only reads files, it doesn't execute" | Your dev tooling executes what appears in the tree. Read via `git show` instead. |
| "The working tree is clean, so checking the fork branch out is safe" | Clean vs dirty protects your WIP, not you. The hazard is untrusted content inside the project tree — language servers, watchers, and build daemons act on it. Use `git show` or an outside worktree. |
| "I'll detach onto FETCH_HEAD and browse with Read/Grep — tools, not execution" | The danger is what lands in the tree, not which tool reads it. Watchers and build daemons act on materialized files. `git show` reads without materializing; a worktree outside the project browses without exposing it to project tooling. |
| "Small diff, known contributor" | Trust is the user's call after the review, not yours before it. |
| "CI hasn't run, so I'll run the tests myself" | Report "CI pending" as a finding. That is the honest verdict. |
| "I'll ask the user for permission to run it" | Don't offer. Deliver the static review; execution stays in CI. |

## Red flags — stop and re-read the workflow

- A Criteria table with the rows you happened to look at. Every listed criterion has a row; one you could not check says `not-checked` and why.
- Ending the review without asking send-back / fix-it / chat-only.
- Asking only "should I post this?" — the disposition question includes **fix it** every time.
- An option (b) that does not say whose branch it pushes to and which approvals the push drops.
- Reaching for `git stash` to make room for a checkout.
- `git checkout`, `git switch` or `git stash` in a clone you found for another repo — clean or not.
- `git switch --detach FETCH_HEAD`, `git checkout refs/review-pr/<n>`, or `gh pr checkout` on a fork PR — even "just to browse". `git show` is the reading path.
- Any command that would execute fork code.
- Rebasing, force-pushing, or merging the base into a PR branch — even to "clear" the behind finding.
- Posting one comment per finding instead of one review.
- Resolving a thread another reviewer opened.
- Stopping after the PR picture to ask whether the reviewer understood it.
- Reviewing an `AB#` PR without saying whether its criteria were read.
- Calling the branch up to date because `mergeStateStatus` is not `BEHIND`.
- `gh pr review` / `gh pr merge` / `gh api .../reviews` without an explicit user pick in step 7.
