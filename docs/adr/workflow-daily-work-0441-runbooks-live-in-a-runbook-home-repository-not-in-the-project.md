# guide-and-verify and resolve-the-ticket keep a ticket's runbook in the runbook home named in CLAUDE.md, a git repository of its own, not in the project's repository

```mermaid
flowchart TD
    Q{"where does a ticket's runbook live?"} -->|chosen| H["in the runbook home a CLAUDE.md names
    ('Runbooks: <folder>'): subfolder ado-<org>-<project> or
    gh-<owner>-<repo>, snapshots beside it; the home is its own
    git repository, committed there; no home named: the
    project's own convention, as before"]
    Q -->|rejected| P["in the project's repository (before): runbooks and
    hundreds of snapshot files fill the project's history
    and its git status"]
    Q -->|rejected| I["in the project, git-ignored: no history at all, and a
    runbook made in a worktree dies with the worktree"]
    Q -->|rejected| F["a fixed path such as C:\runbook written into the skill:
    the plugin is used on other machines and by other people"]
```

Decided 2026-12-04 by Pon: "แก้สกิลที่สร้าง runbook ด้วย ไม่ให้เอา runbook เข้า git เป้าหมายคือมันรกไป", then "เปลี่ยนใหม่ สร้าง folder ใน drive c ชื่อ runbook แล้วให้ทุกโปรเจ็คมาดูที่นี่ folder runbook commit ได้ปกติ", then "เอาตามนี้" to the layout by tracker project.

Measured on MG-AI-Creditor-Enquiry-Agent before the move: 22 tracked runbooks and 358 tracked snapshot files out of 692 tracked files; 50 uncommitted files, 8 of them runbooks. Moved the same day to `C:\runbook\ado-mackaygoodwin-elevate\` (408 files, SHA-256 identical before the path rewrite).

Why by tracker project and not by repository: a runbook belongs to a ticket, and one ticket's work can span repositories (Task #394 worked in MG-Elevate and in the private work-log repository). The ticket URL names the tracker project, so the folder is found one way.

Change: `guide-and-verify/SKILL.md` gains "Where the runbook lives"; `resolve-the-ticket/SKILL.md` step 2 searches the home by path (search tools of the project never reach it). The home is a setting of the user (`Runbooks: <folder>` in `~/.claude/CLAUDE.md`, a project's CLAUDE.md / AGENTS.md wins), not a path in the skill.
