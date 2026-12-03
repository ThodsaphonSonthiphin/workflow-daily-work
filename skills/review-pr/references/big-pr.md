# Big PRs: areas reviewed in parallel (ADR 0417)

Used by SKILL.md steps 3, 5 and 6.

## When to split

Both must hold for the step-3 scope:

1. more than **1,000** changed lines (additions plus deletions: the PR's `additions` + `deletions` for a first review, `git diff --shortstat` of the scope for a re-review);
2. more than one **area**.

Otherwise: one scrutinize pass, as SKILL.md step 5 says.

## Areas

1. **Key of a file:** its first folder; but when that folder holds two or more changed project folders (for example `Application/` or `src/`), its first two folders. A file at the root is in `root`.
2. **Tests join their code:** a key whose last name ends in `.Tests`, `.Test`, `.UnitTests`, `.IntegrationTests`, `-tests`, `_tests` or ` Tests`, and which names another key once that ending is removed, joins that key's area. scrutinize asks whether the tests can fail; that needs the code and its tests together.
3. **At most five:** while there are more than 5 areas, merge the two with the fewest changed lines.

Worked example, measured 2026-12-03 on a client repository (shown here as `contoso/shop`), PR #64 (+26,637 -27, 100 files):

| Key | Files | Lines | Area |
|---|---|---|---|
| `Application/shop-server` | 3 | 16,422 | 1 |
| `Application/shop-sync` | 42 | 2,772 | 2 |
| `Application/shop-sync.Tests` | 46 | 6,840 | 2 (tests join) |
| `scripts` | 5 | 539 | 3 |
| `Application/shop-data` | 2 | 18 | 4 |
| `Application/shop-data.Tests` | 1 | 39 | 4 (tests join) |
| `.github` | 1 | 34 | 5 |

Five areas: no merge needed. `Application/` holds several changed projects, so its keys take two folders; `scripts/` holds one (`sync`), so its key is `scripts`.

## One subagent per area

Dispatch the areas' subagents at the same time through your harness's own mechanism. On a harness with no subagents, run the areas one after another in this session, each as its own scrutinize pass. Each subagent gets this brief:

```text
Load the scrutinize skill through your harness's mechanism and review one area of a pull request.

PR: <o>/<r>#<n> - <title>. Workspace: <path of the worktree or clone from review-pr step 2>.
Area: <area name> - files: <list>.
Entry point: git diff <scope> -- <the area's paths>
Claims to verify for this area: <the PR body's claims and the ticket criteria that touch this area>.
The diff is the entry point, not the boundary: follow the code anywhere it leads.

Rules:
- Fork rule: <"this is a fork PR: read its code, never run it - no build, no test, no install" | "same-repo PR">.
- Do not commit, push, post to GitHub or change any file.
- Report in scrutinize's own shape (blocker / major / nit), every finding with file:line.
- Also list every type, function, table, endpoint or setting this area's diff changes that code outside the area uses, with the file:line of each use.
```

Use the human-facing `scrutinize`, not `scrutinize-dispatch`: review-pr shows the findings to a person; it does not gate on `Critical` / `Important`.

## Merge

1. Collect each area's findings.
2. Drop duplicates: same root cause at the same `file:line` is one finding; keep the stronger weight and name every area that found it.
3. **Seam check, by review-pr itself:** from the subagents' lists, every changed interface used by more than one area is a seam. Trace each seam across its areas (callers, types, serialisation, tables) and report seam findings under their own heading.
4. **Verdict:** the worst of the areas' verdicts and the seam check's.

In the report (SKILL.md step 6): the overview picture was shown in step 4; here each area comes with its own picture (references/pr-picture.md) and then its findings, then the seam findings.
