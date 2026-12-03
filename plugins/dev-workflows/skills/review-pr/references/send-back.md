# Send back: one review (ADR 0421)

Used by SKILL.md step 7, option (a).

## Inline or body

A finding goes **inline** when its line is inside a hunk of the PR's diff; every other finding goes
in the **body** with its `file:line`.

The hunks:

```bash
gh api repos/<o>/<r>/pulls/<n>/files --paginate --jq '.[] | {filename, patch}'
```

In each `patch`, a header `@@ -a,b +c,d @@` covers new-file lines `c` to `c+d-1` (side `RIGHT`) and
old-file lines `a` to `a+b-1` (side `LEFT`, for a removed line). A file with no `patch` (binary,
too large) has no inline place: its findings go in the body.

Findings that land in the body: a caller the PR did not touch, a missing test file, a seam between
areas, the behind-base finding, anything at a line outside every hunk.

## The draft

- One body: the verdict in one line, then the body findings, each with `file:line` and its weight.
- One inline comment per inline finding: what is wrong, why it matters, what to do.
- A fix of a few lines, on `RIGHT` lines, is a suggestion the author can commit from the PR page:

  ````markdown
  ```suggestion
  var row = rows.FirstOrDefault() ?? throw new InvalidOperationException("no row");
  ```
  ````

  The suggestion replaces lines `start_line` to `line` (or `line` alone) with its content.
- Written in the language the PR is written in.

Show the whole draft - the body and every inline comment with its `path:line` - and post only on
the reviewer's approval.

## Post: one call

Write the payload to a file and send it:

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
- **HTTP 422:** nothing was posted. Move the inline comments GitHub could not place into the body (with their `file:line`), post once more, and tell the reviewer which ones moved.

## Re-review only: replies and resolve

On a first review, post no replies: the thread table goes in the review body.

After the review is posted, for each thread the thread check judged:

```bash
gh api repos/<o>/<r>/pulls/<n>/comments/<databaseId>/replies --method POST -f body="<verdict>: <evidence>"
```

Then resolve a thread **only** when it is the reviewer's own (its first comment's author is the reviewer) and its verdict is ADDRESSED:

```bash
gh api graphql -f query='mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}' -F t=<thread id>
```

A thread another reviewer opened gets the reply and stays open for them. A DISPUTED thread is never resolved by review-pr.
