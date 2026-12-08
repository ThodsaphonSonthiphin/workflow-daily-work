# The gate guards only tracker projects with a folder in the runbook home; a create whose project cannot be told is stopped

```mermaid
flowchart TD
    Q{"which tracker creates does the gate
    of ADRs 0456 and 0457 stop or check?"} -->|chosen| C["only creates into a tracker project with a
    folder in the runbook home
    (<runbook home>/ado-org-project, gh-owner-repo);
    a create whose project cannot be told is stopped"]
    Q -->|rejected| A["every create on any tracker:
    an issue for an upstream tool's repository,
    or work for another organization, is stopped too
    although no plan of ours covers it"]
    Q -->|rejected| B["a list of guarded projects in CLAUDE.md:
    a second list to keep in step with the
    folders the runbook home already has"]
```

Decided 2026-12-05 by Claude, under Pon's "fixall" on finding 4 of the hook review. Easy to reverse: drop the folder test in `gated()` and every create is guarded again.

The gate exists so a ticket's Tasks are created only after its plan is complete ([ADR 0456](workflow-daily-work-0456-tracker-items-are-created-only-through-the-create-skills-a-direct-create-command-is-stopped.md), [ADR 0457](workflow-daily-work-0457-the-gate-checks-the-task-table-the-decision-map-and-the-planned-tasks.md)). Its plans live in the runbook home ([ADR 0455](workflow-daily-work-0455-the-task-table-is-one-file-per-ticket-in-the-runbook-home.md)): a tracker project with no folder there has no Task tables and no plans for the gate to check. Stopping a create there gave only false denies - a bug report for an upstream tool, a test issue in a scratch repository.

- **Guarded:** the create's tracker project has a folder `<runbook home>/<tracker project>` - `ado-<org>-<project>` or `gh-<owner>-<repo>`, lowercase, spaces made `-`. An Azure DevOps MCP create names only the project, so a folder `ado-*-<project>` under any organization counts.
- **Where the project comes from:** a create-skill run, as before (command, environment, then input file); `gh issue create`, its `--repo` / `-R`; `az boards work-item create`, its `--org` URL and `--project` / `-p`; a REST create, its URL (`dev.azure.com/<org>/<project>/` or `<org>.visualstudio.com/<project>/`, `%20` decoded); an MCP create, its `owner` and `repo`, or its `project`.
- **Cannot be told** (no flag, a shell variable in the value, a URL held in a variable): the direct create is stopped, and the reason says how to name the project. A create-skill run always names it, or it is stopped as before.
- **No runbook home** (no `Runbooks:` line naming an absolute folder, or the folder does not exist): every create is stopped, as before - the gate cannot tell what it guards.
