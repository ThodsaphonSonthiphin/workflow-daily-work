# The Environment Story and its Tasks are created through ado-create-work-items, extended by three opt-in fields

```mermaid
flowchart TD
    Q{who creates the Environment Story<br/>and its Tasks on the board?} -->|chosen| A["guide-and-verify writes a backlog_input.json and loads
    ado-create-work-items (dry run, then a real run on an
    explicit yes); create-backlog.cs gains three opt-in
    inputs: an existing parent by id, Markdown fields,
    StackRank"]
    Q -->|rejected| B["guide-and-verify calls the ADO REST API itself -
    a second dry-run gate, Markdown and StackRank logic
    that drifts from the first"]
    Q -->|rejected| C["guide-and-verify drafts Markdown only and the person
    creates the cards by hand - StackRank and the links back
    to the runbook depend on hand work"]
```

Ruled 2026-12-03 by the user (Pon), option A. Measured in the script before the ruling:
`create-backlog.cs` always creates its `parent` (it cannot put Tasks under an open Story), writes
Description as HTML (`references/data-contracts.md`, "HTML fields ... must be HTML"), and sets no
`Microsoft.VSTS.Common.StackRank`, so new cards sort behind the board's "Show more items". All
three are added as **opt-in** inputs so every existing caller (classify-work-items →
findings-to-ado-backlog) behaves exactly as before: a `parent` with an `id` links to that item
and creates nothing; a Markdown format request adds the `multilineFieldsFormat` op; a StackRank
request sets it. One place creates work items, behind one gate (ADR 0002, repo as single source).

Measured again while writing the spec (same day): `BuildPatch` already writes every key of
`fields` as `/fields/<name>`, so `Microsoft.VSTS.Common.StackRank` set in `fields` already works -
the StackRank input is a documented field in `data-contracts.md`, not script code. The script code
changes are two: the existing parent by id, and the Markdown format op.

On GitHub the Environment Story maps to a milestone: `create_github_issues.py` already gets or
creates a milestone by title, so the Tasks join an existing one with no script change. If a GitHub
run needs more than that, the skill falls back to a Markdown draft the person creates by hand.
