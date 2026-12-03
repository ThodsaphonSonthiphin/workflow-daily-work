# guide-and-verify: work to do again in another environment or system becomes a tracker ticket

```mermaid
flowchart TD
    Q{a runbook step must be done again<br/>in another environment or system,<br/>such as Production} -->|chosen| A["a tracker work item (Story or Task) for that work,
    so it sits on the board with an owner and a state"]
    Q -->|rejected| B["a section at the end of each runbook -
    on deploy day the person opens every runbook
    (about 10 files) and has no order across tickets"]
    Q -->|rejected| C["a separate -prod file per ticket -
    the same hunt as B with twice the files"]
    Q -->|rejected| D["one list file per project with a marker in each step -
    one file to open, but a file nobody is assigned to
    and the board does not show"]
```

Ruled 2026-12-03 by the user (Pon) in a client-project session, after that project's 22 runbooks
were found to hold no single list of the steps Production needs again: the Production work was
spread over Deployment sections, Status lines, notes under steps, Decisions rows, and one
Production ticket that had no runbook yet. Pon's answer: "create an ADO ticket, Story or Task, for
what must be done again in the other system". The runbook keeps the steps as done in the first
environment; the ticket carries the work for the next one.
