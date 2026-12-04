# Decision maps live in a map home named in CLAUDE.md, outside the project; a project's own line wins, and workflow-daily-work keeps its maps in the repo

```mermaid
flowchart TD
    Q{"which projects keep their decision maps
    outside the project's repository?"} -->|chosen| A["every project, in the map home named by a
    'Decision maps: folder' line in ~/.claude/CLAUDE.md;
    a project's CLAUDE.md / AGENTS.md line wins, and
    workflow-daily-work's says docs/decision-map"]
    Q -->|rejected| B["every project, workflow-daily-work too: its 3 maps
    leave GitHub, and the 15 ADRs that name a map path
    point at a folder only one machine has"]
    Q -->|rejected| C["client tracker work only: the personal projects
    keep a history that is mostly map commits"]
    Q -->|rejected| S["no change, docs/decision-map/ in every repo (ADR 0042):
    each worktree holds its own copy, so a claim made in
    one is not seen in another, and a ticket worked in the
    client code repository has its map in a different one"]
```

- **Status:** Accepted (scope). The folder, the layout, the Map pointer, the `Detail:` shape, the move of the existing maps and the folder choice without a ticket are ADRs 0443-0448.
- **Date:** 2026-12-04
- **Partly supersedes:** ADR 0042 (a local map lives in `docs/decision-map/<slug>/`) for
  every project whose map home is not `docs/decision-map`.

Decided 2026-12-04 by Pon: asked "แก้สกิลที่สร้าง decison map ให้เก็บไว้ที่ c/dicisoin map ดีไหม", then "เอา A".

Measured before the decision on Pon's machine, 9 maps in 6 projects (client names left out; this repository is public):

| project | map files / all files | commits touching a map / all | remote | ADRs naming a map path |
|---|---|---|---|---|
| a client project's work-log repository | 63 / 326 | 60 / 124 | none | 43 |
| a personal project (task-system sync) | 23 / 51 | 6 / 6 | none | |
| a personal project (notes feed) | 10 / 15 | 2 / 2 | none | |
| workflow-daily-work | 36 / 1210 | 41 / 682 | GitHub | 15 |
| two folders that are not git repositories | their maps have no history | | | |

Three reasons for a home outside the project, the first shared with runbooks (ADR 0441):

1. **History.** Half of the client work-log repository's commits are map commits.
2. **One map, whichever repository the work is in.** The client's tickets are worked in
   five worktrees of the client code repository; their map is in the work-log repository.
3. **Claims across worktrees.** `work-map` says both "claim first, so a session a minute
   later sees it" and "for genuine isolation give each session its own git worktree". With
   the map in the repository, each worktree has its own copy, and a claim made in one is
   invisible in the others. A map outside every worktree is read by all of them.

Why workflow-daily-work keeps its maps: they are the design record of this plugin, already
on GitHub (backed up and visible), cited by 15 ADRs, and 3% of its files. Its worktree
claim problem is met by the GitHub backend instead, which `practice-english-writing`
already uses.

The home is a setting of the user, as `Runbooks:` is (ADR 0441): a fixed path in the skill
was rejected there because the plugin is used on other machines and by other people. With
no line anywhere, the skills keep `docs/decision-map/` as before.
