---
name: github-create-issues
description: >-
  Create GitHub Issues from a github_backlog_input.json (the output of
  classify-github-issues) via the bundled create_github_issues.py script. Always
  shows a visual dry-run table first and only creates real issues after the user
  explicitly approves. Use this whenever there is a github_backlog_input.json or
  any file of items to file in GitHub, or when the user says "create these GitHub
  issues", "file the backlog", "push these to GitHub", or "create the issues".
  This is the step that actually writes to the repo, so prefer it over hand-rolling
  API calls. After creating, it writes github_backlog_result.json for
  github-writeback-tracking.
effort: max
---

<!-- generated: third-party requirements -->
> **Requires:** `pip install requests` — this skill's scripts import `requests`.

# github-create-issues

Take a `github_backlog_input.json` and create the issues in GitHub by driving
the bundled `create_github_issues.py`. The script creates the milestone and labels
if needed, creates each issue, then creates a tracking issue with a task list
linking them all.

Creating issues is effectively un-undoable (close is manual; notifications already
fired). So this skill is built around a hard gate: **visual dry-run always, real
run only on an explicit "yes".**

For the exact JSON shapes see `references/data-contracts.md`.

## Prerequisites

- **Auth** — `gh auth login` once (the script reads `gh auth token`). Or set
  `$env:GH_TOKEN`. See the `github-auth` skill.
- **Owner/repo** — set `$env:GH_OWNER` / `$env:GH_REPO`, or include `owner` /
  `repo` in the JSON. Env vars override the JSON.
- **Python + requests + openpyxl** — run the setup checker if unsure:
  `powershell -ExecutionPolicy Bypass -File "${CLAUDE_SKILL_DIR}/scripts/setup_check_github.ps1"`

## Step 0 — The tracker gate must be installed (ADR 0459)

Before the dry run, check that the tracker gate is registered:

```powershell
python -I -c "import json,os,sys; s=json.load(open(os.path.expanduser('~/.claude/settings.json'),encoding='utf-8-sig')); h=json.dumps(s.get('hooks',{})); p=[k for k,v in s.get('enabledPlugins',{}).items() if v and k.split('@')[0]=='dev-workflows']; sys.exit(0 if ('tracker-gate.py' in h or p) and not s.get('disableAllHooks') else 1)"
```

Exit 0: go on. Any other exit: stop before any tracker write and say "The tracker gate is not
installed: run `scripts/install-tracker-gate.ps1` from the workflow-daily-work repository,
then restart Claude Code."

The gate checks the real run (Step 2): the input names its ticket with a top-level
`"parent": <issue number>` (or `source` on an Environment item), the ticket's Task table
(`<runbook home>/gh-<owner>-<repo>/task-tables/gh-<n>.md`) has a Task on every line, no
Decision ticket for it is open, and every item's `key` is named in the table. A direct
`gh issue create` is stopped too.

**Write `parent` before the real run.** When `github_backlog_input.json` has no top-level
`parent`, ask which issue these issues are the Tasks of, and add `"parent": <issue number>`
to the input (the script ignores it; the gate reads it). An item that names no ticket stops
the whole run.

A deny creates nothing. Reasons that start with `#<n>:` are the plan's: go back to the plan
stage of issue `#<n>`. Any other reason is the run's - no ticket named, no input file, no
tracker project, no `Runbooks:` line, no items: fix the input or the command and run again.
A reason that starts "Tracker gate: the gate script failed" is the gate's own error: relay it to the person and stop - never create the items another way.

## Step 1 — VISUAL DRY-RUN (creates nothing)

GitHub Issues has no `validateOnly` API. Instead: read `github_backlog_input.json`
and render a formatted table for the user to review before any API call.

Present:

```
 # | Key    | Title                              | Labels               | Assignee
---|--------|------------------------------------|----------------------|---------
 1 | row-1  | Portal label "Auto" should show... | bug, P1, size:S      | —
 2 | row-2  | Add rate limiting to API           | enhancement, P2, ... | pon
...
Milestone: Audit Wave 1
Tracking issue: yes (created last, links all above)
Total: 2 issues
```

> **GATE — stop here.** Do not proceed until the user has explicitly approved the
> list (e.g. "create them", "go ahead", "yes").

If the user requests changes, update `github_backlog_input.json` and re-render the
table. The table is free — re-rendering costs nothing.

## Step 2 — REAL RUN (only after explicit approval)

```powershell
$env:GH_OWNER = "Cartagena365"
$env:GH_REPO  = "GlassHull"
python "${CLAUDE_SKILL_DIR}/scripts/create_github_issues.py" `
  --input  "<workdir>/github_backlog_input.json" `
  --output "<workdir>/github_backlog_result.json"
```

The script prints one line per created issue (`key X -> #N <url>`) and a final
`tracking issue -> #N <url>`. Then it writes `github_backlog_result.json`.

Relay the output to the user. Surface any failure clearly — a partial run is better
visible than silent.

## After creating — verify

Confirm the items landed. Check `github_backlog_result.json` — every item should
have a `number` and `url`. Items without a `number` failed; surface them to the user.

## Idempotency — don't double-create

`create_github_issues.py` is **not** idempotent: re-running on the same
`github_backlog_input.json` creates a second set of issues. After a successful run,
hand off to **github-writeback-tracking** to stamp `Issue #` / `Issue URL` back onto
source rows. Once a row carries an Issue #, treat it as done. To re-file a subset,
prune the input to only the un-filed `key`s first.
