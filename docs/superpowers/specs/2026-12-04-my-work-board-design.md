# my-work: a pick-up board with the GitHub pull request of every ticket

> **Partly superseded 2026-12-08:** the pick-up sort and the do-next rule changed (ADR 0474, spec 2026-12-08-my-work-knowledge-base-design.md).

- **Date:** 2026-12-04
- **Skill:** `plugins/ado-backlog/skills/my-work/SKILL.md` and `plugins/ado-backlog/scripts/my-work.cs` (ado-backlog plugin); the generated copy `skills/my-work/` follows
- **Decisions:** ADRs `workflow-daily-work-0452` (+ amendment 1) and `workflow-daily-work-0453`; decision log rows D-001 to D-009 in `docs/decisions.md`
- **Glossary:** `CONTEXT.md`, section "my-work terms" (Pick-up work, Container, Blocked ticket, Waiting for review, Later sprint)
- **Measured against:** Azure DevOps organization `mackaygoodwin`, project `Elevate`, and GitHub `mackaygoodwin/MG-Elevate`, read 2026-12-04

```mermaid
graph TD
    D["/daily start"] --> S["my-work.cs"]
    S --> A["Azure DevOps: WIQL @Me, fields,<br/>child + predecessor links, iterations"]
    S --> G["GitHub (gh): open PRs that involve me,<br/>my PRs merged in 30 days, then one view per PR"]
    A --> J["join: AB#&lt;id&gt; in title/body<br/>or branch &lt;id&gt;-…"]
    G --> J
    J --> B1["Pick up next"]
    J --> B2["Waiting for review"]
    J --> B3["Blocked"]
    J --> B4["Later sprints · Containers you own"]
    J --> B5["Resolved waiting for close · Closed this sprint"]
    G --> B6["GitHub block: mine open ·<br/>waiting on me · waiting on them · stale"]
```

## 1. Why

`my-work` lists every ticket assigned to the person as one flat table, open first, and calls the top row the "do next". Against the real board it fails in eight ways (all read 2026-12-04):

| # | What the board showed | What is true | Fixed by |
|---|---|---|---|
| 1 | 29 open rows; the top row is Epic #141 | 9 of the 29 are containers the person owns (1 Epic, 6 Features, 2 Stories with children); work in hand is Task #394 | §2, ADR 0452 |
| 2 | no sprint | Sprint 3 ends 2026-12-04, Sprint 4 starts 2026-12-07; rows span Sprint 1 to 5 (Feature #142 is Active in Sprint 1) | §2 |
| 3 | #406 at the top as Active | tags `Blocked; Waiting on Lead`, predecessor #460 (the release owner, Active) | §2 |
| 4 | no GitHub | the work item carries no GitHub link (no Boards-GitHub connection); the join exists only as `AB#<id>` in PR titles/bodies and the `<id>-…` branch name; #405 ↔ PR #64 merged, #394 ↔ PR #72 open | §4, ADR 0453 |
| 5 | `github-my-work` lists issues: none here | the project's GitHub holds pull requests only: 1 open PR of the person, 4 PRs of a teammate the person reviewed, 16 open PRs in all | §5 |
| 6 | `AZDO_ORG is not set` unless typed each run | the organization is the person's, set nowhere | §7, D-006 |
| 7 | titles cut at 58 characters | the prefix `[Sprint 2.7] Task (AB#196): ` uses 28 of them | §8, D-008 |
| 8 | `✓ 14 completed` | 14 Stories Resolved and waiting for the client's close (oldest #143, 29 Oct); 6 Tasks Closed are not counted at all | §6, D-007 |

The web alternatives (a static HTML renderer, a Claude artifact, a hosted app) were weighed and set aside for this design (D-005); the pick-up and match rules below are written so a later renderer reuses them.

## 2. The board

Only tickets assigned to the person appear in any block (ADR 0040 stands). A ticket lands in exactly one block, tested top-down:

```mermaid
flowchart TD
    T["ticket assigned to me, not Closed/Removed"] --> C{"has a child?"}
    C -->|yes| CONT["Containers you own<br/>(ids by type)"]
    C -->|no| D{"State Resolved?"}
    D -->|yes| RES["Resolved, waiting for close (count, oldest)"]
    D -->|no| B{"tag contains Blocked, or a Predecessor<br/>not in a Completed state?"}
    B -->|yes| BL["Blocked<br/>(tag text + blocker id, title, owner, State)"]
    B -->|no| W{"matched PR open, not draft, review<br/>required or approved-not-merged?"}
    W -->|yes| WR["Waiting for review<br/>(PR, state, reviewers, since)"]
    W -->|no| P{"iteration = current sprint,<br/>or State Active?"}
    P -->|yes| PU["Pick up next"]
    P -->|no| L["Later sprints (ids by sprint)"]
```

Order inside **Pick up next**: current sprint first, then Active before New, then Priority, then id. A ticket with no iteration is pick-up only when Active. *Changes requested* on the PR, or a merged PR with the ticket still open, is Pick up next (there is work: fix, or check and resolve).

Blocks print in this order: header lines, Pick up next (table), Waiting for review, Blocked, Later sprints, Containers you own, the two finished lines (§6), then the GitHub block (§5). An empty block prints nothing, except Pick up next, which prints "nothing to pick up" with the counts.

Header lines:

```
  Sprint 3 · ends today · Sprint 4 starts Mon 7 Dec
  29 open: 7 pick up · 1 waiting for review · 1 blocked · 11 later · 9 containers
```

"Current sprint" is the iteration the team's iterations API marks `timeFrame: current`; "ends today" / "ends in n days" from its `finishDate`; the next sprint from the first `future` one. With no team iterations (a project without sprints), the sprint column and header line are omitted and Pick up next is "Active, or New with no iteration".

The project groups stay: one set of blocks per Azure DevOps project, largest first, as today.

## 3. What is read

```mermaid
sequenceDiagram
    participant M as my-work.cs
    participant Z as az (Entra token)
    participant A as Azure DevOps REST 7.1
    participant H as gh (GitHub CLI)
    M->>Z: account get-access-token --resource 499b84ac-…
    M->>A: POST wiql: AssignedTo = @Me AND (State NOT IN (Closed, Removed) OR ClosedDate >= @Today-30)
    A-->>M: ids (51 today)
    M->>A: POST workitemsbatch: Id, Type, Title, State, TeamProject, Priority, Parent, IterationPath, Tags, ClosedDate
    M->>A: POST wiql (WorkItemLinks): Hierarchy-Forward and Dependency-Reverse from those ids
    M->>A: POST workitemsbatch: the blockers' Title, State, AssignedTo
    M->>A: GET work/teamsettings/iterations per project (current, future)
    M->>H: search prs --involves=@me --state=open --json repository,number,updatedAt,author,isDraft,title
    M->>H: search prs --review-requested=@me --state=open
    M->>H: search prs --author=@me --merged --merged-at=">=today-30d"
    loop every PR not stale
        M->>H: pr view <url> --json headRefName,body,title,isDraft,reviewDecision,reviewRequests,latestReviews,commits,statusCheckRollup,mergedAt,state
    end
    Note over M,H: any gh failure → one line "GitHub: unavailable (reason)", board continues
    M-->>M: join, classify, render
```

- The 30-day window for Closed tickets serves §6; Resolved tickets are read as today (they are not Closed).
- `gh search prs` returns no review state, so one `gh pr view` per non-stale PR follows (ten today). A PR stale by D-002 (no update for 30 days) gets no view call. `--involves=@me` covers author, assignee, mention and commenter only, so a second search `--review-requested=@me` brings in the pull requests whose review was asked of the person (final review, 2026-12-04).
- `AZDO_INCLUDE_CLOSED=true` keeps its meaning (every Closed/Removed ticket, in the full tables).
- Every call stays read-only. Nothing is written to either tracker.

## 4. Ticket ↔ pull request (D-004)

A PR of the person matches ticket `<id>` when its title or body contains `AB#<id>` (whole number: `AB#40` does not match `AB#405`) or its head branch starts with `<id>-`. Candidates are the person's open PRs and the person's PRs merged in the last 30 days; when several match, the newest by `createdAt` wins. Example today: PR #48 carries no `AB#` and matches #408 by its branch `408-fix-stale-integration-tests`.

The GitHub cell of a ticket row:

| situation | cell |
|---|---|
| no match | `–` |
| open, draft | `PR #n · draft` |
| open, review required | `PR #n · review required · waiting: <requested reviewers>` |
| open, changes requested | `PR #n · changes requested · by <reviewer>` |
| open, approved, not merged | `PR #n · approved · waiting: merge` |
| merged | `PR #n merged <d Mon>` |
| checks failed or still running (any open state) | `… · ✗ checks` appended |

Reviewer names are GitHub logins as `gh` gives them.

## 5. The GitHub block (D-001, D-002, D-008)

Read from all of GitHub, no setting: open PRs that involve the person, grouped by repository (`owner/name`), repositories with the most PRs first.

| list | rule |
|---|---|
| Mine, open | author is the person: `#n <branch> · <state> · waiting: <reviewers>` |
| Waiting on me | review requested of the person; or the person has reviewed it and the author pushed a commit after the person's last review |
| Waiting on them | the person's last review was *changes requested* or *commented* and no commit came after it |
| stale | no update for 30 days: one line, repository and ids, no view call |

A PR that involves the person only by a comment or a mention, with no review by the person (today: #62, where the person commented) is in none of the three lists; it is named in a closing line `also commented on / mentioned in: #62`. Today's output:

```
▌ GitHub
  mackaygoodwin/MG-Elevate
    Mine, open ........ #72 394-raw-allow-list · review required · waiting: reviewer-a, reviewer-b
    Waiting on me ..... none
    Waiting on them ... #69 #63 #39 #66(draft) reviewer-a · changes requested, nothing pushed since
    also commented on / mentioned in: #62
  stale (>30 days) ... ThodsaphonSonthiphin/workflow-daily-work #13 #5 #2 · ThodsaphonSonthiphin/exercise #2
```

## 6. The finished lines (D-007)

```
  Resolved, waiting for close: 14 (oldest #143, 29 Oct) · Closed this sprint: 405 408 404 402
```

"Closed this sprint": `ClosedDate` on or after the current sprint's `startDate`; with no sprints, the last 14 days. `AZDO_SHOW_DONE=true` prints the full Resolved and Closed tables as today.

## 7. Configuration and failure (D-006, ADR 0453)

- `AZDO_ORG` is set once per person in `~/.claude/settings.json` under `env`. The SKILL shows that, with a placeholder value `<your-organization>` and the glossary's warning that it is the bare name, not a URL or tenant. The script's error names the file.
- `gh` missing, not logged in, or any `gh` call failing: one line `GitHub: unavailable (<first line of the error>)` under the header; the GitHub column prints `?` and the GitHub block is skipped. Waiting for review cannot be computed then, so those tickets fall through to Pick up next.
- `az` failing stops the run as today (no board without the tracker).
- `NO_COLOR`, the OSC 8 links on `#` and PR numbers, and the pipe-safe plain output stay.

## 8. Rendering (D-008)

Columns: `#`, `State`, `Sp` (`S3`, blank when no iteration), `Type` (`US` for User Story, else as today), `Title`, `GitHub`. Title drops a leading `[Sprint n.m] <Type> (AB#id): ` or `[Sprint n.m] ` prefix; width cap 40. The second line of a Waiting for review or Blocked row (reviewers / blocker) is indented under the title. Terminal-diagram rules apply: box-drawing, monospace, under 110 columns.

## 9. Files touched

| file | change |
|---|---|
| `plugins/ado-backlog/scripts/my-work.cs` | the reads of §3, the classification of §2, the join of §4, the GitHub block of §5, the lines of §6, the rendering of §8; `--fixture <dir>` and `--json` (§10) |
| `plugins/ado-backlog/skills/my-work/SKILL.md` | the board's blocks and rules in the reader's words, `gh` as optional prerequisite, `AZDO_ORG` in settings.json, the GitHub column and block, after-listing hand-offs (`resolve-the-ticket` for the first pick-up row, `review-pr` for a PR waiting on me) |
| `plugins/ado-backlog/README.md`, `QUICKSTART.md` | the `my-work` row and line |
| `plugins/dev-workflows/skills/daily/SKILL.md`, `PLAYBOOK.md` | START says "the board: your Azure DevOps tickets with their GitHub pull requests"; `github-my-work` is still the twin for a GitHub-Issues project |
| `plugins/ado-backlog/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | ado-backlog 0.3.1 → 0.4.0 (both files; ADR 0056: global max) |
| `skills/my-work/` | regenerated by `scripts/generate_skills_tree.py`; `check_skills_tree.py` must pass |
| `~/.claude/skills/my-work/` | refreshed by `scripts/sync-personal-skills.ps1` after merge |
| `docs/adr/…0452`, `…0453`, `docs/decisions.md`, `CONTEXT.md`, `CLAUDE.md` | written during grilling |

## 10. Tests (D-009)

`my-work.cs` takes `--fixture <dir>` (JSON files that stand in for each `az`, Azure DevOps and `gh` answer, in the shape the real calls return) and `--json` (the classified board as JSON instead of the table). A Python test, `plugins/ado-backlog/scripts/test_my_work.py`, runs `dotnet run` with `UseAppHost=false` (ADR 0439) against a fixture captured from the 2026-12-04 board, anonymized, and asserts: #141 is a container, #394 is waiting for review on PR #72 with two reviewers, #406 is blocked by #460, #399 is pick-up though in Sprint 4, #466 is later, #48's branch matches #408, the stale line holds four PRs, the finished line counts the fixture's two Resolved tickets with #143 oldest and lists 405 408 404 402 (395, closed before the sprint, excluded), and a `gh` failure fixture yields the unavailable line with #394 in pick-up. Each task of the plan writes its failing test first.

## 11. Out of scope

- An HTML renderer (D-005), a web app, more than one organization per run, writing to either tracker, `github-my-work` (unchanged), the Boards-GitHub connection.

## 12. Assumptions stated

- The branch and `AB#` conventions of `MG-Elevate/CLAUDE.md` hold for the person's PRs; a PR with neither shows `–` on its ticket row and still appears in the GitHub block.
- The project's process is Agile-like: Resolved exists on Stories and Bugs, Tasks go New → Active → Closed. The classification uses state categories where the API gives them (Completed), so Scrum/Basic processes work; the "Resolved, waiting for close" line is empty for them.
