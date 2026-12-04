---
name: my-work
description: >-
  The morning board: the Azure DevOps tickets assigned to you, pick-up work first (a leaf
  ticket, not blocked, in the current sprint or already Active), each with its GitHub pull
  request, then the tickets waiting for review, the blocked ones with their blocker, the later
  sprints, the containers you own, and a GitHub block of the pull requests waiting on you or on
  others. Use whenever the user asks "what's on my plate", "what should I work on next", "my
  work items / my tasks", "show my backlog", "read my task hub", "daily standup prep", or starts
  the day wanting their remaining work. The START station of the daily-work flow. Read-only —
  it lists, it never changes anything.
effort: max
---

# my-work

One board, one command. Every ticket assigned to you lands in exactly one block
(ADR 0452):

| block | rule |
|---|---|
| **pick up next** | no child ticket, not blocked, in the current sprint or already Active. Sorted: current sprint first, Active before New, then priority, then id. The first row is the do-next. |
| **waiting for review** | its pull request is open, not a draft, and awaits a review or is approved and not merged. Shows whom it waits on and since when. |
| **blocked** | tag `Blocked`, or a Predecessor ticket not yet done. Shows the tag text and the blocker (id, title, owner, state). |
| later sprints | a leaf in a future sprint, not started: ids only |
| containers you own | an Epic, Feature or Story with children: ids only |
| the finished lines | `resolved, waiting for close: n (oldest #id, date)` and `closed this sprint: ids` |

The **GitHub** column of a row says `PR #n · <state> · waiting: <reviewers>`, `PR #n merged
<date>`, `–` when the ticket has no pull request, or `?` when GitHub could not be read. A
pull request belongs to a ticket when its title or body says `AB#<id>` or its branch starts
with `<id>-` (D-004). `✗ checks` is appended when checks fail or still run.

The **GitHub block** at the end reads all of GitHub for the open pull requests that involve
you, no setting needed (D-001): *mine, open* · *waiting on me* (review requested of you, or the
author pushed after your last review) · *waiting on them* (you asked for changes or commented
and nothing was pushed since) · *also commented on / mentioned in*. A pull request with no
update for 30 days is *stale* and collapses to one line (D-002).

## Run it

Prerequisites: `az login` (or `$env:AZDO_PAT`), the .NET 10 SDK, and **`AZDO_ORG` set once**
in `~/.claude/settings.json` (D-006) — the organization is yours, not the project's:

```json
{ "env": { "AZDO_ORG": "<your-organization>" } }
```

`<your-organization>` is the bare name after `dev.azure.com/`, not a URL and not the Azure
tenant. The GitHub CLI (`gh auth login`) is optional: without it the board prints one line
`GitHub: unavailable (<reason>)`, the GitHub column shows `?`, and the Azure DevOps part is
complete (ADR 0453).

```powershell
$env:UseAppHost = "false"        # no apphost .exe is built; Windows cannot refuse to start one
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs"
```

Run it from any folder: the board does not depend on the repository you are in. The `#` and
`PR #n` cells are clickable links (click / Ctrl+click in VS Code or Windows Terminal). Colors
and links switch off when the output is piped, or with `$env:NO_COLOR = "1"`.

## Options

- `$env:AZDO_SHOW_DONE = "true"` — also print the Resolved and Closed tables, not only the two lines.
- `$env:AZDO_INCLUDE_CLOSED = "true"` — read every Closed/Removed ticket, not only the last 30 days.
- `$env:AZDO_PAT = "..."` — a PAT (scope: Work Items = Read) instead of the az token; see **ado-auth**.
- `--json` — the classified board as JSON (what the tests read); `--fixture <dir>` and
  `--today yyyy-MM-dd` — offline runs against recorded answers (`examples/my-work-fixture/`).

## After listing

- The first row of **pick up next** is the do-next: hand it to **resolve-the-ticket** with its
  ticket URL when the user wants to start or continue it.
- A pull request under **waiting on me** goes to **review-pr**.
- A row under **blocked** names who must act; a row under **waiting for review** names the
  reviewers — say so, and do not propose that row as work to start.
- To turn a *findings source* (an audit, review or spreadsheet) into new work items, hand off
  to **findings-to-ado-backlog**. For 401/403/wrong-organization errors, see **ado-auth**.
