# Big PRs: areas reviewed in parallel (ADR 0417)

Used by SKILL.md steps 3, 4, 5 and 6.

## When to split

Both must hold for the step-3 scope:

1. more than **1,000** changed lines (additions plus deletions);
2. more than one **area**.

Otherwise: one scrutinize pass, as SKILL.md step 5 says.

**Lines per file** come from `--numstat` (added plus deleted; a binary file, shown as `-`, counts 0):

- first review: `git diff --numstat <remote>/<base>...<head>`;
- re-review: the command [re-review.md](re-review.md) gives for its case — the scope's own lines, or the whole PR when the branch was rebased or the base was merged in.

The changed lines of the scope are the sum over its files.

## Areas

1. **Key of a file:** its first folder; but when that folder holds two or more changed project folders (for example `Application/` or `src/`), its first two folders. A first folder named `tests` or `test` always keys by its first two folders (`tests/shop-sync`), so rule 2 can join it to its code. A file directly in such a folder (`Application/README.md`, `tests/conftest.py`) takes that folder as its key (`Application`, `tests`). A file at the root is in `root`.
2. **Tests join their code:** a key whose last name ends in `.Tests`, `.Test`, `.UnitTests`, `.IntegrationTests`, `-tests`, `_tests` or ` Tests`, and which names another key once that ending is removed, joins that key's area. A key under a `tests/` or `test/` folder (`tests/shop-sync`) whose last name is another key's last name joins that key's area too. A test key that names no other key joins the area of the only key that is not a test key, when there is exactly one such key; other test keys stay areas of their own. scrutinize asks whether the tests can fail; that needs the code and its tests together.
3. **At most five:** while there are more than 5 areas, merge the two with the fewest changed lines; on a tie, the two whose first keys sort first. A merged area is named by its keys joined with ` + `.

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
Head: <head ref> at <headRefOid>. Read any file at the head with: git show <head ref>:<path>
Area: <area name> - files: <list>.
Entry point: <git diff <scope> -- <the area's paths> | on a rebased or merged re-review: git show <commit> -- <the area's paths>, for each commit the range-diff shows as changed or new>
Context: <on a rebased or merged re-review, the range-diff output; otherwise none>
Claims to verify for this area: <the PR body's claims and the ticket criteria that touch this area>.
The diff is the entry point, not the boundary: follow the code anywhere it leads.

Rules:
- Fork rule: <"this is a fork PR: read its code with git show or in the workspace, never check it out (not even detached) and never run it - no build, no test, no install, no git hooks" | "same-repo PR">.
- Do not commit, push, post to GitHub or change any file.
- Do not dispatch subagents. Nobody will answer a question: decide, and say what you assumed.
- Report in scrutinize's own shape (blocker / major / nit), every finding with file:line.
- For each ticket criterion above: say what this area does for it, with file:line, and the test that covers it.
- Also list every type, function, table, endpoint or setting this area's diff changes that code outside the area uses, with the file:line of each use.
```

Use the human-facing `scrutinize`, not `scrutinize-dispatch`: review-pr shows the findings to a person; it does not gate on `Critical` / `Important`.

## Merge

1. Collect each area's findings.
2. Drop duplicates: same root cause at the same `file:line` is one finding; keep the stronger weight and name every area that found it.
3. **Seam check, by review-pr itself:** from the subagents' lists, every changed interface used by more than one area is a seam. Trace each seam across its areas (callers, types, serialisation, tables), check every claim or ticket criterion that touches no single area, and report seam findings under their own heading.
4. **One Criteria table for the whole PR** ([criteria-table.md](criteria-table.md)), made by review-pr itself from the areas' answers and the seam check. What a subagent opened or ran counts as evidence. A criterion that no area answered is yours to check.
5. **Verdict:** the worst of the areas' verdicts, the seam check's, and the behind-or-conflict finding's (SKILL.md step 1, item 5).

In step 4 the overview picture shows the areas and only the seams the diff itself shows (a changed part in one area that another area's changed lines use); the seam check finds the rest. In the report (SKILL.md step 6), each area comes with its own picture ([pr-picture.md](pr-picture.md)) and then its findings, then the seam findings.
