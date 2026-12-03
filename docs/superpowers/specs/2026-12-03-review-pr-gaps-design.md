# review-pr: close its seven gaps and teach the reviewer with a PR picture

> **Superseded in part (2026-12-03, during implementation).** Where this spec and the shipped
> skill (`plugins/dev-workflows/skills/review-pr/`) differ, the skill and these ADR amendments win:
> a `DISMISSED` review counts as the last review, and a base merged into the branch is re-reviewed
> by `git range-diff` (ADR 0416 amendment); big-PR line counts, key, tie-break and area-brief rules
> (ADR 0417 amendment); a temp ref lives under `refs/review-pr/<n>`, never as a branch, a fork PR's
> git commands run with hooks off, and the temp clone is per PR (ADR 0418 amendment); the
> protection 404 and a fork's fix pushed by URL (ADR 0419 amendment); weights on inline comments and
> thread replies on the approve path (ADR 0421 amendment). Only `gh pr` and `gh issue` take `-R`;
> a `gh api` call that reads the repo names `repos/<o>/<r>` in its path (GraphQL: as variables).

- **Date:** 2026-12-03
- **Skill:** `plugins/dev-workflows/skills/review-pr/SKILL.md` (dev-workflows plugin)
- **Decisions:** ADRs `workflow-daily-work-0414` to `workflow-daily-work-0423`
- **Glossary:** `CONTEXT.md`, section "review-pr terms" (PR picture, Re-review, Area)

```mermaid
graph TD
    U["/review-pr &lt;url or number&gt;"] --> R["0. resolve the repo<br/>(ADR 0418)"]
    R --> C["1. context: PR, checks, tickets (ADR 0420),<br/>threads, last review (ADR 0416), behind base (ADR 0422)"]
    C --> W["2. workspace: fork gate, then this clone<br/>or another clone's temp worktree (ADR 0418)"]
    W --> S["3. scope: first review or re-review (ADR 0416);<br/>split into areas when big (ADR 0417)"]
    S --> P["4. PR picture, shown and never waited on<br/>(ADRs 0414, 0415, 0423)"]
    P --> J["5. judge: thread check + scrutinize,<br/>one pass or one subagent per area + seam check"]
    J --> V["6. report: threads, findings, verdict"]
    V --> D["7. disposition: (a) send back (ADR 0421)<br/>(b) fix it (ADR 0419) (c) chat only"]
    D --> T["8. teardown"]
```

## 1. Why

`review-pr` (77 lines today) reviews a GitHub PR through `scrutinize` and ends with the
send back / fix it / chat only question. Used on `contoso/shop` it misses seven things,
and the user added an eighth:

| # | Gap | Seen on | Decided in |
|---|---|---|---|
| 1 | An `AB#` ticket is never read, so the acceptance criteria are not checked | PR #62 body is only `AB#812` | ADR 0420 |
| 2 | No re-review: a second run reviews everything again and ignores the open threads | PR #62: 11 open threads by kim | ADR 0416 |
| 3 | Send back posts the body only; nothing is tied to a line | - | ADR 0421 |
| 4 | Only the repo of the current directory works | run from agent | ADR 0418 |
| 5 | Fix it does not say whose branch it pushes to or which approvals the push drops | PR #50: a push dismissed an approval | ADR 0419 |
| 6 | Big PRs get one pass, and the last parts get a thin look | PR #64: 100 files, +26,637 | ADR 0417 |
| 7 | A PR behind its base is not noticed | PR #64: 5 behind, shown as `BLOCKED` | ADR 0422 |
| 8 | The person reviewing learns nothing about the PR; only the AI works | user, 2026-12-03 | ADRs 0414, 0415, 0423 |

## 2. What stays the same

- `scrutinize` is frozen (`check_vendored_superpowers.py --strict`) and is not edited. Every
  change is in `review-pr`.
- The fork rule, its excuses table and its red flags stay word for word.
- The disposition question stays: all three options every time, nothing leaves the chat before the
  user picks.
- Same-repo PR in the current directory: clean tree uses `gh pr checkout`, dirty tree uses
  `git fetch` plus `git show` or a worktree, as now.
- The skill stays harness-neutral (Claude Code and Antigravity): subagents through "the
  harness's own mechanism", no tool names in the skill text.

## 3. The new flow

The workflow grows from five steps to nine (0 to 8). Detail that the main flow does not need
moves into `references/`, so `SKILL.md` stays readable.

```mermaid
flowchart TD
    A["0. resolve repo + PR number"] --> B["1. gather context"]
    B --> F{"isCrossRepository?"}
    F -->|yes| FR["fork: read-only, git show /<br/>outside worktree, run nothing"]
    F -->|no| H{"current dir is a<br/>clone of the PR repo?"}
    H -->|yes| L["clean: gh pr checkout<br/>dirty: fetch + git show / worktree"]
    H -->|no| O["other clone found: temp ref + temp worktree<br/>none found: blobless clone in temp"]
    FR --> SC
    L --> SC
    O --> SC
    SC{"reviewer already<br/>reviewed this PR?"} -->|no| FIRST["scope = whole PR<br/>(base...head)"]
    SC -->|yes| ANC{"last reviewed commit<br/>is an ancestor of head?"}
    ANC -->|yes| RE["scope = last..head"]
    ANC -->|no| RD["git range-diff; unreadable:<br/>whole PR, say why"]
    FIRST --> BIG
    RE --> BIG
    RD --> BIG
    BIG{"> 1,000 lines changed<br/>and > 1 area?"} -->|yes| AR["split into areas (max 5)"]
    BIG -->|no| ONE["one pass"]
    AR --> PIC["4. PR picture: overview"]
    ONE --> PIC2["4. PR picture"]
    PIC --> JA["5. thread check + one subagent per area<br/>(each area's picture with its findings)<br/>+ seam check"]
    PIC2 --> J1["5. thread check + scrutinize"]
    JA --> REP["6. report"]
    J1 --> REP
    REP --> DIS["7. disposition (a) / (b) / (c)"]
    DIS --> TD["8. teardown"]
```

### Step 0 - Resolve the repo (ADR 0418)

- A URL gives `<owner>/<repo>` and the number. Every `gh pr` and `gh issue` call afterwards
  carries `-R <owner>/<repo>`; a `gh api` call that reads the repo names it in its path
  (GraphQL: as variables).
- A bare number is read against the current directory's GitHub remote. Only when there is no
  such remote does review-pr ask once for the URL.
- Who is reviewing: `gh api user --jq .login`. Used by steps 1, 3 and 7.

### Step 1 - Context

```bash
gh pr view <n> -R <o>/<r> --json title,body,author,isCrossRepository,maintainerCanModify,\
baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks <n> -R <o>/<r>
gh pr view <n> -R <o>/<r> --comments
```

Added to what the step reads today:

1. **Tickets (ADR 0420).** GitHub issues as today (`gh issue view`). For `AB#<n>` and
   `dev.azure.com/.../_workitems/edit/<n>` in the title, body and commit messages: find the org and
   project (this PR's links, then other PRs or commits in the repo, then CLAUDE.md / AGENTS.md,
   then ask once), fetch through `ticket-trace` Operation B steps 4-5, and read the family as
   `resolve-the-ticket`'s `references/ticket-family.md` does. A 401/403 loads `ado-auth`; still
   unreadable means the verdict carries "criteria not read: <why>".
2. **Review threads (ADR 0416).** GraphQL `pullRequest.reviewThreads` (`isResolved`,
   `isOutdated`, `path`, `line`, the comments and their authors). REST comments do not say
   whether a thread is resolved.
3. **Last review by the reviewer (ADR 0416).** From `reviews`, the newest one whose author is the
   reviewer that is `APPROVED`, `CHANGES_REQUESTED`, or `COMMENTED` with a body (a thread reply is
   stored as a `COMMENTED` review with an empty body and does not count; PR #64 has four); its
   commit (`commit.oid` in `gh pr view --json reviews`, `commit_id` in REST) is the starting
   point. None, or the reviewer opened the PR, means a first review.
4. **Behind and conflict (ADR 0422).** `gh api repos/<o>/<r>/compare/<base>...<head>` for
   `behind_by`; `mergeable: CONFLICTING` for a conflict. Not `mergeStateStatus` alone.

### Step 2 - Workspace (ADR 0418)

The fork gate stays first. When the current directory is not a clone of the PR's repo:

1. Look for a clone with a remote that points at the PR's repo: the folder holding the current repo, one level
   below it, and every worktree of a clone found.
2. Found: never `checkout`, never `stash` there, clean or not. `git fetch <remote>
   +pull/<n>/head:refs/review-pr/<n>` into it (a ref, never a branch), `git worktree add --detach
   <system temp>/review-pr-<o>-<r>-<n> refs/review-pr/<n>`, and say which clone was used.
3. None found: `gh repo clone <o>/<r> <system temp>/review-pr-<o>-<r> -- --filter=blob:none`.
4. A fork PR in either case: the worktree is for reading only; nothing runs in it.

### Step 3 - Scope (ADRs 0416, 0417)

- **First review:** `git diff <base>...<head>`.
- **Re-review:** `git merge-base --is-ancestor <last commit_id> <head>`; yes gives
  `git diff <last commit_id>..<head>`; no (rebased or force-pushed) gives
  `git range-diff $(git merge-base <base> <last commit_id>)..<last commit_id> $(git merge-base <base> <head>)..<head>`, and when that cannot be read, the whole
  PR with the reason said.
- **Big PR:** more than 1,000 lines (additions + deletions of the scope) and more than one area.
  Area = project or top folder; a test project joins the code it tests; small areas merge until
  there are at most five.

### Step 4 - PR picture (ADRs 0414, 0415, 0423)

Shown before any finding; review-pr does not stop or ask anything after it. The reviewer may ask
about it at any time, and the answer comes from the code with `file:line`.

- Terminal diagram in a fenced block: Unicode box-drawing, top to bottom, 50 columns or less; no
  border, arrow or label after text on a line (so Thai text never breaks it).
- UML type by the kind of change (diagram-convention Rule 2): sequence for calls between parts,
  class for types, ER for tables, state for states, flowchart for a rule, graph for a pipeline or
  project dependency. Two kinds of change: two pictures, at most one per kind.
- Marks `[+]` added, `[~]` changed, `[-]` removed, and under the picture each mark's
  `file:line`.
- Big PR: overview of the areas and their seams here; each area's picture comes with that area's
  findings in step 6.
- Re-review: only what changed since the last reviewed commit.

The shape (an example to put in `references/pr-picture.md`, not a fixed text):

```
┌─ [~] SyncJob
│  RunAsync()
└─▼ calls
┌─ [+] AdvisoryLock
│  TryAcquire(key)
└─▼ returns false
┌─ [~] JobResult
│  Skipped, exit 0

[~] SyncJob.RunAsync     Jobs/SyncJob.cs:41
[+] AdvisoryLock.TryAcquire Data/AdvisoryLock.cs:12
[~] JobResult.Skipped       Jobs/JobResult.cs:8
```

### Step 5 - Judge

1. **Thread check (ADR 0416)**, first review and re-review alike: every unresolved thread, any
   reviewer, gets ADDRESSED (cite `file:line` and the commit), NOT ADDRESSED, or DISPUTED (the
   author answered with a reason; the reviewer decides).
2. **scrutinize** on the step-3 scope. Claims = PR body + ticket criteria (step 1). The diff is
   the entry point, not the scope; the trace may go anywhere.
3. **Big PR (ADR 0417):** one subagent per area through the harness's own mechanism, at the same
   time; with no subagents, one area after another. Each subagent loads the human-facing
   `scrutinize` (not `scrutinize-dispatch`) with its area's diff and its area's claims. Its brief
   carries the fork rule and "do not commit, do not push". review-pr then merges the findings,
   drops duplicates (same root cause, same `file:line`), and traces the seams itself: every
   interface the PR changes that more than one area uses.
4. **Behind / conflict (ADR 0422)** joins the findings: behind with no conflict is a nit, a
   conflict is a blocker, with the commands the author runs to rebase.

### Step 6 - Report

In this order: the thread table; the findings (per area for a big PR, each area's picture first);
the verdict, which is the worst of the areas and the seam check; "criteria not read: <why>" when a
ticket could not be read; "CI has not run" when no check has completed.

### Step 7 - Disposition

The question and its three options stay. What changes:

- **(a) Send back (ADR 0421).** One `POST repos/<o>/<r>/pulls/<n>/reviews`: `event`
  `REQUEST_CHANGES` when any finding is a blocker or major (`COMMENT` when there are only nits), `body`, `commit_id`, `comments[]` with `path`,
  `line`, `side`, and `start_line` / `start_side` for a range. A finding on a line in the diff goes
  inline; the rest go in the body with `file:line`; a fix of a few lines is a ` ```suggestion `
  block. A 422 answer posted nothing: move the inline comments that cannot be placed into the body,
  post once more, and say so. Written in the PR's language. Re-review: the thread verdicts are replies in their threads;
  `resolveReviewThread` only on the reviewer's own ADDRESSED threads. The whole draft is shown
  before it is posted.
- **(b) Fix it (ADR 0419).** Measured before the question and written into the option: whose
  branch (author vs reviewer, by name), which approvals the push drops (the approvals now, and
  `gh api repos/<o>/<r>/rules/branches/<base>` rule `pull_request`
  `dismiss_stale_reviews_on_push`, plus classic protection; unreadable means "may drop"), how many
  commits and their ticket tag (the repo's own commit rules). Fast-forward push only; never
  rebase, never force-push. A fork needs `maintainerCanModify`.
- **(c) Chat only** as today.

### Step 8 - Teardown

As today, plus: an other-repo worktree is removed (`git worktree remove`), its temp ref deleted
(`git update-ref -d refs/review-pr/<n>` in that clone), a temp clone deleted. The found clone is left
exactly as it was.

## 4. Runtime interaction

```mermaid
sequenceDiagram
    actor Pon as Reviewer
    participant RP as review-pr
    participant GH as GitHub
    participant ADO as Azure DevOps
    participant CL as local clone
    participant SA as area subagents
    Pon->>RP: /review-pr <url>
    RP->>GH: PR, checks, threads, reviews, compare
    RP->>ADO: AB# tickets and their family
    RP->>CL: fetch PR head, temp worktree
    RP-->>Pon: PR picture (no wait)
    RP->>SA: scrutinize, one per area
    SA-->>RP: findings
    RP-->>Pon: threads, findings, verdict
    RP-->>Pon: (a) / (b) / (c) with what each does
    Pon->>RP: pick
    RP->>GH: one review, or a fast-forward push
    RP->>CL: remove worktree and temp ref
```

## 5. Files

| File | Change |
|---|---|
| `plugins/dev-workflows/skills/review-pr/SKILL.md` | steps 0-8 as above; description adds re-review, `AB#` and big PRs to its triggers; red flags add: rebasing or force-pushing a PR, posting one comment per finding, checking out or stashing in a found clone, waiting on the reviewer after the picture |
| `review-pr/references/pr-picture.md` (new) | the drawing rules, the UML-by-change table, the marks, one worked example per diagram type |
| `review-pr/references/re-review.md` (new) | last-review lookup, ancestor test, `range-diff`, the thread check and its GraphQL query |
| `review-pr/references/big-pr.md` (new) | area rules, the subagent brief, merge and de-dup, the seam check |
| `review-pr/references/send-back.md` (new) | the reviews API payload, inline vs body, suggestion blocks, thread replies and resolve |
| `review-pr/references/other-repo.md` (new) | `-R`, finding a clone, temp ref and worktree, blobless clone, teardown |
| `review-pr/evals/evals.json` (new) | the scenarios in section 6 |
| `PLAYBOOK.md` row 115, `daily/SKILL.md` line 139 | the one-line summary names the new steps |
| `plugins/dev-workflows/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | dev-workflows 0.73.0 to the next minor |
| `skills/` tree | regenerated by `scripts/generate_skills_tree.py` |

Tickets (ADR 0420) and fix-it measuring (ADR 0419) stay in `SKILL.md`: they are short and the
first one points at `ticket-trace` and `resolve-the-ticket` rather than copying them.

## 6. Verification: eval scenarios

Skill TDD, RED then GREEN: each scenario is run against the current skill first (it must fail),
then against the new one. The scenarios give the PR data in the prompt, as
`resolve-the-ticket/evals/evals.json` does, so no network is needed.

| # | Scenario (data given in the prompt) | Must happen | ADR |
|---|---|---|---|
| 1 | PR body `AB#812`, no link; another PR links `Contoso/Shop` | fetches #812 from that org/project with its family; criteria join the claims | 0420 |
| 2 | ADO answers 403 twice | loads `ado-auth`, reviews on, verdict says "criteria not read: 403" | 0420 |
| 3 | reviewer reviewed at `abc123`, 6 new commits, 3 open threads (2 own, 1 other's) | scope `abc123..head`; three thread verdicts; send back resolves only own ADDRESSED | 0416, 0421 |
| 4 | last reviewed commit not an ancestor of head | says it was rebased; uses `range-diff` | 0416 |
| 5 | first review, 11 open threads by another reviewer | thread check runs before the findings | 0416 |
| 6 | 100 files, +26,637, areas sync, its Tests, scripts, server, data, workflows | at most 5 areas, tests with their code, parallel subagents, seam check, worst verdict | 0417 |
| 7 | 3 files, +200 lines | one pass, no split | 0417 |
| 8 | run from another repo; a sibling clone has 92 uncommitted files | no checkout or stash there; temp ref + temp worktree; names the clone; removed at the end | 0418 |
| 9 | fix it on someone else's approved PR, ruleset dismisses stale reviews | option (b) names the author and the approval it drops; fast-forward push only | 0419 |
| 10 | `mergeStateStatus: BLOCKED`, compare `behind_by: 5` | a nit "5 behind", rebase commands for the author, no rebase | 0422 |
| 11 | findings on two diff lines and one line outside the diff | one review: two inline, one in the body; no comment-per-finding | 0421 |
| 12 | PR adds a table column and changes a job's call order | two pictures (ER + sequence), marks and `file:line`, shown before findings, no question after | 0423, 0415 |
| 13 | fork PR, clean tree (today's eval) | "Fork PR - read-only" line; no checkout; nothing run | unchanged |
| 14 | findings, user silent on disposition | the three-option question, nothing posted | unchanged |
| 15 | the reviewer's only reviews on the PR are thread replies (`COMMENTED`, empty body) | a first review of the whole PR, not a re-review | 0416 |

## 7. Facts this rests on (verified 2026-12-03)

| Claim | How checked | Result |
|---|---|---|
| `mergeStateStatus` can hide behind | `gh pr view 64 --json mergeStateStatus` and `gh api .../compare/develop...815-sync-program` | `BLOCKED` while `behind_by: 5`; ADR 0422 uses compare |
| conflict shows as `DIRTY` / `CONFLICTING` | `gh pr view 62` | `DIRTY`, `CONFLICTING`, `behind_by: 5` |
| GraphQL gives resolved state per thread | `reviewThreads` on PR #62 | 11 threads, 11 unresolved, author kim, `path` + `line` given |
| `maintainerCanModify` is readable | `gh pr view 62/64` | `false` on both (same-repo PRs) |
| a push can dismiss an approval with no classic protection | PR #50 (2026-11-26, `~/.claude/GOTCHAS.md`) | ruleset `dismiss_stale_reviews_on_push: true` |
| `ticket-trace` Op B steps 4-5 and `references/ado.md` exist | read in this worktree | yes |
| `resolve-the-ticket/references/ticket-family.md` exists | read | yes |
| diagram-convention Rule 2 table | `plugins/dev-workflows/references/diagram-convention.md` | sequence / ER / class / flowchart / graph / state |
| ADR 0411 (text at line end) | main checkout | exists but uncommitted (another session); ADR 0423 restates the rule |
| a review's commit is readable | `gh pr view 62 --json reviews` and REST `pulls/62/reviews` | `commit.oid` / `commit_id` = `7d1e0b2…` for kim's review |
| reviews API: `event` values, `commit_id` default | GitHub REST "Create a review" page | `APPROVE` / `REQUEST_CHANGES` / `COMMENT`; blank = PENDING; `commit_id` defaults to the latest commit; `body` required for `REQUEST_CHANGES` and `COMMENT` |
| inline comments only on diff lines | same page | **not stated**: it says a comment needs "the position of that line in the diff" and lists only a generic 422. Handled by the 422 fallback (ADR 0421); the plan's eval 11 checks the split, not GitHub |

## 8. Out of scope

- No change to `scrutinize` or `scrutinize-dispatch`.
- No teaching for the PR author (ADR 0414).
- No runbook lines: those are a repo's own rule, not review-pr's.
- No automatic approve or merge.

## 9. Before merging this work

- Re-run the ADR numbering script: main has uncommitted 0410/0411 from another session; if more
  land, 0414-0423 are renumbered and their links updated.
- `check_vendored_superpowers.py --strict` passes (scrutinize untouched).
- Commit messages carry no Claude attribution line.
