# Send back: one review (ADR 0421)

Used by SKILL.md step 7, option (a). Run the commands in a POSIX shell (Git Bash on Windows): the jq
filters hold double quotes, which Windows PowerShell 5.1 drops.

## Inline or body

A finding goes **inline** when its line is inside a hunk of the PR's diff; every other finding goes
in the **body** with its `file:line`.

The hunks:

```bash
gh api repos/<o>/<r>/pulls/<n>/files --paginate --jq '.[] | {filename, patch}'
```

In each `patch`, a header `@@ -a,b +c,d @@` covers new-file lines `c` to `c+d-1` (side `RIGHT`) and
old-file lines `a` to `a+b-1` (side `LEFT`, for a removed line). A file with no `patch` (binary,
too large) has no inline place: its findings go in the body. An omitted count means 1 (`@@ -3 +3,2 @@` is `-3,1 +3,2`); a new file's header starts `-0,0`, a deleted file's ends `+0,0`.

Findings that land in the body: a caller the PR did not touch, a missing test file, a seam between
areas, the behind-base finding, anything at a line outside every hunk.

## The draft

- One body: the verdict in one line, then the body findings, each with `file:line` and its weight.
- One inline comment per inline finding: its weight (blocker, major or nit), what is wrong, why it matters, what to do.
- A fix of a few lines, on `RIGHT` lines, is a suggestion the author can commit from the PR page:

  ````markdown
  ```suggestion
  var row = rows.FirstOrDefault() ?? throw new InvalidOperationException("no row");
  ```
  ````

  The suggestion replaces lines `start_line` to `line` (or `line` alone) with its content, exactly:
  keep each line's own indentation.
- On a first review, the thread table (each open thread, its verdict and evidence) goes in the body.
- Written in the language the PR is written in.

Show the whole draft - the body, every inline comment with its `path:line`, and on a re-review each
thread reply and the list of threads to be resolved - and post nothing until the reviewer approves it.

## Post: one call

Just before posting, read the head again (`gh pr view <n> -R <o>/<r> --json headRefOid`). If it moved
since step 1, post nothing: tell the reviewer the author pushed during the review, and review the new
commits first.

Build the payload with a JSON serializer, never by hand (the bodies hold newlines, backticks and
suggestion fences), and write it to a file in the system temp folder, never in a repo's working tree:

```json
{
  "commit_id": "<headRefOid reviewed>",
  "event": "REQUEST_CHANGES",
  "body": "<the body>",
  "comments": [
    { "path": "Jobs/Sync.cs", "line": 41, "side": "RIGHT", "body": "<comment>" },
    { "path": "Data/Repo.cs", "line": 12, "side": "RIGHT", "body": "<comment with a suggestion block>" }
  ]
}
```

```bash
gh api repos/<o>/<r>/pulls/<n>/reviews --method POST --input <payload file>
```

For a range, add `start_line` and `start_side` (the first line) and set `line` to the last; a suggestion then replaces the whole range.

- `event`: `REQUEST_CHANGES` when there is any blocker or major finding; `COMMENT` when there are only nits. On a PR the reviewer opened, GitHub allows only `COMMENT`.
- One call: the author gets one notification, and either the whole review is posted or none of it.
- **HTTP 422:** read the `errors` in the reply, then list the reviewer's reviews on the PR
  (`gh api --paginate repos/<o>/<r>/pulls/<n>/reviews --jq '.[] | select(.user.login == "<reviewer>") | {id, state, submitted_at}'`).
  If a review from this attempt is there (posted, or left `PENDING`), post nothing more and tell the
  reviewer. Otherwise:
  - **A line GitHub could not place:** if the error names the comment, move that one into the body
    with its `file:line`; if it does not, move every inline comment into the body (a suggestion block
    is dropped there: it works only inline). Show the reviewer what moved; post once more on their
    approval.
  - **Another cause** (`REQUEST_CHANGES` on the reviewer's own PR, a `commit_id` no longer on the PR,
    a pending review already open): fix that cause, not the comments, and post once more on the
    reviewer's approval.
  - **A second 422:** stop. Post nothing more; show the reviewer both error replies.

## Re-review only: replies and resolve

On a first review, post no replies: the thread table goes in the review body.

After the review is posted, for each thread the thread check judged, write the reply
(`<verdict>: <evidence>`) to a file in the system temp folder and send the file. Never put reply text
in a quoted shell string: the evidence holds backticks and quotes, and a DISPUTED reply quotes the
author, whose text bash could run and PowerShell would mangle.

```bash
gh api repos/<o>/<r>/pulls/<n>/comments/<databaseId>/replies --method POST -F body=@<reply file>
```

Then, once its reply has posted, resolve a thread **only** when it is the reviewer's own (its first comment's author is the reviewer) and its verdict is ADDRESSED:

```bash
gh api graphql -f query='mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}' -F t=<thread id>
```

A thread another reviewer opened gets the reply and stays open for them. A DISPUTED thread is never resolved by review-pr.

If a reply or a resolve fails after the review is posted, never post the review again: tell the
reviewer which threads got no reply or were not resolved.
