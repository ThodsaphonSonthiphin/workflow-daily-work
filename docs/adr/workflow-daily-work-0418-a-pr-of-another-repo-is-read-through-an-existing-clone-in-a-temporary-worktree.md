# A PR of another repo is read through an existing local clone, in a temporary worktree that touches none of its work

```mermaid
flowchart TD
    Q{"review-pr is run outside a clone of the<br/>PR's repo (shop PR #62, run from<br/>agent). where does<br/>the code come from?"} -->|chosen| A["find a local clone with a remote that is the PR's repo;<br/>fetch the PR head to a temporary ref and add a<br/>worktree in temp, outside every project; its branch<br/>and uncommitted files are never touched. None found:<br/>a blobless clone in temp. Both removed at the end"]
    Q -->|rejected| B["a fresh clone in temp every time: the most<br/>isolated, but slower every review (146 MB repo)<br/>and fetched again each time"]
    Q -->|rejected| C["ask the reviewer for the path every time:<br/>clearest, but it stops the review for an<br/>answer - against ADR 0415"]
```

- **Status:** accepted
- **Date:** 2026-12-03

Ruled 2026-12-03 by the user, on Claude's recommendation ("ใช้ clone ที่มีอยู่แล้ว").

The PR's repo comes from its URL, and every `gh pr` and `gh issue` call carries `-R <owner>/<repo>` (a `gh api` call that reads the repo names it in its path); a bare PR
number is read against the current directory's GitHub remote, and only where there is none does
review-pr ask once for the PR's URL. When the current directory is not a clone of that repo,
review-pr looks for one: the folder that holds the current repo and one level below it, plus
every worktree of a clone it finds. Measured 2026-12-03 on a client repository (shown here as `contoso/shop`): from
`C:\Repo\work\agent` this finds `C:\Repo\work\shop`, whose four
worktrees (`shop-811/-813/-814/-816`) share its objects; the main clone has 92 uncommitted
files on `815-sync-program`.

In a clone found this way review-pr never checks out and never stashes, even when the tree is
clean, because that tree holds someone's other work. It fetches the PR head to a temporary ref
and adds a worktree for it in the system temp folder, says which clone it used, and at teardown
removes the worktree and deletes the ref. If no clone is found it makes a blobless clone in temp
(`gh repo clone <owner>/<repo> <temp> -- --filter=blob:none`) and deletes it at teardown. The
fork rule is unchanged: a fork's code is read in that worktree and never run.

**Amendment (2026-12-03, final review).** For a fork PR, every git command in a found clone or the
temporary clone that can fire a hook (`worktree add`, `switch`, commit, push) runs with hooks off,
`git -c core.hooksPath=<an empty temp folder>`: `worktree add` runs the clone's `post-checkout` hook
inside the fork's files (measured 2026-12-03, git 2.56.0.windows.4, scratch repo: `git worktree add
--detach <wt> refs/review-pr/1` ran `.git/hooks/post-checkout` with `<wt>` as its working folder; the
same command with `-c core.hooksPath=<empty folder>` ran no hook), and someone else's clone may hold
hooks nobody reviewed. The temporary clone is named per PR (`review-pr-<owner>-<repo>-<n>`), and a leftover one is
deleted only when it holds no changes and no commit that was not pushed; otherwise review-pr stops
and tells the reviewer. In every repo, current or found, the PR head is fetched into
`refs/review-pr/<n>` and never into a branch, so the fetch can neither overwrite nor delete anyone's
branch; worktrees on it are `--detach`, and teardown deletes it with `git update-ref -d`.
