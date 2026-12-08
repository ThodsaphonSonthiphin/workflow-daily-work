---
title: Briefing sources - does step 2 search the user's knowledge base for answers already given?
type: grilling
mode: HITL
status: open
assignee: 
blocked_by: []
gist: 
---

## Question

Step 2 searches the project, the runbook home and the Decision map home, but not the place where the user keeps copied emails, chats and meeting notes. On a client ticket (2026-12-04) the plan stage opened a Decision ticket asking two people which counts were right and who reads the tables; the tech lead had answered both by email two weeks before, and the email was copied into the user's knowledge base (the raw copy, and a wiki page written from it). Three decisions were made without that answer and redone the same day. Proposed: step 2 reads a `Knowledge base: <folder>` line from the project's CLAUDE.md / AGENTS.md or the global ~/.claude/CLAUDE.md (as it reads `Runbooks:`), searches it by the ticket's number, its parent's and each open point's key terms, and an open point a message there answers goes into the briefing with its source (who, date, file) as decided, not as a question. Questions: (1) is a CLAUDE.md line the right way to find the folder, as for runbooks? (2) which parts are searched - raw copies only, or also pages written from them? (3) how is an answer found there shown in the open-points table (a group, or a column)? (4) what may be quoted from it into a repo file, given repo-data-rules?

**2026-12-08:** questions 1 and 2 answered by D-018 (my-work): a `Knowledge base:` line; wiki pages first, the raw copy only to confirm a statement a tracker draft rests on. Questions 3 and 4 stay open.

<!-- decision-map:graph:start -->
```mermaid
graph TD
    ME["briefing-sources (this ticket)"]
```
<!-- decision-map:graph:end -->
