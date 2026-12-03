# Execution rulings for the Other-environments line: one Task id per environment, per-environment values, secrets, the as-built suffix, the order field, an existing Task reused

```mermaid
flowchart TD
    Q{the plan's words leave a case open<br/>while the skills are written} -->|chosen| A["six rulings, each refining the ADR it names:
    one Task id per environment on the line; a
    per-environment value is do again everywhere after;
    a secret's value is never written; the as-built
    status names the next Task; the order field is the
    process's; an existing Task is reused"]
    Q -->|rejected| B["keep the plan's first words - ' → Task #id' once
    per line, 'same' alone, StackRank on every
    process, a second Task drafted next to an open one"]
```

Ruled 2026-12-03 by the controller during plan execution; for the user to confirm at merge. Each
ruling closes a case the eval runs or the final branch review found open in ADRs 0424-0433:

1. **One Task id per environment on the write-back:** ` → Task #<id>[, Task #<id>]`, one id for
   each environment the line names, in the line's order (refines ADRs 0426, 0430). Why: a line
   `do again in Test, Production` creates two Tasks, and resolve-the-ticket must see both.
2. **A per-environment value is *do again* in every later environment**, even when the release
   would carry this environment's value; each environment's value is named, and "same" is written
   only with the value or file it names (refines ADR 0427). Why: a carried value is wrong
   wherever it must differ.
3. **A secret's value is never written** - not in a step, a line, a Task or a before-snapshot; the
   snapshot records the secret's name and version (refines ADR 0428). Why: a runbook and a card are
   read by more people than the vault is.
4. **architect-and-verify's status suffix:** `as-built (<n> of <n> rows passed, <date>); next:
   Task #<id>`, or `; next: not on the board yet` when the person declines (refines ADR 0432).
   Why: a later resume sees from the status line alone whether the next document is on the board.
5. **The order field and its direction:** a new Task gets the largest order value among the
   Story's open children plus 1; a new Story the smallest among the open Stories under its parent
   minus 1; the order field is the process's - `Microsoft.VSTS.Common.StackRank` on Agile, Basic
   and CMMI, `Microsoft.VSTS.Common.BacklogPriority` on Scrum (refines ADR 0433). Why: a Story
   sorts first and its Tasks in runbook order, never behind the board's "Show more items", on any
   process.
6. **An existing Task is reused, not duplicated:** the hand-off reads the found Story's open
   children; a Task for the same source ticket and environment gets its id written back instead of
   a new Task, and the lines it lacks are listed as changes the person makes on that card
   (refines ADRs 0425, 0426). Why: a second runbook pass, or a classify run after the hand-off,
   would otherwise put the same work on the board twice.

Consequences: the spec's §2, §4, §5 and §8 follow these rulings; the plan's write-back suffix in
its Global Constraints reads ` → Task #<id>[, Task #<id>]`. The ADRs they refine keep their text.
