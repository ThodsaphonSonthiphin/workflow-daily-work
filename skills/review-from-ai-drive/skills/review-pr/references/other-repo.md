# A PR of another repo (ADR 0418)

Used by SKILL.md step 2 when the current directory is not a clone of `<o>/<r>`, and by step 8.
Run the commands in a POSIX shell (Git Bash on Windows) and quote any path that holds a space.

## Find a clone

1. `P` = the folder that holds the current repo's main clone: the first line of
   `git worktree list --porcelain` is `worktree <path>`, and `P` is that path's parent. Outside any
   repo, `P` is the current directory.
2. Candidates: every folder directly in `P`, and every folder one level below those.
3. A candidate is a clone of the PR's repo when one of its remotes points at it:

   ```bash
   git -C <candidate> remote -v
   ```

   A line whose URL ends in `github.com/<o>/<r>` or `github.com:<o>/<r>`, with or without `.git`, case ignored. That remote's name is `<remote>` (do not assume `origin`).
4. Several clones of the same repo (a main clone and its worktrees) share one object store: use the main clone (`git -C <candidate> worktree list` - its first line).

Say which clone you used, in one line: `Using the clone at <path> (remote <remote>); I check nothing out and stash nothing in it.`

## Never in a found clone

No `git checkout`, no `git switch`, no `git stash`, no `git reset`, no new branch, no edit of its files — even when its tree is clean. Its branches and its uncommitted files are someone's other work.

## Get the PR's code

First, before any fetch, save the clone's state as text: the output of `git -C <clone> status --short` and of `git -C <clone> branch --show-current`. Teardown compares with it.

`<temp>` and `<no-hooks>` are as SKILL.md step 0 defines them.

```bash
git -C <clone> fetch <remote> <base> +pull/<n>/head:refs/review-pr/<n>
git -C <clone> worktree add --detach "<temp>/review-pr-<o>-<r>-<n>" refs/review-pr/<n>
```

**A fork PR:** run that `worktree add` with hooks off, `git -C <clone> -c core.hooksPath=<no-hooks> worktree add --detach ...`: it would run the clone's `post-checkout` hook inside the fork's files, and you do not know which hooks someone else's clone has.

The PR head goes to `refs/review-pr/<n>`, never to a branch: it can neither overwrite nor delete anyone's branch, and the `+` lets a later run replace it after a force-push.

If `<temp>/review-pr-<o>-<r>-<n>` is already a worktree of the clone, it is left over from an earlier run of this skill. When `git -C <clone> worktree list` marks it `prunable` (its folder is gone), run `git -C <clone> worktree prune`. When its folder is there with no changes (`git -C <that folder> status --short` prints nothing), remove it (`git -C <clone> worktree remove <that folder>`). With changes, stop and tell the reviewer.

Read, diff and fix in the worktree. There `<head>` is `refs/review-pr/<n>` and the base is `<remote>/<base>`. A fix (step 7, option (b)) commits on the worktree's detached head and pushes `HEAD:<headRefName>`.

A fork PR: the worktree is for reading only - run nothing in it (the fork rule); a fix (step 7, option (b)) commits and pushes with hooks off, as SKILL.md step 7 says.

## No clone found

```bash
gh repo clone <o>/<r> "<temp>/review-pr-<o>-<r>-<n>" -- --filter=blob:none
git -C "<temp>/review-pr-<o>-<r>-<n>" fetch origin +pull/<n>/head:refs/review-pr/<n>
git -C "<temp>/review-pr-<o>-<r>-<n>" switch --detach refs/review-pr/<n>
```

If `<temp>/review-pr-<o>-<r>-<n>` already exists, it is left over from an earlier run of this skill. When both `git -C <that folder> status --short` and `git -C <that folder> log --oneline refs/review-pr/<n>..HEAD` print nothing, delete the folder, then clone. Otherwise (changes, commits not yet pushed, or an error), stop and tell the reviewer.

This clone is yours and outside every project, so switching in it is allowed; `<remote>` is `origin`. A fork PR: run the `switch` with hooks off, `git -C "<temp>/review-pr-<o>-<r>-<n>" -c core.hooksPath=<no-hooks> switch --detach refs/review-pr/<n>`, and run nothing (the fork rule). Say: `No clone of <o>/<r> found near <P>; using a temporary clone.`

## Teardown

Found clone:

```bash
git -C <clone> worktree remove "<temp>/review-pr-<o>-<r>-<n>"
git -C <clone> update-ref -d refs/review-pr/<n>
```

If `worktree remove` refuses (the worktree has changes), say so and leave it; never `--force` without the reviewer's yes. Then check the clone is as it was: `git -C <clone> status --short` and `git -C <clone> branch --show-current` print the same text you saved before the fetch. If not, say what differs.

Temporary clone: delete the folder `<temp>/review-pr-<o>-<r>-<n>`.
