# problem-description saves the walkthrough to the system temp folder: it is read once and not kept

```mermaid
flowchart TD
    Q{"where does the finished
    walkthrough .html go?"} -->|chosen| A["the system temp folder:
    temp/problem-description/name.html;
    the reader opens it once, nothing
    lands in the project"]
    Q -->|rejected| B["the open project's docs/problem-description/
    (ADR 0379): every walkthrough becomes an
    untracked file in a repo that never
    keeps it"]
    Q -->|rejected| C["the harness's own session scratchpad:
    a different place on every harness,
    and on some the person cannot see it"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Supersedes:** the save location in ADR 0379 ("the skill saves the file to
  docs/problem-description/"); the rest of ADR 0379 (no publish step, a page that fits an
  embedded viewer) still holds.

Decided 2026-12-08 by Pon: "skill problem descripton ต้องสร้าง fileใน temp อ่านครั้งเดียวตลอด ไม่เก็บ".

A walkthrough explains one problem to one reader at one moment. Pon reads it once and does
not come back to it. Saving it in the open project left untracked folders behind: on
2026-12-08 the MG-Elevate repo had `docs/problem-description/` with two walkthroughs in it
that were in no commit and that no one would commit.

The skill now writes `<temp>/problem-description/<name>.html`, where `<temp>` is the system
temp folder (`%TEMP%` on Windows, `$TMPDIR` or `/tmp` elsewhere). The verify-and-move step
still runs, now in the other direction: a file the harness put in the project, in its own
scratch folder or under a generic name is moved to temp, so nothing is left in the project.
The skill never commits a walkthrough and does not offer to.

When the person names a path, or asks to keep the walkthrough, the skill uses their path, as
it did before.

The system temp folder, not the harness's session scratchpad: the skill must work the same
on Claude Code and Antigravity (CLAUDE.md, harness-neutral skills), and the system temp
folder is one place both can name and the person can open. `my-work` keeps its day folder
under the same `<temp>` (ADR 0477).
