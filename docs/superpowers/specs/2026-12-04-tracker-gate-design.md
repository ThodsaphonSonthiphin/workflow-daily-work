# Tracker gate - tracker items only after the Task table is complete

```mermaid
flowchart TD
    B["Briefing: Task table shown<br/>one line per AC, L, spec item, target environment"] --> U{"line clear?"}
    U -->|no| D["Decision ticket on the map<br/>(never gated)"]
    U -->|yes| T["line names its Task key(s)"]
    D --> P["Plan: work-map closes it,<br/>the line gets its Task"]
    P --> T
    T --> F["Task table file saved<br/>runbook home/task-tables/ado-N.md"]
    F --> R["create-backlog.cs real run"]
    R --> H{"gate hook<br/>(PreToolUse, Bash, PowerShell, MCP creates)"}
    H -->|all checks pass| OK["Tasks created"]
    H -->|any check fails or script error| NO["deny + reason -> back to plan"]
    OK --> DO["Do and verify starts from a Task in the table"]
```

Decisions: ADRs 0454-0462 (`docs/adr/workflow-daily-work-0454…0462`). Glossary: **Task table** (CONTEXT.md). Origin: a client ticket on 2026-12-04, where five Tasks were created while a Decision ticket of the same Story was open.

## 1. Goal and scope

A ticket's stages run in order - briefing, plan, do and verify, check - and no tracker item for the ticket's work is created before its plan is complete. A hook enforces the creation rule; one skill rule makes the do stage start from a created Task.

In scope: the Task table (shape, file, life cycle in resolve-the-ticket); the gate hook (what it watches, what it checks, how it fails); its installation and the self-check; the changes to resolve-the-ticket, ado-create-work-items and guide-and-verify.

Out of scope: gating comments, links, tags, State or sprint changes (ADR 0454); a hook on loading skills (ADR 0460); moving this PC to the plugin install (ADR 0459, own ticket); the knowledge-base search (map ticket `briefing-sources`).

## 2. The Task table

```mermaid
stateDiagram-v2
    [*] --> Drafted: briefing shows it
    Drafted --> Waiting: a line is unclear -> Decision ticket
    Waiting --> Drafted: Decision ticket closed, line filled
    Drafted --> Complete: every line names a Task, nothing waits
    Complete --> Waiting: new point found -> Decision ticket
    Complete --> [*]: Tasks created through the gate
```

**File** (ADR 0455): `<runbook home>/<tracker project>/task-tables/<tracker>-<id>.md`, for example `D:\runbooks\ado-contoso-shop\task-tables\ado-12.md`. The runbook home is the folder of the `Runbooks:` line (project CLAUDE.md / AGENTS.md first, else `~/.claude/CLAUDE.md`). Committed in the runbook home's repository.

**Shape** - a heading line, then one Markdown table that the hook parses:

```markdown
# Task table - ado-12

| Line | What the ticket asks | Task | Waits on |
|---|---|---|---|
| AC-1 | All product codes loaded with their active flag | `t1` `t3` `t5` | |
| AC-2 | All price templates loaded and linked to their codes | `t2` `t4` `t5` | |
| AC-3 | A search for a sample template returns its code | `t5` | |
| L-1 | A code is inactive when either source flag says so | `t3` | |
| Spec-3 | Optional refresh from the live API | | `12-api-refresh` |
| Env: UAT | Do the work again in UAT | not needed | |
| Env: Production | Do the work again in Production | `e1` | |
```

Rules the hook reads:
- **Line**: `AC-n`, `L-n`, `Spec-n`, or `Env: <environment>` (ADR 0461; environments from the project's chain, ADR 0429, after the first).
- **Task**: one or more backticked keys - the `key` of an item in a create run's input file - or the words `not needed` (allowed only on an `Env:` line; it is a recorded decision). Text outside the backticks (the created Task's id, `` `t4` #480 ``) is ignored.
- **Waits on**: backticked Decision ticket keys; empty when the line is decided (`-`, `—`, `–`, `none` and `n/a` count as empty).
- A line is complete when Task is not empty and Waits on is empty.

**Life cycle in resolve-the-ticket:** the briefing writes the file (a clear line gets its keys, an unclear line its Decision ticket); each closed Decision ticket fills its line during the plan; the plan ends when the table is shown complete. The skill writes this file - its one new write besides the stage blocks.

## 3. The gate hook

```mermaid
sequenceDiagram
    participant C as Claude (Bash / PowerShell tool)
    participant H as tracker-gate.py (PreToolUse)
    participant F as Local files
    C->>H: tool_input.command
    alt not a tracker create command
        H-->>C: exit 0, no output (normal flow)
    else direct create (curl / Invoke-RestMethod / az boards / gh issue create / MCP create)
        H->>F: runbook home: does the target project have a folder?
        H-->>C: deny "create through ado-create-work-items / github-create-issues", or pass when not guarded
    else create-skill run
        H->>F: input JSON (parent, items, keys, source)
        H->>F: Task table of each parent / source ticket
        H->>F: Decision maps of the tracker project
        H-->>C: allow silently, or deny + reason
    end
```

**What it watches** (ADR 0456), matcher `Bash|PowerShell|mcp__.*__(create_issue|issue_write|wit_create_work_item|wit_add_child_work_items)`:

| Command | Verdict |
|---|---|
| `create-backlog.cs` run that does **not** set `AZDO_DRY_RUN` to `true` in the same command | checked (§3 checks) - the script dry-runs unless the variable is the literal `false`, and that value may come from the environment, so only an explicit `true` in the command counts as a dry run |
| `create-backlog.cs` with `AZDO_DRY_RUN=true` / `$env:AZDO_DRY_RUN = "true"`, or `AZDO_PRINT_PATCH` `true` | not checked (writes nothing) |
| `create_github_issues.py` with `--input` (or `--input=`, or an argparse abbreviation such as `--inp`) | checked; its input must carry a gate-only `"parent": <issue number>` field, else deny |
| `create_github_issues.py` with no `--input` flag (`--help`, `py_compile`, a linter) | not checked - the script requires `--input`, so nothing is created |
| ADO REST `POST`/`PATCH` to `_apis/wit/workitems/$<type>`, sent by an HTTP client command (`curl`, `Invoke-RestMethod`, `Invoke-WebRequest`, `irm`, `iwr`, `az rest`), or by a Python command that names `requests`, `httpx` or `urllib` | deny when guarded (below) |
| `az boards work-item create`, `gh issue create` | deny when guarded; with `--help` / `-h`, not checked |
| MCP create tools: GitHub `create_issue`, `issue_write` with `method` `create` (or none); Azure DevOps `wit_create_work_item`, `wit_add_child_work_items` | deny when guarded |
| anything else (comments, links, tags, field updates, reads) | not checked |

A create or launcher named only in quoted text (it may span lines), in a `#` comment, or in a heredoc / here-string body is not a command and is not checked; so is an assignment there (`echo "AZDO_DRY_RUN=true"` does not make a run a dry run). The escape character inside double quotes follows the tool: backslash for Bash, backtick for PowerShell.

**Guarded tracker projects** (ADR 0462): only a create into a tracker project with a folder in the runbook home (`<runbook home>/<tracker project>`) is stopped or checked. The project comes from the run's command, environment and input (below), from `gh --repo` / `-R`, from `az --org` and `--project` / `-p`, from the REST URL (`dev.azure.com/<org>/<project>/`, `<org>.visualstudio.com/<project>/`), or from the MCP call's `owner` and `repo` (GitHub) or `project` (Azure DevOps: a folder `ado-*-<project>` counts). A direct create whose project cannot be told is denied with a reason that says how to name it. With no runbook home - no `Runbooks:` line naming an absolute folder, or the folder does not exist - every create is denied.

**Checks** for a create-skill run into a guarded tracker project (ADRs 0457, 0462), per parent ticket N named by the input (`parent.id`; for an Environment Story run, each item's `source`):
1. The Task table of N exists and every line is complete.
2. No Decision ticket with status `open` or `claimed`, in any map of N's tracker project under the Map home (`Decision maps:` line; `<home>/<tracker project>/decision-map/*/tickets/*.md`), has a `Touches` sentence naming `#N` - itself, or in a range `#a-#b` / `#a–#b` that holds N.
3. Every item `key` of the run is named in N's Task table (for an item with `source`: on an `Env:` line of the source ticket's table). An item with `source` whose type is not `Task` - the new Environment Story, created in its own run before its Tasks - passes when that table has an `Env:` line naming a Task key (D-011).

The tickets checked are each item's `source`, plus `parent.id` (GitHub: `parent`) when any item has no `source`. A run that names no ticket - no parent id and no `source` - is denied (D-010).

**Verdict** (ADR 0458): all pass - exit 0 with no output, so the normal permission flow runs (the hook never answers `allow`). Any check fails - JSON `hookSpecificOutput.permissionDecision: "deny"` with a reason naming the check and the lines, Decision tickets or keys; this holds in every permission mode. Script error or timeout - deny (`onFailure: "block"`, and the script's own top-level `try` denies).

**Tracker project folder:** `ado-<org>-<project>` lowercase, from `AZDO_ORG` / `AZDO_PROJECT` set in the command, else in the environment, else the input's `org` / `project` - the order the create script uses; `gh-<owner>-<repo>` for GitHub, from `GH_OWNER` / `GH_REPO` set in the command, else in the environment, else the input's `owner` / `repo`. Not resolvable - deny with the reason.

## 4. Installation and self-check (ADR 0459)

```mermaid
flowchart LR
    S["plugins/dev-workflows/hooks/tracker-gate.py"] --> P["plugin hooks.json<br/>(plugin installs)"]
    S --> I["scripts/install-tracker-gate.ps1<br/>also called by sync-personal-skills.ps1"]
    I --> U["~/.claude/settings.json<br/>one PreToolUse entry, never duplicated"]
    U --> K{"self-check at start of<br/>resolve-the-ticket / ado-create-work-items"}
    P --> K
    K -->|missing| X["stop, name the install command"]
```

- The install script copies `tracker-gate.py` to `~/.claude/hooks/` and adds one entry: `PreToolUse`, matcher `Bash|PowerShell|mcp__.*__(create_issue|issue_write|wit_create_work_item|wit_add_child_work_items)`, `"type": "command"`, `"shell": "powershell"`, command `python -I "$env:USERPROFILE\.claude\hooks\tracker-gate.py"`, `"onFailure": "block"`. It finds an existing entry by the script name and replaces it in place.
- The self-check reads `~/.claude/settings.json` for that entry, or the plugin enabled in `enabledPlugins`. Missing - the skill stops before any tracker write and says: "The tracker gate is not installed: run `scripts/install-tracker-gate.ps1`."

## 5. Skill changes

| Skill | Change |
|---|---|
| resolve-the-ticket | Briefing writes and shows the Task table (§2) with its lines; open points are its unclear lines. Plan stage ends when the table is complete; a call that would start do and verify while the table is not complete says so and proposes the plan. Do and verify starts from a Task key of the table (ADR 0460). Self-check of §4 at start. |
| ado-create-work-items | Self-check of §4 before the dry run. The real run is unchanged - the gate checks it. Data contract: the optional item field `source` (the source ticket's id, for Environment Story Tasks). |
| guide-and-verify | When it drafts the Environment Story input (ADRs 0426, 0433), each Task item carries `source` and its key matches the source ticket's `Env:` line. |
| github-create-issues | Writes the gate-only `parent` field (the source issue number) into its input; data contract updated. |

## 6. Testing

- **Unit tests** of `tracker-gate.py` in `plugins/dev-workflows/scripts/test_tracker_gate.py` (pytest, beside `test_commit_log.py`, the other hook's test): one per row of the §3 command table; each check failing alone; a complete table passing; a script crash denying; a CRLF table; a ticket number matched whole (`#19` must not match `#197`).
- **Live check** on this PC after install: a real `create-backlog.cs` run for a ticket with an open Decision ticket is denied with its reason in `auto` mode; the same run after the table is complete goes through (against a throwaway test item, deleted by hand after).
- **Skill evals** for resolve-the-ticket: a briefing writes the Task table with a `Spec` line for an optional spec item; a request to start building with an incomplete table is turned back to the plan.

## 7. Risks

- The hook reads command text: a create call built in a way the patterns miss (for example, a script file that calls the REST API) slips past. The create-skill path is the documented way, and the CLAUDE.md rule still applies.
- A typed slash command and a person's own terminal are not gated - by design, the gate is on the agent.
- The GitHub `parent` field is new: github-create-issues must write it in the same change (§5), or every GitHub run is denied. Both input scripts read fields by name and ignore unknown ones (`TryGetProperty` / `plan.get`), so `source` and `parent` change nothing in what they create.
