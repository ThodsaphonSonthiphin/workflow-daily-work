---
description: The morning board — your Azure DevOps tickets, pick-up work first, each with its GitHub pull request, plus the pull requests waiting on you. The daily "what's on my plate / what should I work on next" view.
---

Use the **my-work** skill to print the board.

Run (PowerShell):

```
$env:UseAppHost = "false"
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs"
```

Needs `az login` and `AZDO_ORG` set once in `~/.claude/settings.json` (`env.AZDO_ORG`); the GitHub
CLI (`gh auth login`) is optional. Add `$env:AZDO_SHOW_DONE = "true"` to print the Resolved and
Closed tables. After it prints, name the first row of **pick up next** as the do-next and ask what
I want to do.
