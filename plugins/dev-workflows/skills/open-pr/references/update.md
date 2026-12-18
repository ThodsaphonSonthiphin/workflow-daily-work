# The branch already has an open pull request (D-036)

Used by SKILL.md step 0. The run brings the pull request's title and description up to
date; it never opens a second pull request for the branch.

## What changes from the main workflow

1. **Read what is there:** `gh pr view <n> -R <o>/<r> --json number,url,title,body,baseRefName,isDraft,reviews`. The base is the pull request's own `baseRefName`.
2. **Steps 1-4 run as written** (rules, the branch, findings, evidence), with two differences:
   - **Behind its base is still a finding, but it does not close a text update.** The pull request is open already, and an update pushes nothing.
   - **The base branch was merged** (a stacked pull request whose parent pull request is merged: `gh pr list -R <o>/<r> --head <baseRefName> --state merged`): a blocker. The base must become the repo's target branch, and the branch must be rebased onto it. Give the commands; the person runs them and changes the base:

     ```bash
     git fetch <remote>
     git rebase --onto <remote>/<target> <remote>/<old base> <head>
     git push --force-with-lease
     gh pr edit <n> -R <o>/<r> --base <target>
     ```

3. **Write the new description from the diff as it is now, starting from the old one.** Keep, exactly as they are: every image and attachment link, and every part a person edited on the page that the diff does not contradict. Change: test counts and the commits they ran on, the check table, anything the new commits made untrue, and the title when it no longer matches.
4. **Write the PR check record** (step 6) with the new title and description.
5. **Show only what changes:** each changed part, the old text beside the new. Say which parts stay as they are. Then ask:

   > **"Update pull request #<n> - (a) update its title and description as shown, (b) fix first: nothing on GitHub changes, or (c) chat only: you copy the text yourself?"**

6. **Only after (a):**

   ```bash
   gh pr edit <n> -R <o>/<r> --title "<the title, as title.txt holds it>" --body-file "<the record's body.md>"
   ```

   The gate checks the text and answers "ask". Then read the pull request back and compare, as step 8.3 says.

An update pushes nothing, so no approval is dropped. Say so; and when new commits are still local, say that pushing them is a separate step that may dismiss approvals (step 1's `dismiss_stale_reviews_on_push`).
