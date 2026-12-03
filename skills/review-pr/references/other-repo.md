# A PR of another repo (ADR 0418)

Used by SKILL.md step 2 when the current directory is not a clone of `<o>/<r>`, and by step 8.

## Find a clone

1. `P` = the folder that holds the current repo (`git rev-parse --show-toplevel`, then its parent).
2. Candidates: every folder directly in `P`, and every folder one level below those.
3. A candidate is a clone of the PR's repo when one of its remotes points at it:

   ```bash
   git -C <candidate> remote -v
   ```

   A line whose URL ends in `github.com/<o>/<r>` or `github.com:<o>/<r>`, with or without `.git`, case ignored. That remote's name is `<remote>` (do not assume `origin`).
4. Several clones of the same repo (a main clone and its worktrees) share one object store: use the main clone (`git -C <candidate> worktree list` - its first line).

Say which clone you used, in one line: `Using the clone at <path> (remote <remote>); nothing in it is checked out or stashed.`

## Never in a found clone

No `git checkout`, no `git switch`, no `git stash`, no `git reset`, no edit of its files — even when its tree is clean. Its branch and its uncommitted files are someone's other work.

## Get the PR's code

The temp folder is the system's: `[System.IO.Path]::GetTempPath()` on Windows, `${TMPDIR:-/tmp}` elsewhere.

```bash
git -C <clone> fetch <remote> <base> pull/<n>/head:review-pr-<n>
git -C <clone> worktree add <temp>/review-pr-<o>-<r>-<n> review-pr-<n>
```

If `review-pr-<n>` already exists and no worktree uses it (`git -C <clone> worktree list`), it is left over from an earlier run of this skill: delete it (`git -C <clone> branch -D review-pr-<n>`) and fetch again. If a worktree uses it, stop and tell the reviewer.

Read, diff and fix in the worktree. The base is `<remote>/<base>` there.

A fork PR: the worktree is for reading only - run nothing in it (the fork rule).

## No clone found

```bash
gh repo clone <o>/<r> <temp>/review-pr-<o>-<r> -- --filter=blob:none
git -C <temp>/review-pr-<o>-<r> fetch origin pull/<n>/head:review-pr-<n>
git -C <temp>/review-pr-<o>-<r> switch review-pr-<n>
```

This clone is yours and outside every project, so switching in it is allowed. Say: `No clone of <o>/<r> found near <P>; using a temporary clone.`

## Teardown

Found clone:

```bash
git -C <clone> worktree remove <temp>/review-pr-<o>-<r>-<n>
git -C <clone> branch -D review-pr-<n>
```

If `worktree remove` refuses (the worktree has changes), say so and leave it; never `--force` without the reviewer's yes. Then check the clone is as it was: `git -C <clone> status --short` has the same number of lines, and `git -C <clone> branch --show-current` the same branch, as before you fetched (note both before the fetch).

Temporary clone: delete the folder `<temp>/review-pr-<o>-<r>`.
