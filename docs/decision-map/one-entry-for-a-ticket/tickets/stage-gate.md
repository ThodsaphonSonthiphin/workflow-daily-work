---
title: Stage gate - how does the skill stop a stage from starting early, and tracker items before the plan is done?
type: grilling
mode: HITL
status: open
assignee: 
blocked_by: []
gist: 
---

## Question

The user wants the stages forced in order (briefing -> plan -> do and verify -> check) and tracker items (Tasks) created only after the plan stage has produced a detailed plan. On a client ticket (2026-12-04) Tasks were drafted and created in the tracker while a spec item marked optional had no decision; the missing point was found only after the Tasks existed. Today step 3 proposes the next stage and the person may name another, and nothing stops a tracker write in the middle of the plan stage. Questions: (1) what counts as 'plan done' - no open Decision ticket whose Touches names the ticket, plus what written plan (each Task's work, prerequisites, Done when)? (2) when the person names a later stage while the plan is open, does the skill refuse, or say the gap and ask once? (3) where is the Task list drafted, and which skill creates it (ado-create-work-items / github-create-issues) after the gate opens? (4) a point found after the gate opened: back to the plan stage (map first), and what happens to Tasks already created? Related: briefing-sources (an answer already given), and the user's rule that every open point, optional spec items included, reaches the map.

<!-- decision-map:graph:start -->
```mermaid
graph TD
    ME["stage-gate (this ticket)"]
```
<!-- decision-map:graph:end -->
