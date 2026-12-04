# The gate installs with the skills, and the skills check that it is installed

```mermaid
flowchart TD
    Q{"how does the gate hook get onto a machine
    without the person having to remember it?"} -->|chosen| C["one script in dev-workflows, registered by the
    plugin's hooks.json and by the install scripts in
    ~/.claude/settings.json (no duplicate entry);
    resolve-the-ticket and ado-create-work-items stop
    and name the install command when it is missing"]
    Q -->|rejected| A["plugin install only: the standard way, but this
    PC loads the skills as copies; moving it is its own job"]
    Q -->|rejected| B["install scripts only: a hand copy or npx skills
    skips the hook and nothing says so"]
    Q -->|rejected| D["a hook in the skill's own frontmatter: runs only
    after the skill is loaded and is cleared by /clear,
    so a direct create command is never checked"]
```

Decided 2026-12-04 by Pon ("C"), whose concern was forgetting the install ("อยากให้ตอนติดตั้งสกิลมันทำอัตโนมัติ กลัวลืม").

Hooks reach a machine in the usual ways: a plugin's `hooks/hooks.json` when the plugin is enabled, or a settings file. On this PC the dev-workflows skills are copies in `~/.claude/skills` and the plugin is not enabled, so a plugin-only hook would never run.

- **One source:** the gate script lives in `plugins/dev-workflows/hooks/`.
- **Two registrations:** the plugin's `hooks.json` (plugin installs), and an install step - `scripts/sync-personal-skills.ps1` and a standalone install script - that adds one PreToolUse entry to `~/.claude/settings.json`, matched on `Bash|PowerShell`, and does not add it twice.
- **The self-check:** when resolve-the-ticket or ado-create-work-items starts, it reads `~/.claude/settings.json` (and whether the plugin is enabled). If the gate is not registered, it stops before any tracker write and names the install command. So a forgotten install is caught however the skills were copied.

Rejected for now, not for ever: moving this PC to the plugin install (option A) is the cleaner long-term setup and gets its own ticket.
