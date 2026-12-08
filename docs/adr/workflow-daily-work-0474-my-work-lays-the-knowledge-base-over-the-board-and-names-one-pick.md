# my-work lays the knowledge base over the board and names one pick; Active work sorts before New work in every sprint

```mermaid
flowchart TD
    Q{"what does my-work answer when the
    person asks what to work on?"} -->|chosen| A["the board from the tracker first, then the
    knowledge base laid over it: work deadlines matched
    to tickets, block marks checked in both directions,
    and one pick with its reason and two alternates"]
    Q -->|rejected| B["the board only, first row of Pick up next
    is the do-next: it cannot see a deadline, an
    answer that cleared a block, or a review
    another person waits on"]
    Q -->|rejected| C["start from the knowledge base and look up
    tickets for what it mentions: no list to
    compare against, and work with no note is lost"]
```

- **Status:** Accepted
- **Date:** 2026-12-08
- **Amends:** ADR 0452 (the first row of Pick up next is no longer the do-next; the sort order changes, amendment 2 below)
- **Builds on:** ADR 0453 (one program reads the tracker and GitHub)

Decided 2026-12-08 by Pon, over eleven questions (decision log D-012 to D-020).

## Context

The board of 2026-12-08 put three Active tickets of the previous sprint in rows 11 to 13, under nine New tickets of the current sprint, and named an Active Task as the do-next while two pull requests of a teammate waited on the person's review. The knowledge base held, the same morning: what the person told the team they would do next, a block that was still not cleared, two questions marked "waiting on" a colleague that had not been sent, and two dated reminders. The board showed none of it.

## The rule

When the board is the main work of the turn (D-019), my-work runs four steps in order:

1. **Tracker first.** `my-work.cs --full` reads the tracker and GitHub and writes the day folder (ADR 0477).
2. **Dated items from the knowledge base** (D-018): work deadlines and reminders (D-012), each with its source file and date. The board always prints the date of the knowledge base's last change.
3. **Match.** Every work deadline names its ticket on the board, or says "no ticket" with a draft; on the person's yes the draft goes to resolve-the-ticket at the proposed parent (D-013).
4. **Blocks, then the pick.** Each blocked ticket is compared with the knowledge base in both directions (D-017); then one pick is named by the pick order (D-014, D-015), with its reason and the next two.

With no `Knowledge base:` line, or a folder that cannot be read, steps 2 and 3 are skipped with one line that says so, and the pick comes from the tracker and GitHub alone.

my-work never writes to the knowledge base. Putting tracker items into it is a separate job, out of scope (D-020).

## Amendment 2 to ADR 0452: the sort of Pick up next

Active before New first, then current sprint before other sprints, then priority, then id. The team's order (D-015) is applied in step 4 when the pick is chosen, not in the table's sort, because it is read from the knowledge base. A started ticket of an earlier sprint is work in hand and no longer sorts under unstarted work.

A ticket blocked only by Predecessors that are the person's own open tickets stays in Blocked; its Predecessor is marked "unblocks #n" in Pick up next and wins a tie.

## Consequences

- The SKILL's description no longer says "Read-only - it lists, it never changes anything". It says what it may change and how: an existing ticket's `Blocked` mark, through one script, on the person's yes (ADR 0476).
- The steps are checked by a hook (ADR 0475).
- `github-my-work` is unchanged.
