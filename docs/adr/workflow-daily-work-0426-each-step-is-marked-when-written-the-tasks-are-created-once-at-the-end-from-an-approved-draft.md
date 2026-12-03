# guide-and-verify: each step is marked when written; the Tasks are created once, at the end, from an approved draft

```mermaid
flowchart TD
    Q{when is the work for another<br/>environment put on the board?} -->|chosen| A["mark each step as it is written:
    'Other environments: do again in Production -
    because <why it does not travel>'; at the end one
    draft (Story found or new, its Tasks), the user says
    yes, then the Tasks are created and each line gets
    its Task ID"]
    Q -->|rejected| B["create or edit the Task as each step is written -
    many writes to the board, and a Corrected step
    leaves a stale line on the card"]
    Q -->|rejected| C["mark nothing, collect at the end -
    a step nobody marked is easy to miss"]
```

Ruled 2026-12-03 by the user (Pon), option C, after a web search for the industry pattern. The
closest pattern found is ServiceNow ReleaseOps, which records manual tasks in the first
environment and clones the completed ones when the release is promoted ("Clone/Copy Completed
Deployment Request Tasks - recreates completed manual tasks when promoting the release (e.g., from
TEST to PROD)"); Octopus makes the same point that a manual deployment is written down while it is
done. The line is written while the reason is known. The board is written once, after the user
has seen the draft, because a board item is seen by other people. After creation the runbook's
outcome log gets one dated line with the Task IDs.
