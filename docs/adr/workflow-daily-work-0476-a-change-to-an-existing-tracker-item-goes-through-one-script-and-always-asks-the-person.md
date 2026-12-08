# A change to an existing tracker item goes through one script, and its real run always asks the person

```mermaid
flowchart TD
    Q{"how is 'a tracker write only on the
    person's yes' kept for a tag, a comment
    or a link on an existing ticket?"} -->|chosen| A["one script, update-ticket.cs, dry run by
    default; the tracker gate denies a direct
    update command and answers 'ask' on the
    script's real run, in every permission mode"]
    Q -->|rejected| B["leave these writes ungated (ADR 0454's scope):
    the yes rests on the agent's memory of a rule"]
    Q -->|rejected| C["my-work.cs gains a write mode: the program
    that reads the board every morning could write"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Amends:** ADR 0454 and ADR 0456 (comments, links, tags and field updates on an existing item were out of the gate's scope; they are now in it)

Decided 2026-12-08 by Pon: "a" (question 4).

## The rule

- `plugins/ado-backlog/scripts/update-ticket.cs` takes an input file of operations on existing tickets: add or remove a tag, add a comment, remove a Predecessor link, set State. It prints the before and after of each ticket (the dry run prints each patch body) and writes nothing unless `AZDO_DRY_RUN` is the literal `false`, as `create-backlog.cs` does.
- Each operation carries the ticket's revision as read when the draft was made. The real run reads the revision again and stops on a difference: the ticket moved, draft again.
- `tracker-gate.py` (PreToolUse, `Bash|PowerShell`):

| command | verdict |
|---|---|
| `update-ticket.cs` with `AZDO_DRY_RUN=true`, or with the variable not set to `false` in the command and the environment | not checked (writes nothing) |
| `update-ticket.cs` real run | `permissionDecision: "ask"`, the reason lists the operations |
| ADO REST `PATCH` to `_apis/wit/workitems/<id>`, `POST …/comments`, `az boards work-item update`, `az boards work-item relation add/remove` | deny: "change a ticket through update-ticket.cs" |
| GitHub: `gh issue edit`, `gh issue comment`, `gh issue close` | unchanged in this design (the GitHub twin of the script is later work) |

## Consequences

- The rule holds for every skill, not only my-work: resolve-the-ticket and guide-and-verify change tags and comments through the same script. Their SKILL files say so in the same change.
- my-work proposes only two kinds of operation: the `Blocked` tag with its comment, and its removal (D-017). It never proposes removing a Predecessor link to another person's ticket.
- A pull-request comment or review on GitHub is not a tracker item and is not gated here.
