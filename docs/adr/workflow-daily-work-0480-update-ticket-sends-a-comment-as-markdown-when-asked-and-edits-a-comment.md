# update-ticket.cs sends a comment as Markdown when the operation asks for it, and can edit a comment

```mermaid
flowchart TD
    Q{"how does a comment written in
    Markdown reach the ticket?"} -->|chosen| A["the operation says so:
    format markdown - sent as written,
    with ?format=markdown; no format -
    plain text, escaped, as before"]
    Q -->|rejected| B["every comment is Markdown:
    a plain comment with &lt;, *, _ or #
    would change its meaning"]
    Q -->|rejected| C["keep HTML only: a Markdown table
    or heading shows as raw text,
    and only a hand edit on the board
    can fix it"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Amends:** ADR 0476 ("sends comments as HTML"): a comment is still plain text sent as HTML
  unless its operation carries `"format": "markdown"`; the script also gains `edit-comment`.

Decided 2026-12-08 by Pon: "update-ticket.cs ต้องแก้นะ ทำให้มันแสดง markdown ได้" (update-ticket.cs
must be able to show Markdown).

ADR 0476 made `update-ticket.cs` the only allowed way to comment on an existing ticket, and the
script sent every comment as HTML: it escaped the text and turned line breaks into `<br>`, with
no `format` on the request. Before that, a comment written in Markdown went out as a direct REST
call with `?format=markdown`, and the board showed its headings and tables. After it, a Markdown
comment showed as raw text (`## Done in Dev`, `| Item | Result |`). A hand edit on the board
did not help: the board edits an HTML comment in its rich-text editor, so pasted Markdown is
stored as text inside `<div>` and `<br>`.

The Azure DevOps Comments API (7.1-preview.4) takes `format=markdown|html` on both Add and
Update, and returns the stored `format` on the comment.

## What the script does now

- **`"format": "markdown"`** on any operation that carries a `comment` (`add-comment`, a tag
  operation with its comment, `edit-comment`): the text is sent as written (CRLF becomes LF), on
  `…/comments?format=markdown&api-version=7.1-preview.4`. The tracker's answer must say
  `format: markdown`, or the run stops with exit 3, as it does for a tag change the tracker did
  not take. Any other `format` value, or `format` on an operation with no comment, is bad input.
- **No `format`**: unchanged. The comment is plain text, escaped and sent as HTML, so
  `my-work`'s `Blocked` comments and every existing draft behave as before.
- **A warning** in the dry run and the real run when a plain comment looks like Markdown: a
  line that starts with a `#` heading, a table's `|---|` row or a code fence. It does not stop
  the run; it says to add `"format": "markdown"`.
- **`edit-comment`** (`commentId`, `comment`, optional `format`) replaces the text of a comment
  the ticket already has: `PATCH …/workItems/<id>/comments/<commentId>`. The script first reads
  that comment (a comment the ticket does not have, or a deleted one, stops the run before any
  write, exit 1) and prints its old text beside the new one. One edit per comment per run. The
  ticket's revision is checked as for every operation.

The tracker gate needs no change: it lists the operations as `<op> #<ticket>` whatever their
names (ADR 0476).
