# Re-review and the thread check (ADR 0416)

Used by SKILL.md steps 1, 3 and 5. Run the commands in a POSIX shell (Git Bash on Windows): the jq
filters hold double quotes, which Windows PowerShell 5.1 drops. `<remote>`, `<head>` and
`<reviewer>` are as SKILL.md step 0 defines them.

## Is it a re-review?

```bash
gh pr view <n> -R <o>/<r> --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="<reviewer>") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or .state=="DISMISSED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

- `commit` is null, or `author` is `<reviewer>` → **first review** (the whole PR).
- Otherwise → **re-review** from `commit` (call it `<last>`).

A `COMMENTED` review with an empty body is how GitHub stores a reply inside a thread; it is not a review (measured 2026-12-03 on a client repository (shown here as `contoso/shop`), PR #64: four such reviews, one per reply).

A `DISMISSED` review keeps its commit and counts: a ruleset with `dismiss_stale_reviews_on_push` turns the reviewer's approval into `DISMISSED` at the author's next push, and the re-review starts from it.

## The re-review scope

```bash
git fetch <remote> <base> <last>
git merge-base --is-ancestor <last> <head>
git rev-list --merges <last>..<head>
```

Fetch `<base>` with `<last>`: a stale `<remote>/<base>` would make the PR's commits look like more than they are.

- `<last>` equals `<head>` → nothing changed since your last review: say so, skip scrutinize, and run only the thread check and the Criteria table.
- Exit 0 and `rev-list --merges` prints nothing → scope = `git diff <last>..<head>`; lines per file for the split test = `git diff --numstat <last>..<head>`.
- Exit 1 (the branch was rebased or force-pushed since `<last>`), or `rev-list --merges` prints a commit (the base was merged into the branch, for example by GitHub's "Update branch") → a plain diff would also carry the base's own changes. Say which of the two it is, then compare the PR's own commits before and after:

  ```bash
  git range-diff $(git merge-base <remote>/<base> <last>)..<last> $(git merge-base <remote>/<base> <head>)..<head>
  ```

  Scrutinize's scope is the commits the range-diff marks `!` (changed) and `>` (new), each read with `git show <commit>`. Lines per file for the split test = the whole PR, `git diff --numstat <remote>/<base>...<head>`.
- The fetch fails, or `range-diff` cannot be read → review the whole PR and say why in one line.

scrutinize's rule holds: the scope is the entry point; the trace may follow the code anywhere.

The scope is for new problems only. The [Criteria table](criteria-table.md) is made again in full: every row, against the newest code, also the rows that passed last time (D-069).

## The thread check

```bash
gh api graphql --paginate -f query='query($o:String!,$r:String!,$n:Int!,$endCursor:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$endCursor){totalCount pageInfo{hasNextPage endCursor} nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -f o=<o> -f r=<r> -F n=<n>
```

Count the threads read: when the count is not `totalCount`, say how many were not checked.

For every thread with `isResolved: false`, whoever opened it (the first comment's author), give one verdict from the code as it is at the head:

| Verdict | When | Evidence to cite |
|---|---|---|
| ADDRESSED | the code at that place now does what the thread asked | `file:line` now, and the commit that changed it |
| NOT ADDRESSED | it does not, and nobody answered with a reason | `file:line` now |
| DISPUTED | the PR's author replied with a reason instead of a change | the reply, quoted short; the reviewer decides, review-pr does not |

`isOutdated: true` only says the line moved or changed; judge it from the code now (`originalLine` and the thread's comments say what was asked).

Report it as the first table of step 6:

| # | Thread (who, file:line) | Asked | Verdict | Evidence |
|---|---|---|---|---|
| 1 | pon, `Jobs/Sync.cs:41` | take the lock before the read | ADDRESSED | `Jobs/Sync.cs:38`, commit `c3c3c3c` |

Keep each thread's `id` and its first comment's `databaseId`: send back (references/send-back.md) replies and resolves by them.
