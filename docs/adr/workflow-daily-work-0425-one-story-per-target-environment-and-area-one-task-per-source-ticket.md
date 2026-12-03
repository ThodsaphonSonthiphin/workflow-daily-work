# guide-and-verify: one Story per target environment and area, one Task per source ticket under it

```mermaid
flowchart TD
    Q{how many tickets carry the work<br/>to do again in another environment?} -->|chosen| A["one Story per target environment and area
    (found open, or proposed new), one Task under it
    per source ticket; the Task's Work lists every step
    to do again, each linked to its runbook step"]
    Q -->|rejected| B["one Task per source ticket under that ticket's
    own Story - deploy day is spread over many Stories"]
    Q -->|rejected| C["one Task per step - one Deployment section
    of five steps would give five cards"]
```

Ruled 2026-12-03 by the user (Pon), option A. It follows the pattern the client project's board
already had: a User Story "Run the <sync> in Production" under the area's Feature, with a child
Task for its largest piece, carrying the Production part of a Staging Task. Before proposing a
Story the skill looks for an open one for the same environment and area; a step big enough to be
its own Task stays its own Task under the same Story.
