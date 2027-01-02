---
name: review-from-ai-drive
description: 'Use when the user wants to take over, recheck, finish or send a pull request review that the AI Driver (also "AI Drive", "the Driver") already made and that waits as a Draft: "review from ai drive", "recheck from ai drive", "ai drive มีแจ้งเตือน", "หยิบรีวิวจาก ai drive มาทำต่อ", "เช็ค draft ของ ai driver", a screenshot of the Driver page with "Draft ready" or "need you", or the question which Drafts can be sent. Trigger on /review-from-ai-drive [PR number ...]. Not for a PR that the Driver has not reviewed: use review-pr.'
---

# review-from-ai-drive

The AI Driver reviewed a pull request and wrote a Draft that goes to GitHub in the user's name. This skill tests that Draft before the user sends it. The Draft is a set of claims, not a result: a finding holds only when the code at the reviewed commit shows it. A submitted review cannot be deleted from GitHub.

**Change nothing without a yes to that exact action and PR:** `driver edit`, `undo`, `drop`, `send`, `approve` and `review` each wait for it, and so does everything on GitHub. "Fix it and get it out" in the first message is not that yes: the user has not seen yet what is wrong. Only an `undo` of your own edit that went wrong needs no new yes.

```
1. Status of each Draft ── NEXT is not "recheck" ──> tell the user, done with that PR
   │ NEXT says recheck ── the user wants it out unchecked ──> "Send it unchecked"
2. Test the findings against the code
3. Show one table of what needs a change
4. The user decides ── nothing to change ──> 6
   │ changes
5. One edit order to the Driver, then show what changed
6. The user sends
7. Check GitHub, clean up
```

`<driver>` is the folder of the AI Driver program, as the user's global instructions name it; ask once when they do not. Every `python -m driver` command below runs in that folder.

## 1. Status

```bash
python -I -X utf8 "${CLAUDE_PLUGIN_ROOT}/scripts/ai_drive_drafts.py"
```

It reads only. It lists every Draft that waits, compares each one with GitHub, and ends each with a `NEXT:` line; follow that line. PR numbers as arguments limit it to those.

- **`ALREADY POSTED`:** the review went to GitHub outside the Driver, so the Driver still shows its Draft. The Driver does not check for this: Send would post it a second time. The user presses **Discard draft** on the page, or says yes and you run `python -m driver drop <n>`. Where the words differ, the text on GitHub counts.
- **Which one first:** the PR that the user named; else a PR before the ones built on it (the script prints `built on open PR <n>` under the PR that is on top); else the one with the fewest findings. One PR at a time, through step 7.

Give each Draft one line: the PR in plain words, its author, where it stands, what to press. Then go on with the first one without asking, unless the user asked to send without a recheck.

### Send it unchecked

The user may choose to send without a recheck; it is their review. It can cover only the PRs whose NEXT says recheck: "send them all" never covers the others.

1. Run `python -m driver draft <n>` for each PR it can cover, and read what the Driver says beside the text.
2. Say once, for each of those PRs: the number of blockers, the Driver's warnings, that nobody tested the findings, that it goes out in their name, and that it cannot be deleted. Ask which ones to send, and end the turn, also when the first message named them already.
3. When the user names the PRs, go to step 6 for each.

## 2. Test the findings

**Read the Draft** with `python -m driver draft <n>`: the exact text that is sent, the number of each finding, and around them the Driver's own warnings (for example `CAREFUL`, `OLD DRAFT`, `NEW on GitHub`). It changes nothing in the Draft, but the Driver then counts the text as read by the user. Then read `report.md` in the Draft's folder (evidence, criteria, what was not checked) and the PR's own text: `gh pr view <n> -R <o>/<r> --json body,author,baseRefName`.

**Code:** read it with `git show <commit>:<path>` in the clone that the script names, after a `git fetch`. Make a throwaway worktree only to run something, as `${CLAUDE_PLUGIN_ROOT}/skills/review-pr/references/other-repo.md` says. Never a checkout or a stash in the clone. Never run the code of a fork PR.

**Order:** every blocker, which you test yourself; then the summary text; then the majors; then the nits. With more than about 15 findings left after the blockers, give them to at most 4 subagents at the same time, split by area of the code. Each gets the finding's text, the commit, the clone and the questions below, and looks for the reason the finding is wrong.

For each finding:

1. **Is it true at this commit?** Open the lines it names and follow the path to where the harm happens. Repeat a blocker's own test when one local test can do it. When it cannot (a busy port, a missing database), say "read, not run" and that the Driver's report says it ran. Run no test that can reach a shared or cloud system.
2. **Is it complete?** Count the list of tables, files or call sites again; look for the same fault beside it.
3. **Did this PR cause it?** Compare with the merge base, `git merge-base <remote>/<baseRefName> <commit>`. An old fault can stay, but it must say that it is old.
4. **Does the PR's text or a ticket already answer it?** A known follow-up, a deferred part or a later decision changes the words, and often the weight.
5. **Are its facts still right?** Line numbers, and the state of every other PR or ticket it names.
6. **Is the weight right?** A blocker is something that must not be merged.

**What it missed:** the report's "not checked" list, and the riskiest files that no finding names (permissions, money, migrations, deletes). One short look, not a second review.

## 3. Show the result

Start with one sentence: can the Draft be sent as it is, how many changes you propose, and how many of its findings you tested. Then one table of everything that needs a change, and every blocker you did not test:

| # | Finding, in plain words | Result | Evidence | Change I propose |
|---|---|---|---|---|

- `#` is the Driver's number of the finding, `summary` for the summary text (one row for each statement to change), `new` for one that was missed.
- Result is one of: **incomplete** (true, but it needs more), **too strong**, **wrong**, **missed**, **not checked** (with the reason).

Under the table, one line each:

- **Holds as it is:** the numbers.
- **Not checked:** the numbers of the majors and nits that were not tested.
- **Blockers:** which ones were run, and which ones only read.
- **Warnings of the Driver**, when there are any.

Table, "holds" and "not checked" together name every finding of the Draft once.

When the Draft is marked `LONG`, propose which comments to join or to move into the summary.

## 4. The user decides

Ask in the reply itself which of the changes to make, and end the turn. Recommend sending only when every blocker was tested.

## 5. Change the Draft

Write one edit order with all the accepted changes: the finding's number, what to replace, the new words, and "keep everything else as it is". The user pastes it into "Tell the agent what to change" on the Driver page, or you run it, when their yes said so:

```bash
cd "<driver>" && python -m driver edit <n> "<order>"
```

It starts an agent, so it uses tokens and can wait for the plan's limit; tell the user when it does. Never edit `draft.json` or `payload.json` by hand.

Save the text of `python -m driver draft <n>` before and after, and compare the two: only the accepted changes may differ. Anything else: `python -m driver undo <n>`, and a clearer order. Show the user the changed parts. The Driver takes your `draft` command for the user's reading, so showing it is the only real check.

## 6. Send

The user presses the Send button on the Driver page ("Send as a change request, without approving", or "Send as a comment, without approving"). Or the user writes "send" for this PR after they saw its final text, or after "Send it unchecked". Then run step 1's script for it again, and when NEXT still says recheck:

```bash
cd "<driver>" && python -m driver send <n>
```

When it answers that the draft must be read first, the text is not the one that the user saw: run `python -m driver draft <n>`, show them what is different, and ask again. Never run `draft` and `send` in one go: your `draft` counts as the user's reading, and that switches off this guard.

Always through the Driver, never `gh pr review` or `gh api .../reviews`: only then does the Driver know that the review was sent and close the card. Never `approve` unless the user says approve.

## 7. Check and clean up

Run the script for the PR again: `Driver state: done`, and one `ALREADY POSTED` with the right number of line comments. Give the user the link. Remove what you made (worktree, `refs/review-pr/<n>`), and check that the clone is as you found it. Then the next Draft, from step 1: GitHub can have changed meanwhile.
