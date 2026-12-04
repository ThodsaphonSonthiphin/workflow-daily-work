# resolve-the-ticket sends every gap that needs a decision to the ticket's Decision map; it offers grill-then-plan only when the person names it

```mermaid
flowchart TD
    Q{"a check row needs a decision - where does the decision go?"} -->|chosen| M["the ticket's Decision map, always:
    work-map on an open Decision ticket for it;
    work-map adding it as a new ticket through its own gate
    when the map has none; chart-map when there is no map.
    A no test or fail row whose cause is an unmade decision
    takes the same route. grill-then-plan only when named"]
    Q -->|rejected| G["grill-then-plan when the map has no open ticket for it
    (before): the decision lands in an ADR and a plan,
    never on the map the family's other decisions are on"]
    Q -->|rejected| R["route by the row's result word alone (no test ->
    a test skill, fail -> debug-mantra): a row blocked on a
    decision is sent to a skill that cannot decide it"]
```

Decided 2026-12-04 by Pon: "ควรใช้ decision map เสมอ ไม่ต้องใช้ grill then plan ยกเว้นแต่ว่า user บอก" (always use the Decision map; do not use grill-then-plan unless the user says so), then "fix 1-2".

What happened: the check of MackayGoodwin/Elevate Task #394 (2026-12-04 07:28Z) had AC-1 (`no test`: the scrubber is not built because what its allow-list keeps is not decided) and AC-4 (`fail`: no decision moves the row to the Story that carries the fix). The skill's table sent the first to a test skill and the second to `debug-mantra`; the agent offered `grill-then-plan` for both instead, because 4.5 named it for a decision with no open map ticket. The ticket's family already had a Decision map (`ado-193-ips-api-feed`, 47 tickets, 3 open, none for these points). Pon asked which skill the skill named, then set the rule.

Change, `resolve-the-ticket/SKILL.md`:
- 4.5, row `differs, no decision`: the ticket's Decision map always - `work-map` on an open ticket (ADR 0355), `work-map` adding the point as a new ticket through its own gate, or `chart-map` when there is no map; `grill-then-plan` only when the person names it.
- 4.5, new paragraph "A gap that waits on a decision": a `no test` or `fail` row whose cause is an unmade decision takes that route; its test or fix comes after the decision.
- Stage 2: when `chart-map` says no map is needed, its pointer to `grill-then-plan` is not passed on (ADR 0354's one-line stop is kept).
- "Not this skill" gains a `grill-then-plan` row.

Not changed here: `chart-map`, `daily` and `why-this-logic` still name `grill-then-plan` on their own; Pon chose to change `resolve-the-ticket` only (items 1-2 of the reflection, not item 4).
