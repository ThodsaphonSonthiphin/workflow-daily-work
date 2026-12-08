# my-work: knowledge base, one pick, day folder and gates - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use sp-subagent-driven-development (recommended) or sp-executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** my-work reads the tracker and GitHub, keeps a day folder in temp, lays the knowledge base over the board, names one pick, and two hooks hold the agent to the four steps and to the person's yes before any change to an existing ticket.

**Architecture:** `my-work.cs` gains `--full` (day folder, raw answers, fingerprints, reuse on a second run, the "since" line), the new sort, `unblocks`, Blocked-row tag date and comment, and the two CLAUDE.md lines. The agent writes `findings.json` (the check record); `check_my_work.py` checks it and a Stop hook (`my-work-gate.py`) runs the checker. A new `update-ticket.cs` is the only way to change an existing ticket, and `tracker-gate.py` answers `ask` on its real run and `deny` on direct update commands.

**Tech Stack:** .NET 10 file-based C# programs (`dotnet run x.cs`), Python 3.12 standard library (hooks run as `python -I`), pytest 9, PowerShell 5.1 install scripts.

**Spec:** `docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md` (ADRs `workflow-daily-work-0474` to `0477`, decision log D-012 to D-021). Read it before any task.

**Amended after the pre-flight scan (rulings P1-P13, D1-D3, R1-R2)** - `.superpowers/sdd/2026-12-08-my-work-knowledge-base/preflight-scan.md` and the rulings in `progress.md` of the same folder.

## Global Constraints

- Work only in the worktree `C:\Repo\workflow-daily-work\.claude\worktrees\my-work-knowledge-base`, branch `my-work-knowledge-base`. Never commit on `main`.
- **No `Co-Authored-By` or any other Claude attribution line in any commit message.** Commit subjects follow the repo style: `feat(ado-backlog): …`, `fix(…)`, `test(…)`, `docs(…)`, naming the ADR or decision id.
- Run every `dotnet run` with `UseAppHost=false` (ADR 0439; `$env:UseAppHost = "false"` or the test helper's env).
- Hooks and checkers: Python standard library only; they run as `python -I`.
- A tracker write in tests goes only to fixtures. No task calls the live tracker or GitHub except Task 1's probe (Claude Code only) and Task 12 (read-only board run).
- No real person's name, organization or login in any committed file (spec header rule); fixtures use `Acme`, `me-dev`, `Lead One`, `fixture-org`.
- Versions are minted from the global max across every branch and worktree (ADR 0056). Measured 2026-12-08: ado-backlog `0.5.0`, dev-workflows `0.83.0`. Re-measure in Task 11 before writing.
- ADR numbers 0474-0477 are taken by this design; decision ids D-012 to D-021 are taken.
- Table output stays under 110 columns (D-008). A line that can grow (`since HH:mm: …`, `Pick-up order: …`) is cut with `Util.Trunc(line, 109)` (ends in "…"); the `day folder:` line and the `Knowledge base: unavailable (…)` line are exempt, so a path stays copyable.
- `skills/` is generated: never hand-edit it; regenerate with `python scripts/generate_skills_tree.py` and check with `python scripts/check_skills_tree.py`.

## File map

| file | task | responsibility |
|---|---|---|
| `docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md` | 1, 3, 7, 8 | the spec; §13 gets the hook facts measured in Task 1 |
| `plugins/ado-backlog/scripts/my-work.cs` | 2-6 | the board program |
| `plugins/ado-backlog/scripts/test_my_work.py` | 2-6 | its tests |
| `plugins/ado-backlog/examples/my-work-fixture/*` | 2, 3 | recorded answers; gains `System.Rev`, `updates-406.json`, `comments-406.json` |
| `plugins/ado-backlog/scripts/update-ticket.cs` (new) | 7 | the one way to change an existing ticket |
| `plugins/ado-backlog/scripts/test_update_ticket.py` (new) | 7 | its tests |
| `plugins/dev-workflows/hooks/tracker-gate.py` | 8 | `ask` / `deny` for ticket updates |
| `plugins/dev-workflows/scripts/test_tracker_gate.py` | 8 | its tests |
| `plugins/ado-backlog/scripts/check_my_work.py` (new) | 9 | checks `findings.json` against the board |
| `plugins/ado-backlog/scripts/test_check_my_work.py` (new) | 9 | its tests |
| `plugins/ado-backlog/hooks/my-work-gate.py`, `plugins/ado-backlog/hooks/hooks.json` (new) | 10 | the Stop hook and its plugin registration |
| `plugins/ado-backlog/scripts/test_my_work_gate.py` (new) | 10 | its tests |
| `scripts/install-my-work-gate.ps1` (new), `scripts/sync-personal-skills.ps1` | 10 | install for copied skills |
| SKILL and docs files listed in Task 11 | 11 | the person-facing rules |

---

### Task 1: Verify the hook facts the design rests on (spec §13)

No other task starts until this one reports PASS on both facts. If either fails, stop the plan and report to the person: §8 or §9 of the spec goes back to grilling.

**Files:**
- Modify: `docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md` (§13 first bullet)
- Scratch only (not committed): `<scratchpad>/hook-probe/`

**Interfaces:**
- Produces: the measured shape of (a) the Stop hook payload (`transcript_path`, `session_id`, `stop_hook_active`) and its block output (`{"decision": "block", "reason": …}`), (b) the transcript JSONL entry shape (`type`, `message.content[]` with `tool_use` / `tool_result` blocks, `timestamp`, `uuid`), (c) PreToolUse `permissionDecision: "ask"`, (d) whether `systemMessage` is shown from a Stop hook. Tasks 9 and 10 read the transcript with these names; if any name differs, update Tasks 9-10 code in this plan before they start.

- [ ] **Step 1: Read the reference.** Ask the `claude-code-guide` agent (or read the Claude Code hooks reference page) for: the Stop hook input fields; the Stop output that blocks the end of a turn and how `stop_hook_active` behaves on the next Stop; the PreToolUse `hookSpecificOutput.permissionDecision` values (expect `allow`, `deny`, `ask`) and whether `ask` prompts in auto/accept-edits modes; whether `systemMessage` is a common output field. Copy the exact field names into a note.

- [ ] **Step 2: Probe the Stop hook.** In the scratchpad create `hook-probe/stop.py`:

```python
import json, os, sys
p = json.loads(sys.stdin.buffer.read() or b"{}")
log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stop-payloads.jsonl")
with open(log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(p) + "\n")
if not p.get("stop_hook_active"):
    print(json.dumps({"decision": "block", "reason": "probe: say the word PROBE-OK and stop"}))
```

and `hook-probe/settings.json`:

```json
{ "hooks": { "Stop": [ { "hooks": [ { "type": "command", "command": "python -I \"<scratchpad>/hook-probe/stop.py\"" } ] } ] } }
```

Run: `claude -p "Run the shell command: echo probe-run" --settings "<scratchpad>/hook-probe/settings.json" --output-format json`
Expected: `stop-payloads.jsonl` has 2 lines; the first has `transcript_path` (a file that exists) and `stop_hook_active: false`; the second `stop_hook_active: true`; the result text contains `PROBE-OK`. Open the transcript file and copy one `assistant` entry with a `tool_use` block and the `user` entry with its `tool_result` into the note (shape only).

- [ ] **Step 3: Probe `ask`.** Add to the probe settings a PreToolUse entry, matcher `Bash|PowerShell`, command `python -I "<scratchpad>/hook-probe/ask.py"`, where `ask.py` prints `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "probe ask"}}` when the command contains `probe-ask`. Run `claude -p "Run the shell command: echo probe-ask" --settings … --output-format json`.
Expected (headless has no prompt): the command is not run and the result mentions permission / approval, not a hook error. Interactive confirmation of the prompt is done in Task 12.

- [ ] **Step 4: Record.** Replace the first bullet of spec §13 with "**Verified 2026-12-xx:** …" stating each measured field name, the probe commands and their results. If a field name differs from this plan (`transcript_path`, `decision`/`reason`, `permissionDecision: "ask"`, `message.content[].type == "tool_use"` / `"tool_result"`, `tool_use_id`), list the difference and fix Tasks 8-10 of this plan in the same commit.

- [ ] **Step 5: Commit**

```bash
git add docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md docs/superpowers/plans/2026-12-08-my-work-knowledge-base.md
git commit -m "docs(ado-backlog): the Stop hook payload and the ask decision are measured before the gates are built (spec 13, ADRs 0475-0476)"
```

---

### Task 2: The new sort, `unblocks`, and the revision of each ticket (ADR 0474 amendment 2)

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (fields list ~line 78; `Ticket` record ~line 637; the ticket loop ~96-101; section 5 ~232-278; `RowJson` ~300; JSON `tickets` ~312; `PrintRows` second line ~504)
- Modify: `plugins/ado-backlog/examples/my-work-fixture/batch-mine.json`
- Test: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Produces: `Ticket(... , int Rev)` (last positional field); `Util.HasTag(string tags, string tag)`; `unblocksAll: Dictionary<int, List<int>>`; JSON `tickets[].rev`, `projects[].pickUp[].unblocks` (array of ids, `[]` when none).

- [ ] **Step 1: Add `System.Rev` to the fixture.** Run from the worktree root:

```bash
python - <<'EOF'
import json, pathlib
p = pathlib.Path("plugins/ado-backlog/examples/my-work-fixture/batch-mine.json")
d = json.loads(p.read_text(encoding="utf-8"))
for wi in d["value"]:
    wi["fields"]["System.Rev"] = 9 if wi["id"] == 406 else 5
p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
EOF
```

- [ ] **Step 2: Write the failing tests.** In `test_my_work.py` change the four pick-up order assertions and the row equality, and add four tests:

```python
# in test_every_ticket_lands_in_one_block: Active (399, Sprint 4) now sorts above New (400, Sprint 3)
    assert [r["id"] for r in acme["pickUp"]] == [399, 400]

# in test_a_pull_request_that_needs_work_sends_the_ticket_back_to_pick_up (~line 145) and in
# test_gh_unavailable_keeps_the_ado_board (~line 167): 394 and 399 are Active, 400 is New (ADR 0474 amendment 2)
    assert [r["id"] for r in acme["pickUp"]] == [394, 399, 400]

# in test_rows_carry_the_github_cell_and_the_reason: rows carry "unblocks"
    assert pick[400] == {"id": 400, "state": "New", "sprint": "S3", "type": "Task",
                         "title": "Find the API endpoint", "github": "–", "unblocks": []}


def test_every_ticket_carries_its_revision(board):
    by_id = {t["id"]: t for t in board["tickets"]}
    assert by_id[406]["rev"] == 9
    assert by_id[400]["rev"] == 5


def test_active_work_of_an_earlier_sprint_sorts_above_new_work(tmp_path):
    # 399 (Active) moves to Sprint 2, a past sprint; 400 is New in Sprint 3, the current one.
    # The old sort (current sprint first) gave [400, 399].
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(399, "System.IterationPath", "Acme\\Sprint 2"))
    acme = run(fixture)["projects"][0]
    assert [r["id"] for r in acme["pickUp"]] == [399, 400]
    assert {r["id"]: r for r in acme["pickUp"]}[399]["sprint"] == "S2"


def test_active_work_of_the_current_sprint_sorts_first(tmp_path):
    # 400 (New, Sprint 3, the current sprint) becomes Active: it now sorts above 399 (Active, Sprint 4)
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(400, "System.State", "Active"))
    acme = run(fixture)["projects"][0]
    assert [r["id"] for r in acme["pickUp"]] == [400, 399]


def test_my_own_predecessor_is_marked_as_unblocking(tmp_path):
    fixture = tmp_path / "fixture"
    shutil.copytree(FIXTURE, fixture)
    links = json.loads((fixture / "links.json").read_text(encoding="utf-8"))
    links["workItemRelations"].append(
        {"rel": "System.LinkTypes.Dependency-Reverse", "source": {"id": 399}, "target": {"id": 400}})
    (fixture / "links.json").write_text(json.dumps(links), encoding="utf-8")
    blockers = json.loads((fixture / "batch-blockers.json").read_text(encoding="utf-8"))
    blockers["value"].append({"id": 400, "fields": {"System.Id": 400, "System.Title": "Find the API endpoint",
                              "System.State": "New", "System.AssignedTo": {"displayName": "Me Person"}}})
    (fixture / "batch-blockers.json").write_text(json.dumps(blockers), encoding="utf-8")
    acme = run(fixture)["projects"][0]
    assert 399 in [r["id"] for r in acme["blocked"]]
    pick = {r["id"]: r for r in acme["pickUp"]}
    assert pick[400]["unblocks"] == [399]
    assert "unblocks #399" in run(fixture, as_json=False)
```

Also change `test_a_done_ticket_is_finished_work` only if it fails for the new order (it expects `[399]`, which stays true).

- [ ] **Step 3: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: FAIL in the four order assertions (the two existing tests now expect `[394, 399, 400]`), the earlier-sprint test, the row equality, `rev`, and `unblocks` (KeyError).

- [ ] **Step 4: Implement.** In `my-work.cs`:

```csharp
// fields list: add "System.Rev"
    "Microsoft.VSTS.Common.ClosedDate", "Microsoft.VSTS.Common.ResolvedDate", "System.Rev",

// ticket construction (end of the new Ticket(...) call):
            Util.DateOnlyOf(f, "Microsoft.VSTS.Common.ClosedDate"), Util.DateOnlyOf(f, "Microsoft.VSTS.Common.ResolvedDate"),
            Util.Int(f, "System.Rev") ?? 0));

// record:
record Ticket(int Id, string Type, string Title, string State, string Project, int? Priority,
              int? Parent, string Iteration, string Tags, DateOnly? ClosedDate, DateOnly? ResolvedDate, int Rev);

// Util:
    public static bool HasTag(string tags, string tag)
        => tags.Split(';', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries).Any(x => Eq(x, tag));
```

In section 5, declare before `var board = …`: `var mineIds = new HashSet<int>(tickets.Select(t => t.Id)); var unblocksAll = new Dictionary<int, List<int>>();`. Replace the `tagBlocked` computation with `bool tagBlocked = Util.HasTag(t.Tags, "Blocked");`. After the `foreach (var t in grp)` loop and before the sorts:

```csharp
    foreach (var r in blocked)
        foreach (var b in r.BlockedBy.Where(b => mineIds.Contains(b.Id)))
        {
            if (!unblocksAll.TryGetValue(b.Id, out var l)) unblocksAll[b.Id] = l = new List<int>();
            if (!l.Contains(r.T.Id)) l.Add(r.T.Id);
        }
    pickUp = pickUp.OrderBy(r => Util.StateRank(r.T.State)).ThenBy(r => InCurrent(r.T) ? 0 : 1)
                   .ThenBy(r => r.T.Priority ?? 99)
                   .ThenByDescending(r => unblocksAll.GetValueOrDefault(r.T.Id)?.Count ?? 0)
                   .ThenBy(r => r.T.Id).ToList();
```

(remove the old `pickUp = pickUp.OrderBy(r => InCurrent …` line). `RowJson` gains `unblocks = (IEnumerable<int>?)unblocksAll.GetValueOrDefault(r.T.Id)?.OrderBy(x => x) ?? Array.Empty<int>(),` as its last member; the JSON `tickets` projection gains `rev = t.Rev,`. In `PrintRows`, the `second` switch gains, before `_ => null`:

```csharp
            "pick-up" when unblocksAll.TryGetValue(r.T.Id, out var ub) =>
                "unblocks " + string.Join(" ", ub.OrderBy(x => x).Select(x => "#" + x)),
```

- [ ] **Step 5: Run the tests.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/examples/my-work-fixture/batch-mine.json
git commit -m "feat(ado-backlog): my-work sorts Active work above New in every sprint, marks my own predecessor as unblocking, and carries each ticket's revision (ADR 0474)"
```

---

### Task 3: A Blocked row shows when the tag was added and the latest comment (D-016)

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (new block after the sprints section, ~line 160; JSON `blocked` rows ~365; `PrintRows` ~507; `Util`)
- Create: `plugins/ado-backlog/examples/my-work-fixture/updates-406.json`, `comments-406.json`
- Modify: spec §3, the Blocked-rows bullet ("first 200 characters on the row" → "first 90 characters on the row, 110-column rule D-008; full text in the JSON")
- Test: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `Util.HasTag` (Task 2).
- Produces: `record BlockInfo(DateOnly? TagAdded, string Comment, DateOnly? CommentDate, string CommentBy)`; `blockInfo: Dictionary<int, BlockInfo>` (in memory; Task 5's `BuildJson` reads it for the blocked rows); fixture keys `updates-<id>`, `comments-<id>`; JSON blocked rows gain `tagAdded`, `comment`, `commentDate`, `commentBy`. (No JSON root `blockInfo`: nothing reads it.)

- [ ] **Step 1: Write the fixture files.** The paths are the ones the live API answered on 2026-12-08 (project in the path; comments api-version `7.1-preview.4`).

`updates-406.json`:

```json
{"count":3,"value":[
{"id":1,"rev":1,"fields":{"System.Tags":{"newValue":"Me"},"System.ChangedDate":{"newValue":"2026-11-25T02:00:00Z"}}},
{"id":2,"rev":2,"fields":{"System.State":{"oldValue":"New","newValue":"Active"},"System.ChangedDate":{"oldValue":"2026-11-25T02:00:00Z","newValue":"2026-12-02T05:00:00Z"}}},
{"id":3,"rev":3,"fields":{"System.Tags":{"oldValue":"Me","newValue":"Blocked; Waiting on Lead"},"System.ChangedDate":{"oldValue":"2026-12-02T05:00:00Z","newValue":"2026-12-04T01:40:37.84Z"}}}
]}
```

`comments-406.json`:

```json
{"totalCount":2,"count":1,"comments":[
{"id":11,"text":"<div>Blocked: <b>Lead One</b> must release develop to Staging (#460).</div>","createdDate":"2026-12-04T01:40:37.84Z","createdBy":{"displayName":"Me Person"}}
]}
```

- [ ] **Step 2: Write the failing tests.**

```python
def test_a_blocked_row_says_when_it_was_tagged_and_the_last_comment(board):
    acme = board["projects"][0]
    row = acme["blocked"][0]
    assert row["id"] == 406
    assert row["tagAdded"] == "2026-12-04"
    assert row["comment"] == "Blocked: Lead One must release develop to Staging (#460)."
    assert row["commentDate"] == "2026-12-04" and row["commentBy"] == "Me Person"
    paths = {r["key"]: r["path"] for r in board["requests"]}
    assert paths["updates-406"] == "/Acme/_apis/wit/workItems/406/updates?api-version=7.1"
    assert paths["comments-406"] == "/Acme/_apis/wit/workItems/406/comments?$top=1&order=desc&api-version=7.1-preview.4"


def test_a_ticket_with_no_recorded_updates_still_prints(tmp_path):
    # 399 tagged Blocked: no updates-399 / comments-399 fixture files, as a 404 would give
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(399, "System.Tags", "Blocked"))
    row = {r["id"]: r for r in run(fixture)["projects"][0]["blocked"]}[399]
    assert row["tagAdded"] is None and row["comment"] == ""


def test_the_table_shows_the_tag_date_and_the_comment(board):
    out = run(as_json=False)
    assert "since 4 Dec" in out
    assert "last comment 4 Dec: Blocked: Lead One must release" in out
    assert max(len(line) for line in out.splitlines()) < 110
```

And in the existing `test_table_names_every_block_and_the_pull_request` (~line 196), the Blocked row's second line now carries the tag date (D-016):

```python
    assert 'tag "Blocked; Waiting on Lead" since 4 Dec · after #460 Release develop to Staging (Lead One, Active)' in out
```

- [ ] **Step 3: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q -k "blocked_row or no_recorded or tag_date"`
Expected: FAIL (KeyError `tagAdded`). The edited assertion of `test_table_names_every_block_and_the_pull_request` fails too (run it with `-k table_names`).

- [ ] **Step 4: Implement.** After the sprints section (after `Sprint? NextSprint…`):

```csharp
// ── 2b) Blocked tickets: when the tag was added, the latest comment (D-016) ──
var blockInfo = new Dictionary<int, BlockInfo>();
foreach (var t in tickets.Where(t => Util.HasTag(t.Tags, "Blocked") && !finishedStates.Any(s => Util.Eq(t.State, s))))
    blockInfo[t.Id] = await ReadBlockInfo(t);

async Task<BlockInfo> ReadBlockInfo(Ticket t)
{
    DateOnly? tagAdded = null, commentDate = null;
    string comment = "", commentBy = "";
    string project = Uri.EscapeDataString(t.Project);
    try
    {
        using var u = JsonDocument.Parse(await src.AdoGetAsync($"updates-{t.Id}",
            $"/{project}/_apis/wit/workItems/{t.Id}/updates?api-version={Api}"));
        foreach (var up in u.RootElement.GetProperty("value").EnumerateArray())
        {
            if (!up.TryGetProperty("fields", out var uf) || !uf.TryGetProperty("System.Tags", out var tg)) continue;
            if (Util.HasTag(Util.Str(tg, "newValue"), "Blocked") && !Util.HasTag(Util.Str(tg, "oldValue"), "Blocked"))
                tagAdded = uf.TryGetProperty("System.ChangedDate", out var cd) ? Util.DateOnlyOf(cd, "newValue") : null;
        }
    }
    catch (HttpRequestException e) when (e.StatusCode == System.Net.HttpStatusCode.NotFound) { /* no history: no date */ }
    try
    {
        using var c = JsonDocument.Parse(await src.AdoGetAsync($"comments-{t.Id}",
            $"/{project}/_apis/wit/workItems/{t.Id}/comments?$top=1&order=desc&api-version=7.1-preview.4"));
        if (c.RootElement.TryGetProperty("comments", out var cs) && cs.ValueKind == JsonValueKind.Array && cs.GetArrayLength() > 0)
        {
            var c0 = cs[0];
            comment = Util.PlainText(Util.Str(c0, "text"));
            commentDate = Util.DateOnlyOf(c0, "createdDate");
            commentBy = Util.Str(c0, "createdBy");
        }
    }
    catch (HttpRequestException e) when (e.StatusCode == System.Net.HttpStatusCode.NotFound) { /* no comments */ }
    return new BlockInfo(tagAdded, comment, commentDate, commentBy);
}
```

`Util`:

```csharp
    public static string PlainText(string html)
        => Regex.Replace(System.Net.WebUtility.HtmlDecode(Regex.Replace(html, "<[^>]+>", " ")), @"\s+", " ").Trim()
                .Replace(" .", ".").Replace(" ,", ",");
```

Record: `record BlockInfo(DateOnly? TagAdded, string Comment, DateOnly? CommentDate, string CommentBy);`

JSON blocked rows: add `tagAdded = blockInfo.GetValueOrDefault(r.T.Id)?.TagAdded?.ToString("yyyy-MM-dd"), comment = blockInfo.GetValueOrDefault(r.T.Id)?.Comment ?? "", commentDate = blockInfo.GetValueOrDefault(r.T.Id)?.CommentDate?.ToString("yyyy-MM-dd"), commentBy = blockInfo.GetValueOrDefault(r.T.Id)?.CommentBy ?? "",`. The JSON root gets no `blockInfo` member.

`PrintRows`, the `"blocked"` case of `second` becomes:

```csharp
            "blocked" => string.Join(" · ", new[] {
                    r.T.Tags.Length > 0 ? $"tag \"{r.T.Tags}\"" + (blockInfo.GetValueOrDefault(r.T.Id)?.TagAdded is DateOnly ta ? $" since {Util.Day(ta)}" : "") : "" }
                .Concat(r.BlockedBy.Select(x => $"after #{x.Id} {x.Title} ({x.Owner}, {x.State})")).Where(s => s.Length > 0)),
```

and after the line that prints `second`, add:

```csharp
        if (r.Kind == "blocked" && blockInfo.GetValueOrDefault(r.T.Id) is { Comment.Length: > 0 } bi)
            Console.WriteLine(Dim($"│ {new string(' ', wId)} │ " + Util.Trunc(
                $"last comment {(bi.CommentDate is DateOnly cd ? Util.Day(cd) : "")}: {bi.Comment}", 90)));
```

- [ ] **Step 5: Run the whole file.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: all PASS. If `test_fixture_run_records_the_requests_it_makes` lists requests exactly, add the two new keys to its expectation.

- [ ] **Step 6: Edit spec §3** (the 200 → 90 characters sentence above) and commit.

```bash
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/examples/my-work-fixture/updates-406.json plugins/ado-backlog/examples/my-work-fixture/comments-406.json docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md
git commit -m "feat(ado-backlog): a Blocked row says when the tag was added and shows the latest comment (D-016)"
```

---

### Task 4: The `Knowledge base:` and `Pick-up order:` lines, and the knowledge base's last change (D-015, D-018)

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (arguments; after section 1; header rendering ~line 395; JSON root; `Util`)
- Test: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Produces: argument `--claude-home <dir>` (tests); `Util.ReadSettingLines(string cwd, string home) -> Dictionary<string,string>`; `Util.KnowledgeBaseState(string? folder, DateOnly today) -> Kb`; `record Kb(string? Folder, string? Commit, DateOnly? LastChange, int? WorkingDaysAgo, string? Unavailable)`; `Util.WorkingDaysBetween(DateOnly from, DateOnly to)`; JSON `knowledgeBase {folder, commit, lastChange, workingDaysAgo, unavailable}` and `pickUpOrder` (string or null). Task 9 reads `knowledgeBase` from `board.json`.

- [ ] **Step 1: Make every test run isolated from the real home.** In `test_my_work.py`, at module level add `import tempfile` and `EMPTY_HOME = tempfile.mkdtemp(prefix="my-work-home-")`, and change `run`:

```python
def run(fixture=FIXTURE, as_json=True, env_extra=None, extra_args=(), cwd=None, claude_home=None):
    env = dict(os.environ, UseAppHost="false", AZDO_ORG="fixture-org", NO_COLOR="1")
    for name in ("AZDO_PAT", "AZDO_INCLUDE_CLOSED", "AZDO_SHOW_DONE"):
        env.pop(name, None)
    env.update(env_extra or {})
    cmd = ["dotnet", "run", str(SCRIPT), "--", "--fixture", str(fixture), "--today", TODAY,
           "--claude-home", str(claude_home or EMPTY_HOME), *extra_args]
    if as_json:
        cmd.append("--json")
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, timeout=900,
                            cwd=str(cwd or EMPTY_HOME))
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout) if as_json else result.stdout
```

- [ ] **Step 2: Write the failing tests.**

```python
def _git(*args, cwd, date):
    env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   cwd=cwd, env=env, check=True, capture_output=True)


def _home_with(tmp_path, text):
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_text(text, encoding="utf-8")
    return home


def test_the_knowledge_base_line_gives_the_last_commit(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "index.md").write_text("x", encoding="utf-8")
    _git("init", "-q", cwd=kb, date="2026-12-02T10:00:00+07:00")
    _git("add", "-A", cwd=kb, date="2026-12-02T10:00:00+07:00")
    _git("commit", "-q", "-m", "ingest", cwd=kb, date="2026-12-02T10:00:00+07:00")
    home = _home_with(tmp_path, f"Runbooks: C:\\r\nKnowledge base: {kb}\nPick-up order: sprint, then priority\n")
    b = run(claude_home=home)
    assert b["knowledgeBase"]["folder"] == str(kb)
    assert b["knowledgeBase"]["lastChange"] == "2026-12-02"
    assert b["knowledgeBase"]["workingDaysAgo"] == 2      # Thu 3 and Fri 4 Dec
    assert len(b["knowledgeBase"]["commit"]) == 40
    assert b["knowledgeBase"]["unavailable"] is None
    assert b["pickUpOrder"] == "sprint, then priority"
    out = run(claude_home=home, as_json=False)
    assert "⚠ Knowledge base: last change 2026-12-02 (2 working days ago)" in out
    assert "Pick-up order: sprint, then priority" in out


def test_a_folder_with_no_git_uses_its_newest_file(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    page = kb / "page.md"
    page.write_text("x", encoding="utf-8")
    import datetime
    t = datetime.datetime(2026, 12, 4, 9, 0).timestamp()
    os.utime(page, (t, t))
    home = _home_with(tmp_path, f"Knowledge base: `{kb}`\n")
    kbs = run(claude_home=home)["knowledgeBase"]
    assert kbs["commit"] is None and kbs["lastChange"] == "2026-12-04" and kbs["workingDaysAgo"] == 0


def test_a_project_line_beats_the_global_line(tmp_path):
    kb = tmp_path / "kb2"
    kb.mkdir()
    (kb / "a.md").write_text("x", encoding="utf-8")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text(f"Knowledge base: {kb}\n", encoding="utf-8")
    home = _home_with(tmp_path, "Knowledge base: C:\\nowhere\n")
    assert run(claude_home=home, cwd=proj)["knowledgeBase"]["folder"] == str(kb)


def test_no_line_and_a_missing_folder_are_reported(tmp_path):
    b = run()
    assert b["knowledgeBase"]["unavailable"] == "no Knowledge base: line in CLAUDE.md"
    assert "Knowledge base" not in run(as_json=False)
    home = _home_with(tmp_path, "Knowledge base: C:\\does-not-exist-xyz\n")
    assert run(claude_home=home)["knowledgeBase"]["unavailable"].startswith("folder not found")
    assert "Knowledge base: unavailable (folder not found" in run(claude_home=home, as_json=False)


def test_a_long_pick_up_order_line_is_cut_at_110_columns(tmp_path):
    # D-008: the line is cut with "…"; the JSON keeps the whole rule
    home = _home_with(tmp_path, "Pick-up order: " + "sprint, then what I told the team, " * 6 + "then priority\n")
    out = run(claude_home=home, as_json=False)
    line = next(l for l in out.splitlines() if "Pick-up order:" in l)
    assert len(line) == 109 and line.endswith("…")
    assert run(claude_home=home)["pickUpOrder"].endswith("then priority")
```

- [ ] **Step 3: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q -k "knowledge or newest_file or project_line or no_line or pick_up_order"`
Expected: FAIL: `unknown argument '--claude-home'`.

- [ ] **Step 4: Implement.** Arguments: `string? claudeHome = null;` and `case "--claude-home": claudeHome = args[++i]; break;` (add it to the unknown-argument message). After the `today`/culture lines:

```csharp
var settingLines = Util.ReadSettingLines(Directory.GetCurrentDirectory(),
    claudeHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
string? pickUpOrder = settingLines.GetValueOrDefault("Pick-up order");
Kb kb = Util.KnowledgeBaseState(settingLines.GetValueOrDefault("Knowledge base"), today);
```

`Util`:

```csharp
    static readonly string[] SettingNames = ["Knowledge base", "Pick-up order"];

    // CLAUDE.md / AGENTS.md from the current folder up to the project root (the first folder with .git) or the
    // drive root, then <home>/.claude/CLAUDE.md; for each name the first file that has the line wins.
    public static Dictionary<string, string> ReadSettingLines(string cwd, string home)
    {
        var files = new List<string>();
        for (var d = new DirectoryInfo(cwd); d is not null; d = d.Parent)
        {
            files.Add(Path.Combine(d.FullName, "CLAUDE.md"));
            files.Add(Path.Combine(d.FullName, "AGENTS.md"));
            if (Directory.Exists(Path.Combine(d.FullName, ".git")) || File.Exists(Path.Combine(d.FullName, ".git"))) break;
        }
        files.Add(Path.Combine(home, ".claude", "CLAUDE.md"));
        var found = new Dictionary<string, string>();
        foreach (string f in files.Where(File.Exists))
        {
            string text = File.ReadAllText(f, Encoding.UTF8);
            foreach (string name in SettingNames.Where(n => !found.ContainsKey(n)))
            {
                var m = Regex.Match(text, @"^[ \t>*-]*" + Regex.Escape(name) + @":[ \t]*(.+?)[ \t]*\r?$", RegexOptions.Multiline);
                string v = m.Success ? m.Groups[1].Value.Trim('`', ' ') : "";
                if (v.Length > 0 && !v.StartsWith('<')) found[name] = v;
            }
        }
        return found;
    }

    public static int WorkingDaysBetween(DateOnly from, DateOnly to)
    {
        int n = 0;
        for (var d = from.AddDays(1); d <= to; d = d.AddDays(1))
            if (d.DayOfWeek is not (DayOfWeek.Saturday or DayOfWeek.Sunday)) n++;
        return n;
    }

    public static Kb KnowledgeBaseState(string? folder, DateOnly today)
    {
        if (folder is null) return new Kb(null, null, null, null, "no Knowledge base: line in CLAUDE.md");
        if (!Directory.Exists(folder)) return new Kb(folder, null, null, null, $"folder not found: {folder}");
        try
        {
            string? commit = null; DateOnly? last = null;
            if (Directory.Exists(Path.Combine(folder, ".git")))
            {
                var psi = new ProcessStartInfo("git") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
                foreach (string a in new[] { "-C", folder, "log", "-1", "--format=%H%n%cI" }) psi.ArgumentList.Add(a);
                using var p = Process.Start(psi)!;
                string[] lines = p.StandardOutput.ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
                p.WaitForExit();
                if (p.ExitCode == 0 && lines.Length >= 2)
                {
                    commit = lines[0];
                    last = DateOnly.FromDateTime(DateTimeOffset.Parse(lines[1], CultureInfo.InvariantCulture).LocalDateTime);
                }
            }
            if (last is null)
            {
                var newest = Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories)
                    .Where(f => !f.Contains(Path.DirectorySeparatorChar + ".git" + Path.DirectorySeparatorChar))
                    .Select(File.GetLastWriteTime).DefaultIfEmpty(DateTime.MinValue).Max();
                if (newest == DateTime.MinValue) return new Kb(folder, null, null, null, "the folder is empty");
                last = DateOnly.FromDateTime(newest);
            }
            return new Kb(folder, commit, last, WorkingDaysBetween(last.Value, today), null);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or System.ComponentModel.Win32Exception)
        {
            return new Kb(folder, null, null, null, $"cannot read: {e.Message}");
        }
    }
```

Record: `record Kb(string? Folder, string? Commit, DateOnly? LastChange, int? WorkingDaysAgo, string? Unavailable);`

JSON root: `knowledgeBase = new { folder = kb.Folder, commit = kb.Commit, lastChange = kb.LastChange?.ToString("yyyy-MM-dd"), workingDaysAgo = kb.WorkingDaysAgo, unavailable = kb.Unavailable }, pickUpOrder,`.

Rendering, after the `GitHub: unavailable` line:

```csharp
if (kb.Folder is not null)
    Console.WriteLine(kb.Unavailable is not null
        ? Paint("33", $"  Knowledge base: unavailable ({kb.Unavailable})")
        : kb.WorkingDaysAgo > 1
            ? Paint("33", $"  ⚠ Knowledge base: last change {kb.LastChange:yyyy-MM-dd} ({kb.WorkingDaysAgo} working days ago)")
            : Dim($"  Knowledge base: last change {kb.LastChange:yyyy-MM-dd} ({kb.WorkingDaysAgo} working days ago)"));
if (pickUpOrder is not null) Console.WriteLine(Dim(Util.Trunc($"  Pick-up order: {pickUpOrder}", 109)));   // D-008
```

(The `Knowledge base: unavailable (…)` line is not cut: its path must stay copyable.)

- [ ] **Step 5: Run the whole file.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py
git commit -m "feat(ado-backlog): my-work reads the Knowledge base and Pick-up order lines and prints when the knowledge base last changed (D-015, D-018)"
```

---

### Task 5: `--full` writes the day folder; `--json-out` (ADR 0477)

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (arguments; source wrapping after `src` is created ~line 67; the JSON block becomes a function ~299-385; end of output)
- Test: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `kb`, `pickUpOrder` (Task 4), `blockInfo` (Task 3).
- Produces: arguments `--full`, `--temp-root <dir>`, `--json-out <file>`; `string dayDir = <tempRoot>/my-work/<slug(org)>/<yyyy-MM-dd>`; `sealed class DayFolderSource : ISource` with `string? Reused(string key)` (returns the text of `raw/<key>.json` or null; used by Task 6); files `readings.jsonl` (one JSON object per line: `time`, `source` = `ado`|`github`, `key`, `query`, `count`, `fingerprint`, `reused`), `raw/<key>.json`, `raw/ticket-<id>.json` (one work item each), `raw/board.json`, `raw/board.prev.json`, `findings.prev.json` (at the start of a `--full` run an existing `findings.json` - the agent's check record of the run before - is moved there, as `board.json` is moved to `board.prev.json`); JSON root `generatedAt` (ISO with offset) and `dayFolder` (null without `--full`); the last table line `  day folder: <dayDir>`. Tasks 9 and 10 read `raw/board.json`, `findings.prev.json` (Task 9's `reused` check) and the `day folder:` line / `dayFolder` field.

- [ ] **Step 1: Write the failing tests.**

```python
def test_full_writes_the_day_folder(tmp_path):
    root = tmp_path / "temp"
    b = run(extra_args=("--full", "--temp-root", str(root)))
    day = root / "my-work" / "fixture-org" / TODAY
    assert b["dayFolder"] == str(day)
    readings = [json.loads(l) for l in (day / "readings.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["key"] for r in readings] == [r["key"] for r in b["requests"]]
    first = readings[0]
    assert first["source"] == "ado" and first["key"] == "wiql-mine" and "WorkItems" in first["query"]
    assert first["count"] == 14 and len(first["fingerprint"]) == 12 and first["reused"] is False
    assert json.loads((day / "raw" / "wiql-mine.json").read_text(encoding="utf-8")) == \
        json.loads((FIXTURE / "wiql-mine.json").read_text(encoding="utf-8"))
    assert json.loads((day / "raw" / "ticket-406.json").read_text(encoding="utf-8"))["id"] == 406
    saved = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    assert saved["org"] == "fixture-org" and saved["generatedAt"]
    assert not (day / "raw" / "board.prev.json").exists()
    run(extra_args=("--full", "--temp-root", str(root)))
    assert (day / "raw" / "board.prev.json").exists()


def test_a_full_run_moves_the_last_findings_to_findings_prev(tmp_path):
    # ADR 0475 step 2: "reused" is checked against the check record of the run before, which the agent cannot write
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    day = root / "my-work" / "fixture-org" / TODAY
    assert not (day / "findings.prev.json").exists()
    (day / "findings.json").write_text('{"knowledgeBase": {"commit": null, "lastChange": "2026-12-04"}}',
                                       encoding="utf-8")
    run(extra_args=("--full", "--temp-root", str(root)))
    assert not (day / "findings.json").exists()
    prev = json.loads((day / "findings.prev.json").read_text(encoding="utf-8"))
    assert prev["knowledgeBase"]["lastChange"] == "2026-12-04"


def test_full_prints_the_day_folder_last(tmp_path):
    root = tmp_path / "temp"
    out = run(as_json=False, extra_args=("--full", "--temp-root", str(root)))
    assert out.rstrip().splitlines()[-1].strip() == f"day folder: {root / 'my-work' / 'fixture-org' / TODAY}"


def test_without_full_nothing_is_written(tmp_path):
    root = tmp_path / "temp"
    b = run(extra_args=("--temp-root", str(root)))
    assert b["dayFolder"] is None and not root.exists()


def test_day_folders_older_than_seven_days_are_removed(tmp_path):
    base = tmp_path / "temp" / "my-work" / "fixture-org"
    (base / "2026-11-20").mkdir(parents=True)
    (base / "2026-11-28").mkdir(parents=True)
    (base / "notes").mkdir(parents=True)
    run(extra_args=("--full", "--temp-root", str(tmp_path / "temp")))
    assert not (base / "2026-11-20").exists()
    assert (base / "2026-11-28").exists() and (base / "notes").exists()


def test_json_out_writes_the_board_while_the_table_prints(tmp_path):
    target = tmp_path / "board.json"
    out = run(as_json=False, extra_args=("--json-out", str(target)))
    assert "pick up next" in out
    assert json.loads(target.read_text(encoding="utf-8"))["org"] == "fixture-org"
```

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q -k "full or day_folders or json_out"`
Expected: FAIL: `unknown argument '--full'`.

- [ ] **Step 3: Implement.** Arguments: `bool full = false; string tempRoot = Path.GetTempPath(); string? jsonOutFile = null;` with cases `--full`, `--temp-root`, `--json-out`. After `ISource src = …`:

```csharp
string dayDir = Path.Combine(tempRoot, "my-work", Util.Slug(org), today.ToString("yyyy-MM-dd"));
DayFolderSource? day = null;
if (full)
{
    string orgDir = Path.GetDirectoryName(dayDir)!;
    if (Directory.Exists(orgDir))
        foreach (string d in Directory.GetDirectories(orgDir))
            if (DateOnly.TryParseExact(Path.GetFileName(d), "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var dd)
                && dd < today.AddDays(-7))
                Directory.Delete(d, recursive: true);
    Directory.CreateDirectory(Path.Combine(dayDir, "raw"));
    // the agent's check record of the run before: the checker's "reused" evidence (ADR 0475 step 2)
    string findingsPath = Path.Combine(dayDir, "findings.json");
    if (File.Exists(findingsPath)) File.Move(findingsPath, Path.Combine(dayDir, "findings.prev.json"), overwrite: true);
    src = day = new DayFolderSource(src, dayDir);
}
```

After each work item is parsed in the batch loop, when `day is not null`: `day.SaveRaw($"ticket-{id}", wi.GetRawText());`.

The class:

```csharp
sealed class DayFolderSource(ISource inner, string dir) : ISource
{
    public IReadOnlyList<(string Key, string Path, string Body)> Requests => inner.Requests;
    string Raw(string key) => Path.Combine(dir, "raw", key + ".json");

    public void SaveRaw(string key, string text) => File.WriteAllText(Raw(key), text, new UTF8Encoding(false));
    public string? Reused(string key) => File.Exists(Raw(key)) ? File.ReadAllText(Raw(key), Encoding.UTF8) : null;

    public void Log(string source, string key, string query, string text, bool reused)
    {
        int? count = null;
        try
        {
            using var d = JsonDocument.Parse(text);
            var r = d.RootElement;
            count = r.ValueKind == JsonValueKind.Array ? r.GetArrayLength()
                : r.TryGetProperty("workItems", out var w) ? w.GetArrayLength()
                : r.TryGetProperty("value", out var v) && v.ValueKind == JsonValueKind.Array ? v.GetArrayLength()
                : r.TryGetProperty("comments", out var c) && c.ValueKind == JsonValueKind.Array ? c.GetArrayLength() : null;
        }
        catch (JsonException) { }
        string fp = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(Encoding.UTF8.GetBytes(text)))[..12].ToLowerInvariant();
        string line = JsonSerializer.Serialize(new { time = DateTimeOffset.Now.ToString("o"), source, key, query, count, fingerprint = fp, reused });
        File.AppendAllText(Path.Combine(dir, "readings.jsonl"), line + "\n", new UTF8Encoding(false));
    }

    public async Task<string> AdoPostAsync(string key, string pathAndQuery, object body)
    {
        string text = await inner.AdoPostAsync(key, pathAndQuery, body);
        SaveRaw(key, text);
        Log("ado", key, pathAndQuery + " " + JsonSerializer.Serialize(body), text, false);
        return text;
    }

    public async Task<string> AdoGetAsync(string key, string pathAndQuery)
    {
        string text = await inner.AdoGetAsync(key, pathAndQuery);
        SaveRaw(key, text);
        Log("ado", key, pathAndQuery, text, false);
        return text;
    }

    public async Task<string> GhAsync(string key, params string[] ghArgs)
    {
        string text = await inner.GhAsync(key, ghArgs);
        SaveRaw(key, text);
        Log("github", key, "gh " + string.Join(" ", ghArgs), text, false);
        return text;
    }
}
```

Note: `query` of a POST holds the WIQL in its body, so the `wiql-mine` line contains `WorkItems`.

Turn the `if (jsonOut) { var json = new { … }; Console.WriteLine(…); return; }` block into `object BuildJson() => new { … };` (same members, plus `generatedAt = DateTimeOffset.Now.ToString("o"), dayFolder = full ? dayDir : null,`), then:

```csharp
string boardJson = JsonSerializer.Serialize(BuildJson(), Util.JsonOptions);
if (full)
{
    string bj = Path.Combine(dayDir, "raw", "board.json");
    if (File.Exists(bj)) File.Move(bj, Path.Combine(dayDir, "raw", "board.prev.json"), overwrite: true);
    File.WriteAllText(bj, boardJson, new UTF8Encoding(false));
}
if (jsonOutFile is not null) File.WriteAllText(jsonOutFile, boardJson, new UTF8Encoding(false));
if (jsonOut) { Console.WriteLine(boardJson); return; }
```

At the very end of the table rendering (after the GitHub block): `if (full) { Console.WriteLine(); Console.WriteLine($"  day folder: {dayDir}"); }`.

- [ ] **Step 4: Run the whole file.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py
git commit -m "feat(ado-backlog): my-work --full keeps the day folder - every read logged with its query, raw answers, the board - and --json-out writes the board beside the table (ADR 0477)"
```

---

### Task 6: A second run the same day reads only what moved, and says what changed (ADR 0477)

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (the batch loop of section 2; `ReadBlockInfo` callers; the `gh pr view` loop of section 3; the JSON `prs` projection; table header)
- Test: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `DayFolderSource.Reused`, `DayFolderSource.Log`, `raw/board.json`, `raw/ticket-<id>.json` (Task 5).
- Produces: fixture key `batch-rev` (chunks `batch-rev-1`, …); JSON `prs[].updatedAtTime` (ISO, from the search); line `  since HH:mm: <changes>` under the header (`no change` when none); JSON `since` (array of strings, `[]` on a first run).

- [ ] **Step 1: Write the failing test.**

```python
def test_a_second_run_reads_only_what_moved_and_says_so(tmp_path):
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    second = tmp_path / "second"
    shutil.copytree(FIXTURE, second)
    batch = json.loads((second / "batch-mine.json").read_text(encoding="utf-8"))
    for wi in batch["value"]:
        if wi["id"] == 400:
            wi["fields"].update({"System.State": "Closed", "System.Rev": 6,
                                 "Microsoft.VSTS.Common.ClosedDate": "2026-12-04T05:00:00Z"})
    (second / "batch-mine.json").write_text(json.dumps(batch), encoding="utf-8")
    (second / "batch-rev.json").write_text(json.dumps({"count": len(batch["value"]), "value": [
        {"id": wi["id"], "fields": {"System.Id": wi["id"], "System.Rev": wi["fields"]["System.Rev"]}}
        for wi in batch["value"]]}), encoding="utf-8")
    search = json.loads((second / "gh-search-open.json").read_text(encoding="utf-8"))
    for p in search:
        if p["number"] == 69:
            p["updatedAt"] = "2026-12-04T12:00:00Z"
    (second / "gh-search-open.json").write_text(json.dumps(search), encoding="utf-8")

    b = run(second, extra_args=("--full", "--temp-root", str(root)))
    keys = [r["key"] for r in b["requests"]]
    assert "batch-rev" in keys
    assert json.loads(next(r["body"] for r in b["requests"] if r["key"] == "batch-mine"))["ids"] == [400]
    assert "updates-406" not in keys and "comments-406" not in keys     # 406 did not move
    views = sorted(k for k in keys if k.startswith("gh-pr-"))
    assert views == ["gh-pr-acme-shop-69"]                                # only the PR that moved
    assert b["prs"] and {p["number"] for p in b["prs"]} == {72, 69, 63, 71, 62, 13, 68, 64, 60, 48}
    assert "#400 closed" in b["since"]
    day = root / "my-work" / "fixture-org" / TODAY
    reused = [json.loads(l) for l in (day / "readings.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(r["key"] == "gh-pr-acme-shop-72" and r["reused"] for r in reused)


def test_the_since_line_prints_under_the_header(tmp_path):
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    out = run(as_json=False, extra_args=("--full", "--temp-root", str(root)), env_extra={})
    assert "since " in out and "no change" in out
```

The second test needs `batch-rev.json` in the default fixture too: add it in Step 3.

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q -k "second_run or since_line"`
Expected: FAIL (`batch-rev` not requested).

- [ ] **Step 3: Add `batch-rev.json` to the default fixture.**

```bash
python - <<'EOF'
import json, pathlib
d = pathlib.Path("plugins/ado-backlog/examples/my-work-fixture")
b = json.loads((d / "batch-mine.json").read_text(encoding="utf-8"))
rev = {"count": len(b["value"]), "value": [{"id": w["id"], "fields": {"System.Id": w["id"], "System.Rev": w["fields"]["System.Rev"]}} for w in b["value"]]}
(d / "batch-rev.json").write_text(json.dumps(rev, indent=1) + "\n", encoding="utf-8")
EOF
```

- [ ] **Step 4: Implement.** Before section 2's batch loop, load the previous board of the day:

```csharp
JsonDocument? prevBoard = null;
if (day is not null && day.Reused("board") is string prevText) prevBoard = JsonDocument.Parse(prevText);
var prevPrTimes = new Dictionary<string, string>();
if (prevBoard is not null && prevBoard.RootElement.TryGetProperty("prs", out var pps))
    foreach (var p in pps.EnumerateArray()) prevPrTimes[Util.Str(p, "url")] = Util.Str(p, "updatedAtTime");
```

Replace the batch loop with:

```csharp
int[] fetchIds = ids;
var unchanged = new HashSet<int>();
if (prevBoard is not null)
{
    var prevRev = prevBoard.RootElement.GetProperty("tickets").EnumerateArray()
        .ToDictionary(t => t.GetProperty("id").GetInt32(), t => t.TryGetProperty("rev", out var r) ? r.GetInt32() : -1);
    int revChunk = 0;
    foreach (int[] chunk in ids.Chunk(200))
    {
        string key = revChunk++ == 0 ? "batch-rev" : $"batch-rev-{revChunk - 1}";
        using var rd = JsonDocument.Parse(await src.AdoPostAsync(key, $"/_apis/wit/workitemsbatch?api-version={Api}",
            new { ids = chunk, fields = new[] { "System.Id", "System.Rev" }, errorPolicy = "Omit" }));
        foreach (var wi in rd.RootElement.GetProperty("value").EnumerateArray())
        {
            if (wi.ValueKind != JsonValueKind.Object) continue;
            int id = wi.GetProperty("id").GetInt32();
            if (prevRev.TryGetValue(id, out int pr) && pr == (Util.Int(wi.GetProperty("fields"), "System.Rev") ?? -2)
                && day!.Reused($"ticket-{id}") is not null)
                unchanged.Add(id);
        }
    }
    foreach (int id in unchanged)
    {
        string text = day!.Reused($"ticket-{id}")!;
        day.Log("ado", $"ticket-{id}", "reused: revision unchanged", text, true);
        using var td = JsonDocument.Parse(text);
        tickets.Add(Util.TicketFrom(td.RootElement));
    }
    fetchIds = ids.Where(i => !unchanged.Contains(i)).ToArray();
}
var fetchSet = new HashSet<int>(fetchIds);
int chunkNo = 0;
foreach (int[] chunk in fetchIds.Chunk(200))
{
    string key = chunkNo == 0 ? "batch-mine" : $"batch-mine-{chunkNo}";
    chunkNo++;
    using var doc = JsonDocument.Parse(await src.AdoPostAsync(key, $"/_apis/wit/workitemsbatch?api-version={Api}",
        new { ids = chunk, fields, errorPolicy = "Omit" }));
    foreach (var wi in doc.RootElement.GetProperty("value").EnumerateArray())
    {
        if (wi.ValueKind != JsonValueKind.Object || !fetchSet.Contains(wi.GetProperty("id").GetInt32())) continue;
        tickets.Add(Util.TicketFrom(wi));
        day?.SaveRaw($"ticket-{wi.GetProperty("id").GetInt32()}", wi.GetRawText());
    }
}
```

and move the existing `new Ticket(…)` construction into `Util.TicketFrom(JsonElement wi)` (same field reads, `Rev` from `System.Rev`).

`ReadBlockInfo`: at its start, when `unchanged.Contains(t.Id)` and both `day.Reused($"updates-{t.Id}")` and `day.Reused($"comments-{t.Id}")` exist, parse those texts instead of calling `src`, and `day.Log(..., reused: true)` each. Write it as a local helper:

```csharp
async Task<string> AdoGetOrReuse(string key, string path, bool canReuse)
{
    if (canReuse && day?.Reused(key) is string t) { day.Log("ado", key, "reused: " + path, t, true); return t; }
    return await src.AdoGetAsync(key, path);
}
```

and call it with `canReuse: unchanged.Contains(t.Id)` for both reads. A 404 from a live read stays handled as before; a reused file never throws.

Section 3: the `Pr` record gains `public DateTime? UpdatedAtTime { get; init; }`, set from `Util.DateTimeOf(p, "updatedAt")` when a search row is added. In the `pr view` loop, replace the call with:

```csharp
        string viewKey = $"gh-pr-{Util.Slug(pr.Repo)}-{pr.Number}";
        string iso = pr.UpdatedAtTime?.ToString("o") ?? "";
        string viewText = day is not null && prevPrTimes.GetValueOrDefault(pr.Url) == iso && day.Reused(viewKey) is string vt
            ? Reuse(viewKey, vt)
            : await src.GhAsync(viewKey, "pr", "view", pr.Url, "--json",
                "headRefName,body,isDraft,reviewDecision,reviewRequests,latestReviews,commits,statusCheckRollup,mergedAt,state");
        using var doc = JsonDocument.Parse(viewText);
```

with `string Reuse(string key, string text) { day!.Log("github", key, "reused: updatedAt unchanged", text, true); return text; }`. The JSON `prs` projection gains `updatedAtTime = p.UpdatedAtTime?.ToString("o"),`.

The "since" list. Declare its two variables once, just above `object BuildJson() => new { … }` (Task 5), and add the member `since,` to `BuildJson`:

```csharp
var since = new List<string>();      // "#400 closed", "PR #57 merged", ...; [] on a first run
string sinceTime = "";               // HH:mm of the run before
```

Then fill it just above Task 5's line `string boardJson = JsonSerializer.Serialize(BuildJson(), Util.JsonOptions);`. The first `BuildJson()` call below still sees an empty `since`, so the comparison is not circular; Task 5's line, which runs after this block, serializes the filled list:

```csharp
if (prevBoard is not null)
{
    using var cur = JsonDocument.Parse(JsonSerializer.Serialize(BuildJson(), Util.JsonOptions));
    var (pb, pst) = Util.BlockMap(prevBoard.RootElement);
    var (cb, cst) = Util.BlockMap(cur.RootElement);
    foreach (var (id, state) in cst.OrderBy(k => k.Key))
    {
        if (!pst.TryGetValue(id, out var was)) { since.Add($"#{id} new"); continue; }
        if (!Util.Eq(was, state) && (finishedStates.Any(s => Util.Eq(state, s)) || Util.Eq(state, "Resolved")))
            since.Add($"#{id} {(Util.Eq(state, "Resolved") ? "resolved" : "closed")}");
        else if (cb.GetValueOrDefault(id) is { Length: > 0 } nb && nb != pb.GetValueOrDefault(id))
            since.Add($"#{id} now in {nb}");
    }
    var merged = Util.MergedPrs(prevBoard.RootElement);
    foreach (int n in Util.MergedPrs(cur.RootElement).Except(merged).OrderBy(n => n)) since.Add($"PR #{n} merged");
    sinceTime = DateTimeOffset.Parse(Util.Str(prevBoard.RootElement, "generatedAt"), CultureInfo.InvariantCulture).ToString("HH:mm");
}
```

`Util`:

```csharp
    // id -> the board block it is in ("Pick up next", "Waiting for review", "Blocked", "Later", "Containers", "" when finished),
    // id -> State.
    public static (Dictionary<int, string>, Dictionary<int, string>) BlockMap(JsonElement root)
    {
        var block = new Dictionary<int, string>();
        var state = root.GetProperty("tickets").EnumerateArray().ToDictionary(t => t.GetProperty("id").GetInt32(), t => Str(t, "state"));
        foreach (var p in root.GetProperty("projects").EnumerateArray())
            foreach (var (prop, name) in new[] { ("pickUp", "Pick up next"), ("waitingForReview", "Waiting for review"), ("blocked", "Blocked") })
                foreach (var r in p.GetProperty(prop).EnumerateArray()) block[r.GetProperty("id").GetInt32()] = name;
        foreach (var p in root.GetProperty("projects").EnumerateArray())
        {
            foreach (var id in p.GetProperty("later").EnumerateArray()) block[id.GetInt32()] = "Later";
            foreach (var id in p.GetProperty("containers").EnumerateArray()) block[id.GetInt32()] = "Containers";
        }
        return (block, state);
    }

    public static HashSet<int> MergedPrs(JsonElement root)
        => root.TryGetProperty("prs", out var prs)
            ? prs.EnumerateArray().Where(p => p.TryGetProperty("merged", out var m) && m.ValueKind == JsonValueKind.True
                                              || Str(p, "mergedAt").Length > 0 && Str(p, "state") != "OPEN" && Str(p, "state") != "open")
                 .Select(p => p.GetProperty("number").GetInt32()).ToHashSet()
            : [];
```

The order in the file is: the two declarations, `object BuildJson() => new { …, since, … };`, the `if (prevBoard is not null) { … }` block above, then Task 5's `string boardJson = …` and the writes of `raw/board.json` / `--json-out` / `--json`. `since` and `sinceTime` are declared nowhere else.

Rendering, under the header box (before the GitHub-unavailable line), cut to 110 columns (D-008):

```csharp
if (prevBoard is not null)
    Console.WriteLine(Dim(Util.Trunc($"  since {sinceTime}: " + (since.Count == 0 ? "no change" : string.Join(" · ", since)), 109)));
```

- [ ] **Step 5: Run the whole file.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work.py -q`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/examples/my-work-fixture/batch-rev.json
git commit -m "feat(ado-backlog): a second my-work run the same day reads only the tickets and pull requests that moved, and prints what changed since the last run (ADR 0477)"
```

---

### Task 7: `update-ticket.cs`, the one way to change an existing ticket (ADR 0476)

**Files:**
- Create: `plugins/ado-backlog/scripts/update-ticket.cs`
- Create: `plugins/ado-backlog/scripts/test_update_ticket.py`
- Modify: spec §9 (drop "and `AZDO_PRINT_PATCH`": "the dry run prints each patch body"); ADR 0476 "The rule" first bullet likewise

**Interfaces:**
- Produces: `dotnet run update-ticket.cs -- <input.json> [--fixture <dir>] [--json]`; input `{ "org"?, "operations": [ { "ticket": int, "rev": int, "op": "add-tag"|"remove-tag"|"add-comment"|"remove-predecessor"|"set-state", "tag"?, "comment"?, "predecessor"?: int, "state"? } ] }`; fixture key `item-<id>` (GET `/_apis/wit/workitems/<id>?$expand=relations&api-version=7.1`); exit codes 0 done or dry run, 1 bad input, 2 a ticket moved (revision differs), 3 a write failed. `--json` prints `{ "mode": "dry-run"|"real", "changes": [ { "ticket", "op", "before", "after" } ], "requests": [ { "method", "path", "body" } ] }`. Task 8 matches the script name `update-ticket.cs`.

- [ ] **Step 1: Write the failing tests.**

```python
"""Offline tests of update-ticket.cs (ADR 0476): --fixture reads item-<id>.json and records every request."""
import json, os, pathlib, shutil, subprocess
import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")
SCRIPT = pathlib.Path(__file__).with_name("update-ticket.cs")
ITEM = {"id": 430, "rev": 4, "fields": {"System.Tags": "Blocked; IPS", "System.TeamProject": "Acme", "System.State": "Active"},
        "relations": [{"rel": "System.LinkTypes.Dependency-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/460"},
                      {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": "https://dev.azure.com/fixture-org/_apis/wit/workItems/196"}]}


def run(tmp_path, ops, real=False):
    fx = tmp_path / "fx"
    fx.mkdir(exist_ok=True)
    (fx / "item-430.json").write_text(json.dumps(ITEM), encoding="utf-8")
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"operations": ops}), encoding="utf-8")
    env = dict(os.environ, UseAppHost="false", AZDO_ORG="fixture-org", AZDO_DRY_RUN="false" if real else "true")
    r = subprocess.run(["dotnet", "run", str(SCRIPT), "--", str(inp), "--fixture", str(fx), "--json"],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=900)
    return r.returncode, (json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else None), r.stdout + r.stderr


REMOVE = {"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked", "comment": "Unblocked: answer came (email, 2026-12-07)."}


def test_dry_run_writes_nothing(tmp_path):
    code, out, _ = run(tmp_path, [REMOVE])
    assert code == 0 and out["mode"] == "dry-run"
    assert out["changes"] == [{"ticket": 430, "op": "remove-tag", "before": "Blocked; IPS", "after": "IPS"}]
    assert [r["method"] for r in out["requests"]] == ["GET"]


def test_real_run_patches_with_a_revision_test_and_posts_the_comment(tmp_path):
    code, out, _ = run(tmp_path, [REMOVE], real=True)
    assert code == 0 and out["mode"] == "real"
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert patch["path"] == "/_apis/wit/workitems/430?api-version=7.1"
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4},
                                         {"op": "add", "path": "/fields/System.Tags", "value": "IPS"}]
    post = next(r for r in out["requests"] if r["method"] == "POST")
    assert post["path"] == "/Acme/_apis/wit/workItems/430/comments?api-version=7.1-preview.4"
    assert json.loads(post["body"]) == {"text": "Unblocked: answer came (email, 2026-12-07)."}


def test_a_ticket_that_moved_stops_before_any_write(tmp_path):
    code, out, text = run(tmp_path, [dict(REMOVE, rev=3)], real=True)
    assert code == 2 and "#430 moved: revision 4, the draft was made at 3" in text
    assert "PATCH" not in text


def test_remove_predecessor_removes_that_relation_only(tmp_path):
    code, out, _ = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "remove-predecessor", "predecessor": 460}], real=True)
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4}, {"op": "remove", "path": "/relations/0"}]


def test_add_tag_and_set_state(tmp_path):
    code, out, _ = run(tmp_path, [{"ticket": 430, "rev": 4, "op": "add-tag", "tag": "Waiting on Lead"},
                                  {"ticket": 430, "rev": 4, "op": "set-state", "state": "Closed"}], real=True)
    patch = next(r for r in out["requests"] if r["method"] == "PATCH")
    assert json.loads(patch["body"]) == [{"op": "test", "path": "/rev", "value": 4},
                                         {"op": "add", "path": "/fields/System.Tags", "value": "Blocked; IPS; Waiting on Lead"},
                                         {"op": "add", "path": "/fields/System.State", "value": "Closed"}]


@pytest.mark.parametrize("op", [{"ticket": 430, "rev": 4, "op": "delete"}, {"ticket": 430, "op": "add-tag", "tag": "x"},
                                {"ticket": 430, "rev": 4, "op": "add-tag"}])
def test_bad_input_is_refused(tmp_path, op):
    code, _, _ = run(tmp_path, [op])
    assert code == 1
```

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_update_ticket.py -q`
Expected: FAIL (script missing).

- [ ] **Step 3: Write `update-ticket.cs`.**

```csharp
#!/usr/bin/env dotnet
// update-ticket.cs
// .NET 10 file-based program - change EXISTING Azure DevOps work items: add or remove a tag, add a comment,
// remove a Predecessor link, set State (ADR 0476). The only way the skills change an existing ticket; the
// tracker gate asks the person before a real run. Dry run unless AZDO_DRY_RUN is the literal "false".
//
//   dotnet run update-ticket.cs -- <input.json> [--fixture <dir>] [--json]
//
// Input: { "org"?: "...", "operations": [ { "ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked",
//          "comment"?: "..." }, ... ] }   op: add-tag | remove-tag | add-comment | remove-predecessor | set-state
// Every operation carries the revision the draft was made at; a ticket whose revision differs stops the run
// before anything is written (exit 2). Exit 1: bad input. Exit 3: a write failed.
// --fixture <dir>: read item-<id>.json, record every request, send nothing (the tests).

#:property JsonSerializerIsReflectionEnabledByDefault=true
#:property PublishAot=false

using System.Diagnostics;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Nodes;

string? inputPath = null, fixtureDir = null;
bool jsonOut = false;
for (int i = 0; i < args.Length; i++)
{
    switch (args[i])
    {
        case "--fixture": fixtureDir = args[++i]; break;
        case "--json": jsonOut = true; break;
        default: inputPath ??= args[i]; break;
    }
}
try { Console.OutputEncoding = Encoding.UTF8; } catch { }
if (inputPath is null) return Fail(1, "usage: dotnet run update-ticket.cs -- <input.json> [--fixture <dir>] [--json]");

JsonNode? root;
try { root = JsonNode.Parse(File.ReadAllText(inputPath, Encoding.UTF8)); }
catch (Exception e) { return Fail(1, $"cannot read {inputPath}: {e.Message}"); }
string? org = Environment.GetEnvironmentVariable("AZDO_ORG") ?? root?["org"]?.GetValue<string>();
if (org is null) return Fail(1, "AZDO_ORG is not set and the input has no \"org\"");
bool real = Environment.GetEnvironmentVariable("AZDO_DRY_RUN") == "false";

string[] known = ["add-tag", "remove-tag", "add-comment", "remove-predecessor", "set-state"];
var ops = new List<Op>();
foreach (var n in root?["operations"]?.AsArray() ?? [])
{
    string op = n?["op"]?.GetValue<string>() ?? "";
    int? ticket = n?["ticket"]?.GetValue<int>(), rev = n?["rev"]?.GetValue<int>();
    var o = new Op(ticket ?? 0, rev ?? -1, op, n?["tag"]?.GetValue<string>(), n?["comment"]?.GetValue<string>(),
                   n?["predecessor"]?.GetValue<int>(), n?["state"]?.GetValue<string>());
    string? bad = !known.Contains(op) ? $"unknown op '{op}' (known: {string.Join(", ", known)})"
        : ticket is null ? "an operation has no \"ticket\""
        : rev is null ? $"#{ticket}: no \"rev\" - the revision the draft was made at"
        : op is "add-tag" or "remove-tag" && string.IsNullOrWhiteSpace(o.Tag) ? $"#{ticket}: {op} needs \"tag\""
        : op == "add-comment" && string.IsNullOrWhiteSpace(o.Comment) ? $"#{ticket}: add-comment needs \"comment\""
        : op == "remove-predecessor" && o.Predecessor is null ? $"#{ticket}: remove-predecessor needs \"predecessor\""
        : op == "set-state" && string.IsNullOrWhiteSpace(o.State) ? $"#{ticket}: set-state needs \"state\"" : null;
    if (bad is not null) return Fail(1, bad);
    ops.Add(o);
}
if (ops.Count == 0) return Fail(1, "the input has no operations");

var requests = new List<object>();
HttpClient? http = null;
string baseUrl = $"https://dev.azure.com/{org}";
if (fixtureDir is null)
{
    http = new HttpClient();
    string? pat = Environment.GetEnvironmentVariable("AZDO_PAT");
    http.DefaultRequestHeaders.Authorization = !string.IsNullOrEmpty(pat)
        ? new AuthenticationHeaderValue("Basic", Convert.ToBase64String(Encoding.ASCII.GetBytes($":{pat}")))
        : new AuthenticationHeaderValue("Bearer", await EntraToken());
}

// 1) read every ticket, check its revision
var items = new Dictionary<int, JsonNode>();
foreach (int id in ops.Select(o => o.Ticket).Distinct())
{
    string path = $"/_apis/wit/workitems/{id}?$expand=relations&api-version=7.1";
    requests.Add(new { method = "GET", path, body = "" });
    string text = fixtureDir is not null ? File.ReadAllText(Path.Combine(fixtureDir, $"item-{id}.json"), Encoding.UTF8)
                                         : await (await Ok(await http!.GetAsync(baseUrl + path), $"read #{id}")).Content.ReadAsStringAsync();
    items[id] = JsonNode.Parse(text)!;
}
var moved = ops.GroupBy(o => o.Ticket)
    .Select(g => (id: g.Key, now: items[g.Key]["rev"]!.GetValue<int>(), draft: g.First().Rev))
    .Where(x => x.now != x.draft).ToList();
if (moved.Count > 0)
    return Fail(2, string.Join("; ", moved.Select(m => $"#{m.id} moved: revision {m.now}, the draft was made at {m.draft}"))
                   + ". Nothing was written. Read the ticket again and redo the draft.");

// 2) the changes, one PATCH per ticket plus its comments
var changes = new List<object>();
var patches = new Dictionary<int, JsonArray>();
var comments = new List<(int Id, string Project, string Text)>();
foreach (var g in ops.GroupBy(o => o.Ticket))
{
    var item = items[g.Key];
    var f = item["fields"]!;
    string tags = f["System.Tags"]?.GetValue<string>() ?? "", project = f["System.TeamProject"]!.GetValue<string>();
    var patch = new JsonArray { new JsonObject { ["op"] = "test", ["path"] = "/rev", ["value"] = g.First().Rev } };
    var removeIdx = new List<int>();
    foreach (var o in g)
    {
        switch (o.Name)
        {
            case "add-tag" or "remove-tag":
                var list = tags.Split(';', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries).ToList();
                if (o.Name == "add-tag" && !list.Contains(o.Tag!, StringComparer.OrdinalIgnoreCase)) list.Add(o.Tag!);
                if (o.Name == "remove-tag") list.RemoveAll(t => string.Equals(t, o.Tag, StringComparison.OrdinalIgnoreCase));
                string after = string.Join("; ", list);
                changes.Add(new { ticket = g.Key, op = o.Name, before = tags, after });
                tags = after;
                break;
            case "set-state":
                changes.Add(new { ticket = g.Key, op = o.Name, before = f["System.State"]?.GetValue<string>() ?? "", after = o.State });
                patch.Add(new JsonObject { ["op"] = "add", ["path"] = "/fields/System.State", ["value"] = o.State });
                break;
            case "remove-predecessor":
                var rels = item["relations"]?.AsArray() ?? [];
                int idx = rels.Select((r, i) => (r, i)).FirstOrDefault(x =>
                    x.r?["rel"]?.GetValue<string>() == "System.LinkTypes.Dependency-Reverse"
                    && (x.r?["url"]?.GetValue<string>() ?? "").EndsWith("/" + o.Predecessor, StringComparison.Ordinal), (null, -1)).i;
                if (idx < 0) return Fail(1, $"#{g.Key} has no Predecessor link to #{o.Predecessor}");
                removeIdx.Add(idx);
                changes.Add(new { ticket = g.Key, op = o.Name, before = $"after #{o.Predecessor}", after = "" });
                break;
            case "add-comment":
                changes.Add(new { ticket = g.Key, op = o.Name, before = "", after = o.Comment });
                break;
        }
        if (o.Comment is not null) comments.Add((g.Key, project, o.Comment));
    }
    string originalTags = f["System.Tags"]?.GetValue<string>() ?? "";
    if (tags != originalTags) patch.Insert(1, new JsonObject { ["op"] = "add", ["path"] = "/fields/System.Tags", ["value"] = tags });
    foreach (int i in removeIdx.OrderByDescending(i => i)) patch.Add(new JsonObject { ["op"] = "remove", ["path"] = $"/relations/{i}" });
    if (patch.Count > 1) patches[g.Key] = patch;
}

foreach (dynamic c in changes) Console.Error.WriteLine($"#{c.ticket} {c.op}: \"{c.before}\" -> \"{c.after}\"");
if (!real)
{
    Console.Error.WriteLine("DRY RUN - nothing was written. Set AZDO_DRY_RUN=false to write.");
    return Done("dry-run");
}

// 3) write
foreach (var (id, patch) in patches)
{
    string path = $"/_apis/wit/workitems/{id}?api-version=7.1";
    string body = patch.ToJsonString();
    requests.Add(new { method = "PATCH", path, body });
    if (http is not null)
    {
        var resp = await http.PatchAsync(baseUrl + path, new StringContent(body, Encoding.UTF8, "application/json-patch+json"));
        if (!resp.IsSuccessStatusCode) return Fail(3, $"#{id}: PATCH failed ({(int)resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}");
    }
}
foreach (var (id, project, text) in comments)
{
    string path = $"/{Uri.EscapeDataString(project)}/_apis/wit/workItems/{id}/comments?api-version=7.1-preview.4";
    string body = new JsonObject { ["text"] = text }.ToJsonString();
    requests.Add(new { method = "POST", path, body });
    if (http is not null)
    {
        var resp = await http.PostAsync(baseUrl + path, new StringContent(body, Encoding.UTF8, "application/json"));
        if (!resp.IsSuccessStatusCode) return Fail(3, $"#{id}: comment failed ({(int)resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}");
    }
}
Console.Error.WriteLine("written.");
return Done("real");

int Done(string mode)
{
    if (jsonOut)
        Console.WriteLine(JsonSerializer.Serialize(new { mode, changes, requests },
            new JsonSerializerOptions { WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
    return 0;
}

static int Fail(int code, string message) { Console.Error.WriteLine(message); return code; }

static async Task<HttpResponseMessage> Ok(HttpResponseMessage r, string what)
{
    if (!r.IsSuccessStatusCode) throw new HttpRequestException($"{what} failed ({(int)r.StatusCode}): {await r.Content.ReadAsStringAsync()}");
    return r;
}

static async Task<string> EntraToken()
{
    var psi = new ProcessStartInfo { FileName = OperatingSystem.IsWindows() ? "cmd.exe" : "az",
        RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
    const string a = "account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798 --query accessToken -o tsv";
    psi.Arguments = OperatingSystem.IsWindows() ? "/c az " + a : a;
    using var p = Process.Start(psi)!;
    string token = (await p.StandardOutput.ReadToEndAsync()).Trim();
    await p.WaitForExitAsync();
    if (p.ExitCode != 0 || token.Length == 0) throw new InvalidOperationException("failed to get an Entra token: run 'az login'");
    return token;
}

record Op(int Ticket, int Rev, string Name, string? Tag, string? Comment, int? Predecessor, string? State);
```

Note on the tests: they read `stdout` from the first `{`; the human lines go to `stderr` so the JSON is clean. `test_a_ticket_that_moved…` reads the combined text.

- [ ] **Step 4: Run the tests.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_update_ticket.py -q`
Expected: all PASS. If `foreach (dynamic c …)` fails to compile (no `Microsoft.CSharp`), replace `changes` with `List<Change>` of `record Change(int ticket, string op, string before, string? after)` and print its fields.

- [ ] **Step 5: Edit spec §9 and ADR 0476 (AZDO_PRINT_PATCH dropped), then commit.**

```bash
git add plugins/ado-backlog/scripts/update-ticket.cs plugins/ado-backlog/scripts/test_update_ticket.py docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md docs/adr/workflow-daily-work-0476-a-change-to-an-existing-tracker-item-goes-through-one-script-and-always-asks-the-person.md
git commit -m "feat(ado-backlog): update-ticket.cs changes an existing ticket's tags, comment, predecessor or State, dry run by default and stopped when the ticket moved since the draft (ADR 0476)"
```

---

### Task 8: The tracker gate asks before `update-ticket.cs` writes and stops direct updates (ADR 0476)

**Files:**
- Modify: `plugins/dev-workflows/hooks/tracker-gate.py` (patterns after `GH_INPUT` ~line 64; new `update_verdict`; `main` ~536)
- Modify: `plugins/dev-workflows/scripts/test_tracker_gate.py` (new section at the end)
- Modify: ADR 0476 table row: "`update-ticket.cs` with `AZDO_DRY_RUN=true` set in the command before the run: not checked; any other run: `ask`" (the hook reads the command, as for create runs). Row 32 ("the reason lists the operations") stays true: the ask reason lists them.

**Interfaces:**
- Consumes: the script name `update-ticket.cs` and its input format `{"operations": [{"ticket", "op", …}]}` (Task 7); `quiet_spans`, `_loud`, `assigned`, `first_group`, `_load_plan`, `ARG`, `HTTP_CLIENT`, `CMD_START`, `AT`, `ENV_PREFIX`, `LAUNCH_PREFIX`, `SEGMENT` (existing).
- Produces: `update_verdict(command, cwd=None) -> tuple[str, str] | None` (`("deny", reason)` / `("ask", reason)`; the ask reason is `UPDATE_ASK` followed by ` Operations: <op> #<ticket>; …` read from the input file the command names, relative paths against `cwd`, or `UPDATE_ASK` alone when that file cannot be read); `update_operations(input_path, cwd) -> list[str]`; `decide(decision, reason)` printing `hookSpecificOutput` with `permissionDecision` = decision.

- [ ] **Step 1: Write the failing tests.**

```python
# ---- ADR 0476: changes to existing tickets ------------------------------------------------

UPD = 'dotnet run --no-cache -p:UseAppHost=false "C:/s/update-ticket.cs" -- "C:/w/ops.json"'


@pytest.mark.parametrize("cmd", [
    UPD,
    '$env:AZDO_DRY_RUN = "false"; ' + UPD,
    "AZDO_DRY_RUN=false dotnet run update-ticket.cs -- ops.json",
])
def test_a_real_update_run_asks(cmd):
    assert tg.update_verdict(cmd)[0] == "ask"


@pytest.mark.parametrize("cmd", [
    '$env:AZDO_DRY_RUN = "true"; ' + UPD,
    "AZDO_DRY_RUN=true dotnet run update-ticket.cs -- ops.json",
    "git log --grep update-ticket.cs",
    'Get-Content "C:/s/update-ticket.cs"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/_apis/wit/workItems/406/updates?api-version=7.1"',
    'Invoke-RestMethod -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments?$top=1"',
])
def test_reads_and_dry_runs_pass(cmd):
    assert tg.update_verdict(cmd) is None


@pytest.mark.parametrize("cmd", [
    "az boards work-item update --id 406 --fields System.Tags=x",
    "az boards work-item relation remove --id 406 --relation-type predecessor --target-id 460",
    'Invoke-RestMethod -Method Patch -Uri "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1" -Body $b',
    'curl -X PATCH "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1" -d @p.json',
    'Invoke-RestMethod -Method Post -Uri "https://dev.azure.com/o/p/_apis/wit/workItems/406/comments?api-version=7.1-preview.4" -Body $c',
    'az rest --method patch --url "https://dev.azure.com/o/_apis/wit/workitems/406?api-version=7.1"',
])
def test_direct_updates_are_denied(cmd):
    verdict, reason = tg.update_verdict(cmd)
    assert verdict == "deny" and "update-ticket.cs" in reason


def _ops_file(folder):
    (folder / "ops.json").write_text(json.dumps({"operations": [
        {"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked", "comment": "Unblocked: x."},
        {"ticket": 399, "rev": 12, "op": "add-tag", "tag": "Blocked"}]}), encoding="utf-8")


def test_the_ask_reason_lists_the_operations(tmp_path):
    # ADR 0476: the person approves the operations, not a script name
    _ops_file(tmp_path)
    verdict, reason = tg.update_verdict("dotnet run update-ticket.cs -- ops.json", str(tmp_path))
    assert verdict == "ask" and reason.startswith(tg.UPDATE_ASK)
    assert "Operations: remove-tag #430; add-tag #399." in reason


def test_an_unreadable_input_still_asks_with_the_fixed_text(tmp_path):
    assert tg.update_verdict("dotnet run update-ticket.cs -- missing.json", str(tmp_path)) == ("ask", tg.UPDATE_ASK)
    (tmp_path / "bad.json").write_text("not json", encoding="utf-8")
    assert tg.update_verdict("dotnet run update-ticket.cs -- bad.json", str(tmp_path)) == ("ask", tg.UPDATE_ASK)


def _hook(command, home):
    payload = {"tool_name": "PowerShell", "tool_input": {"command": command}, "cwd": str(home)}
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home))
    p = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(payload).encode("utf-8"),
                       capture_output=True, env=env)
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_the_hook_answers_ask_and_deny(tmp_path):
    out = _hook(UPD, tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"
    out = _hook("az boards work-item update --id 406 --state Closed", tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert _hook('$env:AZDO_DRY_RUN = "true"; ' + UPD, tmp_path) is None


def test_the_hook_reads_the_input_from_the_payload_cwd(tmp_path):
    _ops_file(tmp_path)
    out = _hook("dotnet run update-ticket.cs -- ops.json", tmp_path)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"
    assert "remove-tag #430; add-tag #399" in out["hookSpecificOutput"]["permissionDecisionReason"]
```

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/dev-workflows/scripts/test_tracker_gate.py -q -k "update or ask_and_deny or reads_and_dry or operations or unreadable or payload_cwd"`
Expected: FAIL: `module 'tracker_gate' has no attribute 'update_verdict'`.

- [ ] **Step 3: Implement.** After `GH_INPUT`:

```python
# ADR 0476: an existing ticket is changed only through update-ticket.cs, and its real run asks the person.
UPDATE_RUN = re.compile(
    CMD_START + AT + ENV_PREFIX + LAUNCH_PREFIX + r"dotnet(?:\.exe)?[\"']?\s+run\b"
    + SEGMENT + r"update-ticket\.cs", re.I)
DIRECT_UPDATE = [
    re.compile(CMD_START + AT + r"az(?:\.exe)?\s+boards\s+work-item\s+(?:update|relation\s+(?:add|remove))\b", re.I),
]
WORKITEM_ID_URL = re.compile(r"_apis/wit/workitems/\d+(?![\d/])", re.I)
COMMENTS_URL = re.compile(r"_apis/wit/workitems/\d+/comments", re.I)
PATCH_METHOD = re.compile(r"(?:-Method|--method|--request|-X)\s*['\"]?patch\b|\.patch\(", re.I)
POST_METHOD = re.compile(r"(?:-Method|--method|--request|-X)\s*['\"]?post\b|\.post\(|\s(?:-d|--data(?:-raw|-binary)?)\s", re.I)
UPDATE_DENY = ("Tracker gate (ADR 0476): an existing ticket is changed only through update-ticket.cs "
               "(ado-backlog), so the person sees the change and says yes first. Run it with "
               "AZDO_DRY_RUN=true to show the change, then for real once the person said yes.")
UPDATE_ASK = ("Tracker gate (ADR 0476): update-ticket.cs may write to the tracker. Approve only if you "
              "said yes to these changes in this conversation.")
# The input file: the first argument after update-ticket.cs (and an optional --).
UPDATE_INPUT = re.compile(r"update-ticket\.cs[\"']?\s+(?:--\s+)?" + ARG, re.I)


def update_operations(input_path, cwd):
    """'<op> #<ticket>' for each operation of update-ticket.cs's input file; [] when the file
    cannot be read (best effort: the ask then falls back to the fixed text)."""
    if not input_path:
        return []
    try:
        plan = _load_plan(input_path, cwd or os.getcwd())
    except (OSError, ValueError):
        return []
    ops = plan.get("operations") if isinstance(plan, dict) else None
    return [f"{o.get('op')} #{o.get('ticket')}" for o in ops if isinstance(o, dict)] if isinstance(ops, list) else []


def update_verdict(command, cwd=None):
    """('deny', reason) for a direct change to an existing ticket, ('ask', reason) for an
    update-ticket.cs run that may be real (the reason lists its operations), else None."""
    spans = quiet_spans(command)
    http = HTTP_CLIENT.search(command)
    if any(_loud(rx, command, spans) for rx in DIRECT_UPDATE) or (http and (
            (WORKITEM_ID_URL.search(command) and PATCH_METHOD.search(command))
            or (COMMENTS_URL.search(command) and POST_METHOD.search(command)))):
        return ("deny", UPDATE_DENY)
    for m in _loud(UPDATE_RUN, command, spans):
        script = m.end() - len("update-ticket.cs")
        dry = assigned(command, "AZDO_DRY_RUN", before=script)
        if dry is None or dry.lower() != "true":
            im = UPDATE_INPUT.match(command, script)
            ops = update_operations(first_group(im) if im else None, cwd)
            return ("ask", UPDATE_ASK + (" Operations: " + "; ".join(ops) + "." if ops else ""))
    return None


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
```

`main`, the `try` block becomes:

```python
    try:
        payload = json.loads(sys.stdin.buffer.read())  # 0 bytes raise: fail closed
        if not isinstance(payload, dict) or "tool_name" not in payload:
            raise ValueError("the hook got no PreToolUse payload")
        reason = gate(payload, home)
        verdict = None
        if not reason and payload.get("tool_name") in ("Bash", "PowerShell"):
            verdict = update_verdict(payload["tool_input"]["command"], payload.get("cwd") or os.getcwd())
    except Exception as e:  # fail closed (ADR 0458)
        reason, verdict = (f"Tracker gate: the gate script failed ({type(e).__name__}: {e}), "
                           "so the command is stopped (fail closed, ADR 0458)."), None
    if reason:
        deny(reason)
    elif verdict:
        decide(*verdict)
    return 0
```

Update the module docstring: add a third bullet "- a change to an existing ticket goes only through update-ticket.cs: a direct update command is denied, a real update-ticket.cs run answers "ask" and its reason lists the operations of the input file (ADR 0476)", and change "the hook never answers "allow"" to "the hook never answers "allow"; it answers "ask" only for update-ticket.cs".

- [ ] **Step 4: Run the whole test file.**
Run: `python -m pytest plugins/dev-workflows/scripts/test_tracker_gate.py -q`
Expected: all PASS (the create tests unchanged).

- [ ] **Step 5: Edit ADR 0476's table row, then commit.**

```bash
git add plugins/dev-workflows/hooks/tracker-gate.py plugins/dev-workflows/scripts/test_tracker_gate.py docs/adr/workflow-daily-work-0476-a-change-to-an-existing-tracker-item-goes-through-one-script-and-always-asks-the-person.md
git commit -m "feat(dev-workflows): the tracker gate asks before update-ticket.cs writes, listing its operations, and stops a direct change to an existing ticket (ADR 0476)"
```

---

### Task 9: `check_my_work.py`, the checker of the check record (ADR 0475)

**Files:**
- Create: `plugins/ado-backlog/scripts/check_my_work.py`
- Create: `plugins/ado-backlog/scripts/test_check_my_work.py`

**Interfaces:**
- Consumes: `raw/board.json` (Tasks 2-6: `generatedAt`, `tickets[].rev`, `projects[].pickUp|waitingForReview|blocked`, `github.repos[].name|waitingOnMe|mine`, `knowledgeBase`); `findings.prev.json` (Task 5: the check record of the day's run before); the knowledge base folder itself (its current state, read the way `my-work.cs` reads it in Task 4: `git log -1 --format=%H` when the folder has `.git`, else the date of its newest file); the transcript shape measured in Task 1 (a Stop hook feedback entry is a `type: "user"` entry with string `message.content` starting "Stop hook feedback:", `isMeta: true`, `hookText: true`).
- Produces: `check(day: str, transcript: str | None = None) -> list[str]` (empty = complete); CLI `python check_my_work.py <day> [--transcript <path>]` exit 0/1; `VERDICTS`, `KINDS`, `PICK_KINDS`; `kb_state(folder) -> str | None`; `same_state(a, b) -> bool`. The one transcript parser, imported by Task 10's gate (D3): `read_entries(path) -> list[dict]`, `blocks_of(entry) -> list[dict]`, `is_typed(entry) -> bool` (a prompt the person typed; never an `isMeta` entry), `this_turn(entries) -> (list, dict)`, `text_of(content) -> str`, `tool_uses(entries) -> list[(id, name, input)]`, `is_board_run(input) -> bool`. The check record format (`findings.json`) is spec §8, with `blocks[].verdict` one of `cleared`, `your-move`, `still-blocked`, `ask-owner`, `yours`, `not-marked`; `items[].kind` one of `work-deadline`, `reminder`, `other-deadline`; `pick.kind` one of `ticket` (`id`: in Pick up next or Waiting for review), `pr` (`repo`, `number`: rule 2 in `waitingOnMe`, rule 3 in `mine`), `deadline` (`item`: the index in `items` of a `work-deadline` with `ticket: null` and a `draft`; rule 1), `none`.

- [ ] **Step 1: Write the failing tests.**

```python
"""Tests of check_my_work.py (ADR 0475, spec section 8)."""
import datetime, importlib.util, json, os, pathlib, shutil, subprocess, sys
import pytest

HERE = pathlib.Path(__file__).parent
_spec = importlib.util.spec_from_file_location("check_my_work", HERE / "check_my_work.py")
cmw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmw)

# The knowledge base of the fixture has no git: its state is the date of its newest file.
KB_TIME = datetime.datetime(2026, 12, 8, 9, 0).timestamp()


def board(kb_folder):
    return {
        "generatedAt": "2026-12-08T09:00:00+07:00",
        "tickets": [{"id": 394, "rev": 7}, {"id": 399, "rev": 12}, {"id": 400, "rev": 5}, {"id": 406, "rev": 9}],
        "projects": [{"pickUp": [{"id": 399}, {"id": 400}], "waitingForReview": [{"id": 394}],
                      "blocked": [{"id": 406}]}],
        "github": {"repos": [{"name": "acme/shop", "mine": [72], "waitingOnMe": [57]}]},
        "knowledgeBase": {"folder": str(kb_folder), "commit": None, "lastChange": "2026-12-08",
                          "workingDaysAgo": 0, "unavailable": None},
    }


def findings():
    return {
        "run": "2026-12-08T09:05:00+07:00", "board": "raw/board.json",
        "knowledgeBase": {"folder": "", "commit": None, "lastChange": "2026-12-08", "reused": False, "unavailable": None},
        "items": [
            {"kind": "work-deadline", "what": "export", "due": "2026-12-12", "ticket": 399,
             "source": "wiki/a.md", "sourceDate": "2026-12-07", "mark": "reported"},
            {"kind": "work-deadline", "what": "board pack", "due": "2026-12-12", "ticket": None,
             "draft": {"title": "Board pack export", "type": "User Story", "parent": 310, "sprint": "Sprint 4"},
             "source": "wiki/a.md", "sourceDate": "2026-12-07", "mark": "reported"},
            {"kind": "reminder", "what": "weekly update", "due": "Tue", "source": "wiki/a.md", "sourceDate": "2026-12-08", "mark": "reported"},
        ],
        "blocks": [{"ticket": 406, "rev": 9, "verdict": "still-blocked", "source": "wiki/a.md", "sourceDate": "2026-12-08"}],
        "pick": {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 2, "reason": "a teammate waits on you"},
        "drafts": [],
    }


def make_day(tmp_path):
    """A day folder whose findings.json passes, and its knowledge base (no git, newest file 2026-12-08).
    Task 10's gate tests import it."""
    kb = tmp_path / "kb"
    (kb / "wiki").mkdir(parents=True)
    page = kb / "wiki" / "a.md"
    page.write_text("x", encoding="utf-8")
    os.utime(page, (KB_TIME, KB_TIME))
    d = tmp_path / "day"
    (d / "raw").mkdir(parents=True)
    (d / "raw" / "board.json").write_text(json.dumps(board(kb)), encoding="utf-8")
    f = findings()
    f["knowledgeBase"]["folder"] = str(kb)
    (d / "findings.json").write_text(json.dumps(f), encoding="utf-8")
    return d


@pytest.fixture
def day(tmp_path):
    return make_day(tmp_path)


def kb_of(day):
    return pathlib.Path(json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"])


def edit(day, change):
    p = day / "findings.json"
    f = json.loads(p.read_text(encoding="utf-8"))
    change(f)
    p.write_text(json.dumps(f), encoding="utf-8")


def test_a_complete_record_passes(day):
    assert cmw.check(str(day)) == []


def test_no_board_fails_step_1(tmp_path):
    assert cmw.check(str(tmp_path))[0].startswith("step 1")


def test_no_findings_fails(day):
    (day / "findings.json").unlink()
    assert "no findings.json" in cmw.check(str(day))[0]


def test_findings_older_than_the_board_fail(day):
    edit(day, lambda f: f.update(run="2026-12-08T08:00:00+07:00"))
    assert any(p.startswith("step 1") for p in cmw.check(str(day)))


def test_another_knowledge_base_state_fails_step_2(day):
    edit(day, lambda f: f["knowledgeBase"].update(lastChange="2026-12-01"))
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))


def test_a_knowledge_base_that_changed_after_the_findings_fails_step_2(day):
    # spec section 8 step 2: compared with the folder's CURRENT state, not the board's
    newer = kb_of(day) / "wiki" / "b.md"
    newer.write_text("y", encoding="utf-8")
    t = datetime.datetime(2026, 12, 9, 8, 0).timestamp()
    os.utime(newer, (t, t))
    assert any(p.startswith("step 2") and "2026-12-09" in p for p in cmw.check(str(day)))


def _git(*args, cwd):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   cwd=cwd, check=True, capture_output=True)


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_a_git_knowledge_base_is_compared_with_its_current_commit(day):
    kb = kb_of(day)
    _git("init", "-q", cwd=kb)
    _git("add", "-A", cwd=kb)
    _git("commit", "-q", "-m", "one", cwd=kb)
    head = subprocess.run(["git", "-C", str(kb), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert cmw.kb_state(str(kb)) == head
    edit(day, lambda f: f["knowledgeBase"].update(commit=head[:7]))     # a short hash names the same commit
    assert cmw.check(str(day)) == []
    (kb / "wiki" / "b.md").write_text("y", encoding="utf-8")
    _git("add", "-A", cwd=kb)
    _git("commit", "-q", "-m", "two", cwd=kb)
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))


def test_a_deadline_with_neither_ticket_nor_draft_fails_step_3(day):
    edit(day, lambda f: f["items"][1].pop("draft"))
    assert any("step 3" in p and "draft" in p for p in cmw.check(str(day)))


def test_a_ticket_not_on_the_board_fails_step_3(day):
    edit(day, lambda f: f["items"][0].update(ticket=999))
    assert any("#999" in p for p in cmw.check(str(day)))


def test_a_missing_source_file_fails_step_3(day):
    edit(day, lambda f: f["items"][2].update(source="wiki/nope.md"))
    assert any("wiki/nope.md" in p for p in cmw.check(str(day)))


def test_a_blocked_ticket_with_no_verdict_fails_step_4(day):
    edit(day, lambda f: f.update(blocks=[]))
    assert any("#406" in p and "step 4" in p for p in cmw.check(str(day)))


def test_a_verdict_for_an_old_revision_fails_step_4(day):
    edit(day, lambda f: f["blocks"][0].update(rev=8))
    assert any("revision" in p for p in cmw.check(str(day)))


@pytest.mark.parametrize("pick", [
    {"kind": "ticket", "id": 399, "rule": 4, "reason": "Active work"},                      # Pick up next
    {"kind": "ticket", "id": 394, "rule": 4, "reason": "its review came back"},             # Waiting for review
    {"kind": "pr", "repo": "acme/shop", "number": 72, "rule": 3, "reason": "your PR, changes requested"},
    {"kind": "deadline", "item": 1, "rule": 1, "reason": "due tomorrow, no ticket yet"},    # spec section 6 rule 1
])
def test_every_kind_of_pick_the_rules_allow_passes(day, pick):
    edit(day, lambda f: f.update(pick=pick))
    assert cmw.check(str(day)) == []


@pytest.mark.parametrize("pick", [
    {"kind": "ticket", "id": 406, "rule": 4, "reason": "x"},        # blocked, not pick-up
    {"kind": "pr", "repo": "acme/shop", "number": 58, "rule": 2, "reason": "x"},
    {"kind": "pr", "repo": "acme/shop", "number": 72, "rule": 2, "reason": "x"},   # mine: rule 3, not a review
    {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 3, "reason": "x"},   # waiting on me: rule 2
    {"kind": "deadline", "item": 0, "rule": 1, "reason": "x"},     # that deadline has a ticket
    {"kind": "deadline", "item": 2, "rule": 1, "reason": "x"},     # a reminder
    {"kind": "deadline", "item": 7, "rule": 1, "reason": "x"},     # no such item
    {"kind": "deadline", "item": 1, "rule": 4, "reason": "x"},     # a deadline pick is rule 1
    {"kind": "ticket", "id": 399, "rule": 9, "reason": "x"},
    {"kind": "ticket", "id": 399, "rule": 4, "reason": " "},
    {"kind": "none", "reason": "nothing"},                            # there is work
    {"kind": "task", "id": 399, "rule": 4, "reason": "x"},
])
def test_a_wrong_pick_fails_step_4(day, pick):
    edit(day, lambda f: f.update(pick=pick))
    assert any(p.startswith("step 4") for p in cmw.check(str(day)))


def test_no_knowledge_base_passes_only_with_a_reason(day):
    b = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))
    b["knowledgeBase"] = {"folder": None, "commit": None, "lastChange": None, "workingDaysAgo": None,
                          "unavailable": "no Knowledge base: line in CLAUDE.md"}
    (day / "raw" / "board.json").write_text(json.dumps(b), encoding="utf-8")
    edit(day, lambda f: f.update(items=[], knowledgeBase={"unavailable": None}))
    assert any(p.startswith("step 2") for p in cmw.check(str(day)))
    edit(day, lambda f: f.update(knowledgeBase={"unavailable": "no Knowledge base: line in CLAUDE.md"}))
    assert cmw.check(str(day)) == []


def _transcript(tmp_path, commands):
    lines = [{"type": "user", "message": {"role": "user", "content": "what do I work on?"}}]
    for i, c in enumerate(commands):
        lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{i}", "name": c[0], "input": c[1]}]}})
        lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": f"t{i}", "content": "ok"}]}})
    p = tmp_path / "t.jsonl"
    p.write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
    return str(p)


def test_the_transcript_must_show_a_knowledge_base_read_after_the_board(day, tmp_path):
    kb = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"]
    board_run = ("PowerShell", {"command": "dotnet run my-work.cs -- --full"})
    t = _transcript(tmp_path, [board_run])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))
    t = _transcript(tmp_path, [("Read", {"file_path": kb + "\\wiki\\a.md"}), board_run])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))     # read BEFORE the board does not count
    t = _transcript(tmp_path, [board_run, ("Grep", {"pattern": "#406", "path": kb.replace("\\", "/")})])
    assert cmw.check(str(day), t) == []


def test_reused_findings_pass_only_against_the_run_before(day, tmp_path):
    # ADR 0475 step 2: the evidence is findings.prev.json, which my-work.cs --full moved there (Task 5)
    edit(day, lambda f: f["knowledgeBase"].update(reused=True))
    t = _transcript(tmp_path, [("PowerShell", {"command": "dotnet run my-work.cs -- --full"})])
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # no findings.prev.json
    (day / "readings.jsonl").write_text(json.dumps({"source": "kb", "key": "overview", "fingerprint": "2026-12-08"})
                                        + "\n", encoding="utf-8")
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # a line the agent wrote is not evidence
    prev = findings()
    prev["knowledgeBase"]["lastChange"] = "2026-12-01"
    (day / "findings.prev.json").write_text(json.dumps(prev), encoding="utf-8")
    assert any(p.startswith("step 2") for p in cmw.check(str(day), t))      # the run before read another state
    prev["knowledgeBase"]["lastChange"] = "2026-12-08"
    (day / "findings.prev.json").write_text(json.dumps(prev), encoding="utf-8")
    assert cmw.check(str(day), t) == []


FEEDBACK = {"type": "user", "isMeta": True, "hookText": True, "uuid": "f1",
            "message": {"role": "user", "content": "Stop hook feedback:\nmy-work gate (ADR 0475): ..."}}
TYPED = {"type": "user", "uuid": "u1", "message": {"role": "user", "content": "what do I work on?"}}


def test_stop_hook_feedback_is_not_a_typed_prompt():
    # measured in Task 1's probe: the feedback of a Stop block is a user entry with isMeta true
    assert cmw.is_typed(TYPED) and not cmw.is_typed(FEEDBACK)
    tool_result = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1", "content": "ok"}]}}
    assert not cmw.is_typed(tool_result)
    entries = [{"type": "user", "uuid": "u0", "message": {"content": "earlier"}}, TYPED,
               {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "PowerShell",
                                                               "input": {"command": "dotnet run my-work.cs -- --full"}}]}},
               tool_result, FEEDBACK]
    turn, first = cmw.this_turn(entries)
    assert first is TYPED and len(turn) == 4
    assert [(i, n) for i, n, _ in cmw.tool_uses(turn)] == [("b1", "PowerShell")]
    assert cmw.is_board_run(cmw.tool_uses(turn)[0][2])


def test_the_cli_exits_1_and_lists_the_problems(day):
    edit(day, lambda f: f.update(blocks=[]))
    r = subprocess.run([sys.executable, "-I", str(HERE / "check_my_work.py"), str(day)], capture_output=True, text=True)
    assert r.returncode == 1 and "#406" in r.stdout
```

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_check_my_work.py -q`
Expected: FAIL (module missing).

- [ ] **Step 3: Write `check_my_work.py`.**

```python
#!/usr/bin/env python
"""check_my_work.py - check the check record of a my-work run (ADR 0475, spec section 8).

  python check_my_work.py <day folder> [--transcript <path>]

Compares findings.json with raw/board.json of the same day folder and with the knowledge
base's current state and, given a transcript, that the knowledge base was read after the board
run. Prints one line per problem and exits 1, or prints "check record complete" and exits 0.
It also holds the one transcript parser; my-work-gate.py imports it, so the two cannot drift.
Standard library only (it runs as python -I).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime

KINDS = {"work-deadline", "reminder", "other-deadline"}
VERDICTS = {"cleared", "your-move", "still-blocked", "ask-owner", "yours", "not-marked"}
PICK_KINDS = ("ticket", "pr", "deadline", "none")
RULES = {1, 2, 3, 4, 5}
HEX = re.compile(r"[0-9a-f]{7,40}")


def _load(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def _time(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def _is_date(text):
    try:
        date.fromisoformat(str(text)[:10])
        return True
    except (TypeError, ValueError):
        return False


def _slash(text):
    return str(text).replace("\\\\", "/").replace("\\", "/").lower()


# ---- the transcript (shape measured in Task 1; my-work-gate.py imports these) -------------

def read_entries(path):
    """Every JSON object line of a transcript, in order."""
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append(e)
    return out


def blocks_of(entry):
    c = (entry.get("message") or {}).get("content")
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def is_typed(entry):
    """A prompt the person typed. Not a tool result, and not an isMeta entry: the feedback of
    a Stop hook block is a user entry with string content and isMeta true (Task 1 probe), and
    must not start a new turn."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    c = (entry.get("message") or {}).get("content")
    if isinstance(c, str):
        return True
    bl = blocks_of(entry)
    return bool(bl) and not any(b.get("type") == "tool_result" for b in bl)


def this_turn(entries):
    """(the entries from the last typed prompt on, that prompt's entry)."""
    start = max((i for i, e in enumerate(entries) if is_typed(e)), default=0)
    return entries[start:], (entries[start] if entries else {})


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(x.get("text", x.get("content", ""))) if isinstance(x, dict) else str(x)
                         for x in content)
    return ""


def tool_uses(entries):
    """(id, name, input) of every tool_use block, in order."""
    return [(b.get("id"), b.get("name"), b.get("input") if isinstance(b.get("input"), dict) else {})
            for e in entries for b in blocks_of(e) if b.get("type") == "tool_use"]


def is_board_run(tool_input):
    cmd = str((tool_input or {}).get("command", ""))
    return "my-work.cs" in cmd and "--full" in cmd


def kb_read_after_board(transcript, folder):
    """True when a tool call after the last `my-work.cs --full` run names a path under the folder."""
    uses = tool_uses(read_entries(transcript))
    last = max((i for i, (_, _, inp) in enumerate(uses) if is_board_run(inp)), default=None)
    if last is None:
        return False
    want = _slash(folder).rstrip("/")
    return any(want in _slash(json.dumps(inp)) for _, _, inp in uses[last + 1:])


# ---- the knowledge base's state ---------------------------------------------------------

def kb_state(folder):
    """The folder's current state, read as my-work.cs reads it (Task 4): the last commit's full
    hash when it has .git, else the date (yyyy-MM-dd, local) of its newest file outside .git;
    None when it cannot be read or holds no file."""
    if os.path.isdir(os.path.join(folder, ".git")):
        try:
            r = subprocess.run(["git", "-C", folder, "log", "-1", "--format=%H"],
                               capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    newest = None
    try:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d != ".git"]
            for name in files:
                m = os.path.getmtime(os.path.join(root, name))
                newest = m if newest is None or m > newest else newest
    except OSError:
        return None
    return None if newest is None else datetime.fromtimestamp(newest).date().isoformat()


def same_state(a, b):
    """Equal, or two hashes of which one is the start of the other (a short hash names the commit)."""
    a, b = str(a or "").lower(), str(b or "").lower()
    if not a or not b:
        return False
    return a == b or bool(HEX.fullmatch(a) and HEX.fullmatch(b) and (a.startswith(b) or b.startswith(a)))


def earlier_state(day):
    """The knowledge base state named by findings.prev.json, the check record of the day's run
    before (my-work.cs --full moves findings.json there, Task 5); None when there is none."""
    try:
        kb = _load(os.path.join(day, "findings.prev.json")).get("knowledgeBase") or {}
    except (OSError, ValueError, AttributeError):
        return None
    return (kb.get("commit") or kb.get("lastChange")) if isinstance(kb, dict) else None


def check(day, transcript=None):
    board_path = os.path.join(day, "raw", "board.json")
    findings_path = os.path.join(day, "findings.json")
    if not os.path.exists(board_path):
        return ["step 1: no raw/board.json in the day folder - run my-work.cs --full first"]
    if not os.path.exists(findings_path):
        return ["steps 2-4: no findings.json in the day folder - write the check record (my-work SKILL)"]
    board, f = _load(board_path), _load(findings_path)
    problems = []

    # step 1
    run, generated = _time(f.get("run")), _time(board.get("generatedAt"))
    if run is None:
        problems.append("step 1: findings.run is not a time")
    elif generated is not None and run < generated:
        problems.append("step 1: findings.json is older than the latest board run - update it from this board")

    # step 2
    bkb, fkb = board.get("knowledgeBase") or {}, f.get("knowledgeBase") or {}
    kb_on = bool(bkb.get("folder")) and not bkb.get("unavailable")
    if not kb_on:
        if not fkb.get("unavailable"):
            problems.append("step 2: the board has no knowledge base "
                            f"({bkb.get('unavailable')}); findings.knowledgeBase.unavailable must say why")
    else:
        # spec section 8 step 2: the folder's CURRENT state, not the one the board recorded
        current = kb_state(bkb["folder"])
        recorded = fkb.get("commit") or fkb.get("lastChange")
        if current is None:
            problems.append(f"step 2: the knowledge base folder {bkb['folder']} cannot be read now")
        elif not same_state(recorded, current):
            problems.append(f"step 2: findings name knowledge base state {recorded}, the folder is now at "
                            f"{current} - read the pages that changed")
        elif fkb.get("reused"):
            # only the run before can be evidence: the agent writes readings.jsonl itself (ADR 0475)
            if not same_state(earlier_state(day), current):
                problems.append("step 2: findings say reused, but findings.prev.json (the run before today) "
                                f"does not name knowledge base state {current} - read the knowledge base")
        elif transcript is not None and not kb_read_after_board(transcript, bkb["folder"]):
            problems.append("step 2: no read under the knowledge base folder after the board run in this turn")

    # step 3
    revs = {t.get("id"): t.get("rev") for t in board.get("tickets") or []}
    items = f.get("items")
    if not isinstance(items, list):
        problems.append("step 3: findings.items is not a list")
        items = []
    for it in items:
        kind, what = it.get("kind"), it.get("what", "?")
        if kind not in KINDS:
            problems.append(f"step 3: '{what}' has kind {kind!r} (one of {sorted(KINDS)})")
            continue
        if kind == "work-deadline":
            t = it.get("ticket")
            if t is None and not it.get("draft"):
                problems.append(f"step 3: work deadline '{what}' has no ticket and no draft")
            elif t is not None and t not in revs:
                problems.append(f"step 3: work deadline '{what}' names #{t}, which is not on the board")
        if kb_on:
            src = it.get("source")
            if not src or not os.path.exists(os.path.join(bkb["folder"], src)):
                problems.append(f"step 3: '{what}' cites {src!r}, not a file in the knowledge base")
            if not _is_date(it.get("sourceDate")):
                problems.append(f"step 3: '{what}' has no sourceDate")

    # step 4
    pick_ids, waiting_ids, blocked = set(), set(), {}
    for p in board.get("projects") or []:
        pick_ids |= {r["id"] for r in p.get("pickUp") or []}
        waiting_ids |= {r["id"] for r in p.get("waitingForReview") or []}
        for r in p.get("blocked") or []:
            blocked[r["id"]] = revs.get(r["id"])
    gh_repos = (board.get("github") or {}).get("repos") or []
    waiting_on_me = {(r.get("name"), n) for r in gh_repos for n in r.get("waitingOnMe") or []}
    mine = {(r.get("name"), n) for r in gh_repos for n in r.get("mine") or []}
    rows = {b.get("ticket"): b for b in f.get("blocks") or []}
    for tid, rev in sorted(blocked.items()):
        b = rows.get(tid)
        if b is None:
            problems.append(f"step 4: blocked ticket #{tid} has no verdict in findings.blocks")
        elif rev is not None and b.get("rev") != rev:
            problems.append(f"step 4: the verdict of #{tid} is for revision {b.get('rev')}, the board has {rev}")
        elif b.get("verdict") not in VERDICTS:
            problems.append(f"step 4: #{tid} has verdict {b.get('verdict')!r} (one of {sorted(VERDICTS)})")
    # the pick, by the rules of spec section 6
    pick = f.get("pick") or {}
    kind, rule = pick.get("kind"), pick.get("rule")
    if kind == "ticket":
        if pick.get("id") not in pick_ids | waiting_ids:
            problems.append(f"step 4: the pick #{pick.get('id')} is not in Pick up next or Waiting for review")
    elif kind == "pr":
        key = (pick.get("repo"), pick.get("number"))
        if not ((rule == 2 and key in waiting_on_me) or (rule == 3 and key in mine)):
            problems.append(f"step 4: the pick PR {key[0]}#{key[1]} is neither waiting on you (rule 2) "
                            "nor yours (rule 3)")
    elif kind == "deadline":
        i = pick.get("item")
        it = items[i] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(items) else None
        if not (isinstance(it, dict) and it.get("kind") == "work-deadline"
                and it.get("ticket") is None and it.get("draft")):
            problems.append(f"step 4: the pick names items[{i}], which is not a work deadline with no ticket "
                            "and a draft")
        elif rule != 1:
            problems.append(f"step 4: a deadline pick is rule 1, not {rule!r}")
    elif kind == "none":
        if pick_ids or waiting_on_me:
            problems.append("step 4: the pick is none, but there is pick-up work or a review waiting on you")
    else:
        problems.append(f"step 4: pick.kind is {kind!r} (one of {', '.join(PICK_KINDS)})")
    if kind in ("ticket", "pr", "deadline") and rule not in RULES:
        problems.append(f"step 4: the pick's rule is {rule!r} (1-5, spec section 6)")
    if not str(pick.get("reason", "")).strip():
        problems.append("step 4: the pick has no reason")
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("day")
    ap.add_argument("--transcript")
    a = ap.parse_args(argv)
    problems = check(a.day, a.transcript)
    for p in problems:
        print(p)
    if not problems:
        print("check record complete")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: Run the tests.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_check_my_work.py -q`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add plugins/ado-backlog/scripts/check_my_work.py plugins/ado-backlog/scripts/test_check_my_work.py
git commit -m "feat(ado-backlog): check_my_work.py checks the check record against the board, the knowledge base and the turn's reads (ADR 0475)"
```

---

### Task 10: The my-work gate (Stop hook), its plugin registration and its install (ADR 0475, D-021)

**Files:**
- Create: `plugins/ado-backlog/hooks/my-work-gate.py`, `plugins/ado-backlog/hooks/hooks.json`
- Create: `scripts/install-my-work-gate.ps1`
- Modify: `scripts/sync-personal-skills.ps1` (new section 7 after section 6)
- Create: `plugins/ado-backlog/scripts/test_my_work_gate.py`

**Interfaces:**
- Consumes: from `check_my_work` (Task 9), imported, never copied (one transcript parser): `check(day, transcript)`, `read_entries`, `this_turn`, `blocks_of`, `text_of`, `tool_uses`, `is_board_run`; `make_day(tmp_path)` from `test_check_my_work.py` (tests); the `day folder: <path>` line / `"dayFolder"` JSON field (Task 5) - the day folder is found from the printed line, not from `AZDO_ORG` (the hook's environment may lack it; spec §8 says so); the Stop payload names measured in Task 1 (`transcript_path`, `session_id`) and the Stop hook feedback entry (`type: "user"`, string `message.content` starting "Stop hook feedback:", `isMeta: true`), which `is_typed` skips so a block does not start a new turn.
- Produces: hook output `{"decision": "block", "reason": "my-work gate (ADR 0475): …"}`, or after 3 blocks in one turn `{"systemMessage": "my-work gate: …"}`; `my-work-gate.py --install`; state file at the path in env `MY_WORK_GATE_STATE` when set (the tests set it), else `<temp>/my-work/gate-state.json`. The SKILL's self-check (Task 11) looks for `my-work-gate.py` in `~/.claude/settings.json` `hooks.Stop`.

- [ ] **Step 1: Write the failing tests.**

```python
"""Tests of the my-work gate Stop hook (ADR 0475)."""
import json, os, pathlib, subprocess, sys
import pytest

HOOKS = pathlib.Path(__file__).resolve().parent.parent / "hooks"
GATE = HOOKS / "my-work-gate.py"


def transcript(tmp_path, day=None, run_board=True, name="t.jsonl"):
    """A turn: the typed prompt, then (run_board) the --full run whose result prints `day folder: <day>`;
    with day=None the result has no `day folder:` line at all."""
    lines = [{"type": "user", "uuid": "u1", "message": {"role": "user", "content": "what do I work on?"}}]
    if run_board:
        text = "... table ...\n" + (f"  day folder: {day}\n" if day is not None else "")
        lines.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "b1", "name": "PowerShell",
                      "input": {"command": "$env:UseAppHost='false'; dotnet run my-work.cs -- --full"}}]}})
        lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b1",
                      "content": [{"type": "text", "text": text}]}]}})
    p = tmp_path / name
    p.write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
    return p


def append(t, entry):
    t.write_text(t.read_text(encoding="utf-8") + "\n" + json.dumps(entry), encoding="utf-8")


def run_gate(tmp_path, t):
    # the state file is named explicitly: TMPDIR / TEMP differences cannot share it between runs
    env = dict(os.environ, MY_WORK_GATE_STATE=str(tmp_path / "gate-state.json"))
    payload = {"session_id": "s1", "transcript_path": str(t), "hook_event_name": "Stop", "stop_hook_active": False}
    p = subprocess.run([sys.executable, "-I", str(GATE)], input=json.dumps(payload).encode(), capture_output=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_a_turn_without_the_full_board_is_not_checked(tmp_path):
    assert run_gate(tmp_path, transcript(tmp_path, run_board=False)) is None


def test_an_incomplete_record_blocks_the_turn(tmp_path):
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text(json.dumps({"projects": [], "tickets": []}), encoding="utf-8")
    out = run_gate(tmp_path, transcript(tmp_path, day))
    assert out["decision"] == "block" and "no findings.json" in out["reason"]


def test_a_missing_day_folder_line_blocks(tmp_path):
    # the --full run's result has no `day folder:` line at all
    out = run_gate(tmp_path, transcript(tmp_path, day=None))
    assert out["decision"] == "block" and "printed no 'day folder:' line" in out["reason"]


def test_a_complete_record_lets_the_turn_end(tmp_path):
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from test_check_my_work import make_day
    day = make_day(tmp_path)
    kb = json.loads((day / "raw" / "board.json").read_text(encoding="utf-8"))["knowledgeBase"]["folder"]
    tr = transcript(tmp_path, day)
    append(tr, {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r1", "name": "Read",
                "input": {"file_path": kb + "/wiki/a.md"}}]}})
    assert run_gate(tmp_path, tr) is None


def test_after_three_blocks_the_turn_may_end_with_a_warning(tmp_path):
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text("{}", encoding="utf-8")
    t = transcript(tmp_path, day)
    assert [run_gate(tmp_path, t)["decision"] for _ in range(3)] == ["block"] * 3
    out = run_gate(tmp_path, t)
    assert "decision" not in out and "my-work gate" in out["systemMessage"]


def test_stop_hook_feedback_does_not_start_a_new_turn(tmp_path):
    # Task 1 probe: each block comes back as a user entry with string content and isMeta true.
    # Read as a typed prompt, it would hide the --full run and reset the three-block count.
    day = tmp_path / "day"
    (day / "raw").mkdir(parents=True)
    (day / "raw" / "board.json").write_text("{}", encoding="utf-8")
    t = transcript(tmp_path, day)
    for i in range(3):
        out = run_gate(tmp_path, t)
        assert out["decision"] == "block"
        append(t, {"type": "user", "isMeta": True, "hookText": True, "uuid": f"f{i}",
                   "message": {"role": "user", "content": "Stop hook feedback:\n" + out["reason"]}})
    out = run_gate(tmp_path, t)
    assert "decision" not in out and "my-work gate" in out["systemMessage"]


def test_install_adds_one_stop_entry_and_copies_both_files(tmp_path):
    env = dict(os.environ, USERPROFILE=str(tmp_path), HOME=str(tmp_path))
    for _ in range(2):
        subprocess.run([sys.executable, "-I", str(GATE), "--install"], check=True, capture_output=True, env=env)
    s = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    entries = [e for e in s["hooks"]["Stop"] if any("my-work-gate.py" in h["command"] for h in e["hooks"])]
    assert len(entries) == 1
    assert (tmp_path / ".claude" / "hooks" / "my-work-gate.py").exists()
    assert (tmp_path / ".claude" / "hooks" / "check_my_work.py").exists()


def test_plugin_hooks_json_registers_the_gate_on_stop():
    hooks = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert "my-work-gate.py" in hooks["Stop"][0]["hooks"][0]["command"]
```

- [ ] **Step 2: Run to see them fail.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work_gate.py -q`
Expected: FAIL (hook missing).

- [ ] **Step 3: Write `my-work-gate.py`.**

```python
#!/usr/bin/env python
"""
my-work-gate.py - ado-backlog Stop hook (ADR 0475).

On a turn that ran `my-work.cs --full`, the turn may end only when the check record
(findings.json in the day folder the run printed) passes check_my_work.py. A failed check
answers {"decision": "block", "reason": ...}; after three blocks in one turn it lets the turn
end with a warning (D-021). A turn with no --full run is not checked.

The transcript is read by check_my_work's parser (one parser for the checker and the gate).
Without check_my_work.py beside the hook or in ../scripts the gate cannot read the turn: it
warns (systemMessage) and does not block. Once the turn is known to hold a --full run, a
checker that crashes counts as a failed check.

Standard library only: it runs as `python -I`.
  (no argument)  the hook: reads the Stop payload on stdin
  --install      copies this file and check_my_work.py to ~/.claude/hooks/ and registers
                 one Stop entry in ~/.claude/settings.json
Environment: MY_WORK_GATE_STATE names the block-count file (tests); default
<temp>/my-work/gate-state.json.
"""
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_NAME = "my-work-gate.py"
CHECKER = "check_my_work.py"
MAX_BLOCKS = 3
DAY_LINE = re.compile(r"day folder: ([^\r\n]+)")
DAY_FIELD = re.compile(r'"dayFolder":\s*"((?:[^"\\]|\\.)*)"')


def checker_dir():
    """Beside the hook (~/.claude/hooks, after --install) or ../scripts (the plugin)."""
    for d in (HERE, os.path.normpath(os.path.join(HERE, "..", "scripts"))):
        if os.path.exists(os.path.join(d, CHECKER)):
            return d
    raise FileNotFoundError(f"{CHECKER} is not beside the hook or in ../scripts")


def load_checker():
    # python -I keeps the script's folder and PYTHONPATH off sys.path; an explicit insert works.
    d = checker_dir()
    if d not in sys.path:
        sys.path.insert(0, d)
    import check_my_work
    return check_my_work


def full_run(cmw, turn):
    """(ran, day folder or None) for the last my-work.cs --full run of the turn."""
    ids = [i for i, _, inp in cmw.tool_uses(turn) if cmw.is_board_run(inp)]
    if not ids:
        return False, None
    day = None
    for e in turn:
        for b in cmw.blocks_of(e):
            if b.get("type") == "tool_result" and b.get("tool_use_id") == ids[-1]:
                text = cmw.text_of(b.get("content"))
                m = DAY_LINE.findall(text) or [json.loads('"' + x + '"') for x in DAY_FIELD.findall(text)]
                if m:
                    day = m[-1].strip()
    return True, day


def state_path():
    return (os.environ.get("MY_WORK_GATE_STATE")
            or os.path.join(tempfile.gettempdir(), "my-work", "gate-state.json"))


def bump(session, marker):
    path = state_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        with open(path, encoding="utf-8") as fh:
            state = json.load(fh)
    except (OSError, ValueError):
        state = {}
    key = f"{session}|{marker}"
    n = state.get(key, 0) + 1
    state = {key: n}                      # one turn is tracked at a time
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    return n


def gate(payload):
    transcript = payload.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return None
    cmw = load_checker()      # missing: main() turns the error into a warning, never a block
    turn, first = cmw.this_turn(cmw.read_entries(transcript))
    ran, day = full_run(cmw, turn)
    if not ran:
        return None
    try:
        problems = (["the my-work.cs --full run printed no 'day folder:' line"] if not day
                    else cmw.check(day, transcript))
    except Exception as e:  # a broken checker counts as a failed check
        problems = [f"the check could not run ({type(e).__name__}: {e})"]
    if not problems:
        return None
    marker = first.get("uuid") or first.get("timestamp") or ""
    if bump(payload.get("session_id", ""), marker) > MAX_BLOCKS:
        return {"systemMessage": "my-work gate (ADR 0475, D-021): ended after three blocks; still missing: "
                                 + "; ".join(problems)}
    return {"decision": "block",
            "reason": "my-work gate (ADR 0475): the check record is not complete - " + "; ".join(problems)
                      + ". Do the missing steps of the my-work SKILL, update findings.json in the day folder, "
                        "then end the turn."}


def user_entry():
    return {"hooks": [{
        "type": "command",
        "shell": "powershell",
        "command": 'python -I "$env:USERPROFILE\\.claude\\hooks\\my-work-gate.py"',
        "timeout": 60,
    }]}


def is_gate_entry(entry):
    return any(HOOK_NAME in str(h.get("command", "")) for h in entry.get("hooks") or [])


def install(home):
    # the same copy / backup / merge / replace steps as tracker-gate.py's install (another plugin):
    # kept as a copy, as sharing it would need a module both plugins ship
    hooks_dir = os.path.join(home, ".claude", "hooks")
    os.makedirs(hooks_dir, exist_ok=True)
    for name, src in ((HOOK_NAME, os.path.abspath(__file__)),
                      (CHECKER, os.path.join(checker_dir(), CHECKER))):
        dest = os.path.join(hooks_dir, name)
        if not (os.path.exists(dest) and os.path.samefile(src, dest)):
            shutil.copyfile(src, dest)
    path = os.path.join(home, ".claude", "settings.json")
    settings = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            settings = json.load(fh)
        backup = path + ".bak-my-work-gate"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
    stop = settings.setdefault("hooks", {}).setdefault("Stop", [])
    stop[:] = [e for e in stop if not is_gate_entry(e)]
    stop.append(user_entry())
    tmp = path + ".tmp-my-work-gate"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    print(f"my-work gate installed in {hooks_dir}; one Stop entry in {path}. Restart Claude Code.")
    return 0


def main(argv):
    if "--install" in argv:
        return install(os.path.expanduser("~"))
    try:
        payload = json.loads(sys.stdin.buffer.read() or b"{}")
        out = gate(payload if isinstance(payload, dict) else {})
    except Exception as e:  # never hold a session on a broken payload: warn only
        out = {"systemMessage": f"my-work gate failed ({type(e).__name__}: {e}); the turn was not checked."}
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

`plugins/ado-backlog/hooks/hooks.json`:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -I \"${CLAUDE_PLUGIN_ROOT}/hooks/my-work-gate.py\" 2>/dev/null || python -I \"${CLAUDE_PLUGIN_ROOT}/hooks/my-work-gate.py\"",
            "timeout": 60
          }
        ]
      }
    ]
  }
}
```

`scripts/install-my-work-gate.ps1`:

```powershell
<#
.SYNOPSIS
  Install the my-work gate: copy plugins/ado-backlog/hooks/my-work-gate.py and
  plugins/ado-backlog/scripts/check_my_work.py to ~/.claude/hooks/ and register one Stop
  entry in ~/.claude/settings.json (ADR 0475).

.DESCRIPTION
  The gate holds a turn that ran `my-work.cs --full` until the check record is complete.
  Plugin installs get it from the plugin's hooks.json; this script is for skills used as
  copies in ~/.claude/skills. Running it twice leaves one entry. Restart Claude Code after.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File ./scripts/install-my-work-gate.ps1
#>
[CmdletBinding()]
param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$gate = (Resolve-Path (Join-Path $PSScriptRoot '..\plugins\ado-backlog\hooks\my-work-gate.py')).Path
& $Python -I $gate --install
if ($LASTEXITCODE -ne 0) { throw "my-work gate install failed (exit $LASTEXITCODE)" }
```

`scripts/sync-personal-skills.ps1`, append after section 6:

```powershell
# 7. The my-work gate travels with my-work (ADR 0475), installed the same way.
if ($PersonalSkills -ne $defaultPersonal) {
  Write-Host "${tag}skipped the my-work gate (custom -PersonalSkills: $PersonalSkills)"
} elseif ($DryRun) {
  Write-Host "${tag}would install the my-work gate (scripts/install-my-work-gate.ps1)"
} else {
  try {
    & (Join-Path $PSScriptRoot 'install-my-work-gate.ps1')
  } catch {
    Write-Host "WARNING: the my-work gate was not installed: $($_.Exception.Message). Run scripts/install-my-work-gate.ps1." -ForegroundColor Yellow
  }
}
```

- [ ] **Step 4: Run the tests.**
Run: `python -m pytest plugins/ado-backlog/scripts/test_my_work_gate.py plugins/ado-backlog/scripts/test_check_my_work.py -q`
Expected: all PASS. Run the two files together, as here: `test_a_complete_record_lets_the_turn_end` imports `make_day` from `test_check_my_work.py`.

- [ ] **Step 5: Commit**

```bash
git add plugins/ado-backlog/hooks plugins/ado-backlog/scripts/test_my_work_gate.py scripts/install-my-work-gate.ps1 scripts/sync-personal-skills.ps1
git commit -m "feat(ado-backlog): the my-work gate holds a turn that ran the full board until its check record is complete, and lets go after three blocks (ADR 0475, D-021)"
```

---

### Task 11: The SKILL, the command, `/daily`, the other skills, docs, versions, banners and the skills tree

**Files:**
- Modify: `plugins/ado-backlog/skills/my-work/SKILL.md` (replace whole file)
- Modify: `plugins/ado-backlog/commands/my-work.md`
- Modify: `plugins/dev-workflows/skills/daily/SKILL.md` (Auto board, ~line 76-87; START, ~line 120-123)
- Modify: `plugins/dev-workflows/skills/resolve-the-ticket/SKILL.md` (~line 609), `plugins/dev-workflows/skills/guide-and-verify/SKILL.md` (~line 281), `plugins/ado-backlog/skills/ado-create-work-items/SKILL.md` (section "Linking to an existing parent", ~line 32)
- Modify: `plugins/ado-backlog/README.md` (lines 27, 32), `plugins/ado-backlog/QUICKSTART.md` (line 32), `PLAYBOOK.md` (lines 18, 34)
- Modify: `plugins/ado-backlog/.claude-plugin/plugin.json`, `plugins/dev-workflows/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Modify: ADRs 0452, 0454, 0456 (banner); `docs/decision-map/one-entry-for-a-ticket/tickets/briefing-sources.md` (answer note); `CLAUDE.md` of this repo is unchanged
- Regenerate: `skills/`

**Interfaces:**
- Consumes: everything above: `--full`, `day folder:`, `findings.prev.json` (Task 5), `findings.json` format (Task 9), verdict, item kind and pick kind names (`ticket`, `pr`, `deadline`, `none`; Task 9), `update-ticket.cs` (Task 7), the gate names (Tasks 8, 10). Every script path in the SKILL is written `${CLAUDE_PLUGIN_ROOT}/scripts/<name>`.

- [ ] **Step 1: Replace `plugins/ado-backlog/skills/my-work/SKILL.md` with:**

````markdown
---
name: my-work
description: >-
  The morning board and the one pick: the Azure DevOps tickets assigned to you with their GitHub
  pull requests, then your knowledge base laid over them - work deadlines matched to tickets
  (a deadline with no ticket gets a draft), reminders, every Blocked mark checked against what
  the knowledge base says, and ONE piece of work to do next with its reason. Use whenever the
  user asks "what's on my plate", "what should I work on next", "my work items / my tasks",
  "show my backlog", "daily standup prep", or starts the day. The START station of the
  daily-work flow. It writes nothing to the knowledge base; it changes an existing ticket only
  through update-ticket.cs after the user's yes, and a hook checks its four steps.
effort: max
---

# my-work

The board comes from the tracker; the knowledge base is laid over it (ADR 0474). Four steps,
in order, every time the board is the main work of the turn (`/daily start`, this skill by
name, "what do I work on"). A bare `/daily` shows only the table (step 1 without `--full`).

## Step 0 - the gates must be installed

```powershell
$s = Get-Content "$env:USERPROFILE\.claude\settings.json" -Raw
if ($s -notmatch 'my-work-gate\.py' -or $s -notmatch 'tracker-gate\.py') { "MISSING" } else { "ok" }
```

`MISSING` and the ado-backlog plugin is not installed as a plugin: stop and tell the user to run
`powershell -ExecutionPolicy Bypass -File scripts/install-my-work-gate.ps1` (and
`install-tracker-gate.ps1`) in the workflow-daily-work repository, then restart Claude Code.

## Step 1 - the tracker first

```powershell
$env:UseAppHost = "false"
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs" -- --full
```

It prints the board and, last, `day folder: <path>`. In that folder (ADR 0477):
`readings.jsonl` (every read with its query), `raw/` (raw answers, `raw/board.json` the
classified board), and - yours to write - `findings.json`, the check record. A second run the
same day reads only what moved, prints `since HH:mm: …`, and moves the last `findings.json` to
`findings.prev.json`: start from that file, redo only what the change touches, and write a new
`findings.json`.

Two lines in CLAUDE.md (the project's first, else `~/.claude/CLAUDE.md`) steer it:
`Knowledge base: <folder>` and `Pick-up order: <rule>`. The board prints both and the
knowledge base's last change. With no knowledge base, skip steps 2-3 and write
`"knowledgeBase": {"unavailable": "<the board's reason>"}`.

## Step 2 - dated items from the knowledge base (D-012, D-018)

Read, under the knowledge base folder: its overview page and index, the pages changed in the
last 14 days (on a second run: only the pages changed since the state in `findings.prev.json`),
and the pages that name a ticket on the board or its parent. Append one line per read to
`readings.jsonl`: `{"time": "<iso>", "source": "kb", "key": "<page>", "query": "<search or path>",
"fingerprint": "<the board's knowledgeBase.commit, else lastChange>", "reused": false}`.

Sort every dated item into one kind:

| kind | what | on the board |
|---|---|---|
| `work-deadline` | something the user must build, change in a system or deliver, with a date or "urgent" | needs a ticket |
| `reminder` | a team routine or an HR item (weekly update, timesheet, leave, training) | one line: `also due: <what> <when> (<source>, <date>)` |
| `other-deadline` | another person's date | only when a ticket of the user is tied to it |

Every item keeps its `source` (path relative to the knowledge base) and `sourceDate`. Write
"not found in the knowledge base as of <last change>", never "there is none".

## Step 3 - match each work deadline to a ticket (D-013)

A ticket on the board: put its id in `ticket`. None: `"ticket": null` and a `draft`
(`title`, `type`, proposed `parent`, `sprint`), shown as `⚠ no ticket: …`. On the user's yes,
hand the draft to **resolve-the-ticket** at the proposed parent; the ticket is created there,
through the tracker gate. Never create it here.

## Step 4 - blocks, then the pick

**Blocks (D-017).** For every row of the board's Blocked block write a `blocks` row with the
ticket's `rev` from `raw/board.json` and one verdict:

| verdict | when | draft |
|---|---|---|
| `cleared` | the knowledge base says, after the tag date, that the thing waited for happened | remove the tag, comment naming the source |
| `your-move` | it says a question was to be sent and nothing shows it was | none; say "the next move may be yours" |
| `still-blocked` | nothing newer than the mark | none |
| `ask-owner` | the Predecessor is another person's ticket that looks done | none; never draft removing that link |
| `yours` | the Predecessor is the user's own ticket | none; it feeds the pick |
| `not-marked` | (for a Pick up next ticket) the knowledge base says it waits on someone | add the tag `Blocked` and a comment: who must act, what is needed |

Before showing a draft, open the raw copy behind the wiki page and confirm the words and date.

**The pick (D-014, D-015).** The first rule with a candidate wins:

1. a work deadline due today or tomorrow, or marked urgent;
2. a pull request waiting on the user's review;
3. the user's pull request with changes requested or failing checks; a ticket whose pull request is merged and that is still open;
4. Active tickets of any sprint, nearest work deadline first;
5. New tickets by `Pick-up order:` (else sprint, priority, id); a ticket that unblocks another wins a tie.

`"pick"` is one of, with `rule`, `reason`, and `then` (the next two):

| pick | when |
|---|---|
| `{"kind": "deadline", "item": <index in items>}` | rule 1, a work deadline with no ticket yet (`ticket: null`, with its `draft`) |
| `{"kind": "pr", "repo": "<owner/name>", "number": n}` | rule 2, a pull request waiting on the user; rule 3, the user's own pull request |
| `{"kind": "ticket", "id": n}` | a ticket in Pick up next or Waiting for review (rules 1, 3, 4, 5) |
| `{"kind": "none"}` | no rule has a candidate |

## findings.json (the check record)

```json
{ "run": "<iso time, after the board run>", "board": "raw/board.json",
  "knowledgeBase": {"folder": "…", "commit": "<the board's>", "lastChange": "<the board's>", "reused": false, "unavailable": null},
  "items":  [ {"kind": "work-deadline", "what": "…", "due": "…", "ticket": 399, "source": "wiki/…", "sourceDate": "…", "mark": "reported"} ],
  "blocks": [ {"ticket": 406, "rev": 9, "verdict": "still-blocked", "source": "wiki/…", "sourceDate": "…"} ],
  "pick":   {"kind": "pr", "repo": "acme/shop", "number": 57, "rule": 2, "reason": "…", "then": ["…", "…"]},
  "drafts": [ {"id": "d1", "op": "remove-tag", "ticket": 430, "rev": 4, "answer": null} ] }
```

`knowledgeBase.commit` / `lastChange` are the knowledge base's current state (the checker reads
the folder again). `reused: true` only when `findings.prev.json` - the run before today's -
names that same state; otherwise read the knowledge base in this turn.
Check it yourself before you answer: `python "${CLAUDE_PLUGIN_ROOT}/scripts/check_my_work.py" "<day folder>"`.
The my-work gate (a Stop hook, ADR 0475) runs the same check with the transcript and holds the
turn until it passes.

## Output, under the table

```
  since 09:02: #412 closed · PR #57 merged
  Knowledge base: last change 2026-12-08 (0 working days ago)
  also due: weekly update Tue afternoon (team-rhythm, 2026-12-08)
  ⚠ no ticket: "…" due 2026-12-12 - draft: Story under #310, Sprint 4 (email-…, 2026-12-07)
  blocked: #406 still blocked as of 2026-12-08 · #483 your move?
  ▶ pick: review PR #57 (rule 2: a teammate waits on you since 3 Dec)
    then: close #394 (rule 3) · #399 (rule 4)
```

Write the same to `board.md` in the day folder.

## Changing a ticket (ADR 0476)

Every draft that changes an existing ticket goes through one script, after the user says yes
to that draft. Show it first as a dry run:

```powershell
$env:AZDO_DRY_RUN = "true"
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/update-ticket.cs" -- "<day folder>\drafts.json"
```

`drafts.json`: `{"operations": [{"ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked",
"comment": "Unblocked: … (<source>, <date>)."}]}`. On yes, run it again with
`$env:AZDO_DRY_RUN = "false"`: the tracker gate asks the user once more. A ticket that moved
since the draft stops the run (exit 2): read it again and redo the draft. Record each answer in
`findings.json` `drafts[].answer`; a draft already answered is not shown again unless its
evidence changed.

## Run it by hand

Prerequisites: `az login` (or `$env:AZDO_PAT`), the .NET 10 SDK, `AZDO_ORG` set once in
`~/.claude/settings.json` (`{"env": {"AZDO_ORG": "<your-organization>"}}`, the bare name after
`dev.azure.com/`). The GitHub CLI is optional: without it the board prints
`GitHub: unavailable (<reason>)`.

Options: `--full` (day folder), `--json`, `--json-out <file>`, `$env:AZDO_SHOW_DONE = "true"`,
`$env:AZDO_INCLUDE_CLOSED = "true"`, `$env:NO_COLOR = "1"`; tests: `--fixture <dir>`,
`--today yyyy-MM-dd`, `--temp-root <dir>`, `--claude-home <dir>`.

## The board's blocks (ADR 0452)

| block | rule |
|---|---|
| pick up next | no child, not blocked, in the current sprint or already Active. Sorted Active before New, current sprint first, priority, a ticket that unblocks another, id. |
| waiting for review | its pull request is open, not a draft, awaiting review or approved and not merged |
| blocked | tag `Blocked` (with the date it was added and the latest comment), or a Predecessor not yet done |
| later sprints, containers you own, finished lines | ids only |

A pull request belongs to a ticket when its title or body says `AB#<id>` or its branch starts
with `<id>-`. The GitHub block lists *mine, open* · *waiting on me* · *waiting on them* · stale.

## After the pick

- A ticket: hand it to **resolve-the-ticket** with its URL when the user wants to start it.
- A pull request waiting on the user: **review-pr**.
- For 401/403/wrong-organization errors: **ado-auth**.
````

- [ ] **Step 2: Replace the body of `plugins/ado-backlog/commands/my-work.md`** (keep the frontmatter, change its description to "The morning board and the one pick - your Azure DevOps tickets with their GitHub pull requests, your knowledge base laid over them, and one piece of work to do next.") with:

```markdown
Use the **my-work** skill: run the board with `--full`, then do its steps 2-4 and name the pick.
```

- [ ] **Step 3: `/daily`.** In `plugins/dev-workflows/skills/daily/SKILL.md`, Auto board: after "Invoke the **`my-work`** skill … when the user asks)." add the sentence: "On this bare path run only the table (no `--full`, steps 2-4 skipped) and print one line under it: *knowledge base not laid over: choose START for the pick* (D-019)." In START, replace "Then invoke the **`my-work`** skill from the ado-backlog plugin (`ado-backlog:my-work`): the board — your Azure DevOps tickets with their GitHub pull requests." with "Then invoke the **`my-work`** skill from the ado-backlog plugin (`ado-backlog:my-work`) and run all four of its steps: the board, the knowledge base laid over it, and the one pick (ADR 0474)."

- [ ] **Step 4: The other skills.** Add one sentence each:
  - `resolve-the-ticket/SKILL.md`, at the end of the paragraph containing "a comment, a tag or an": "When the user asks you to change a tag, a comment, a Predecessor link or the State of an existing ticket, do it only through `update-ticket.cs` (ado-backlog, ADR 0476): dry run first, then the real run, which the tracker gate asks the user to approve."
  - `guide-and-verify/SKILL.md`, after "Then write the outcome where the next person finds it, with the measurement attached.": "A comment or tag written to the ticket goes through `update-ticket.cs` (ado-backlog, ADR 0476)."
  - `ado-create-work-items/SKILL.md`, at the end of the section "Linking to an existing parent, Markdown, card order": "This skill creates new items only. To change an existing item (tag, comment, Predecessor link, State) use `update-ticket.cs` in the same plugin (ADR 0476)."

- [ ] **Step 5: README, QUICKSTART, PLAYBOOK.**
  - `plugins/ado-backlog/README.md` line 27: `| \`my-work\` | The morning board and the one pick: *your* ADO tickets with their GitHub pull requests, your knowledge base laid over them (deadlines, reminders, block checks), one piece of work to do next. Also \`update-ticket.cs\`: the one way to change an existing ticket. |`; line 32: `- **\`/ado-backlog:my-work\`** — the morning board and the one pick.`
  - `QUICKSTART.md` line 32: `/ado-backlog:my-work                             # the board, the knowledge base laid over it, the one pick`
  - `PLAYBOOK.md` line 18: `START["☀️ 1. START<br/><b>ado-backlog:my-work</b><br/>the board + knowledge base: one pick"]`; line 34: `| 1. START | \`/daily start\` | \`ado-backlog:my-work\` — the board (your Azure DevOps tickets with their GitHub pull requests), your knowledge base laid over it, and one piece of work to do next (\`github-my-work\` for a GitHub-Issues project) |`

- [ ] **Step 6: Versions.** Re-measure the global max (Global Constraints). If still `0.5.0` / `0.83.0`, set ado-backlog `0.6.0` and dev-workflows `0.84.0` in each `plugin.json` and in `.claude-plugin/marketplace.json`. Append to the ado-backlog `description` in both files: " my-work lays the knowledge base over the board and names one pick; update-ticket.cs changes an existing ticket; the my-work gate (Stop hook) checks the steps (ADRs 0474-0477)." Append to dev-workflows `description`: " The tracker gate also asks before update-ticket.cs writes and stops direct ticket updates (ADR 0476)."

- [ ] **Step 7: Banners.** At the top of ADR 0452, under the title: `> **Amended 2026-12-08 by ADR 0474** (amendment 2): Active sorts before New in every sprint; the first row of Pick up next is no longer the do-next - the pick is.` At the top of ADRs 0454 and 0456: `> **Amended 2026-12-08 by ADR 0476:** changes to existing items (tags, comments, links, State) are now in scope: through update-ticket.cs, whose real run asks the person; direct update commands are denied.` At the top of `docs/superpowers/specs/2026-12-04-my-work-board-design.md`: `> **Partly superseded 2026-12-08:** the pick-up sort and the do-next rule changed (ADR 0474, spec 2026-12-08-my-work-knowledge-base-design.md).` In `briefing-sources.md`, append under the Question: `**2026-12-08:** questions 1 and 2 answered by D-018 (my-work): a \`Knowledge base:\` line; wiki pages first, the raw copy only to confirm a statement a tracker draft rests on. Questions 3 and 4 stay open.`

- [ ] **Step 8: Regenerate and check the skills tree.**
Run: `python scripts/generate_skills_tree.py` then `python scripts/check_skills_tree.py`
Expected: the checker exits 0; `skills/my-work/scripts/` now holds `my-work.cs`, `update-ticket.cs`, `check_my_work.py`, and the generated `skills/my-work/SKILL.md` names them as `${CLAUDE_SKILL_DIR}/scripts/…` (the generator follows only `${CLAUDE_PLUGIN_ROOT}/…` references - `REF_RE` in `scripts/generate_skills_tree.py` - copies each file and rewrites the reference). The source SKILL keeps `${CLAUDE_PLUGIN_ROOT}/scripts/…`, as the current SKILL and command do: a plugin install has no `skills/my-work/scripts/` folder. If a script is missing from the tree, confirm the source SKILL names it as `${CLAUDE_PLUGIN_ROOT}/scripts/<name>` and rerun.

- [ ] **Step 9: Run every test touched by this plan.**
Run: `python -m pytest plugins/ado-backlog/scripts plugins/dev-workflows/scripts/test_tracker_gate.py -q`
Expected: all PASS.

- [ ] **Step 10: Commit**

```bash
git add -A plugins PLAYBOOK.md .claude-plugin docs skills scripts
git commit -m "docs(ado-backlog, dev-workflows): my-work's four steps, the check record and update-ticket.cs in the SKILL; /daily START runs the full board; ado-backlog 0.6.0, dev-workflows 0.84.0; the skills tree (ADRs 0474-0477)"
```

---

### Task 12: Live run on the user's own board (read-only) and the interactive check of `ask`

Done by the controller with the person present; no subagent.

- [ ] **Step 1: Install from the worktree** (the person says yes first; it edits `~/.claude/settings.json`, with a backup): `powershell -ExecutionPolicy Bypass -File scripts/install-my-work-gate.ps1` and `scripts/install-tracker-gate.ps1`. Ask the person to restart Claude Code.

- [ ] **Step 2: Add the line** `Pick-up order: sprint, then what I told the team at the last Developers Meeting, then priority` to the `CLAUDE.md` of the user's project repository only if the person says yes (it is their file); `Knowledge base:` is already in the global CLAUDE.md.

- [ ] **Step 3: Run the board** from the client project folder with the worktree's script (ADR 0439, no apphost):

```powershell
$env:UseAppHost = "false"
dotnet run -p:UseAppHost=false "<worktree>/plugins/ado-backlog/scripts/my-work.cs" -- --full
```

If Windows answers "Access is denied" (an apphost cached by an earlier build), add `--no-cache` and note it beside the time. Do steps 2-4 by the new SKILL. Expected: the gate blocks if a step is missing; `check_my_work.py "<day folder>"` prints `check record complete`. Record the pick and the number of reads.

- [ ] **Step 4: Run it again** within the hour, with the same command. Expected: `since HH:mm:` line; `findings.prev.json` holds the first run's check record; `readings.jsonl` shows `reused: true` for unchanged tickets and pull requests; the second run is faster (record both times).

- [ ] **Step 5: Interactive `ask` (read-only: nothing is written).** Write a `drafts.json` of one operation on one of the person's tickets whose `rev` is deliberately one below the ticket's revision on the board, then run the real run:

```powershell
$env:UseAppHost = "false"; $env:AZDO_DRY_RUN = "false"
dotnet run -p:UseAppHost=false "<worktree>/plugins/ado-backlog/scripts/update-ticket.cs" -- "<day folder>\drafts.json"
```

Expected: the tracker gate's permission prompt appears before the command runs, and its reason lists the operation (`<op> #<ticket>`). The person answers **No**: the command does not run and nothing is written. (Had the answer been yes by mistake, the wrong `rev` stops the script with exit 2 before any write.) Record in spec §13 that the prompt was seen, in which permission mode, and its reason text.

- [ ] **Step 6: Commit the record**

```bash
git add docs/superpowers/specs/2026-12-08-my-work-knowledge-base-design.md
git commit -m "docs(ado-backlog): the live run of the full board, its second run and the ask prompt are recorded (spec 13)"
```

Then tell the person the branch is ready for them to rebase onto `main` (they do the rebase), with the commands: `git fetch origin`, `git rebase origin/main` from the worktree, then push and open the pull request; after merge, `scripts/sync-personal-skills.ps1` refreshes `~/.claude/skills/my-work`.
