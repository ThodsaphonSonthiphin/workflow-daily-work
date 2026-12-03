# Re-review and the thread check (ADR 0416)

Used by SKILL.md steps 1, 3 and 5.

## Is it a re-review?

```bash
gh pr view <n> -R <o>/<r> --json author,reviews --jq '.author.login as $a | [.reviews[] | select(.author.login=="<me>") | select(.state=="APPROVED" or .state=="CHANGES_REQUESTED" or (.state=="COMMENTED" and (.body|length)>0))] | sort_by(.submittedAt) | last | {author:$a, commit:.commit.oid, state:.state, at:.submittedAt}'
```

- `commit` is null, or `author` is `<me>` → **first review** (the whole PR).
- Otherwise → **re-review** from `commit` (call it `<last>`).

A `COMMENTED` review with an empty body is how GitHub stores a reply inside a thread; it is not a review (measured 2026-12-03 on a client repository (shown here as `contoso/shop`), PR #64: four such reviews, one per reply).

## The re-review scope

```bash
git fetch <remote> <last>
git merge-base --is-ancestor <last> <head>
```

- `<last>` equals `<head>` → nothing changed since your last review: say so, skip scrutinize, and run only the thread check.
- Exit 0 → scope = `git diff <last>..<head>`; lines in scope = `git diff --shortstat <last>..<head>`.
- Exit 1 → the branch was rebased or force-pushed since `<last>`. Say so, then compare the PR's own commits before and after:

  ```bash
  git range-diff $(git merge-base <remote>/<base> <last>)..<last> $(git merge-base <remote>/<base> <head>)..<head>
  ```

- The fetch fails, or `range-diff` cannot be read → review the whole PR and say why in one line.

scrutinize's rule holds: the scope is the entry point; the trace may follow the code anywhere.

## The thread check

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){nodes{id isResolved isOutdated path line originalLine comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}' -F o=<o> -F r=<r> -F n=<n>
```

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
