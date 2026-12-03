# resolve-the-ticket: NOT READY while a do-again line has no Task; the person may vouch

```mermaid
flowchart TD
    Q{the ticket's runbook has steps<br/>whose work is not yet on the board} -->|chosen| A["one check row per do-again or unproven line,
    counted when it carries a Task ID; a runbook with no
    other-environments line at all gets one row 'not
    classified' that does not count; the person may vouch
    'no work elsewhere', and the row counts as told, in
    the 'rest on your word' number"]
    Q -->|rejected| B["only a warning beside READY - the skill's own rule:
    a warning beside READY is read as READY; Sonar teams
    report 'we fix this later' creeping in"]
    Q -->|rejected| C["no change - the Production Tasks can be forgotten,
    as they were across the client project's 22 runbooks"]
```

Ruled 2026-12-03 by the user (Pon), "A+", after a web search. The gate asks only that the work for
the next environment is on the board, not that it is done: Scrum.org holds Done to "potentially
releasable", and teams that cannot deploy each sprint keep release criteria apart (Productboard,
Microsoft Engineering Playbook). A hard block is the recognised form (Jira "required links"
validators on the Done transition; automation only acts after the fact); the override follows the
SonarSource practice of blocking with a deliberate, visible escape. resolve-the-ticket still writes
nothing to the tracker: guide-and-verify creates the Tasks (ADR 0426). Tickets already closed are
not checked again, so only tickets checked from now on meet the gate.
