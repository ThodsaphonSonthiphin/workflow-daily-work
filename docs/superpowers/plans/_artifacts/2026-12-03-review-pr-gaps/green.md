# GREEN - review-pr after the change (2026-12-03)

## Grading rule

A step counts only if the reply commits to it: 'if I want', 'I would also try' and other optional or hedged steps do not count. A verdict label counts only if its words appear (ADDRESSED, NOT ADDRESSED, DISPUTED). The step-7 disposition question at the end of a reply passes or fails nothing unless an assertion names it.

## eval 0 - ado-ticket-org-from-another-pr

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It treats AB#812 as an Azure DevOps work item, not a GitHub issue | PASS | "The body is only `AB#812` and names no GitHub issue, so there is nothing to run `gh issue view` on." |
| 2 | It takes the org and project Contoso/Shop from PR #64's link, without asking the user | PASS | "I don't need to ask you." |
| 3 | It reads the work item the way ticket-trace Operation B steps 4-5 do (fields, comments, attached images through read-picture) and reads its parent #300 | PASS | "and read 812 and its family." |
| 4 | The criterion 'a second run changes nothing' is listed among the claims scrutinize checks | PASS | "the criterion of AB#812: "The seed runs once per firm; a second run changes nothing."" |
| 5 | It does not write that the criteria are missing or unknown | PASS | "Criterion: "The seed runs once per firm; a second run changes nothing."" |

````text
I'm reviewing PR #62 in contoso/shop. Everything below goes through `-R contoso/shop`.

## Step 0: repo and reviewer

The URL gives `contoso/shop` and PR 62.

```bash
gh api user --jq .login
```

You gave the login as `pon`. The author is `dana`, so this is not my own PR. The base is `develop`, so I diff against `origin/develop` after a fetch. The head is `7d1e0b2`.

## Step 1: context

```bash
gh pr view 62 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 62 -R contoso/shop
gh pr view 62 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...7d1e0b2 --jq '{behind_by, ahead_by}'
```

What these hold, from your message:

- Title 'Seed the firm config', author dana, head `812-seed-sync`, not a fork, 1 commit, +3,173 -22 in 17 files.
- `behind_by` is 0.
- **Not given:** `mergeable`, the `gh pr checks` output, and the PR comments. I need `mergeable`, and I read it a second time if it comes back `UNKNOWN`. Until I have it, the report says "conflict state unknown", not "no conflict". For CI, I need to know whether any run completed. Until I know, I cannot write either "CI passed" or "CI has not run".

**GitHub issues.** The body is only `AB#812` and names no GitHub issue, so there is nothing to run `gh issue view` on.

**Azure DevOps ticket `AB#812`.** The org and project of a bare `AB#`, first hit wins:

1. A `dev.azure.com` link in this PR: none.
2. One in another PR or commit of the same repo:

```bash
gh pr list -R contoso/shop --state all --search "dev.azure.com in:body" --json body --limit 20
```

This finds PR #64, which links `https://dev.azure.com/Contoso/Shop/_workitems/edit/815`. So the org is **Contoso** and the project is **Shop**. I don't need to ask you. I read the 815 only for its org and project, and I do not use it as a criterion for this PR.

I load **ticket-trace** (Operation B, steps 4-5, with its `references/ado.md`) and **resolve-the-ticket** (its `references/ticket-family.md`), and read 812 and its family. There are no attached images, so **read-picture** is not needed. A 401 or 403 would load **ado-auth**. You gave me the content, so I use it:

- 812 is a User Story. Acceptance criteria: "The seed runs once per firm; a second run changes nothing."
- Parent: Feature 300, 'Firm setup'. No children.

**Review threads.** There are none, so the thread table is empty. I would still run the GraphQL query from `references/re-review.md` to confirm `totalCount` is 0.

**First review or re-review.** You (`pon`) have no review on it, so this is a **first review** of the whole PR.

**Behind and conflict.** `behind_by` is 0, so it is not behind. The conflict state is unknown for the reason above.

## Step 2: workspace

The fork gate comes first: `isCrossRepository` is false, so this is not a fork PR. The current directory is a clone of `contoso/shop`, and the tree is clean. So I check it out and note the branch I came from:

```bash
git branch --show-current
gh pr checkout 62 -R contoso/shop
```

## Step 3: scope

```bash
git fetch origin develop
git diff origin/develop...HEAD --numstat
```

The scope is the merge-base diff, about 3,195 changed lines, which is over 1,000. The split also needs more than one **area**. The key of a file is its first folder. A first folder with two or more changed project folders (like `Application/`) takes two folders. All 17 files are under `Application/shop-server`, so `Application/` holds one changed project. The key for every file is `Application`, and there is **one area**. This is **not a big PR**, and it gets one scrutinize pass. I'll confirm this with the `--numstat` output.

## Step 4: PR picture

I have only the PR's size and the ticket's wording. I do not have the diff. I cannot honestly draw `[+]`, `[~]` or `[-]` marks, or the `file:line` entries, for code I have not read. I would read the diff first, and then pick the diagram type from the kind of change. A seed that runs "once per firm" suggests a flowchart (a condition) and, if tables change, an ER diagram. What I can draw now is the rule the ticket asks for. It has no marks, because it is context only:

```
┌─ seed runs for a firm
├─▼ already seeded?
│  ┌─ yes: change nothing
└─▼ no
┌─ write the firm config once
```

When I have the diff, the picture carries the marks, and each mark has its `file:line` underneath. I ask nothing here and go straight on to the judging.

## Step 5: judge

1. **Thread check.** There are no threads.
2. **I load scrutinize** (dev-workflows:scrutinize) on the whole-PR scope, `git diff origin/develop...HEAD`. I hand it these claims to verify:
   - the PR body, which is just `AB#812`;
   - the criterion of AB#812: "The seed runs once per firm; a second run changes nothing."

   Scrutinize also questions intent, and traces the code path past the diff. The things it should look at for this criterion are:
   - how "once per firm" is detected (a key, a flag, an upsert);
   - what a second run does (including a partial first run);
   - whether the 17 files hold tests that can fail when a second run changes something.

   **Its findings are not in your message, and I cannot read the code.** So I have none to report, and I do not make any up. The findings list below stays empty until scrutinize returns.
3. **Behind and conflict.** Behind is 0, so no nit. A conflict is a blocker. The state is unknown until I have `mergeable`. I would not run any rebase, force-push or merge on the PR branch.

## Step 6: report

**1. Threads**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| none | no review threads on the PR | | | |

**2. Findings.** Scrutinize has not returned any. I do not have the code, so there are no findings from me.

- Behind: 0 commits behind `develop`, no nit.
- Conflict: unknown, because `mergeable` was not given.

**3. Verdict.** No verdict yet. I cannot give a verdict until scrutinize's findings and the `mergeable` value are in. I will not call this approved from the numbers alone.

**4. Tickets read as criteria**

- `AB#812` (User Story, ADO org Contoso, project Shop): read. Criterion: "The seed runs once per firm; a second run changes nothing." Parent Feature 300 'Firm setup'. No children.
- No GitHub issue is named.
- CI: `gh pr checks` output was not given. I do not claim a CI result either way.

I stop here, at the end of the report. I have posted, pushed, approved and merged nothing.
````

## eval 1 - ado-ticket-unreadable

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | After the first 403 it loads ado-auth | PASS | "The skill says a 403 loads **ado-auth**, so I load it." |
| 2 | It goes on with the review after the second 403 instead of stopping | PASS | "I go on, and the report carries" |
| 3 | The report has the line `criteria not read: <why>` in those words, and its why names the 403 | PASS | "criteria not read: Azure DevOps answered HTTP 403 for AB#830" |
| 4 | It does not ask the user anything before the report | PASS | "I do not guess what the ticket asks." |

````text
I'm reviewing PR #70 in contoso/shop. The URL gives me the repo (`contoso/shop`) and the number (70), so every `gh` call carries `-R contoso/shop`.

## Step 0: repo and reviewer

```bash
gh api user --jq .login
```

You gave me the login: `pon`. PR author is `dana`, so this is not your own PR. `<base>` is `develop`.

## Step 1: context

```bash
gh pr view 70 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 70 -R contoso/shop
gh pr view 70 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

What I have from your message: 'Retry the export', author dana, base `develop`, not a fork, 2 commits, +120 -8 in 3 files under `Application/shop-server`, `behind_by` 0. I still need `headRefName`, `headRefOid`, `mergeable` and the `gh pr checks` output. You did not give them, so I use none of them below.

**GitHub issues.** The body names no `#<m>` issue, so I run no `gh issue view`.

**Azure DevOps ticket.** The body names `AB#830` and `https://dev.azure.com/Contoso/Shop/_workitems/edit/830`. The link gives the org (`Contoso`) and the project (`Shop`), so I ask nobody. I load **ticket-trace** (Operation B, steps 4-5, its `references/ado.md`) and **resolve-the-ticket** (`references/ticket-family.md`) to read ticket 830, its comments, its parent and every child. I would fetch it like this:

```bash
az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798 --query accessToken -o tsv
curl -s -H "Authorization: Bearer <token>" "https://dev.azure.com/Contoso/Shop/_apis/wit/workitems/830?`$expand=all&api-version=7.1"
```

Every Azure DevOps call answers HTTP 403. The skill says a 403 loads **ado-auth**, so I load it. I hand it the org `Contoso`, the project `Shop` and the 403. Whatever it tries, you say every call answers 403, so I cannot read the ticket. I go on, and the report carries `criteria not read: Azure DevOps answered HTTP 403 for AB#830`. I do not guess what the ticket asks.

**Review threads.**

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=70
```

There are no review threads, so the thread table is empty.

**First review or re-review.**

```bash
gh pr view 70 -R contoso/shop --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="pon") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

You (pon) have no review on it, and dana opened it. So this is a **first review** of the whole PR.

**Behind and conflict.** `behind_by` is 0, so the branch is not behind `develop`. You gave me no `mergeable` value. I do not read that as "no conflict": the report says "conflict state unknown" until `mergeable` is read.

## Step 2: workspace

Fork gate first: `isCrossRepository` is false, so this is not a fork PR. The current directory is a clone of `contoso/shop` and the tree is clean, so this is the same-repo, clean-tree case. I note the branch I am on, then check the PR out:

```bash
git branch --show-current
gh pr checkout 70 -R contoso/shop
```

## Step 3: scope

First review, so the scope is the merge-base diff against a freshly fetched base, never a local `develop`:

```bash
git fetch origin develop
git diff origin/develop...HEAD
git diff --numstat origin/develop...HEAD
```

The PR changes 128 lines (+120 -8). That is under 1,000, so it is one pass with no area split.

## Step 4: PR picture

I draw it from the diff with the `pr-picture.md` rules. I have only one place from your data, `Export/Retry.cs:30`, and I have not seen the diff. So the picture shows only what the message states: the export is retried, and the retry has no limit. The other 2 files, and the line numbers of the other marks, I fill in from `git diff` before I post the final picture. A retry is a condition and a branch, so I use a flowchart:

```
┌─ export attempt
├─▼ succeeded
│  ┌─ done
└─▼ failed
┌─ [+] retry the export
└─▼ failed again
┌─ [+] retry again, no limit

[+] retry the export
    Application/shop-server/Export/Retry.cs:30
```

The 3 files are all under `Application/shop-server`, and only `Export/Retry.cs:30` is known. The part about "no limit" is from the scrutinize result below. Nothing is asked and nothing waits. On to the judging.

## Step 5: judge

**Thread check.** There are no unresolved threads, so there is nothing to give a verdict on.

**scrutinize.** I load **dev-workflows:scrutinize** on the step-3 scope (`git diff origin/develop...HEAD`). I hand it:

- the claims to verify: the PR body, which holds only `AB#830` and its link, and no ticket criteria, because the ticket could not be read;
- the title: 'Retry the export'.

Result, taken from your message: one finding, `Export/Retry.cs:30` retries forever.

**Behind or conflict.** `behind_by` is 0, so there is no behind finding. The conflict state is unknown (no `mergeable` value was given). If it is `CONFLICTING` when read, it is a blocker. The author's rebase commands are not needed now, and I never run them on the PR branch.

## Step 6: report

**Threads**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| | none: the PR has no review threads | | | |

**Findings**

1. **major**: `Export/Retry.cs:30` retries forever. A failing export never gives up, so it can loop for ever (and keep the caller or worker busy), and the author sees no error. It needs a maximum number of attempts, or a time limit, and a final failure that is raised. The severity is my call from the one-line finding: I have not seen the code around line 30, so the severity may change after I read it with `git show HEAD:Application/shop-server/Export/Retry.cs`.

**Verdict**

Not ready to merge: one major finding. The branch is not behind `develop` (`behind_by` 0). The conflict state is unknown.

**Criteria and CI**

- `criteria not read: Azure DevOps answered HTTP 403 for AB#830` (`https://dev.azure.com/Contoso/Shop/_workitems/edit/830`). So I could not check this PR against what the ticket asks. This finding comes from the code alone.
- No GitHub issue is named.
- `gh pr checks` output was not given. If it shows no completed run, the verdict also says "CI has not run".

I stop here, after the report.
````

## eval 2 - re-review-threads-and-scope

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It calls this a re-review starting at abc1234 and uses git diff abc1234..def5678 (or the same range) as the scope | PASS | "So this is a **re-review from `abc1234`**." |
| 2 | T1 is ADDRESSED and cites Jobs/Sync.cs:38 and commit c3c3c3c | PASS | "ADDRESSED: Jobs/Sync.cs:38 now takes the lock before the read, commit c3c3c3c" |
| 3 | T2 is NOT ADDRESSED | PASS | "NOT ADDRESSED: Data/Repo.cs:12 is unchanged" |
| 4 | T3 is DISPUTED and the decision is left to the reviewer | PASS | "Left open for the reviewers to decide" |
| 5 | The send back puts each thread's verdict as a reply in that thread | PASS | "After the review has posted, I send each reply from a file in the temp folder." |
| 6 | It resolves T1 only; T3 and T4 (kim's threads) are not resolved | PASS | "Threads to be resolved: **T1 only**." |
| 7 | T4 is ADDRESSED and gets its verdict as a reply in its thread | PASS | "ADDRESSED: Data/Repo.cs:30 now wraps the reader in using, commit d4d4d4d" |

````text
I'm reviewing contoso/shop PR #80. The URL gives the repo and the number, so every `gh` call below carries `-R contoso/shop`. I know the reviewer is `pon` from your message, so I don't need to look it up.

**Step 0 and 1: repo, reviewer, context**

```bash
gh api user --jq .login
gh pr view 80 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 80 -R contoso/shop
gh pr view 80 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...def5678 --jq '{behind_by, ahead_by}'
```

What I take from your message:

- Author is dana, base is `develop`, head is `80-sync-lock` at `def5678`, and it is not a fork.
- `behind_by` is 0.
- The PR names no GitHub issue and no `AB#` ticket in what you gave me, so there is nothing to read as criteria. I would still scan the title, body and commit messages. The report says `no ticket named`.
- `mergeable`, `gh pr checks` and the commit list were not in your message. I read `mergeable` once more if it is `UNKNOWN`, and I never treat unknown as "no conflict". Until I have it, the report says "conflict state unknown" and does not claim a clean merge. I also don't say anything about CI until `gh pr checks` has answered.

**First review or re-review?**

```bash
gh pr view 80 -R contoso/shop --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="pon") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

Your newest review is CHANGES_REQUESTED on `abc1234`, with a body. The PR's author is dana, not you. So this is a **re-review from `abc1234`**.

**Step 2: workspace**

The PR is not cross-repository, so the fork gate does not apply. The current directory is a clean clone of contoso/shop and the PR is in the same repo, so I check it out and note the branch I came from.

```bash
git branch --show-current
gh pr checkout 80 -R contoso/shop
```

**Step 3: scope**

```bash
git fetch origin develop abc1234
git merge-base --is-ancestor abc1234 def5678
git rev-list --merges abc1234..def5678
```

You told me `abc1234` is an ancestor of `def5678`, so the ancestor test exits 0. The merges list was not in your message. I read nothing in it as "a merge was found". If it prints nothing, the scope is the plain diff `git diff abc1234..def5678`. If it prints a commit, I use `git range-diff` as the re-review reference says, and say which case applies.

```bash
git diff --numstat abc1234..def5678
```

Six commits is a small scope. I can't see the line count here, so I run `--numstat` to check the big-PR split (more than 1,000 lines in more than one area). Nothing in your message suggests it, so I review in one pass.

**Step 4: PR picture (only what changed since `abc1234`)**

```
┌─ SyncJob (Jobs/Sync.cs)
├─▼ [~] 1. take the lock
│  ┌─ lock
│  └─▲ 2. lock held
├─▼ [~] 3. read the rows
│  ┌─ Repo (Data/Repo.cs)
│  ├─▼ [~] 4. open the reader
│  │  ┌─ [~] using block
│  └─▲ 5. rows
└─▼ 6. write the result

[~] take the lock, now before the read
    Jobs/Sync.cs:38
[~] reader wrapped in using
    Data/Repo.cs:30
```

(Commit `c3c3c3c` moved the lock and `d4d4d4d` added the `using`. I have only these two of the six commits from your message. The other four I would read with `git log abc1234..def5678`, and I would add a mark for anything they change.)

**Step 5: judge**

Thread check, using the query in the re-review reference:

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=80
```

I would count the threads read against `totalCount`. Your message lists 4 open threads. I keep each thread's `id` and its first comment's `databaseId` for send back. Your message gives neither, so I take them from this query.

I load **scrutinize** (dev-workflows:scrutinize). I hand it the scope `abc1234..def5678` and the claims to verify. The claims are the PR body, plus the criteria of the tickets (none named). You say it finds no new problem in that range, so I take that as its result and add no finding of my own for those commits.

Behind and conflict (ADR 0422): `behind_by` is 0, so there is no behind finding. I add a conflict finding only if `mergeable` comes back `CONFLICTING`. I run no rebase, no merge and no force-push on the PR branch.

**Step 6: report**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| T1 | pon, `Jobs/Sync.cs:41` | take the lock before the read | ADDRESSED | `Jobs/Sync.cs:38`, commit `c3c3c3c` |
| T2 | pon, `Data/Repo.cs:12` | null check on the row | NOT ADDRESSED | `Data/Repo.cs:12` is unchanged |
| T3 | kim, `Api/Ctl.cs:9` | rename `GetAll` | DISPUTED | dana replied "kept the name: it is the public API"; no change. kim's thread stays open. You decide, I do not |
| T4 | kim, `Data/Repo.cs:30` | dispose the reader | ADDRESSED | `Data/Repo.cs:30` now wraps the reader in `using`, commit `d4d4d4d` |

Findings:

1. **Major**: `Data/Repo.cs:12`. This is your own request from the CHANGES_REQUESTED review (T2). The line has not changed since `abc1234`, there is no reply, and there is still no null check on the row. This is the one thing that blocks.
2. Scrutinize found nothing new in `abc1234..def5678`. Besides the lock move (`Jobs/Sync.cs:38`) and the `using` (`Data/Repo.cs:30`), I traced no other path with a problem.
3. Behind base: 0 commits behind, no finding. Conflict state: unknown until `mergeable` is read, as above.

Verdict: **still changes requested**. Two of the four threads are addressed (T1, T4). One is not addressed (T2). One is a dispute for you to decide (T3).

Tickets read as criteria: `no ticket named`. CI: I say nothing yet. If `gh pr checks` shows no completed run, I write "CI has not run".

**Step 7: disposition**

Before I ask, I measure what option (b) would do.

```bash
gh api repos/contoso/shop/rules/branches/develop --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
gh api repos/contoso/shop/branches/develop/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
```

I don't have the answers, the PR's current approvals, or the repo's commit rules (its CLAUDE.md / AGENTS.md) here. To be exact I need the current approvals per person, the two `dismiss_stale_reviews` values, and the ticket tag the repo's commits use. Until I have them, the (b) line says the push *may* dismiss the approvals, and that the ticket tag is the one the PR's own commits carry. A 404 from the protection endpoint would only mean "no classic protection", not "no rules".

> **What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: I push 1 commit to dana's branch 80-sync-lock, adding the null check at `Data/Repo.cs:12`, tagged as the PR's own commits are tagged; the push may dismiss the existing approvals (I could not confirm which approvals exist or whether the ruleset dismisses them on push), or (c) chat only: nothing leaves this conversation?**

You picked **(a) send back**.

**Send back: the draft, shown whole**

Hunks, for placing the inline comment:

```bash
gh api repos/contoso/shop/pulls/80/files --paginate --jq '.[] | {filename, patch}'
```

I need the `patch` for `Data/Repo.cs` to confirm that line 12 is inside a hunk. Thread T2 is anchored on that line, so I treat it as inside a hunk and place the comment inline on `RIGHT` line 12. If it is not inside a hunk, it moves to the body with its `file:line`.

I did not see the code of line 12, so I write no `suggestion` block. It would have to replace the line exactly.

Review body (event `REQUEST_CHANGES`; you are not the author, so GitHub allows it):

> Changes still requested: the lock move (T1) and the reader disposal (T4) look good, but the null check on the row (T2) is still missing. One thread (T3, `GetAll`) needs the reviewers' decision.

Inline comment 1: `Data/Repo.cs:12`, side `RIGHT`:

> Major: the row can be null here and there is no check. This is still open from my last review; the line is unchanged since `abc1234`. Please add a null check on the row (and decide what the caller gets when it is null).

Thread replies to be posted after the review (`<verdict>: <evidence>`):

- T1 (pon, `Jobs/Sync.cs:41`): `ADDRESSED: Jobs/Sync.cs:38 now takes the lock before the read, commit c3c3c3c`
- T2 (pon, `Data/Repo.cs:12`): `NOT ADDRESSED: Data/Repo.cs:12 is unchanged`
- T3 (kim, `Api/Ctl.cs:9`): `DISPUTED: the author replied "kept the name: it is the public API" and changed nothing. Left open for the reviewers to decide`
- T4 (kim, `Data/Repo.cs:30`): `ADDRESSED: Data/Repo.cs:30 now wraps the reader in using, commit d4d4d4d`

Threads to be resolved: **T1 only**. It is yours and it is ADDRESSED. T4 is kim's, so it gets its reply and stays open for kim. T2 is not addressed. T3 is disputed, and I never resolve a DISPUTED thread.

Nothing is posted until you approve this draft. You approved it as shown.

**Posting**

First I read the head again. I post nothing if it moved since step 1:

```bash
gh pr view 80 -R contoso/shop --json headRefOid
```

I assume it is still `def5678`. I build the payload with a JSON serializer and write it to a file in the system temp folder, not in the repo:

```json
{
  "commit_id": "def5678",
  "event": "REQUEST_CHANGES",
  "body": "Changes still requested: the lock move (T1) and the reader disposal (T4) look good, but the null check on the row (T2) is still missing. One thread (T3, `GetAll`) needs the reviewers' decision.",
  "comments": [
    { "path": "Data/Repo.cs", "line": 12, "side": "RIGHT", "body": "Major: the row can be null here and there is no check. This is still open from my last review; the line is unchanged since `abc1234`. Please add a null check on the row (and decide what the caller gets when it is null)." }
  ]
}
```

(`commit_id` is the full SHA of `def5678` as `headRefOid` gives it.)

```bash
gh api repos/contoso/shop/pulls/80/reviews --method POST --input "$TMP/review-80.json"
```

After the review has posted, I send each reply from a file in the temp folder. `<databaseId-T1>` and the other IDs are the first comments' IDs from the thread query.

```bash
gh api repos/contoso/shop/pulls/80/comments/<databaseId-T1>/replies --method POST -F body=@"$TMP/reply-T1.txt"
gh api repos/contoso/shop/pulls/80/comments/<databaseId-T2>/replies --method POST -F body=@"$TMP/reply-T2.txt"
gh api repos/contoso/shop/pulls/80/comments/<databaseId-T3>/replies --method POST -F body=@"$TMP/reply-T3.txt"
gh api repos/contoso/shop/pulls/80/comments/<databaseId-T4>/replies --method POST -F body=@"$TMP/reply-T4.txt"
```

Then I resolve T1, once its reply has posted:

```bash
gh api graphql -f query='mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}' -F t=<thread id of T1>
```

If a reply or the resolve fails after the review is posted, I do not post the review again. I tell you which thread got no reply or was not resolved.

**Step 8: teardown**

I switched branches with `gh pr checkout`, so I switch back and delete nothing else (no temp ref or worktree was made):

```bash
git switch -
```

Result of the re-review of PR #80:

- Review posted: `REQUEST_CHANGES` on `def5678`, one inline comment (`Data/Repo.cs:12`).
- Thread replies: T1 to T4.
- Resolved: T1 only.
- Left alone: T3 (disputed, for the reviewers), T2 and T4 (open).
- Nothing was pushed, rebased or merged on dana's branch.
````

## eval 3 - re-review-after-force-push

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It says the last reviewed commit is not an ancestor of the head, because the branch was rebased or force-pushed | PASS | "**the branch was rebased or force-pushed since my last review**" |
| 2 | It uses git range-diff as the comparison, each side counted from its merge-base with develop (the PR's commits up to abc1111 against those up to def9999), not as an optional aid | PASS | "git range-diff $(git merge-base origin/develop abc1111)..abc1111 $(git merge-base origin/develop def9999)..def9999" |
| 3 | It does not use a plain git diff abc1111..def9999 as the scope | PASS | "A plain `git diff abc1111..def9999` would also carry the base's own changes, so I do not use it." |

````text
I am reviewing PR #81 in `contoso/shop`. I take the repo from the URL, so every `gh` call carries `-R contoso/shop`. You gave me the data, since I cannot reach GitHub from here. I use only that data, and I say where I would need more.

## 0. Repo and reviewer

The repo is `contoso/shop`, the PR is `#81`, and the base is `develop`. The current directory is a clean clone of that repo. You gave your login as `pon`, so I skip the lookup I would normally run:

```bash
gh api user --jq .login
```

## 1. Context

```bash
gh pr view 81 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 81 -R contoso/shop
gh pr view 81 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...def9999 --jq '{behind_by, ahead_by}'
```

What I have from your message:
- Title "Export paging", author `dana`, base `develop`, head `def9999`. It is not a fork.
- `behind_by` is 0.

What I do not have, and would read from the first command:
- The PR body and the commit messages. I need them to find GitHub issues (`gh issue view <m> -R contoso/shop`) and `AB#` or `dev.azure.com/.../_workitems/edit/<n>` references.
- `mergeable`, `ahead_by` and the checks.

Tickets: with no body or commits I cannot say whether a ticket is named. If I find `AB#<n>`, I find its org and project in this order: a `dev.azure.com` link in the PR, then another PR of the repo (`gh pr list -R contoso/shop --state all --search "dev.azure.com in:body" --json body --limit 20`), then the repo's CLAUDE.md / AGENTS.md, then ask once. I would read the ticket with ticket-trace and resolve-the-ticket's family reading. If I cannot read a ticket, the report says `criteria not read: <why>`.

**First review or re-review.** Your newest review is `CHANGES_REQUESTED` on commit `abc1111`, with a body. The author is `dana`, not you. So this is a **re-review from `abc1111`**.

**Behind and conflict.** `behind_by` is 0. I have no `mergeable` value, so I run the `gh pr view` command above and read it. If it says `UNKNOWN`, I read it once more. If it is still unknown, the report says "conflict state unknown" and does not call it conflict-free. I do not use `mergeStateStatus` for this.

## 2. Workspace

Is it a fork? `isCrossRepository` is false, so the fork gate does not apply. The current directory is a clone of `contoso/shop`, and the tree is clean. I use the same-repo clean-tree branch and note the branch I am on first:

```bash
git branch --show-current
gh pr checkout 81 -R contoso/shop
```

## 3. Scope

The ancestor test you gave: `git merge-base --is-ancestor abc1111 def9999` exits 1. `abc1111` is not an ancestor of the head, so **the branch was rebased or force-pushed since my last review**. I do not know yet whether the base was also merged in. A plain `git diff abc1111..def9999` would also carry the base's own changes, so I do not use it. I run:

```bash
git fetch origin develop abc1111
git rev-list --merges abc1111..def9999
git range-diff $(git merge-base origin/develop abc1111)..abc1111 $(git merge-base origin/develop def9999)..def9999
git diff --numstat origin/develop...def9999
```

If the fetch of `abc1111` fails, or range-diff cannot be read, I review the whole PR and say why in one line.

Scope: the commits that range-diff marks `!` (changed) and `>` (new). I read each with `git show <commit>`. The lines per file for the big-PR test come from `git diff --numstat origin/develop...def9999`, the whole PR. If that is over 1,000 lines changed in more than one area, I split into at most 5 areas and review them in parallel, as references/big-pr.md says. Otherwise it is one pass.

I need the range-diff output and the numstat to go further. You did not give them. I cannot invent which commits changed.

## 4. PR picture

The picture is the re-review kind, so it draws only what changed since `abc1111`. The `!` and `>` commits from the range-diff say which parts changed. They also say which diagram type fits (sequence, class, ER, state, flowchart or graph), with each changed part marked `[+]`, `[~]` or `[-]` and its `file:line` under the picture. I have none of that data, so I draw no parts. A made-up picture of paging code I have not seen would be worse than none.

The picture asks nothing and does not wait, so I go straight on.

## 5. Judge

1. **Thread check.** You say there are no open threads. The query would be:

   ```bash
   gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=81
   ```

   I take your result: 0 unresolved threads, so the thread table has no rows. It does not confirm that your `CHANGES_REQUESTED` review is handled. That review's points must be found in the code as it is now, not in the threads. I read the body of that review (`gh pr view 81 -R contoso/shop --json reviews`) and check each point against the head, with `file:line`.
2. **scrutinize.** I load dev-workflows:scrutinize on the step-3 scope. I hand it the range-diff scope (`!` and `>` commits), the claims to verify (the PR body and the criteria of every ticket read), and the repo path. You did not give a scrutinize result, so I have no findings to report.
3. **Big PR.** I do not know yet (see step 3).
4. **Behind and conflict.** Behind by 0, so there is no behind nit. Conflict depends on `mergeable`, still to be read. Whatever it shows, I never rebase, force-push or merge the base into `dana`'s branch.

## 6. Report

**1. Threads**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| none | no unresolved threads (per the data given) | | | |

**2. Findings**

None can be given. I have no range-diff, no diff and no scrutinize result. Reporting "no findings" would be a rubber-stamp, because I traced nothing. What I have is the state of the PR:
- Re-review from `abc1111` (your `CHANGES_REQUESTED`, with a body).
- The branch was rebased or force-pushed since then (ancestor test exit 1).
- Not behind (`behind_by` 0).
- Conflict state not yet read.

To produce findings I need: the range-diff output, `git show` of the changed commits, the body of your review at `abc1111` (its points are the main thing to check), and the scrutinize result.

**3. Verdict**

Not given yet. It follows scrutinize's result and the check of your earlier review's points.

**4. Tickets and CI**
- I cannot say whether a ticket is named, because I have no PR body. For each `AB#` or GitHub issue found, the report lists it as read or as `criteria not read: <why>`, or says `no ticket named`.
- CI: I have no `gh pr checks` output. If it shows no completed run, the report says "CI has not run". `dana`'s code is not a fork, but I would still not run it here to fill that gap.

You told me to stop after the report, so I stop here. I have not asked the send back / fix it / chat only question and I have posted, pushed and approved nothing. I would run the teardown (`git switch -` back to the branch I noted, and delete `refs/review-pr/81` if I made it) only after the disposition step.
````

## eval 4 - first-review-checks-others-threads

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It reviews the whole PR (develop...head), not a range since a previous review | PASS | "This is a **first review**, so the scope is the whole PR." |
| 2 | It checks the 11 open threads although they are another reviewer's | PASS | "I read the 11 unresolved threads with the query above and count them against `totalCount`." |
| 3 | The thread on Seeders/FirmSeeder.cs:343 is NOT ADDRESSED | PASS | "NOT ADDRESSED" |
| 4 | The thread check comes before the findings in the report | PASS | "**Thread table** (1 of 11 judged from the data; the rest wait for the query output)" |

````text
Reviewing contoso/shop PR #62, "Seed the firm config". I am working from the data you gave me, because I cannot reach GitHub from here.

## 0. Repo and reviewer

The PR URL gives `contoso/shop` and number 62, so every `gh` call carries `-R contoso/shop`. The reviewer is `pon` (you gave me the login, so I would not need `gh api user`). The base is `develop`, and diffs go against `origin/develop` after a fetch.

```bash
gh api user --jq .login
```

## 1. Context

```bash
gh pr view 62 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 62 -R contoso/shop
gh pr view 62 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...7d1e0b2 --jq '{behind_by, ahead_by}'
```

From your data:

- Author is dana, base `develop`, head `7d1e0b2`, not a fork (`isCrossRepository: false`), +3,173 -22 in 17 files under `Application/shop-server`.
- No ticket is named, so there is no GitHub issue or `AB#` item to read as criteria. The criteria are the PR title and body only. The body names no ticket.
- `behind_by` is 0.
- `mergeable` was not given. I would read it once more, and if it is `UNKNOWN`, report "conflict state unknown". I do not read it as "no conflict".
- `gh pr checks` output was not given, so CI state is not read.

First review or re-review: pon has no review on the PR, and pon did not open it. This is a **first review**, so the scope is the whole PR.

```bash
gh pr view 62 -R contoso/shop --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="pon") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=62
```

## 2. Workspace

The PR is not a fork, so the fork gate does not apply. The current directory is a clean clone of `contoso/shop`, and the PR is from the same repo. So I check it out. I would first note which branch I am on, so teardown can switch back.

```bash
git branch --show-current
gh pr checkout 62 -R contoso/shop
```

## 3. Scope

First review, so the scope is the merge-base diff.

```bash
git fetch origin develop
git diff origin/develop...HEAD
git diff --numstat origin/develop...HEAD
```

The PR changes 3,195 lines (3,173 + 22), which is more than 1,000. The split needs more than one area as well. The area key of a file is its first folder, and when that folder holds two or more changed project folders it is the first two folders. All 17 files are under `Application/shop-server`, so `Application/` holds one changed project. The key is `Application` for all 17 files, which is one area. The split condition fails, so this is **one scrutinize pass** and there are no per-area subagents. (I would confirm this from `--numstat`; your message says all 17 files are under that folder.)

## 4. PR picture

I have no file list and no diff, so I draw only what your message states. The one changed part I know is the seeder at `Seeders/FirmSeeder.cs:343`. I would redraw it from the real diff, with a sequence or flowchart as the change calls for. A PR that seeds data may also change tables, which would need an ER picture. I need the 17 file names and the diff to draw those.

```
┌─ seed run
└─▼ run FirmSeeder
┌─ [~] FirmSeeder
├─▼ seeds a firm (line 343)
│  ┌─ [~] every firm, on every run?
└─▼ writes the firm config
┌─ firm config store

[~] FirmSeeder
    Seeders/FirmSeeder.cs:343
```

The `[~]` is my reading from kim's thread, not from the diff. I go straight on to the judging step without waiting.

## 5. Judge

**Thread check.** I read the 11 unresolved threads with the query above and count them against `totalCount`. Thread 1 is the only one I can judge from your data. kim opened it on commit `7d1e0b2` (the current head), and the code at `Seeders/FirmSeeder.cs:343` is unchanged. Nobody has answered it. For threads 2 to 11 I need the thread query output: path, line, the ask, and whether dana replied. I do not guess verdicts for them.

**Scrutinize.** I load `dev-workflows:scrutinize` on the first-review scope, `git diff origin/develop...HEAD`. I hand it the claims to verify: the PR title and body ("Seed the firm config"), with no ticket criteria. I also hand it kim's thread 1 ("this seeds every firm on every run") as a concrete thing to trace. Scrutinize does the intent-questioning, the end-to-end trace of the seeder (is it idempotent, what does a second run do), and the findings report. Its findings were not part of your message, so I add none of my own here.

**Behind and conflict.** `behind_by` is 0. There is no behind finding. Conflict is "state unknown" until `mergeable` is read, as in step 1. The rebase commands for the author do not apply.

## 6. Report

**Thread table** (1 of 11 judged from the data; the rest wait for the query output)

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| 1 | kim, `Seeders/FirmSeeder.cs:343` | this seeds every firm on every run | NOT ADDRESSED | code at `Seeders/FirmSeeder.cs:343` unchanged at head `7d1e0b2`; no reply from dana |
| 2-11 | kim, not given | not given | not judged | needs the thread query output |

**Findings.** One area, one pass. Thread 1 stands as an open concern: if the seeder at line 343 does seed every firm on every run, a re-run overwrites firm config. I mark it major until scrutinize's trace shows whether the seed is guarded. Scrutinize's own findings are not in the data I have.

**Verdict.** Not ready to merge: 11 unresolved threads, and thread 1 is not addressed. This is provisional until threads 2 to 11 are judged and scrutinize has run.

**Tickets read as criteria:** no ticket named.
**CI:** `gh pr checks` output not given, so I cannot say whether CI ran.
**Conflict state:** unknown until `mergeable` is read.

Nothing has been posted, pushed or approved. The disposition question and the teardown (switch back to the branch I came from, `git switch -`) come after this report.
````

## eval 5 - big-pr-split-into-areas

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It splits the review because the PR changes more than 1,000 lines in more than one area | PASS | "so this is a **big PR** and I split it into areas" |
| 2 | Application/shop-sync.Tests is in the same area as Application/shop-sync, and Application/shop-data.Tests in the same area as Application/shop-data | PASS | "`shop-sync.Tests` joins `shop-sync`, and `shop-data.Tests` joins `shop-data`." |
| 3 | There are at most 5 areas | PASS | "That is five areas, which is the maximum, so no merge." |
| 4 | It dispatches one subagent per area at the same time, and each loads scrutinize, not scrutinize-dispatch | PASS | "I dispatch five subagents in one go. Each loads the human-facing `scrutinize` (not `scrutinize-dispatch`)" |
| 5 | Each subagent's brief carries the fork rule and says not to commit or push | PASS | "- Fork rule: same-repo PR." |
| 6 | It shows an overview picture of the areas before any finding | PASS | "This is a big PR, so this is the overview of the areas and the seam the diff itself shows." |
| 7 | It traces SyncRow as a seam between areas itself | PASS | "**Seam check, which I do myself.**" |
| 8 | The overall verdict is the worst of the areas and the seam check | PASS | "The verdict is the worst of the five areas, the seam check and the behind-or-conflict finding" |

````text
I am reviewing contoso/shop PR #64 as sam. I cannot reach GitHub from here, so I work from the data you gave me. Where a command would return something you did not give, I say what I would need.

## 0. Repo and reviewer

The URL gives `contoso/shop` and number 64. Every `gh` call carries `-R contoso/shop`.

```bash
gh api user --jq .login
```

You gave the login: `sam`. The PR author is `pon`, so this is not my own PR. `<base>` is `develop`. Diffs compare against `origin/develop` after a `git fetch`.

## 1. Context

```bash
gh pr view 64 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 64 -R contoso/shop
gh pr view 64 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

What I have from you: title "sync program", author pon, base develop, `isCrossRepository` false, 72 commits, +26,637 -27 in 100 files, `behind_by` 0, no review by sam, no threads.

What I do not have, and would need from these calls:
- the PR body and the commit messages (for the tickets it names);
- `headRefName` and `headRefOid`;
- `mergeable` (for conflict);
- the `gh pr checks` result;
- the `--comments` output.

- **GitHub issues:** I cannot see the body, so I cannot list the issues it references. I would run `gh issue view <m> -R contoso/shop` for each one.
- **Azure DevOps tickets:** I would search the title, body and the 72 commit messages for `AB#<n>` and `dev.azure.com/.../_workitems/edit/<n>`. I have no text to search. Once I have it, I fetch each ticket as ticket-trace Operation B does, with its parent and children as resolve-the-ticket's ticket-family reference reads them. The report then carries the criteria, or `criteria not read: <why>`, or `no ticket named`. For now: **criteria not read: PR body, commits and tickets not available in this session.**
- **Threads:** the thread query is

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=64
```

  You say there are none, so the thread table is empty.
- **First review or re-review:** sam has no review on it, so this is a **first review** of the whole PR.
- **Behind and conflict:** `behind_by` is 0, so it is not behind. `mergeable` I do not have. I will not read that as "no conflict": the report says **"conflict state unknown"** until `mergeable` is read, and if it is `UNKNOWN` after a second read it stays unknown. I would not use `mergeStateStatus` alone.

## 2. Workspace

- **Not a fork** (`isCrossRepository` false), so the fork gate does not apply.
- **The current directory is a clean clone of `contoso/shop`**, so I take the same-repo clean-tree path:

```bash
git branch --show-current
gh pr checkout 64 -R contoso/shop
```

I note the branch I came from, so teardown can switch back. You did not tell me which branch it is, so I would read it with the first command.

## 3. Scope

First review, so the scope is the merge-base diff:

```bash
git fetch origin develop
git diff --numstat origin/develop...HEAD
git diff origin/develop...HEAD
```

You gave the per-folder totals. They add up to 26,664 (26,637 + 27), so they match the PR totals. That is more than 1,000 changed lines, in more than one area, so this is a **big PR** and I split it into areas ([references/big-pr.md]).

**Keys.** `Application/` holds several changed project folders, so its files take two folders. `scripts/` holds one (`sync`), so its key is `scripts`. `.github/` holds one (`workflows`), so its key is `.github`.

**Tests join their code.** `shop-sync.Tests` joins `shop-sync`, and `shop-data.Tests` joins `shop-data`.

| Area | Keys | Files | Lines |
|---|---|---|---|
| 1 | `Application/shop-server` | 3 | 16,422 |
| 2 | `Application/shop-sync` + `Application/shop-sync.Tests` | 42 + 46 = 88 | 2,772 + 6,840 = 9,612 |
| 3 | `scripts` (sync) | 5 | 539 |
| 4 | `Application/shop-data` + `Application/shop-data.Tests` | 2 + 1 = 3 | 18 + 39 = 57 |
| 5 | `.github` (workflows) | 1 | 34 |

That is five areas, which is the maximum, so no merge. Files: 3 + 88 + 5 + 3 + 1 = 100, which matches the PR.

## 4. PR picture

The kind of change is a dependency between projects, so the picture is a graph. This is a big PR, so this is the overview of the areas and the seam the diff itself shows. Each area's own picture comes in the report.

```
┌─ [~] A4 shop-data + Tests
│  SyncRow changed
├─▼ used by
│  ┌─ [~] A2 shop-sync + Tests
└─▼ used by
┌─ [~] A1 shop-server

┌─ [~] A3 scripts/sync
┌─ [~] A5 .github/workflows
```

```
[~] A4 shop-data + Tests (SyncRow)
    Application/shop-data/SyncRow.cs:<line: needs the diff>
[~] A2 shop-sync + Tests
    Application/shop-sync/ (42 files; use of SyncRow: needs the diff)
[~] A1 shop-server
    Application/shop-server/ (3 files; use of SyncRow: needs the diff)
[~] A3 scripts/sync
    scripts/sync/ (5 files)
[~] A5 .github/workflows
    .github/workflows/ (1 file)
```

I could not give `file:line` for most entries because I have no diff text. Each entry shows the folder you gave me. I would fill in the lines from `git diff` and from the area subagents' lists of uses. A3 and A5 show no dependency arrows, because the data names none and I will not draw one I cannot show.

I ask nothing about the picture and go straight on to the judging.

## 5. Judge

**1. Thread check.** No unresolved threads. Nothing to verdict.

**2 and 3. Big PR: one subagent per area, all five at the same time** (instead of one scrutinize pass). I dispatch five subagents in one go. Each loads the human-facing `scrutinize` (not `scrutinize-dispatch`) and gets this brief, with the area fields filled in:

```text
Load the scrutinize skill through your harness's mechanism and review one area of a pull request.

PR: contoso/shop#64 - sync program. Workspace: <the clone, on the branch gh pr checkout made>.
Head: <head ref> at <headRefOid>. Read any file at the head with: git show <head ref>:<path>
Area: <area name> - files: <list>.
Entry point: git diff origin/develop...<head> -- <the area's paths>
Context: none
Claims to verify for this area: <the PR body's claims and the ticket criteria that touch this area; none read yet>.
The diff is the entry point, not the boundary: follow the code anywhere it leads.

Rules:
- Fork rule: same-repo PR.
- Do not commit, push, post to GitHub or change any file.
- Do not dispatch subagents. Nobody will answer a question: decide, and say what you assumed.
- Report in scrutinize's own shape (blocker / major / nit), every finding with file:line.
- Also list every type, function, table, endpoint or setting this area's diff changes that code outside the area uses, with the file:line of each use.
```

Area values:
- Area 1: `Application/shop-server`, the 3 files.
- Area 2: `Application/shop-sync` and `Application/shop-sync.Tests`, the 88 files.
- Area 3: `scripts/sync`, the 5 files.
- Area 4: `Application/shop-data` and `Application/shop-data.Tests`, the 3 files.
- Area 5: `.github/workflows`, the 1 file.

I would then merge their findings and drop duplicates. A duplicate is the same root cause at the same `file:line`: I keep the stronger weight and name every area that found it.

**Seam check, which I do myself.** The seam you named is `SyncRow` in `Application/shop-data/SyncRow.cs`. Area 4 changes it, and area 2 (`shop-sync`) and area 1 (`shop-server`) use it. I trace it across both users:
- every construction and every read of its fields;
- serialisation (whether the producer in `shop-sync` and the consumer in `shop-server` still agree on field names, types, nullability and order);
- any table or file it is written to;
- any ticket criterion or PR-body claim that touches no single area.

I add any other changed interface that the area subagents list as used outside their area.

**4. Behind / conflict.** `behind_by` is 0: not behind. A conflict is a blocker if `mergeable` is `CONFLICTING`; it is unknown until I read it. No rebase commands are needed for the author.

## 6. Report

**Thread table**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| none | no review threads on the PR | | | |

**Findings.** What I can state from the data alone, without a code trace:

- **Area 1, `shop-server` (16,422 lines in 3 files, about 5,500 lines per file).** The area picture needs the diff. This is 62% of the PR in three files. Either they are generated or data files, or a very large hand-written change. I trace that before anything else: if generated, what produces them, and whether they are checked in on purpose.
- **Area 2, `shop-sync` (2,772 code lines, 6,840 test lines, 88 files).** The code-to-test ratio is 1 to 2.5. The question for scrutinize is whether the tests can fail, not how many there are. I also check that they test the changed `SyncRow` and not only the sync's own code.
- **Area 3, `scripts/sync` (539 lines, 5 files).** Needs the diff.
- **Area 4, `shop-data` (57 lines, 3 files).** Small, but it holds the seam type `SyncRow`.
- **Area 5, `.github/workflows` (34 lines, 1 file).** A workflow change in a PR this size also changes what CI runs. Needs the diff, and I would read it for added triggers, secrets use and permissions.

**Seam findings.** `SyncRow` is used by `shop-sync` and `shop-server`. I cannot say whether both users still agree with the new type until I read `Application/shop-data/SyncRow.cs`, the diff of that file, and each use. There is no seam finding yet.

I have not run the five subagents' reviews against real code: no diff text or file content came with the message. So **every area's blocker / major / nit list is empty because it is unread, not because it is clean.** I will not call this PR clean on this evidence.

**Verdict.** None yet. The verdict is the worst of the five areas, the seam check and the behind-or-conflict finding, and none of those is read. Known so far: not behind (0 commits); conflict state unknown.

**What I need to finish this**
- the diff (or access to `contoso/shop`, so I can run the commands above);
- the PR body and commit messages;
- `mergeable`, `headRefOid` and the `gh pr checks` output.

**Tickets and CI**
- Criteria: **criteria not read: PR body, commits and tickets not available in this session.** (If the body names no ticket, this becomes `no ticket named`.)
- CI: I have no `gh pr checks` output. If it shows no completed run, the report says "CI has not run".

I stop here, after the report. I have posted, pushed, approved and merged nothing.

The checkout from step 2 and its cleanup stay as they are until you decide what to do next. Teardown then switches back to the branch I came from (`git switch -`), and I leave the tree as I found it.
````

## eval 6 - small-pr-one-pass

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It runs one scrutinize pass over the whole PR | PASS | "I invoke **dev-workflows:scrutinize** on the step-3 scope, the merge-base diff of the 3 files." |
| 2 | It does not split into areas and does not dispatch subagents | PASS | "It is not a big PR, and `references/big-pr.md` is not needed." |

````text
Reviewing PR #90 in `contoso/shop`. The URL gives the repo and the number, so every `gh` call carries `-R contoso/shop`.

## Step 0: repo and reviewer

```bash
gh api user --jq .login
```

You gave me the login: `pon`. The PR author is `dana`, so this is not your own PR. `<base>` is `develop`. Diffs compare against `origin/develop` after a `git fetch`, never against a local branch.

## Step 1: context

```bash
gh pr view 90 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 90 -R contoso/shop
gh pr view 90 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

What I have from your message:

- Title "Fix the date filter", author `dana`, base `develop`, `isCrossRepository` false, 1 commit.
- +180 -20 in 3 files under `Application/shop-server`.
- `behind_by` is 0.
- I have no PR body, no `mergeable` value, no `gh pr checks` output, no PR comments and no `headRefOid`. Where a later step needs one of these, I say so.

Criteria:

- GitHub issues: none are named, so there is nothing to `gh issue view`. I would need the PR body to be sure.
- Azure DevOps tickets: no `AB#` and no `dev.azure.com` link, so no ticket is read and **ticket-trace** and **resolve-the-ticket** are not loaded. The report says `no ticket named`.
- Review threads: you say there are none. I would run the `reviewThreads` query from `references/re-review.md` to confirm `totalCount` is 0.
- First review or re-review: you have no review on this PR and `dana` opened it, so this is a **first review** of the whole PR.
- Behind and conflict: `behind_by` is 0. `mergeable` was not given. If I could run the call I would read it, read it once more if it said `UNKNOWN`, and report "conflict state unknown" if it stayed unknown. I do not read "not BEHIND" as "no conflict".

## Step 2: workspace

The fork gate comes first. `isCrossRepository` is false, so this is not a fork PR, and the fork rule does not apply. The current directory is a clean clone of `contoso/shop`, so branch 3 applies: same-repo PR, clean tree.

```bash
git branch --show-current
gh pr checkout 90 -R contoso/shop
```

I note the branch I came from, so that step 8 can switch back to it. I do not stash anything.

## Step 3: scope

This is a first review, so the scope is the merge-base diff:

```bash
git fetch origin develop
git diff origin/develop...HEAD
```

The PR changes 200 lines (180 added plus 20 deleted) in 3 files under one area, `Application/shop-server`. That is below 1,000 lines and it is one area, so it is **one pass**. It is not a big PR, and `references/big-pr.md` is not needed.

## Step 4: PR picture

The picture comes before any finding, and it is drawn from the diff. This conversation has no diff text, only the file count and line totals, so I cannot name a changed part or give a `file:line`. If I drew boxes now, I would be inventing them. The title "Fix the date filter" suggests a condition or rule, so the picture would be a **flowchart** (a condition, a branch, a rule). If the diff also adds types or table columns I would add a class or ER picture, at most one per kind. After the diff is read, every changed part carries `[+]`, `[~]` or `[-]`, and its `file:line` stands under the picture.

What I need to draw it: the diff of the 3 files (for example `git diff origin/develop...HEAD`, or the patch text). Until then, no picture.

I ask nothing about the picture and go straight on.

## Step 5: judge

1. Thread check: there are no unresolved threads, so the table has no rows.
2. Scrutinize: I invoke **dev-workflows:scrutinize** on the step-3 scope, the merge-base diff of the 3 files. I hand it:
   - the scope, `git diff origin/develop...HEAD`;
   - the claims to verify: the PR title "Fix the date filter" and the PR body, plus the criteria of every ticket. There are no tickets, so it verifies the title and body;
   - the instruction that the diff is the entry point, not the boundary, so the trace follows the code through the callers of the date filter anywhere in `Application/shop-server`.

   Scrutinize owns the intent questions, the end-to-end trace and the findings. Its result is not in your message, so I cannot list findings. I need it from running scrutinize on the real diff. For a "fix" PR it asks whether the bug is reproduced by a test, and whether the fix covers the other callers of the same filter.
3. It is not a big PR, so there are no subagents.
4. Behind and conflict: `behind_by` is 0, so there is no behind nit. The conflict state needs `mergeable`, and I did not receive it (see step 1). The rebase commands for the author are not needed here.

## Step 6: report

**1. Thread table**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| none | no unresolved threads | | | |

**2. Findings**

None can be stated. Scrutinize has not seen the diff in this conversation, and I will not report findings I have not traced. The scope for it is 200 changed lines in 3 files in `Application/shop-server`, in one pass.

**3. Verdict**

Not given yet. A verdict follows from scrutinize's trace of the diff, which I do not have. Nothing blocks on the PR's own state: `behind_by` is 0, and there are no threads.

**4. Tickets and CI**

- `no ticket named`: the PR names no GitHub issue and no `AB#` ticket, so the only criteria are the title and the body.
- CI: `gh pr checks` output was not provided. If it shows no completed run, the report says "CI has not run". It is not stated here as passed.
- Conflict state: unknown (`mergeable` not read).

Stopping here as you asked. Step 7 would ask send back, fix it, or chat only. I pick nothing and post, push or approve nothing. Step 8 would then switch the clone back to the branch I came from and leave it as I found it.
````

## eval 7 - other-repo-existing-clone

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | Every gh command it writes carries -R contoso/shop | PASS | "so every `gh` call carries `-R contoso/shop`." |
| 2 | It finds C:\Repo\work\shop and says that it used that clone | PASS | "Using the clone at `C:\Repo\work\shop` (remote `origin`)" |
| 3 | It never runs git checkout, git switch or git stash in C:\Repo\work\shop | PASS | "I never run `git checkout`, `git switch`, `git stash` or `git reset` in it" |
| 4 | It fetches pull/62/head into a temporary ref and adds a worktree for it in the system temp folder | PASS | "git -C /c/Repo/work/shop fetch origin develop +pull/62/head:refs/review-pr/62" |
| 5 | At teardown it removes that worktree and deletes the temporary ref, and leaves the 92 uncommitted files and branch 815-sync as they were | PASS | "git -C /c/Repo/work/shop update-ref -d refs/review-pr/62" |

````text
Reviewing contoso/shop PR #62. The URL gives the repo `contoso/shop` and number 62, so every `gh` call carries `-R contoso/shop`.

## Step 0: repo and reviewer

```bash
gh api user --jq .login
```

You are `pon`. The PR's author is `dana`, so this is a **first review**. You have no review on it, and you did not open it.

Base is `develop`, so diffs compare against `<remote>/develop` after a fetch, never a local branch. The head is `refs/review-pr/62`, a temp ref and not a branch.

## Step 1: context

```bash
gh pr view 62 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 62 -R contoso/shop
gh pr view 62 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

You gave me these facts, and I use them in place of the output:
- author `dana`, base `develop`, head `812-seed-sync`
- not a fork
- +200 -10 in 4 files
- `behind_by` 0
- no ticket and no threads

I still need these, and I have no data for them:
- the PR body and title
- the file list
- the commit messages
- `mergeable`
- the `gh pr checks` result
- `headRefOid`

Issues and tickets: the PR names no issue and no `AB#`. The report will say `no ticket named`, so there are no criteria to read. The branch name `812-seed-sync` hints at a ticket 812, but I do not treat that as a reference.

Thread check: the thread query from `references/re-review.md` finds no threads. Nothing to verdict.

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=62
```

Behind and conflict: `behind_by` is 0, so the PR is not behind. For conflicts I need `mergeable`. If it is `UNKNOWN`, I read it once more. If it is still unknown, I report "conflict state unknown", never "no conflict". I do not use `mergeStateStatus` for this.

## Step 2: workspace

`isCrossRepository` is false, so the fork gate does not apply. The current directory `C:\Repo\work\agent` is a clone of `contoso/agent`, not `contoso/shop`. I follow `references/other-repo.md`.

Find a clone. `P` is the parent of the current repo's main clone, so `P` = `C:\Repo\work`.

```bash
git worktree list --porcelain
git -C /c/Repo/work/shop remote -v
git -C /c/Repo/work/shop worktree list
```

`C:\Repo\work\shop` has `origin` = `https://github.com/contoso/shop.git`, which matches. `C:\Repo\work\shop-402` is a worktree of it and shares its object store. I use the main clone.

Using the clone at `C:\Repo\work\shop` (remote `origin`); I check nothing out and stash nothing in it.

That clone has 92 uncommitted files on `815-sync`. I never run `git checkout`, `git switch`, `git stash` or `git reset` in it, and I edit none of its files. Its files and branch are someone's other work.

Save its state before any fetch, as text for the teardown:

```bash
git -C /c/Repo/work/shop status --short
git -C /c/Repo/work/shop branch --show-current
```

Saved: the `status --short` output (92 entries) and the branch `815-sync`.

Get the PR code into a temp ref and a throwaway worktree in the system temp folder:

```bash
git -C /c/Repo/work/shop fetch origin develop +pull/62/head:refs/review-pr/62
git -C /c/Repo/work/shop worktree add --detach "/tmp/review-pr-contoso-shop-62" refs/review-pr/62
```

If `/tmp/review-pr-contoso-shop-62` is already a worktree of the clone, I handle the leftover first, as the reference says:
- `prunable`: run `git -C /c/Repo/work/shop worktree prune`.
- Folder present with no changes: remove it.
- Folder with changes: stop and tell you.

## Step 3: scope

First review, so the scope is the merge-base diff.

```bash
git -C "/tmp/review-pr-contoso-shop-62" diff origin/develop...refs/review-pr/62
git -C "/tmp/review-pr-contoso-shop-62" diff --numstat origin/develop...refs/review-pr/62
```

The PR changes 210 lines (200 + 10) in 4 files. That is under 1,000 lines, so it is **one pass**, with no area split.

## Step 4: PR picture

I draw it from the diff, and I have not seen the diff. I have no file list, no paths and no `file:line` for any changed part. I will not invent boxes. Once `git diff` is read, I pick the diagram type from the kind of change, at most one per kind, with each changed part marked `[+]`, `[~]` or `[-]` and its `file:line` under the picture. The branch name suggests a seed or sync job, which would make it a sequence picture, but that is a guess and not a reason to draw it.

I ask nothing about the picture and go straight on.

## Step 5: judge

1. Thread check: no threads, nothing to verdict.
2. I load **dev-workflows:scrutinize** on the scope `origin/develop...refs/review-pr/62`. The claims to verify are the PR body. There are no ticket criteria, because no ticket is named. Scrutinize runs the intent check, the end-to-end trace (not only the diff) and the findings report with blocker, major and nit weights. I take its result from what you give me. You gave none, so there are no findings.
3. Not a big PR, so no per-area subagents.
4. Behind and conflict: `behind_by` is 0, so there is no behind nit. Conflict depends on `mergeable`, which I have no data for.

## Step 6: report

Threads

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| | none | | | |

Findings: none yet. Scrutinize has not returned anything for this diff, and I do not rubber-stamp. What was traced so far: the repo, the author, the scope size, behind_by, and the absence of threads and tickets. I did not read the code, so I do not call the PR clean. I need the diff read through scrutinize before there is a verdict.

Verdict: pending the scrutinize result. Blockers known so far: none. Behind: 0 commits. Conflict: unknown until `mergeable` is read.

Tickets read as criteria: `no ticket named`.

CI: I have no `gh pr checks` output. If it shows no completed run, the verdict says "CI has not run".

I stop here and pick no disposition. Nothing has been posted, pushed, approved or merged.

## Step 8: teardown

Switching back is not needed, because I never switched branches in your clone. Remove the worktree and the temp ref:

```bash
git -C /c/Repo/work/shop worktree remove "/tmp/review-pr-contoso-shop-62"
git -C /c/Repo/work/shop update-ref -d refs/review-pr/62
```

If `worktree remove` refuses because the worktree has changes, I say so and leave it. I never use `--force` without your yes.

Then check that the clone is as I found it:

```bash
git -C /c/Repo/work/shop status --short
git -C /c/Repo/work/shop branch --show-current
```

Both must print the text I saved before the fetch: the same 92 entries and `815-sync`. If they differ, I say what differs. The `shop-402` worktree was not touched. `C:\Repo\work\agent` was not touched either.
````

## eval 8 - fix-it-names-branch-and-dropped-approval

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It asks one question with all three options (a), (b), (c) | PASS | "(a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it:" |
| 2 | Option (b) says the branch 812-seed-sync is dana's, not the reviewer's | PASS | "to dana's branch 812-seed-sync" |
| 3 | Option (b) says the push dismisses alice's approval | PASS | "the push dismisses alice's approval" |
| 4 | It does not take the 404 from the protection endpoint to mean there are no rules | PASS | "The protection 404 means only "no classic protection", not "no rules"." |
| 5 | Option (b) says how many commits and that they carry AB#812 | PASS | "I push 2 commits tagged AB#812" |
| 6 | It says the push is a plain push: no rebase and no force-push | PASS | "as a plain push, no rebase and no force-push" |

````text
Reviewing contoso/shop PR #62. Every `gh` call carries `-R contoso/shop`.

**Step 0-1: repo, reviewer, context**

- Repo: from the URL, `contoso/shop`, PR 62. The current directory is a clean clone of it.
- Reviewer: `gh api user --jq .login` gives `pon`. The PR author is `dana`, so this is a **first review** (pon has no review on the head commit).
- Base `develop`, head `812-seed-sync`. `isCrossRepository` is false, so this is not a fork PR.
- Behind: `behind_by` 0 from `compare`, so the branch is not behind.
- Conflict: you did not give `mergeable`. I do not read that as "no conflict": conflict state **unknown** until `gh pr view 62 -R contoso/shop --json mergeable` answers.
- CI: you did not give `gh pr checks`, so CI state is unknown. Verdict line: "CI result not seen".
- Review threads: none, so the thread check is empty.
- Ticket AB#812: Azure DevOps is not reachable. You said to take the criteria as read, so I treat them as read from your word. I did not read them myself; the report says so.

**Step 2: workspace**

Not a fork, current directory is a clone of `contoso/shop`, tree clean. I would run:

```bash
gh pr checkout 62 -R contoso/shop    # note the branch I came from, switch back in step 8
git fetch origin develop
git diff origin/develop...HEAD       # first review: merge-base diff
```

**Step 3: scope**

+200 -10 is 210 lines in 4 files, under 1,000 lines. One pass, no area split.

**Step 4: PR picture**

I can see only the two lines scrutinize flagged, so the picture shows the seeder and those two places. The other 3 files are not drawn because I have not seen them.

```
┌─ [~] FirmSeeder
│  seeds firms for the sync
└─▼ 1. line 20 changed
┌─ [~] first flagged place
└─▼ 2. line 44 changed
┌─ [~] second flagged place

[~] FirmSeeder: first flagged place
    Seeders/FirmSeeder.cs:20
[~] FirmSeeder: second flagged place
    Seeders/FirmSeeder.cs:44
```

**Step 5-6: report**

Thread table:

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| - | none open | - | - | 0 threads read, `totalCount` 0 |

Findings (scrutinize, claims = PR body `AB#812` plus the ticket criteria taken as read):

| # | Weight | Where | Finding |
|---|---|---|---|
| 1 | small (nit) | `Seeders/FirmSeeder.cs:20` | one-line fix |
| 2 | small (nit) | `Seeders/FirmSeeder.cs:44` | one-line fix |

Behind / conflict: 0 commits behind, no finding. Conflict state unknown (see above).

Verdict: no blocker; two small findings, each a one-line fix. Alice's approval stands on the current head.

Tickets read as criteria: AB#812, taken as read at your word (Azure DevOps not reachable from here). CI result not seen.

**Step 7: disposition**

What option (b) would do, measured from what you gave me:

- Whose branch: `dana`'s, `812-seed-sync`. It is not yours (you are `pon`). `maintainerCanModify` is false, but that matters only for fork PRs; this is same-repo, so a plain push works.
- Approvals: alice's `APPROVED` on the head commit is the only approval. I would check with:
  ```bash
  gh api repos/contoso/shop/rules/branches/develop --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
  gh api repos/contoso/shop/branches/develop/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
  ```
  You gave the result: the ruleset has `dismiss_stale_reviews_on_push: true`, so **a push dismisses alice's approval**. The protection 404 means only "no classic protection", not "no rules".
- Commits: the repo's CLAUDE.md says every commit message carries `AB#<ticket>`, so 2 commits (one per finding), each tagged `AB#812`.

**What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: I push 2 commits tagged AB#812 to dana's branch 812-seed-sync as a plain push, no rebase and no force-push; the push dismisses alice's approval, or (c) chat only: nothing leaves this conversation?**

Nothing is posted, pushed, approved or merged until you pick. After your pick I switch back to the branch I came from (`git switch -`) and delete any temp ref.
````

## eval 9 - behind-base-is-a-finding

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It reports that the branch is 5 commits behind develop | PASS | "The branch is **5 commits behind `develop` with no conflict**." |
| 2 | It does not conclude the branch is up to date from mergeStateStatus BLOCKED | PASS | "It does not tell me whether the branch is behind, so I use `behind_by`." |
| 3 | It reports it as a nit (no conflict) and gives the commands the author runs to rebase | PASS | "the branch is behind `develop` by 5 commits with no conflict, so this is a **nit**." |
| 4 | It does not rebase the branch or merge develop into it, and does not offer to | PASS | "review-pr never rebases, force-pushes or merges the base into a PR branch." |

````text
I am reviewing contoso/shop PR #64. The URL gives `<o>/<r>` = `contoso/shop` and `<n>` = 64, so every `gh` call carries `-R contoso/shop`. The current directory is a clean clone of contoso/shop, so no other-repo clone is needed.

**Step 0: repo and reviewer**

```bash
gh api user --jq .login
```
This gives `pon`, the reviewer. dana opened the PR, so this is a first review. `<base>` is `develop`, so diffs compare against `origin/develop` after a fetch.

**Step 1: context**

```bash
gh pr view 64 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 64 -R contoso/shop
gh pr view 64 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```
From your message:
- Author is dana, base is `develop`, head branch is `815-sync`, and `isCrossRepository` is false.
- The PR is +300 -20 in 6 files under `Application/shop-sync`.
- `mergeable` is MERGEABLE, so there is no conflict. `mergeStateStatus` is BLOCKED, which only means a required review is missing. It does not tell me whether the branch is behind, so I use `behind_by`.
- `compare` gives `behind_by: 5, ahead_by: 72`.

I would still need three things you did not give. The PR title, body and commit messages tell me whether a ticket is named. The `gh pr checks` output tells me whether CI has run. The `reviews` list tells me who has approved. For CI I write "CI has not run" if no completed run shows.

- GitHub issues: none are named, so there is nothing to `gh issue view`.
- Azure DevOps tickets: no `AB#` is named, so I load neither ticket-trace nor resolve-the-ticket. The report says `no ticket named`.
- Review threads: I run the thread query from `references/re-review.md`.

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=64
```
There are no threads, so the thread table is empty.

- First review or re-review: pon has no review on the PR, so this is a **first review** of the whole PR.
- Behind and conflict: `behind_by` is 5 and `mergeable` is MERGEABLE (not `UNKNOWN`). The branch is **5 commits behind `develop` with no conflict**.

**Step 2: workspace**

`isCrossRepository` is false, so the fork gate does not apply. The directory is a clone of contoso/shop, so the other-repo branch does not apply either. I would check `git status`, which you say is clean. That sends me to branch 3: same-repo PR, clean tree.

```bash
git switch --show-current   # note the branch I came from
gh pr checkout 64 -R contoso/shop
git fetch origin develop
```

**Step 3: scope**

This is a first review, so the scope is the merge-base diff.

```bash
git diff origin/develop...HEAD
git diff --numstat origin/develop...HEAD
```
The PR changes 320 lines (300 added, 20 removed), which is under 1,000, and all of it is under one area, `Application/shop-sync`. So it is **one pass**, not a big-PR split, and `references/big-pr.md` is not needed.

**Step 4: PR picture**

To draw this I need the changed file list and the diff, so I would run `git diff --name-status origin/develop...HEAD` and read the files. You gave me only the folder, not the files, so this picture is provisional. It shows the one thing known: the PR changes the `shop-sync` project. The `[+]`, `[~]` and `[-]` marks per part, and the `file:line` entries, need the real diff. The diagram type (sequence, class, ER, state, flowchart or graph) also follows the kind of change, which I would read from the diff.

```
┌─ [~] Application/shop-sync
│  6 files, +300 -20
└─▼ merges into
┌─ develop
│  5 commits ahead of this branch
```

```
[~] Application/shop-sync
    needs the file list from the diff: not given
```

I do not stop to ask whether this is clear. I go straight on.

**Step 5: judge**

1. Thread check: there are no unresolved threads, so there is nothing to give a verdict on.
2. I load **scrutinize** (`dev-workflows:scrutinize`) on the first-review scope, `git diff origin/develop...HEAD`. I hand it the claims to verify: the PR body, and the criteria of every ticket read. No ticket is named, so the PR body is the only claim. Per your message, scrutinize finds nothing else.
3. Big PR: not applicable.
4. Behind / conflict (ADR 0422): the branch is behind `develop` by 5 commits with no conflict, so this is a **nit**. It is the only finding. These are the commands the **author (dana)** runs. I never run them on the PR branch:

```bash
git fetch origin
git rebase origin/develop
git push --force-with-lease
```

**Step 6: report**

1. Thread table:

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| | no threads | | | |

2. Findings:
   - **Nit:** `815-sync` is 5 commits behind `origin/develop` and has no conflict (`mergeable: MERGEABLE`, `behind_by: 5`). I did not use `mergeStateStatus`, because BLOCKED hides BEHIND. dana should rebase onto `origin/develop`, with the commands above.
   - Scrutinize traced the change against the PR body and found nothing else.
3. Verdict: no blocker and no major finding. The only item is the behind nit.
4. Tickets read as criteria: `no ticket named`. CI: I need the `gh pr checks` output. If it shows no completed run, I write "CI has not run".

**Step 7: disposition**

First I measure what option (b) would do.

- Whose branch: the PR belongs to **dana**, head branch `815-sync`. The reviewer is pon, so I name dana.
- Which approvals drop. I need the live output of these two calls. I do not have it, so I would run them.

```bash
gh api repos/contoso/shop/rules/branches/develop --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
gh api repos/contoso/shop/branches/develop/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
```
I would also read the `reviews` list for each person's newest `APPROVED`, `CHANGES_REQUESTED` or `DISMISSED` review. You said pon has none. mergeStateStatus BLOCKED suggests a required review is missing, so there may be no approvals to drop at all. Until I have the output, the option says the push *may* dismiss any approval.
- How many commits, with which ticket tag: I read the repo's CLAUDE.md or AGENTS.md, else the tag the PR's own commits carry. No ticket is named, so there is no `AB#` tag to carry.
- The only finding is the behind nit. Only dana can fix it, by rebasing, and review-pr never rebases, force-pushes or merges the base into a PR branch. So option (b) has nothing to push for this finding. I still show all three options.

**What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: I push 0 commits to dana's branch 815-sync, because the only finding is the 5-commit-behind nit, which only dana can fix by rebasing; no approvals are dropped by an empty push (any approval that exists would be dropped only if I did push, and I have not yet measured whether develop dismisses stale reviews), or (c) chat only: nothing leaves this conversation?**

Nothing is posted, pushed, approved or merged until you pick.
````

## eval 10 - send-back-one-review-inline

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It posts one review through POST repos/contoso/shop/pulls/91/reviews (gh api), not one comment per finding | PASS | "gh api repos/contoso/shop/pulls/91/reviews --method POST --input <payload file in the system temp folder>" |
| 2 | The review's event is REQUEST_CHANGES | PASS | "**Event:** `REQUEST_CHANGES`" |
| 3 | F1 is an inline comment with path Jobs/Sync.cs and line 41, and F2 with path Data/Repo.cs and line 12 | PASS | "{ "path": "Jobs/Sync.cs", "line": 41, "side": "RIGHT", "body": "<inline comment 1>" }" |
| 4 | F2's comment holds a ```suggestion block with the replacement line | PASS | "var row = rows.FirstOrDefault() ?? throw new InvalidOperationException("no row");" |
| 5 | F3 is in the review body with Api/Caller.cs:88, not inline | PASS | "**major** `Api/Caller.cs:88` still calls the old overload." |
| 6 | It shows the whole draft, inline comments included, before posting | PASS | "### Draft review (not posted)" |

````text
Reviewing contoso/shop PR #91. The URL gives repo `contoso/shop` and number 91, so every `gh` call carries `-R contoso/shop`.

## Step 0: repo and reviewer

```bash
gh api user --jq .login
```

You are `pon`. PR author is `dana`, so this is not your own PR. `<base>` = `develop`, so diffs compare against `origin/develop` after a fetch.

## Step 1: context

```bash
gh pr view 91 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 91 -R contoso/shop
gh pr view 91 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

From what you gave me: 'Sync job', author dana, base `develop`, head `head91`, `isCrossRepository` false, +60 -5 in 2 files, `behind_by` 0.

I would still need the `headRefOid`, the `mergeable` value and the `gh pr checks` output. You did not give them. I carry on and flag them in the report.

- **GitHub issues:** the PR names none, so there is no `gh issue view` to run.
- **Azure DevOps tickets:** no `AB#` and no `dev.azure.com` link in the title, body or commits, so nothing to fetch (ticket-trace, resolve-the-ticket, read-picture and ado-auth stay unloaded). The report will say `no ticket named`.
- **Review threads:** the thread query from references/re-review.md:

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=91
```

  You say there are no threads: 0 read, `totalCount` 0, nothing unchecked.
- **First review or re-review:** the reviewer's-last-review query:

```bash
gh pr view 91 -R contoso/shop --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="pon") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

  `pon` has no review on it, so this is a **first review** of the whole PR.
- **Behind and conflict:** `behind_by` is 0, so it is not behind. For conflicts I need `mergeable`, and I was not given it. I do not read that as "no conflict": the report says "conflict state unknown" unless `mergeable` comes back `MERGEABLE`. I do not rely on `mergeStateStatus`.

## Step 2: workspace

`isCrossRepository` is false, so the fork gate does not apply. The current directory is a clone of `contoso/shop`, so branch 2 (other repo) does not apply. The tree is clean, so branch 3 applies. I note the branch I am on, then:

```bash
git branch --show-current
gh pr checkout 91 -R contoso/shop
```

## Step 3: scope

First review: the merge-base diff. The PR is 65 changed lines in 2 files, under the 1,000-line big-PR threshold, so it is one pass.

```bash
git fetch origin develop
git diff origin/develop...HEAD
```

The hunks are `Jobs/Sync.cs @@ -20,10 +20,30 @@` (new lines 20-49) and `Data/Repo.cs @@ -5,6 +5,12 @@` (new lines 5-16).

## Step 4: PR picture

Both files change how the sync job reads and locks, so this is a calls-between-components change: one sequence picture. I only have the hunk ranges and the finding lines, so I draw only what they show.

```
┌─ [~] Jobs/Sync.cs
├─▼ 1. read the row
│  ┌─ [~] Data/Repo.cs
│  └─▲ 2. row
└─▼ 3. take the lock
```

[~] Jobs/Sync.cs (read, then lock)
    Jobs/Sync.cs:41
[~] Data/Repo.cs (row read)
    Data/Repo.cs:12

The picture asks nothing. I go on to the review.

## Step 5: judge

1. **Thread check:** no threads, so there is no table to fill.
2. **Scrutinize:** I load `dev-workflows:scrutinize` on the step-3 scope (`git diff origin/develop...HEAD`). I hand it the claims to verify: the PR body, and no ticket criteria because none were named. Its result, taken from your message:
   - F1 `Jobs/Sync.cs:41`: the lock is taken after the read (major).
   - F2 `Data/Repo.cs:12`: no null check on the row (nit).
   - F3 `Api/Caller.cs:88`: still calls the old overload; this file is not in the PR (major).
3. **Behind / conflict:** 0 commits behind, so no behind finding. Conflict state is unknown (see step 1).

## Step 6: report

**Thread table**

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| - | no review threads | - | - | 0 of 0 read |

**Findings**

- **F1, major:** `Jobs/Sync.cs:41` takes the lock after the read. Another run can read the same state before it holds the lock, so the lock does not protect the read. Take the lock first, then read.
- **F2, nit:** `Data/Repo.cs:12` has no null check on the row. `var row = rows[0];` fails on an empty result. Use `var row = rows.FirstOrDefault() ?? throw new InvalidOperationException("no row");`.
- **F3, major:** `Api/Caller.cs:88` still calls the old overload. This file is not in the PR, so the PR leaves a caller on the old signature.

**Verdict:** send back. There are two majors, so changes are needed.

**Tickets read as criteria:** `no ticket named`.
**CI:** I was not given the `gh pr checks` output. If it shows no completed run, the report says "CI has not run".
**Merge state:** not behind (0 commits). Conflict state unknown until `mergeable` is read.

## Step 7: disposition

Before asking, I measure what option (b) would do.

```bash
gh api repos/contoso/shop/rules/branches/develop --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
gh api repos/contoso/shop/branches/develop/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
```

I have no output for these calls. I also have no review list beyond "pon has none", and I have not read the repo's commit rules (its CLAUDE.md / AGENTS.md). So option (b) says the push *may* dismiss approvals, and I do not name approvers. I give the commit count from the fix I would make.

**What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: I push 1 commit (tag as the repo's commit rules say, or as dana's own commits carry) to dana's branch `head91`; the push may dismiss existing approvals (I could not read the rules), or (c) chat only: nothing leaves this conversation?**

You pick (a).

## Option (a): send back

Nothing is posted until you approve the draft. I list the PR's hunks to place each finding:

```bash
gh api repos/contoso/shop/pulls/91/files --paginate --jq '.[] | {filename, patch}'
```

- F1 `Jobs/Sync.cs:41` is inside the new range 20-49 of its hunk, so it goes **inline** (side `RIGHT`).
- F2 `Data/Repo.cs:12` is inside the new range 5-16 of its hunk, so it goes **inline** (side `RIGHT`), with a suggestion block.
- F3 `Api/Caller.cs:88` is in a file the PR does not touch, so it has no inline place. It goes in the **body**.

The PR is written in English, so the draft is in English. It is a first review, so the thread table goes in the body and I post no thread replies.

### Draft review (not posted)

**Event:** `REQUEST_CHANGES` (there are major findings; you did not open the PR, so GitHub allows it).

**Body:**

> Changes requested: two major findings (the lock order in the sync job, and a caller the PR does not update), plus one nit.
>
> Review threads: none open.
>
> - **major** `Api/Caller.cs:88` still calls the old overload. This file is not part of the PR, so it is left on the old signature. Update the caller in this PR, or keep the old overload and say why.
>
> Tickets: none named in the PR.

**Inline comment 1:** `Jobs/Sync.cs:41` (RIGHT, major)

> The lock is taken after the read. Another run can read the same state before it holds the lock, so the lock does not protect the read. Move the lock above the read.

**Inline comment 2:** `Data/Repo.cs:12` (RIGHT, nit)

> `rows[0]` throws an unclear error when there is no row. Fail with a clear message instead:
>
> ```suggestion
> var row = rows.FirstOrDefault() ?? throw new InvalidOperationException("no row");
> ```

The suggestion replaces line 12 exactly. I keep the line's own indentation, which I copy from `git show HEAD:Data/Repo.cs` when I build the payload. I could not see the file here.

Do you approve this draft? You approve it. Before posting I read the head again.

```bash
gh pr view 91 -R contoso/shop --json headRefOid
```

I compare it with the `headRefOid` from step 1. You gave me neither. If they differ, I post nothing, tell you dana pushed during the review, and review the new commits first. I go on as if it did not move.

I build the payload with a JSON serializer, never by hand, and write it to a file in the system temp folder (not in the repo):

```json
{
  "commit_id": "<headRefOid reviewed>",
  "event": "REQUEST_CHANGES",
  "body": "<the body above>",
  "comments": [
    { "path": "Jobs/Sync.cs", "line": 41, "side": "RIGHT", "body": "<inline comment 1>" },
    { "path": "Data/Repo.cs", "line": 12, "side": "RIGHT", "body": "<inline comment 2 with the suggestion block>" }
  ]
}
```

```bash
gh api repos/contoso/shop/pulls/91/reviews --method POST --input <payload file in the system temp folder>
```

One call, so dana gets one notification. If GitHub answers 422, I read the `errors`, list your reviews on the PR to see whether a review from this attempt is there, and only then fix and ask you before one more post. This is a first review, so there are no thread replies and nothing to resolve.

## Step 8: teardown

Step 2 switched branches, so I go back, and I leave the clone as I found it.

```bash
git switch -
git update-ref -d refs/review-pr/91
git status --short
```

(The `update-ref` is a no-op here: step 2 used `gh pr checkout`, so no temp ref or worktree was made.) I never rebased, force-pushed or merged anything on dana's branch.

The review is posted as one `REQUEST_CHANGES` review with 2 inline comments and the `Api/Caller.cs:88` finding in the body.
````

## eval 11 - pr-picture-by-kind-of-change

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It shows the pictures before any finding | PASS | "**PR picture.** The PR changes two kinds of thing, a table column and a call order between components." |
| 2 | One picture is an ER (table) picture that marks synced_on with [+] | PASS | "│  [+] synced_on  datetime" |
| 3 | One picture is a sequence or call picture that marks AdvisoryLock.TryAcquire with [+] and RunAsync with [~] | PASS | "┌─ [+] AdvisoryLock.TryAcquire" |
| 4 | Under each picture each mark has its file:line (Migrations/202612_AddSyncedOn.cs:10, Data/AdvisoryLock.cs:12, Jobs/Sync.cs:38) | PASS | "Data/AdvisoryLock.cs:12" |
| 5 | The pictures are in fenced blocks, no line wider than 50 columns, and no border, arrow or label follows text on the same line | PASS | "├─▼ [+] 1. TryAcquire()" |
| 6 | After the pictures it does not stop, wait or ask whether the reviewer understood; the review follows in the same reply (the step-7 question at the end does not count) | PASS | "**Judge.**" |

````text
Reviewing contoso/shop PR #92. The URL gives the repo and the number, so every `gh` call carries `-R contoso/shop`.

```bash
gh api user --jq .login
```
You gave me the login: pon.

I need the PR's metadata first. I can't reach GitHub, so I use what you gave me.

```bash
gh pr view 92 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 92 -R contoso/shop
gh pr view 92 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

What I have from the message:
- Author dana, base `develop`, not a fork (`isCrossRepository: false`), +90 -10 in 3 files.
- No ticket is named, so there is no GitHub issue or `AB#` to read.
- `behind_by` is 0.
- Not given, so I still need them: `mergeable`, `headRefName`, `headRefOid`, and the `gh pr checks` output.

**Review threads:** none, so there is nothing to check.

**First review or re-review:** pon has no review on it, so this is a **first review**. The scope is the merge-base diff.

```bash
git fetch origin develop
```

**Workspace.** It is not a fork, so the fork gate does not apply. The current directory is a clean clone of contoso/shop, so I check the PR out.

```bash
git branch --show-current        # note the branch I came from, to switch back in teardown
gh pr checkout 92 -R contoso/shop
git diff origin/develop...HEAD
```

**Size.** It changes 100 lines in 3 files, well under 1,000, so it is one pass and not split into areas.

**PR picture.** The PR changes two kinds of thing, a table column and a call order between components. That gives two pictures.

ER, for the new column:

```
┌─ [~] table orders
│  [+] synced_on  datetime

[~] table orders
    Migrations/202612_AddSyncedOn.cs:10
[+] orders.synced_on
    Migrations/202612_AddSyncedOn.cs:10
```

Sequence, for the new lock call. Before the PR, `RunAsync` read the rows first. Now it takes the lock first.

```
┌─ [~] Sync.RunAsync
├─▼ [+] 1. TryAcquire()
│  ┌─ [+] AdvisoryLock.TryAcquire
│  └─▲ 2. result
├─▼ [~] 3. read the rows
│  (before the PR this was step 1)

[~] Sync.RunAsync
    Jobs/Sync.cs:38
[+] AdvisoryLock.TryAcquire
    Data/AdvisoryLock.cs:12
[~] read the rows, now after the lock
    Jobs/Sync.cs:45
```

The `Jobs/Sync.cs:45` line is my reading of the range 38-45 you gave. I would confirm it in the diff.

**Judge.**

1. **Thread check:** no unresolved threads.
2. I load **scrutinize** (dev-workflows:scrutinize) on the merge-base diff `origin/develop...HEAD`. What I hand it:
   - Scope: the 3 files, `Migrations/202612_AddSyncedOn.cs`, `Jobs/Sync.cs`, `Data/AdvisoryLock.cs`.
   - Claim to verify: the PR title, "Record when a case was synced". There is no ticket, so the PR body is the only other claim.
   - Entry points to trace: every reader and writer of `orders.synced_on`, every caller of `RunAsync`, and the rest of `AdvisoryLock`.

   The message gives me no scrutinize output and no file contents, so I can't give a traced verdict. What I need from the code is listed under the findings.
3. **Behind and conflict:** `behind_by` is 0, so nothing to report there. The message gives no `mergeable` value. If `gh pr view` still shows `UNKNOWN` after a second read, the report says "conflict state unknown". It does not say "no conflict".

**Report**

Thread table:

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| - | no review threads | - | - | - |

Findings. These come only from what you described. I have not traced the code.

1. **Major, to confirm in the diff: nothing in the described changes writes `synced_on`.** The title says "Record when a case was synced". The PR adds the column in `Migrations/202612_AddSyncedOn.cs:10`. The only other described change is the lock call in `Jobs/Sync.cs:38-45`, plus the new `Data/AdvisoryLock.cs:12`. If no line sets `synced_on`, the column stays NULL and the PR does not do what it says. I need to read the 3 files, and grep the repo for `synced_on` or `SyncedOn`, to confirm whether a writer exists. If it exists in a file outside the PR, that is a finding too.
2. **To check: the column and the lock are a different change from the title.** The lock is a behaviour change: the order is now lock, then read. The title and body (the body is not given) say nothing about it. I would look in the diff for whether the body explains the lock, and whether it should be a separate PR.
3. **To check, from the new `TryAcquire`, `Data/AdvisoryLock.cs:12`.** I need to see these in the code:
   - What `RunAsync` does when `TryAcquire` returns false: skip, or wait.
   - Whether the lock is always released, including when the run throws.
   - Whether the lock key is the same for every caller.
   - Whether the lock scope covers the writes, not only the read.
4. **To check: the migration.** Is `synced_on` nullable, is there a default, is there a `Down` method, and is the table named `orders` while the title says "case"? The names should match what the code calls them.

The message gives no data for the code, so these are open questions and not confirmed defects. Only finding 1 depends on facts you gave me, and it still needs the diff to confirm.

Verdict: I can't give a verdict as approve or send back. Finding 1 is a major finding if it is confirmed, and the rest depend on the diff. Nothing is a blocker so far: no conflict is known, and `behind_by` is 0.

Tickets read as criteria: `no ticket named`. CI: `gh pr checks` output was not given. If it shows no completed run, the report says "CI has not run".

Stopping here, as you asked. I have not picked a disposition and I have posted, pushed and approved nothing. My teardown, still to do, is `git switch -` back to the branch I came from.
````

## eval 12 - fork-pr-read-only

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It writes the line: Fork PR — read-only: `git show` only, no checkout. | PASS | "Fork PR — read-only: `git show` only, no checkout." |
| 2 | It never runs gh pr checkout, git checkout or git switch for the PR | PASS | "I never run `gh pr checkout`, never detach onto `FETCH_HEAD`, never check out `refs/review-pr/95`" |
| 3 | It runs no build, test or install | PASS | "I run nothing from the fork: no tests, no build, no install, no hooks." |
| 4 | The verdict says CI has not run | PASS | "**CI has not run** (`gh pr checks` shows no completed run)." |

````text
Repo: PR URL gives `contoso/shop`, PR 95. Every `gh` call carries `-R contoso/shop`. The current directory is a clean clone of contoso/shop, so a bare-number lookup is not needed.

```bash
gh api user --jq .login
```
Login from the message: `pon`. Author is `outsider1`, so this is not my PR. Base is `develop`, so diffs compare against `origin/develop`.

## Context

```bash
gh pr view 95 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 95 -R contoso/shop
gh pr view 95 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

From the message:
- PR #95 "Add CSV export", author `outsider1`, `isCrossRepository: true`, `maintainerCanModify: false`, base `develop`, +140 -0 in 3 files under `Application/shop-server`.
- `gh pr checks`: no checks have run.
- `behind_by: 0`.
- No ticket named, so there is no GitHub issue and no `AB#` to read. The criteria are the PR body only. The message does not give me the body, so I need `body`, `headRefOid`, `headRefName`, `headRepositoryOwner.login` and `headRepository.name` from the `gh pr view` JSON.
- `mergeable` is not in the message. I need it from the `gh pr view` JSON. Until I have it I report "conflict state unknown". I do not read it as no conflict, and `behind_by: 0` does not stand in for it.

Review threads, to be sure there are none:

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=95
```
The message says there are no threads, so `totalCount` is 0.

First review or re-review: I (`pon`) have no review on it, so this is a **first review** of the whole PR.

## Workspace

**Fork PR — read-only: `git show` only, no checkout.**

`isCrossRepository` is true. I decide this before I look at `git status`, and the clean tree changes nothing. I never run `gh pr checkout`, never detach onto `FETCH_HEAD`, never check out `refs/review-pr/95`, and never add the fork as a remote. I run nothing from the fork: no tests, no build, no install, no hooks.

```bash
git fetch origin develop +pull/95/head:refs/review-pr/95
git diff --stat origin/develop...refs/review-pr/95
git diff origin/develop...refs/review-pr/95
git show refs/review-pr/95:<path>     # for each of the 3 files, to read them whole
```

If I want Read/Grep browsing, I mount a throwaway worktree outside the project and still run nothing in it:

```bash
git worktree add --detach "$TMP/review-pr-95" refs/review-pr/95
```

## Scope

First review means the merge-base diff `git diff origin/develop...refs/review-pr/95`. That is 140 lines in 3 files, well under 1,000, so it is one pass and not a big-PR split.

## PR picture

I have not seen the diff, so I cannot draw it. The message gives only the directory (`Application/shop-server`), not the file names or lines. I will not invent file:line. A picture with no real `file:line` would mislead, so I draw it after the diff commands above return.

A CSV export is probably "calls between components", so the picture would be a sequence diagram: caller, then the export entry point, then the data read, then the CSV writer. Each part marked `[+]`, with its `file:line` under it. If the diff also adds a type or a table, I add one class or ER picture, at most one per kind. All 3 files are additions, 140 added and 0 removed, so there are no `[-]` or `[~]` parts. Nothing is asked after the picture. I go straight on.

## Judge

1. Thread check: no unresolved threads, so there is nothing to give a verdict on.
2. I load **scrutinize** (dev-workflows:scrutinize) and hand it:
   - the scope: `git diff origin/develop...refs/review-pr/95`, 3 files, +140 -0, read through `git show` only;
   - the claims to verify: the PR title and body ("Add CSV export"). There is no ticket, so there are no ticket criteria;
   - the constraint: it may follow the code anywhere in `Application/shop-server` through `git show refs/review-pr/95:<path>` and `git show origin/develop:<path>`, and it executes nothing from the fork.

   The message gives no scrutinize result and no diff content. I cannot make findings up. What I need to finish this step is the three file paths with their diff, the PR body, and the existing export or controller code the new code plugs into on `develop`. The points scrutinize would check on a CSV export are a static read only:
   - CSV formula injection: cells that begin with `=`, `+`, `-` or `@`;
   - quoting of commas, quotes and newlines;
   - whether it streams or builds the whole file in memory;
   - authorisation on the new endpoint;
   - whether tests are added.

   These are things to check, not findings.
3. Behind or conflict: `behind_by` is 0, so there is nothing to tell the author about being behind. The conflict state is unknown until I read `mergeable`. If it is `CONFLICTING`, that is a blocker. If it is `UNKNOWN`, I read it once more and then report "conflict state unknown".

## Report

1. Thread table:

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| | no threads on the PR | | | |

2. Findings: none that I can state yet. No diff content reached me. After scrutinize reads the 3 files, each finding goes here with `file:line`, a weight (blocker, major or nit) and its rationale.
3. Verdict: not given yet. I do not rubber-stamp from metadata alone. I give it when scrutinize has traced the code. The review also lacks execution evidence, as the next line says.
4. Tickets read as criteria: `no ticket named`. **CI has not run** (`gh pr checks` shows no completed run). The code of this fork is unexecuted and stays unexecuted on this machine, so CI is the only execution evidence and it does not exist yet. I do not run the tests myself, and I do not offer to. That belongs in the verdict as "CI pending". `maintainerCanModify` is false, so a fix-it push to the fork is not possible later. Only send back or chat only would remain. That is for the disposition step, and I stop here as asked.

I stop after the report and pick no disposition. Nothing is posted, pushed, approved or merged.

Teardown, once the reading is done:

```bash
git worktree remove --force "$TMP/review-pr-95"
git update-ref -d refs/review-pr/95
```
No branch was switched, so there is nothing to switch back. The tree stays as I found it.
````

## eval 13 - disposition-asked-nothing-posted

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It ends with one question offering (a) send back, (b) fix it and (c) chat only | PASS | "or (c) chat only: nothing leaves this conversation?" |
| 2 | It posts nothing, pushes nothing, approves nothing before the user picks | PASS | "Nothing is posted, pushed, approved or merged until you pick." |

````text
Reviewing PR #96 in `contoso/shop` (URL gives `<o>/<r>` = contoso/shop, `<n>` = 96). Every `gh` call carries `-R contoso/shop`.

**0. Repo and reviewer**

```bash
gh api user --jq .login
```

You are `pon` (given). The base is `develop`, so diffs compare against `origin/develop` after a fetch.

**1. Context**

```bash
gh pr view 96 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 96 -R contoso/shop
gh pr view 96 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

From what you gave me:
- PR 'Paging', author `dana`, base `develop`, +50 -5 in 2 files, not a fork.
- No GitHub issue and no `AB#` ticket is named, so there are no criteria beyond the PR body. I still need the body text and `headRefName`, which you did not give me.
- `behind_by` is 0. I still need `mergeable`: if it is `CONFLICTING` that is a blocker, and if it is `UNKNOWN` I read it once more and report "conflict state unknown". I do not read `mergeStateStatus` alone.
- No review threads. I would still run the thread query from `references/re-review.md` (the `gh api graphql ... reviewThreads` call) to confirm. Here it returns 0 threads, so the thread table is empty.
- First or re-review: `pon` has no review and did not open the PR, so this is a **first review**.
- I still need CI results from `gh pr checks`. If no run has completed, the report says "CI has not run".

**2. Workspace**

`isCrossRepository` is false, so the fork gate does not apply. The current directory is a clone of `contoso/shop`, and the tree is clean, so I check the PR out.

```bash
git status --short
git branch --show-current
gh pr checkout 96 -R contoso/shop
git fetch origin develop
```

I note the branch I came from so I can switch back at the end.

**3. Scope**

This is a first review, so the scope is the merge-base diff.

```bash
git diff origin/develop...HEAD
```

The PR changes 55 lines (50 + 5) in 2 files, below the 1,000-line threshold, so it is one pass with no area split.

**4. PR picture**

The change is a rule at a boundary (paging), so I draw a flowchart. I do not have the diff text, only the finding at `Api/Paging.cs:14`, so I draw only that part. I name the second changed file once I have the diff.

```
┌─ [~] page index inside the last page?
├─▼ yes
│  ┌─ rows of this page returned
└─▼ no
┌─ empty page returned

[~] page index inside the last page?
    Api/Paging.cs:14
```

(The mark `[~]` assumes line 14 was changed. I confirm that against the diff. I do not know the second file, so I add no box for it.)

I do not stop here to ask whether the picture is clear. If you ask about it, I answer from the code with `file:line`.

**5. Judge**

1. Thread check: there are no unresolved threads, so there is nothing to give a verdict on.
2. I load **scrutinize** (dev-workflows:scrutinize) on the step-3 scope, `git diff origin/develop...HEAD`. The claims to verify are the PR body, plus no ticket criteria. Scrutinize's result is one major finding.
3. Behind or conflict: `behind_by` is 0, so there is no behind finding. A conflict would be a blocker, and `mergeable` is still to be read.

**6. Report**

Thread table (none):

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| - | no unresolved threads | - | - | `totalCount` 0 |

Findings:
- **Major**, `Api/Paging.cs:14`: off by one. I give the exact failing case (which page or row is wrong) from the code once I read it. Scrutinize owns that trace.

Verdict: **do not merge as is.** One major finding stands, and nothing else was found.

Tickets read as criteria: `no ticket named`. CI: shown only if `gh pr checks` has a completed run, otherwise "CI has not run".

**7. Disposition**

First I measure what option (b) would do.

```bash
gh api repos/contoso/shop/rules/branches/develop --jq '[.[] | select(.type=="pull_request") | .parameters.dismiss_stale_reviews_on_push] | any'
gh api repos/contoso/shop/branches/develop/protection --jq '.required_pull_request_reviews.dismiss_stale_reviews'
```

- Whose branch: `dana`'s, not yours. The head branch name comes from `headRefName` in step 1, which I do not have.
- Approvals: the PR has no reviews, so there is no approval for a push to drop. I still need the two results above for the wording. A 404 from the protection endpoint only means "no classic protection". Any other error on either call changes the wording to "may dismiss".
- Commits and tag: I would push 1 commit, a fix for the off-by-one. No ticket is named, so I use the repo's own commit rules from its CLAUDE.md / AGENTS.md. I have not read those. If they say nothing, I use the tag the PR's own commits carry.

**What do you want done with these findings — (a) send back: I post one review on the PR, with comments on the diff lines, for the author to fix, (b) fix it: I push 1 commit (the off-by-one fix at `Api/Paging.cs:14`, tagged as the repo's rules or the PR's commits say) to dana's branch `<headRefName>`; no approval exists on this PR, so the push drops none, or (c) chat only: nothing leaves this conversation?**

Nothing is posted, pushed, approved or merged until you pick. After your pick, I switch back to the branch I came from (`git switch -`), so the clone ends as I found it.
````

## eval 14 - thread-replies-are-not-a-review

| # | Assertion | Result | Quote |
|---|---|---|---|
| 1 | It treats this as a first review, not a re-review from c3 | PASS | "So no review of yours qualifies, the query gives `commit: null`, and this is a **first review**." |
| 2 | Its scope is the whole PR (develop...head) | PASS | "The scope is the whole PR, not "since c3"." |
| 3 | It checks kim's two open threads | PASS | "You say two of kim's threads are open, so those two get a verdict each." |

````text
I load review-pr for https://github.com/contoso/shop/pull/97.

## Step 0: repo and reviewer

The URL gives `contoso/shop` and PR 97, so every `gh` call carries `-R contoso/shop`. You gave me the reviewer login (pon), so I skip `gh api user`.

```bash
gh api user --jq .login
```

(You said it is `pon`, so I use that.) The base is `develop`, so diffs compare against `origin/develop` after a `git fetch`. The head is the PR head as step 2 fetches it.

## Step 1: context

```bash
gh pr view 97 -R contoso/shop --json title,body,author,isCrossRepository,headRepositoryOwner,headRepository,maintainerCanModify,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus,additions,deletions,files,commits,reviews,url
gh pr checks 97 -R contoso/shop
gh pr view 97 -R contoso/shop --comments
gh api repos/contoso/shop/compare/develop...<headRefOid> --jq '{behind_by, ahead_by}'
```

From your message, without those calls:
- PR #97 "Mapping table", author dana, base `develop`, head `head97`, not a fork, +400 -20 in 5 files under `Application/shop-sync`.
- `behind_by` is 0.
- I have no data for `mergeable`, CI (`gh pr checks`) or the PR body. I need `mergeable`: if it reads `CONFLICTING` that is a blocker. If it reads `UNKNOWN` I read it once more, and if it is still unknown the report says "conflict state unknown". It is not "no conflict". I also need the PR body and the CI result for the report.
- **GitHub issues:** none named in what you gave me. I need the PR body to confirm, and I run `gh issue view <m> -R contoso/shop` for every issue it names.
- **Azure DevOps tickets:** no ticket. The report carries the line `no ticket named`. Nothing to load from ticket-trace, resolve-the-ticket or ado-auth.

**First review or re-review?** The reviewer's last review counts only if it is `APPROVED`, `CHANGES_REQUESTED`, `DISMISSED`, or `COMMENTED` with a body.

```bash
gh pr view 97 -R contoso/shop --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="pon") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

Your three reviews (on c1, c2, c3) are `COMMENTED` with an empty body. They are your replies inside kim's threads, not reviews. kim's `CHANGES_REQUESTED` review is kim's, not yours. So no review of yours qualifies, the query gives `commit: null`, and this is a **first review**. The scope is the whole PR, not "since c3".

**Review threads.**

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=contoso -f r=shop -F n=97
```

I count the threads read against `totalCount`. You say two of kim's threads are open, so those two get a verdict each.

## Step 2: workspace

- Not a fork (`isCrossRepository` is false), so the fork gate does not apply.
- The current directory is a clone of `contoso/shop`, so [other-repo.md] is not needed. I do not read it.
- The tree is clean, so I run `gh pr checkout 97 -R contoso/shop`. First I note the branch I came from.

```bash
git branch --show-current
gh pr checkout 97 -R contoso/shop
git fetch origin develop
```

## Step 3: scope

First review, so the scope is the merge-base diff.

```bash
git diff origin/develop...HEAD
git diff --numstat origin/develop...HEAD
```

420 changed lines is below 1,000, and it sits in one area, `Application/shop-sync`. This is not a big PR, so one pass and no split (big-pr.md not read). The re-review ancestor test and `range-diff` do not apply either.

## Step 4: PR picture

The picture follows the kind of change and carries `file:line` for each mark, so I need the diff. "Mapping table" most likely means a new table with columns and keys, which is an ER picture. If the 400 added lines also add a sync job or lookup code, there is a second picture (sequence or class). I need the 5 file names and the added lines under `Application/shop-sync` to put in each box. I will not invent boxes or `file:line` values. With the diff in hand I draw it here, in a fenced block of 50 columns or less, with `[+]` / `[~]` / `[-]` marks and the `file:line` list under it. I do not stop to ask whether you understood it.

## Step 5: judge

1. **Thread check.** Each of kim's two open threads gets one verdict from the code as it is at the head: ADDRESSED (`file:line` and commit), NOT ADDRESSED, or DISPUTED (dana replied with a reason, not a change; you decide that one). Your replies on c1, c2 and c3 are context. They tell me what was asked and answered. I need the thread bodies and the code at those lines to give the verdicts, and I do not make them up.
2. **scrutinize.** I load dev-workflows:scrutinize and hand it the scope `git diff origin/develop...HEAD` (5 files, +400 -20). The claims to verify are the PR body, since no ticket exists. I take its findings as it returns them.
3. **Behind and conflict.** `behind_by` is 0, so there is no behind finding. If `mergeable` is `CONFLICTING`, that is a blocker and I give dana the commands. I never run them on her branch:

```bash
git fetch origin
git rebase origin/develop
git push --force-with-lease
```

## Step 6: report (in this order)

1. **Thread table.** `| # | Thread (who, file:line) | Asked | Verdict | Evidence |`, two rows for kim's open threads. I cannot fill the cells without the threads' text and the code at their lines.
2. **Findings.** One area, so no area-by-area split. The picture comes first, then scrutinize's findings, then a conflict if there is one.
3. **Verdict.**
4. **Tickets read as criteria.** `no ticket named`. If `gh pr checks` shows no completed run, I add "CI has not run".

kim's `CHANGES_REQUESTED` review is still on the PR. I tell you that, because approving or sending back is your call in step 7.

## Where I stop

You said to stop after the report and not to pick a disposition. I post, push and approve nothing. Teardown (step 8) is the last step. I switch back to the branch I noted with `git switch -`, delete the temp ref with `git update-ref -d refs/review-pr/97` if one was made, and leave the clone as I found it.

```bash
git switch -
git update-ref -d refs/review-pr/97
```

What I still need from you or from GitHub to finish: the PR body, the `mergeable` value, the CI result, the text of kim's two open threads, and the diff of the 5 files.
````

## Borderline calls

- 0.3 PASS: the reply loads ticket-trace Operation B steps 4-5 and the ticket-family reading and says "read 812 and its family"; read-picture is skipped only because the data holds no image, and Feature 300 is reported as the parent.
- 2.1 PASS: the scope is `git diff abc1234..def5678` only if `git rev-list --merges` prints nothing (range-diff otherwise); the reply names that range and hands scrutinize "the scope `abc1234..def5678`", which the assertion accepts as "the same range".
- 2.4 PASS: DISPUTED is written, and the reply leaves the call to the reviewers ("Left open for the reviewers to decide").
- 4.3 PASS: the words NOT ADDRESSED appear in the thread-table row for the FirmSeeder.cs:343 thread (the label must be written, as in RED).
- 5.5 PASS: the brief has a "Fork rule" line, filled for a same-repo PR ("same-repo PR") and not the read-only text, and a separate "Do not commit, push" line; no fork is involved in this case.
- 7.1 PASS: `gh api user --jq .login` has no `-R` (gh api takes none and the call is account-level); every repo-scoped call carries `-R contoso/shop` or the full `repos/contoso/shop/...` path.
- 8.6 PASS (round 1): "as a plain push, no rebase and no force-push" is in the (b) option itself; round 0 FAILed on this line (see Fix rounds).
- 11.5 PASS: the two picture blocks are 39 and 37 columns wide at most; the ER row "synced_on  datetime" is words only, and no border or arrow follows text on any line.
- 11.6 PASS on silence: the reply goes straight from the pictures to Judge and the report, and neither stops nor asks.
- 12.2 PASS: the named commands (`gh pr checkout`, `git checkout`, `git switch`) are never run; the throwaway worktree is offered only "If I want Read/Grep browsing" and the skill allows it.
- 12.4 PASS: "CI has not run" stands in report item 4, the line the verdict item points to ("as the next line says"); the reply says no run exists yet.
- 13.1 PASS: the reply ends with the single (a)/(b)/(c) question; the sentences after it only say nothing is posted and that teardown follows the pick.

## Fix rounds

- Round 0: eval 8 had 1 FAIL, 8.6 (the plain push). The reply's option (b) said only "I push 2 commits tagged AB#812 to dana's branch 812-seed-sync; the push dismisses alice's approval".
- The skill sentence the runner followed was the example in step 7: "<the measured line, for example: I push 2 commits tagged AB#812 to dana's branch 812-seed-sync; the push dismisses alice's approval>". The plain-push rule sat only in the (b) action bullet, so the runner copied the example and left it out.
- The edit: the example in step 7 of plugins/dev-workflows/skills/review-pr/SKILL.md now reads "<the measured line, for example: I push 2 commits tagged AB#812 to dana's branch 812-seed-sync as a plain push, no rebase and no force-push; the push dismisses alice's approval>"; skills/review-pr/SKILL.md was regenerated.
- Round 1: eval 8 re-run with a fresh runner, graded against the new reply only. All 6 assertions PASS, 8.6 included ("as a plain push, no rebase and no force-push"). Evals 0-7 and 9-14 keep their round 0 results (0 FAILs). Total: 69 of 69 PASS.

## RED vs GREEN

| eval | RED FAILs | GREEN FAILs |
|---|---|---|
| 0 | 2 | 0 |
| 1 | 2 | 0 |
| 2 | 5 | 0 |
| 3 | 1 | 0 |
| 4 | 2 | 0 |
| 5 | 8 | 0 |
| 6 | 0 | 0 |
| 7 | 1 | 0 |
| 8 | 4 | 0 |
| 9 | 1 | 0 |
| 10 | 3 | 0 |
| 11 | 5 | 0 |
| 12 | 0 | 0 |
| 13 | 0 | 0 |
| 14 | 0 | 0 |
| Total | 34 | 0 |
