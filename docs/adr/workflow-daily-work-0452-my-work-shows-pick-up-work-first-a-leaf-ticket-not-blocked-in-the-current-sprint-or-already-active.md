# my-work shows pick-up work first: a leaf ticket, not blocked, in the current sprint or already Active; containers, later sprints and blocked tickets collapse to their own blocks

> **Amended 2026-12-08 by ADR 0474** (amendment 2): Active sorts before New in every sprint; the first row of Pick up next is no longer the do-next - the pick is.

```mermaid
flowchart TD
    Q{"what does the morning board answer?"} -->|chosen| A["'what can I pick up now': leaf tickets (no child)
    that are not blocked and sit in the current sprint
    or are already Active, first; blocked tickets with
    their blocker, later-sprint tickets and the
    containers the person owns each collapse to one block"]
    Q -->|rejected| B["the flat list of everything assigned, with Sprint,
    blocked and GitHub columns added: the first row
    is still the Epic the person owns, not work"]
    Q -->|rejected| C["a tree: one block per parent Story with its Tasks
    beneath, the '[Sprint 2.7] Task (AB#196):' prefix
    stripped: context for each Task, but eleven open
    Stories make eleven headers before the first Task"]
```

- **Status:** Accepted
- **Date:** 2026-12-04
- **Amends:** ADR 0040 (my-work lists *my assigned work*; that identity stays: every block holds only tickets assigned to the person)

Decided 2026-12-04 by Pon: "a".

## Context

On the Azure DevOps project where the skill runs today (29 open items assigned to Pon, read 2026-12-04), nine of the "open" rows are containers the person owns as a courtesy (one Epic, six Features, two Stories with children). The script's rule "the top row of each project group is the do-next" named the Epic. The sprint (the current one ends that day), a `Blocked` tag with a Predecessor still Active, and the state of the GitHub branch or pull request for a ticket were all invisible, so the board could not say which ticket to open.

## The rule

- **Pick up next**: a ticket with no child, not blocked, whose iteration is the current sprint or whose State is Active (started in any sprint). Sorted current sprint first, then Active before New, then priority, then id.
- **Blocked**: a leaf whose tags contain `Blocked`, or that has a Predecessor link to a ticket not yet in a Completed state. Shown with the tag text and the blocker (id, title, owner, State).
- **Later sprints**: a leaf in a future iteration, not yet Active.
- **Containers you own**: tickets with a child, listed by type as ids only.

Only tickets assigned to the person appear in any block. A blocker in the Blocked block is shown as the reason, not listed as the person's work.

## Consequences

- The script reads `System.Parent`, `System.IterationPath`, `System.Tags`, the child and Predecessor links, and the team's iterations (which one is current).
- The `daily` START station's wording "ADO task hub" stays true; what it prints changes shape. The GitHub block and the per-row GitHub column are decided separately.
- ADR 0040's reason for keeping my-work untouched (not anyone-can-take work) still holds; this ADR changes the order and grouping of the person's own tickets only.

## Amendment 1 (2026-12-04, Pon "a")

A fifth block, **Waiting for review**, sits between Pick up next and Blocked. A leaf ticket goes there when its matched pull request (D-004) is open, not a draft, and its review decision is *review required* or *approved but not merged*. The row shows the pull request, the state, whom it waits on and since when. *Changes requested* returns the ticket to Pick up next (there is work to do); a merged pull request with the ticket still open is Pick up next too (check, then resolve), unless the ticket is Blocked.

Rejected: folding it into Blocked as "Waiting on others" (a release the lead owns and a one-day review wait would read the same); keeping it in Pick up next at the bottom (the first row of Pick up next would not always be work in hand).
