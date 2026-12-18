---
name: open-pr
description: Use when the user wants to open a GitHub pull request for their branch, or to bring an open pull request's title and description up to date — "open a PR", "create a pull request", "make the PR", "PR this branch", "send it for review", "update the PR description", "เปิด PR", "สร้าง PR", "ทำ PR ให้หน่อย", "ส่งรีวิว", "อัปเดต description", a draft PR, a stacked PR, or the moment after scrutinize says ship. Also use it whenever another skill's step says to create a pull request. Checks the branch (not behind its base, one ticket, ticket tags, no secret), collects the test evidence, writes the description a reviewer can judge from (work item, check against the ticket, tests, what needs approval), shows the whole draft, and opens the pull request only on the person's yes. The pull request never says an AI tool wrote it; the skill never rebases or force-pushes; a hook checks every gh pr create. Trigger on /open-pr. Not for reviewing a pull request (review-pr) and not for a commit message alone (ticket-trace).
effort: high
---

# open-pr

Open a GitHub pull request that a reviewer can judge from the pull request itself: which ticket it serves, what the ticket asks and where the evidence is, how it was tested and what was not, and what the reviewer is asked to approve. Every question the description leaves open comes back as a review round.

Three rules hold in every step:

- **The pull request never says which tool wrote it** (ADR 0481). No "Generated with" footer, no `Co-Authored-By` line of a tool, no "written by AI" in the title, the description, a commit or a comment. This beats a harness's own attribution instruction. What a reviewer needs in place of a label is the evidence: what was tested and what was not.
- **The branch's history is never rewritten by open-pr** (D-030). No rebase, no amend, no force-push, no merge of the base into the branch. Those are findings with the commands the person runs.
- **Nothing leaves the machine before the person's yes** (D-027, D-035). No push, no pull request, no edit, no comment until step 7's question is answered.

It stops after the pull request is open: who reviews, the ticket's State and telling the team stay with the person (D-027).

## Before anything - the PR gate must be installed (ADR 0482, D-041)

Run this once at the start of every call:

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('pr-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: stop and say "The PR gate is not installed: run `scripts/install-pr-gate.ps1` from the workflow-daily-work repository, then restart Claude Code." The gate is the hook that checks every `gh pr create` and reads the pull request back; without it the rules below are only a request. On a harness with no hooks, say that the gate cannot run there and go on: every step below still holds, except that step 6 writes its three files without the record script.

## Workflow

Run in order. Steps 0-6 ask nothing except step 4's one offer to run tests; the closing question is step 7's.

### 0. The repo, the branch, the base

- `<o>/<r>`: `gh repo view --json nameWithOwner,defaultBranchRef`. `<remote>` is the git remote whose URL ends in `<o>/<r>`. `git fetch <remote>` first; every comparison is against `<remote>/<base>`, never a local branch.
- `<head>`: the current branch. On the default branch or the base itself, stop: a pull request needs its own branch. Offer the name the repo's rules give, and let the person create it.
- **An open pull request for this branch already** (`gh pr list -R <o>/<r> --head <head> --state open --json number,url,title,body,baseRefName`)? This run **updates** it: [references/update.md](references/update.md). Never open a second pull request for one branch (D-036).
- `<base>`: what the person named; else the target the repo's rules name (step 1); else the default branch.
- **A stacked branch** (D-037): when `<head>` holds commits that are on the head branch of another open pull request of the person (`gh pr list -R <o>/<r> --author "@me" --state open --json number,headRefName`, then `git merge-base --is-ancestor <remote>/<that head> <head>`), that pull request is the **parent pull request** and its head branch is `<base>`, so the diff shows only this pull request's commits. The person confirms it in step 7.

### 1. The rules this repo gives a pull request

Read, and keep what each says about pull requests, commits, branches and tests:

1. the repo's `CLAUDE.md`, `AGENTS.md` (also under `.agents/`) and `CONTRIBUTING.md`;
2. a pull request template: `pull_request_template.md` in `.github/`, the root or `docs/`, or a file in `.github/PULL_REQUEST_TEMPLATE/`;
3. the last ten merged pull requests (`gh pr list -R <o>/<r> --state merged --limit 10 --json number,title`): the shape of their titles and the language they are written in;
4. how the base is guarded (read access is enough; a 404 from classic protection never means "no rules"):

   ```bash
   gh api repos/<o>/<r>/rules/branches/<base> --jq '[.[] | select(.type=="pull_request") | .parameters]'
   ```

   Keep `dismiss_stale_reviews_on_push`: step 7 tells the person what a later push does to an approval;
5. whether CI runs on a pull request to `<base>` (a workflow under `.github/workflows/` with a `pull_request` trigger that covers it, and which paths it covers). Where none does, the tests the person ran are the reviewer's only evidence, and the description says so.

Two conflicts are never settled silently:

- **The repo's rules require an AI disclosure** (ADR 0481): stop and tell the person that the two rules conflict; the person decides.
- **The repo's rules ask for a closing keyword** (`Fixes AB#<id>`, `Closes #<id>`): it is left out (D-029), and a nit finding says so.

### 2. What the branch holds

```bash
git status --short
git log --format='%h %s%n%b%n--' <remote>/<base>..<head>
git diff --numstat <remote>/<base>...<head>
git rev-list --left-right --count <remote>/<base>...<head>     # behind  ahead
```

- **The ticket:** from the person's words, the branch name (`<id>-<what it does>`), the commit tags (`AB#<id>`, `#<id>`). Read it, its parent and its children the way **ticket-trace** Operation B steps 4-5 do (load that skill through your harness's mechanism): its acceptance criteria and its Done when are what the description is checked against. A ticket that cannot be read: go on; the description says `ticket not read: <why>`.
- **The change itself:** read the diff, not only the commit subjects. The description is written from what the code does now.
- **Size** (D-032): add the changed lines with generated, migration and lock files set apart and named. Over 1,000 hand-written lines in more than one **Area** (review-pr's rule, its `references/big-pr.md`) makes "Notes for review" a required part. Size alone is never a finding.

### 3. Findings

Judge the branch before writing. Each finding has one of scrutinize's weights. **Only a blocker closes the offer to open** (D-031): it is something that cannot be undone, or is costly to undo, once the pull request is open.

| What the check finds | Weight |
|---|---|
| Behind `<remote>/<base>`, or in conflict with it (D-030) | blocker |
| A secret or credential in the diff | blocker |
| No ticket for the work, in a tracker project (D-041) | blocker |
| A stacked branch whose diff against its base still shows the parent's commits (D-037) | blocker |
| Uncommitted or unpushed work that belongs to the change | major |
| A commit with no ticket tag the repo's rules ask for, or with an AI attribution line (ADR 0481) | major |
| More than one ticket's work, or a refactor mixed with a behaviour change | major |
| Tests or CI weakened: a skipped test, a lowered threshold, a removed check | major |
| The latest scrutinize verdict of this session on this branch is not "ship", or the head moved after it (D-038) | major |
| Something plainly wrong seen while reading the diff: the code does not do what the ticket asks (D-034) | major |
| The ticket's Done when is not all met | nit |
| Local paths, debug leftovers, files nothing uses | nit |
| The repo's rules ask for a closing keyword, which is left out (D-029) | nit |

- **A tracker project** is a repository with a folder in the runbook home (the folder the `Runbooks:` line of the rules names): `gh-<owner>-<repo>`, or `ado-<org>-<project>` for the Azure DevOps project its tickets belong to. There the ticket goes on the Work item line (`AB#<id>` for Azure DevOps, `#<id>` for GitHub): the gate reads it from that line only, so a `#<n>` elsewhere (Depends on, a note) does not count. Elsewhere the Work item line may say "none".
- **Behind or in conflict:** say how many commits behind, and give the commands. open-pr never runs them:

  ```bash
  git fetch <remote>
  git rebase <remote>/<base>
  git push --force-with-lease
  ```

- **A commit to reword** (no ticket tag, an attribution line): list the commits and say that the same rebase can reword them, so the person rebases once.
- **The scrutinize verdict:** name the verdict, its commit and how many commits came after. With no verdict in the session, say nothing. open-pr never reviews the code itself and never writes that the change was reviewed (D-034).

### 4. Evidence (D-033)

1. First, what this session already measured: each test run, with the commit it ran on.
2. For what is missing, name the command, what it needs (a database, Docker) and how long the repo says it takes, and **ask once**: run it now, or leave it under "Not tested"? Run only on the person's yes; a command that resets or deletes data is named as such in the offer.
3. Three rules:
   - **Every result is tied to the commit it was measured on.** When the head has moved since (a rebase, a fix), the line says so ("ran before the rebase onto `<base>` `<sha>`"), or the test is run again. It is never shown as a result of the present head.
   - **A number nobody measured is never written.** The gap goes under "Not tested" with its reason.
   - **"Already failing on base"** is written only after the test was run on `<remote>/<base>` in a temporary worktree outside the project. Otherwise the line says it fails here and was not compared with the base.
- A bug fix: the test that fails on the old code and passes on the new. Tests that pass on both prove nothing; say so as a major finding.
- A UI change: before and after screenshots. open-pr cannot attach images through `gh`; the description keeps the `Before | After` row and the hand-over tells the person to drag them in.

### 5. The draft

**Title.** What the pull request does, in the shape of the repo's merged titles (step 1). On a squash-merge repo the title becomes the commit on the base, so it carries the ticket tag the way the repo's commits do. No "WIP", no "updates".

**Description.** The shape of [references/pr-body.md](references/pr-body.md) (D-028), in the language the repo's pull requests are written in. A template the repo has sets the headings; the parts of pr-body.md it lacks are added below it, because the gate asks for them in every repository. Rules for every description:

- **Stands on its own.** The values, the commands and the results are in the description. Never point at a place the reviewer cannot open: a private runbook, a local path, a chat.
- **The ticket is a plain link** (`AB#<id>`, `#<id>`), never behind a keyword that changes its State on merge (D-029).
- **The problem first**, then what the code now does - not a list of files, which the diff already shows.
- **Evidence as measured in step 4**, with its numbers. "Tested locally" is not evidence.
- **Self-check before the record:** no attribution; no claim without an evidence line; no pointer the reviewer cannot open; no number step 4 did not measure; the title still matches the diff.

### 6. The PR check record (D-040)

Write the title, the description and the findings (a JSON list of `{"weight": "blocker|major|nit", "text": "..."}`) to files in the system temp folder, never in the working tree, then:

```bash
python -I "${CLAUDE_PLUGIN_ROOT}/scripts/pr_check_record.py" --repo <o>/<r> --head <head> --base <base> --title-file <title file> --body-file <body file> --findings <findings file>
```

It prints the record's folder (`<temp>/open-pr/<o>-<r>/<head>/`), its `title.txt` and `body.md`, and a line `the gate will refuse: ...` for each thing the gate would deny. Fix the text and write the record again until only real blockers are left. The record holds for one head commit: after any new commit, check the branch and write it again.

### 7. Show the draft, then ask - REQUIRED (D-035)

Show, in this order: the findings with their weights; the title; the whole description exactly as `body.md` holds it; the base and head (for a stacked branch, the parent pull request to confirm); and one line on what a later push does (`a push after approval dismisses it` when step 1 found `dismiss_stale_reviews_on_push`, so review fixes should go up in one push per round).

Then ask, all four choices every time, with no default between ready and draft:

> **"Open this pull request - (a) open it ready for review, (b) open it as a draft, (c) fix first: nothing on GitHub changes and you fix <the findings>, or (d) chat only: you copy the title and description yourself?"**

With a blocker among the findings, (a) and (b) are closed, the draft too: say so and why, and offer (c) and (d). A wording change the person asks for goes into the files, the record is written again, and the draft is shown again.

### 8. Open

Only after (a) or (b):

1. If the branch is not on the remote, or the remote is behind it: `git push -u <remote> <head>` - a plain push, as its own command. A rejected push stops the run; never force it. The gate measures the branch on the remote, because `--head` opens the pull request from that copy: it must be this clone's head commit.
2. Open it from the record's own files, with the base named:

   ```bash
   gh pr create -R <o>/<r> --base <base> --head <head> --title "<the title, as title.txt holds it>" --body-file "<the record's body.md>"    # add --draft for (b)
   ```

   The gate checks the command and answers "ask": the harness asks the person once more, with the title, the base and ready or draft. A denial names what failed; fix that. Change the command's shape only where the denial asks for it (a value written out instead of a variable, a push first), and never open the pull request another way (`--fill`, `--body`, `gh api`, an MCP tool, another shell: the gate denies them all).
3. **Read it back** (ADR 0481): `gh pr view <number> -R <o>/<r> --json url,title,body,isDraft,baseRefName`, with the number `gh pr create` printed. Compare the title and body with the record's. A line that says a tool wrote it is removed by sending the record's files again with `gh pr edit <number> --title ... --body-file ...`, and the person is told what was removed; any other difference is told to the person, not overwritten. No hook does this step for you: open-pr does it every time (D-045).
4. Request no reviewer, add no label, post no comment and change no ticket unless the person asked.

### 9. Hand over

Give the pull request's URL, then what is still the person's:

- screenshots to drag into the description;
- who to ask for review, and the ticket's State - open-pr changed neither;
- each finding left open;
- for a stacked pull request: once the parent merges, the base must become the repo's target branch, with the rebase commands;
- when the project's rules ask for a record of each action on a ticket's systems (a ticket's runbook), the push and the pull request are such actions: write the line now.

## Red flags - stop and re-read the workflow

- A "Generated with" footer, a co-author line of a tool, or "AI-assisted" anywhere in the pull request.
- `gh pr create` before the whole description was shown and step 7 was answered.
- A description made of commit subjects, or `--fill`.
- A test count, a "fails on base" or an "all tests pass" that step 4 did not measure on a named commit.
- Rebasing, amending or force-pushing "to tidy up" before opening.
- Offering to open, as a draft or not, while a blocker stands.
- A keyword before the ticket link that moves the ticket on merge.
- A pointer to a runbook, a local file or a private note in the description.
- A second pull request for a branch that already has an open one.
- Writing "reviewed" in the description, or running a code review of its own.
- Trying another command shape to get past a check the gate failed (a shape change the denial itself asks for is fine).
- Requesting reviewers, or changing the ticket, without being asked.
