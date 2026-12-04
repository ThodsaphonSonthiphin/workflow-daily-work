# my-work pick-up board Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use sp-subagent-driven-development (recommended) or sp-executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `my-work` prints a morning board: the person's Azure DevOps tickets as pick-up work first (leaf, not blocked, current sprint or Active), with the GitHub pull request of each ticket, a Waiting-for-review and a Blocked block, two finished lines, and a GitHub block of the pull requests waiting on the person or on others.

**Architecture:** One .NET 10 file-based C# program (`my-work.cs`, built-in libraries only) reads Azure DevOps through its REST API and GitHub through the `gh` CLI behind one small `ISource` interface with a live and a fixture implementation, classifies every ticket into exactly one block, and prints either the terminal table or (`--json`) the classified board. A Python test runs the program against a fixture directory of recorded answers and asserts the JSON. The SKILL.md, the plugin docs, the `/daily` router and the generated `skills/` tree follow.

**Tech Stack:** C# on .NET SDK 10.0.404 (file-based app, `dotnet run file.cs`), `System.Text.Json`, `HttpClient`, Azure DevOps REST 7.1, GitHub CLI (`gh search prs`, `gh pr view`, `gh api user`), Python 3.12 + pytest for the test, PowerShell on Windows.

**Spec:** `docs/superpowers/specs/2026-12-04-my-work-board-design.md` (ADRs `workflow-daily-work-0452` with amendment 1, `0453`; decision log rows D-001 to D-009 in `docs/decisions.md`; glossary section "my-work terms" in `CONTEXT.md`).

## Global Constraints

- Repo: `C:\Repo\workflow-daily-work`, branch `main`. Run every command from that root. The working tree already holds uncommitted files from other work (ADRs 0410-0448, `docs/reflections/2026-11.md`, `docs/superpowers/plans/2026-12-04-decision-map-home.md`, `docs/superpowers/specs/2026-11-30-…`, `daily-state.md`, two edited ADRs 0042 and 0173, and CRLF-only noise under `skills/`). **Never `git add -A` or `git add .`**; add only the paths each task names.
- Commit messages: `<type>(ado-backlog): <what>` in the repo's style (`feat`, `fix`, `test`, `docs`, `chore`). **No `Co-Authored-By` or other Claude attribution line** (Pon's global rule beats the harness reminder).
- `dotnet run` of a `.cs` file on this machine needs `UseAppHost=false` in the environment (ADR 0439), or Windows refuses to start the built `.exe`. The test sets it; set it in your shell too: PowerShell `$env:UseAppHost = "false"`.
- The program uses built-in libraries only: no NuGet package, no project file. The `#:property JsonSerializerIsReflectionEnabledByDefault=true` directive stays at the top.
- Skills stay harness-neutral (Claude Code + Antigravity): SKILL.md names actions, not one harness's tool; bundled files are referenced as `${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs` only.
- `skills/` at the repo root is generated: never hand-edit it; regenerate with `python scripts/generate_skills_tree.py` and verify with `python scripts/check_skills_tree.py` (exit 0).
- Plugin and marketplace versions must match: `plugins/ado-backlog/.claude-plugin/plugin.json` and the `ado-backlog` entry of `.claude-plugin/marketplace.json`, both `0.3.1` → `0.4.0`.
- Read-only toward both trackers: the program never writes to Azure DevOps or GitHub.
- The fixture is anonymized (organization `fixture-org`, project `Acme`, people `me-dev`, `dev-two`, `lead-one`, repositories `acme/shop`, `me-dev/tools`); the repository is public, so no client name, ticket text or login goes into it.
- Dates in the program are `DateOnly`/UTC; the board date is `--today` when given, else today. The fixture tests pass `--today 2026-12-04`.

---

## File structure

| path | responsibility |
|---|---|
| `plugins/ado-backlog/scripts/my-work.cs` | the whole program. Sections in file order: `1) arguments and config`, `2) Azure DevOps read`, `3) GitHub read`, `4) ticket ↔ pull request`, `5) the blocks`, `6) the GitHub block`, `7) JSON output`, `8) terminal rendering`, then the type declarations (`ISource`, `LiveSource`, `FixtureSource`, `GhUnavailableException`, records, `Util`). Top-level statements first, types after: a file-based app allows no type before the statements. |
| `plugins/ado-backlog/scripts/test_my_work.py` | pytest: runs the program against the fixture with `--json`, asserts the blocks; one table smoke test; one `gh`-unavailable test |
| `plugins/ado-backlog/examples/my-work-fixture/*.json` | the recorded answers, one file per call key (`wiql-mine`, `batch-mine`, `links`, `batch-blockers`, `iterations-acme`, `gh-user`, `gh-search-open`, `gh-search-merged`, `gh-pr-<repo slug>-<n>`) |
| `plugins/ado-backlog/skills/my-work/SKILL.md` | the skill text |
| `plugins/ado-backlog/README.md`, `QUICKSTART.md` | the `my-work` row and line |
| `plugins/dev-workflows/skills/daily/SKILL.md`, `PLAYBOOK.md` | the START station wording |
| `plugins/ado-backlog/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | version 0.4.0 |
| `skills/my-work/` | regenerated |

### Fixture keys (the contract between `FixtureSource` and the fixture directory)

| key | live call it stands for | file |
|---|---|---|
| `wiql-mine` | `POST /_apis/wit/wiql` (ids assigned to me) | `wiql-mine.json` |
| `batch-mine`, `batch-mine-1`, … | `POST /_apis/wit/workitemsbatch`, one per chunk of 200 ids | `batch-mine.json` |
| `links` | `POST /_apis/wit/wiql` (WorkItemLinks: children and predecessors) | `links.json` |
| `batch-blockers` | `POST /_apis/wit/workitemsbatch` for the predecessor targets | `batch-blockers.json` |
| `iterations-<project slug>` | `GET /<project>/_apis/work/teamsettings/iterations` | `iterations-acme.json` |
| `gh-user` | `gh api user` | `gh-user.json` |
| `gh-search-open` | `gh search prs --involves=@me --state=open …` | `gh-search-open.json` |
| `gh-search-merged` | `gh search prs --author=@me --merged --merged-at=>=<today-30> …` | `gh-search-merged.json` |
| `gh-pr-<repo slug>-<n>` | `gh pr view <url> --json …` | `gh-pr-acme-shop-72.json` |
| (file present) | every `gh` call fails with the file's text | `gh-unavailable.txt` |

A slug is the name lower-cased with every run of characters outside `a-z0-9` replaced by `-` (`acme/shop` → `acme-shop`, `Acme` → `acme`).

---

### Task 1: Program skeleton, sources, the Azure DevOps read, the fixture and the first test

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (replace the whole file)
- Create: `plugins/ado-backlog/scripts/test_my_work.py`
- Create: `plugins/ado-backlog/examples/my-work-fixture/wiql-mine.json`, `batch-mine.json`, `links.json`, `batch-blockers.json`, `iterations-acme.json`

**Interfaces:**
- Produces: `ISource` (`AdoPostAsync(key, pathAndQuery, body)`, `AdoGetAsync(key, pathAndQuery)`, `GhAsync(key, params string[] ghArgs)`), `LiveSource`, `FixtureSource`, `GhUnavailableException`; records `Ticket`, `Blocker`, `Sprint`, `Pr`, `Review`, `Row`, `ProjectBoard`, `RepoBlock`, `Cell`; static class `Util`; top-level variables `today`, `jsonOut`, `rich`, `org`, `baseUrl`, `src`, `tickets`, `children`, `predecessors`, `blockers`, `sprints`, `ids`. Later tasks add sections between the numbered markers and extend the JSON object in section 7.

- [ ] **Step 1: Write the fixture files**

`plugins/ado-backlog/examples/my-work-fixture/wiql-mine.json`:

```json
{"queryType":"flat","workItems":[{"id":141},{"id":196},{"id":394},{"id":399},{"id":400},{"id":406},{"id":466},{"id":143},{"id":144},{"id":405},{"id":408},{"id":404},{"id":402},{"id":395}]}
```

`plugins/ado-backlog/examples/my-work-fixture/batch-mine.json`:

```json
{"count":14,"value":[
{"id":141,"fields":{"System.Id":141,"System.WorkItemType":"Epic","System.Title":"[Side Quest] Voice agent","System.State":"Active","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.IterationPath":"Acme","System.Tags":"Me; SideQuest"}},
{"id":196,"fields":{"System.Id":196,"System.WorkItemType":"User Story","System.Title":"[Sprint 2.7] Build the daily sync","System.State":"Active","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":141,"System.IterationPath":"Acme\\Sprint 3","System.Tags":"Me"}},
{"id":394,"fields":{"System.Id":394,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Create the sync job's database role","System.State":"Active","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","System.Tags":"Me; Sync"}},
{"id":399,"fields":{"System.Id":399,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Appointment status rule","System.State":"Active","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 4","System.Tags":"Me"}},
{"id":400,"fields":{"System.Id":400,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Find the API endpoint","System.State":"New","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","System.Tags":"Me"}},
{"id":406,"fields":{"System.Id":406,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Deploy workflow","System.State":"Active","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 4","System.Tags":"Blocked; Waiting on Lead"}},
{"id":466,"fields":{"System.Id":466,"System.WorkItemType":"Task","System.Title":"[Sprint 2] Task (AB#196): Send the production checklist","System.State":"New","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 4"}},
{"id":143,"fields":{"System.Id":143,"System.WorkItemType":"User Story","System.Title":"[Sprint 1.1] Provision the solution","System.State":"Resolved","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":141,"System.IterationPath":"Acme\\Sprint 1","Microsoft.VSTS.Common.ResolvedDate":"2026-10-29T05:21:36.01Z"}},
{"id":144,"fields":{"System.Id":144,"System.WorkItemType":"User Story","System.Title":"[Sprint 1.2] Implement the registry table","System.State":"Resolved","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":141,"System.IterationPath":"Acme\\Sprint 1","Microsoft.VSTS.Common.ResolvedDate":"2026-10-30T01:00:00Z"}},
{"id":405,"fields":{"System.Id":405,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Build the sync program","System.State":"Closed","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","Microsoft.VSTS.Common.ClosedDate":"2026-12-03T06:30:49.723Z"}},
{"id":408,"fields":{"System.Id":408,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Fix 5 stale integration tests","System.State":"Closed","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","Microsoft.VSTS.Common.ClosedDate":"2026-12-01T08:15:24Z"}},
{"id":404,"fields":{"System.Id":404,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Shared data library","System.State":"Closed","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","Microsoft.VSTS.Common.ClosedDate":"2026-11-26T06:44:41Z"}},
{"id":402,"fields":{"System.Id":402,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Mock API","System.State":"Closed","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 3","Microsoft.VSTS.Common.ClosedDate":"2026-11-26T04:38:40Z"}},
{"id":395,"fields":{"System.Id":395,"System.WorkItemType":"Task","System.Title":"[Sprint 2.7] Task (AB#196): Create the schema","System.State":"Closed","System.TeamProject":"Acme","Microsoft.VSTS.Common.Priority":2,"System.Parent":196,"System.IterationPath":"Acme\\Sprint 4","Microsoft.VSTS.Common.ClosedDate":"2026-11-20T03:00:00Z"}}
]}
```

`plugins/ado-backlog/examples/my-work-fixture/links.json` (the first row is what a `MODE (MustContain)` query returns for a source with no link: `source` is absent; the program skips it):

```json
{"queryType":"oneHop","workItemRelations":[
{"rel":null,"target":{"id":141}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":141},"target":{"id":196}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":141},"target":{"id":143}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":141},"target":{"id":144}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":394}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":399}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":400}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":406}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":466}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":405}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":408}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":404}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":402}},
{"rel":"System.LinkTypes.Hierarchy-Forward","source":{"id":196},"target":{"id":395}},
{"rel":"System.LinkTypes.Dependency-Reverse","source":{"id":394},"target":{"id":395}},
{"rel":"System.LinkTypes.Dependency-Reverse","source":{"id":406},"target":{"id":460}}
]}
```

`plugins/ado-backlog/examples/my-work-fixture/batch-blockers.json`:

```json
{"count":2,"value":[
{"id":395,"fields":{"System.Id":395,"System.Title":"[Sprint 2.7] Task (AB#196): Create the schema","System.State":"Closed","System.AssignedTo":{"displayName":"Me Person","uniqueName":"me@example.com"}}},
{"id":460,"fields":{"System.Id":460,"System.Title":"Release develop to Staging","System.State":"Active","System.AssignedTo":{"displayName":"Lead One","uniqueName":"lead@example.com"}}}
]}
```

`plugins/ado-backlog/examples/my-work-fixture/iterations-acme.json`:

```json
{"count":3,"value":[
{"id":"a1","name":"Sprint 2","path":"Acme\\Sprint 2","attributes":{"startDate":"2026-11-09T00:00:00Z","finishDate":"2026-11-20T00:00:00Z","timeFrame":"past"}},
{"id":"a2","name":"Sprint 3","path":"Acme\\Sprint 3","attributes":{"startDate":"2026-11-23T00:00:00Z","finishDate":"2026-12-04T00:00:00Z","timeFrame":"current"}},
{"id":"a3","name":"Sprint 4","path":"Acme\\Sprint 4","attributes":{"startDate":"2026-12-07T00:00:00Z","finishDate":"2026-12-18T00:00:00Z","timeFrame":"future"}}
]}
```

- [ ] **Step 2: Write the failing test**

`plugins/ado-backlog/scripts/test_my_work.py`:

```python
"""Offline tests of my-work.cs against the recorded fixture in examples/my-work-fixture.

--fixture <dir> replaces every az / Azure DevOps / gh answer with <dir>/<key>.json, so no
auth and no network call happens. --json prints the classified board. --today pins the date.
"""
import json
import os
import pathlib
import shutil
import subprocess

import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")

SCRIPT = pathlib.Path(__file__).with_name("my-work.cs")
FIXTURE = pathlib.Path(__file__).resolve().parent.parent / "examples" / "my-work-fixture"
TODAY = "2026-12-04"


def run(fixture=FIXTURE, as_json=True, env_extra=None):
    # UseAppHost=false: no apphost .exe is built, so Windows cannot refuse to start one (ADR 0439).
    env = dict(os.environ, UseAppHost="false", AZDO_ORG="fixture-org", NO_COLOR="1")
    for name in ("AZDO_PAT", "AZDO_INCLUDE_CLOSED", "AZDO_SHOW_DONE"):
        env.pop(name, None)
    env.update(env_extra or {})
    cmd = ["dotnet", "run", str(SCRIPT), "--", "--fixture", str(fixture), "--today", TODAY]
    if as_json:
        cmd.append("--json")
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, timeout=900)
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout) if as_json else result.stdout


@pytest.fixture(scope="module")
def board():
    return run()


def test_reads_tickets_links_blockers_and_sprints(board):
    assert board["org"] == "fixture-org"
    assert board["date"] == TODAY
    by_id = {t["id"]: t for t in board["tickets"]}
    assert set(by_id) == {141, 196, 394, 399, 400, 406, 466, 143, 144, 405, 408, 404, 402, 395}
    assert by_id[406]["parent"] == 196
    assert by_id[406]["iteration"] == "Acme\\Sprint 4"
    assert by_id[406]["tags"] == "Blocked; Waiting on Lead"
    assert by_id[143]["resolvedDate"] == "2026-10-29"
    assert by_id[405]["closedDate"] == "2026-12-03"
    assert set(board["children"]["196"]) == {394, 399, 400, 406, 466, 405, 408, 404, 402, 395}
    assert board["predecessors"]["406"] == [460]
    assert board["predecessors"]["394"] == [395]
    assert board["blockers"]["460"] == {"id": 460, "title": "Release develop to Staging", "state": "Active", "owner": "Lead One"}
    assert board["sprints"]["Acme"] == {"current": "Sprint 3", "endsIn": 0, "next": "Sprint 4", "nextStarts": "2026-12-07"}
```

- [ ] **Step 3: Run the test to verify it fails**

Run (PowerShell, repo root): `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: FAIL — the current program ignores `--fixture` and stops on `AZDO_ORG`/`az` or prints a table, so `json.loads` fails or the assertion on `tickets` fails.

- [ ] **Step 4: Replace `my-work.cs` with the skeleton and the Azure DevOps read**

Replace the whole of `plugins/ado-backlog/scripts/my-work.cs` with:

```csharp
#!/usr/bin/env dotnet
// my-work.cs
// .NET 10 file-based program — the morning board: the Azure DevOps tickets assigned to you,
// pick-up work first, with the GitHub pull request of each ticket (ADRs 0452, 0453).
// Built-in libraries only (HttpClient + System.Text.Json). gh (GitHub CLI) is optional:
// without it the board prints "GitHub: unavailable" and the Azure DevOps part still prints.
//
// Run (PowerShell):
//   az login                                   # or $env:AZDO_PAT
//   dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs"
// AZDO_ORG comes from the environment: set it once in ~/.claude/settings.json under "env".
//
// Options (environment):
//   AZDO_PAT            = "..."   # a PAT (Work Items = Read) instead of the az token
//   AZDO_INCLUDE_CLOSED = "true"  # every Closed/Removed ticket, not only the last 30 days
//   AZDO_SHOW_DONE      = "true"  # print the Resolved and Closed tables, not only the two lines
//   NO_COLOR            = "1"     # no colors, no clickable links
// Options (arguments, used by the tests):
//   --fixture <dir>       read every az / Azure DevOps / gh answer from <dir>/<key>.json
//   --json                print the classified board as JSON instead of the table
//   --today yyyy-MM-dd    the date the board is for (default: now)
//
// Colors and clickable links are emitted only when output is a real terminal (auto-off when piped).

#:property JsonSerializerIsReflectionEnabledByDefault=true

using System.Diagnostics;
using System.Globalization;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.RegularExpressions;

// ── 1) arguments and config ───────────────────────────────────────────────────
string? fixtureDir = null;
bool jsonOut = false;
DateOnly today = DateOnly.FromDateTime(DateTime.Now);
for (int i = 0; i < args.Length; i++)
{
    switch (args[i])
    {
        case "--fixture": fixtureDir = args[++i]; break;
        case "--json": jsonOut = true; break;
        case "--today": today = DateOnly.ParseExact(args[++i], "yyyy-MM-dd", CultureInfo.InvariantCulture); break;
        default: throw new ArgumentException($"unknown argument '{args[i]}' (known: --fixture <dir>, --json, --today yyyy-MM-dd)");
    }
}
string org = Environment.GetEnvironmentVariable("AZDO_ORG")
    ?? (fixtureDir is not null ? "fixture-org"
        : throw new InvalidOperationException(
            "AZDO_ORG is not set. Set it once in ~/.claude/settings.json: {\"env\": {\"AZDO_ORG\": \"<organization>\"}} "
            + "- the bare name after dev.azure.com/, not a URL and not the Azure tenant."));
string? pat = Environment.GetEnvironmentVariable("AZDO_PAT");
bool includeClosed = Util.Eq(Environment.GetEnvironmentVariable("AZDO_INCLUDE_CLOSED"), "true");
bool showDone = Util.Eq(Environment.GetEnvironmentVariable("AZDO_SHOW_DONE"), "true");
bool rich = !jsonOut && !Console.IsOutputRedirected
            && string.IsNullOrEmpty(Environment.GetEnvironmentVariable("NO_COLOR"));
try { Console.OutputEncoding = Encoding.UTF8; } catch { /* ignore */ }

const string Api = "7.1";
string baseUrl = $"https://dev.azure.com/{org}";
ISource src = fixtureDir is null ? await LiveSource.CreateAsync(baseUrl, pat) : new FixtureSource(fixtureDir);
DateOnly staleBefore = today.AddDays(-30);

// ── 2) Azure DevOps: tickets, links, blockers, sprints ────────────────────────
string closedWindow = includeClosed ? ""
    : " AND ([System.State] NOT IN ('Closed','Removed') OR [Microsoft.VSTS.Common.ClosedDate] >= @Today - 30)";
string wiql = "SELECT [System.Id] FROM WorkItems WHERE [System.AssignedTo] = @Me" + closedWindow
            + " ORDER BY [System.ChangedDate] DESC";
int[] ids = Util.WiqlIds(await src.AdoPostAsync("wiql-mine", $"/_apis/wit/wiql?api-version={Api}", new { query = wiql }));
if (ids.Length == 0 && !jsonOut) { Console.WriteLine("No work items are assigned to you. 🎉"); return; }

string[] fields =
[
    "System.Id", "System.WorkItemType", "System.Title", "System.State", "System.TeamProject",
    "Microsoft.VSTS.Common.Priority", "System.Parent", "System.IterationPath", "System.Tags",
    "Microsoft.VSTS.Common.ClosedDate", "Microsoft.VSTS.Common.ResolvedDate",
];
var tickets = new List<Ticket>();
int chunkNo = 0;
foreach (int[] chunk in ids.Chunk(200))
{
    string key = chunkNo == 0 ? "batch-mine" : $"batch-mine-{chunkNo}";
    chunkNo++;
    using var doc = JsonDocument.Parse(await src.AdoPostAsync(key, $"/_apis/wit/workitemsbatch?api-version={Api}",
        new { ids = chunk, fields, errorPolicy = "Omit" }));
    foreach (var wi in doc.RootElement.GetProperty("value").EnumerateArray())
    {
        var f = wi.GetProperty("fields");
        tickets.Add(new Ticket(
            wi.GetProperty("id").GetInt32(),
            Util.Str(f, "System.WorkItemType"), Util.Str(f, "System.Title"), Util.Str(f, "System.State"),
            Util.Str(f, "System.TeamProject"), Util.Int(f, "Microsoft.VSTS.Common.Priority"),
            Util.Int(f, "System.Parent"), Util.Str(f, "System.IterationPath"), Util.Str(f, "System.Tags"),
            Util.DateOnlyOf(f, "Microsoft.VSTS.Common.ClosedDate"), Util.DateOnlyOf(f, "Microsoft.VSTS.Common.ResolvedDate")));
    }
}

var children = new Dictionary<int, List<int>>();
var predecessors = new Dictionary<int, List<int>>();
if (ids.Length > 0)
{
    string linkWiql = "SELECT [System.Id] FROM WorkItemLinks WHERE ([Source].[System.Id] IN (" + string.Join(",", ids) + "))"
        + " AND ([System.Links.LinkType] IN ('System.LinkTypes.Hierarchy-Forward','System.LinkTypes.Dependency-Reverse'))"
        + " MODE (MustContain)";
    using var doc = JsonDocument.Parse(await src.AdoPostAsync("links", $"/_apis/wit/wiql?api-version={Api}", new { query = linkWiql }));
    foreach (var r in doc.RootElement.GetProperty("workItemRelations").EnumerateArray())
    {
        if (!r.TryGetProperty("source", out var s) || s.ValueKind != JsonValueKind.Object) continue;
        int from = s.GetProperty("id").GetInt32();
        int to = r.GetProperty("target").GetProperty("id").GetInt32();
        var map = Util.Str(r, "rel") == "System.LinkTypes.Hierarchy-Forward" ? children : predecessors;
        if (!map.TryGetValue(from, out var list)) map[from] = list = new List<int>();
        list.Add(to);
    }
}

var blockers = new Dictionary<int, Blocker>();
int[] blockerIds = predecessors.Values.SelectMany(v => v).Distinct().ToArray();
if (blockerIds.Length > 0)
{
    using var doc = JsonDocument.Parse(await src.AdoPostAsync("batch-blockers", $"/_apis/wit/workitemsbatch?api-version={Api}",
        new { ids = blockerIds, fields = new[] { "System.Id", "System.Title", "System.State", "System.AssignedTo" }, errorPolicy = "Omit" }));
    foreach (var wi in doc.RootElement.GetProperty("value").EnumerateArray())
    {
        var f = wi.GetProperty("fields");
        int id = wi.GetProperty("id").GetInt32();
        blockers[id] = new Blocker(id, Util.Str(f, "System.Title"), Util.Str(f, "System.State"), Util.Str(f, "System.AssignedTo"));
    }
}

var sprints = new Dictionary<string, List<Sprint>>();   // project -> its iterations
foreach (string project in tickets.Select(t => t.Project).Distinct())
{
    var list = new List<Sprint>();
    try
    {
        using var doc = JsonDocument.Parse(await src.AdoGetAsync("iterations-" + Util.Slug(project),
            $"/{Uri.EscapeDataString(project)}/_apis/work/teamsettings/iterations?api-version={Api}"));
        foreach (var it in doc.RootElement.GetProperty("value").EnumerateArray())
        {
            bool hasAttr = it.TryGetProperty("attributes", out var a) && a.ValueKind == JsonValueKind.Object;
            list.Add(new Sprint(Util.Str(it, "name"), Util.Str(it, "path"),
                hasAttr ? Util.DateOnlyOf(a, "startDate") : null,
                hasAttr ? Util.DateOnlyOf(a, "finishDate") : null,
                hasAttr ? Util.Str(a, "timeFrame") : ""));
        }
    }
    catch (HttpRequestException) { /* a project with no team iterations: no sprint column, no sprint line */ }
    sprints[project] = list;
}
Sprint? CurrentSprint(string project) => sprints[project].FirstOrDefault(s => s.TimeFrame == "current");
Sprint? NextSprint(string project) => sprints[project].Where(s => s.TimeFrame == "future").OrderBy(s => s.Start).FirstOrDefault();

// ── 7) JSON output ────────────────────────────────────────────────────────────
if (jsonOut)
{
    var json = new
    {
        org,
        date = today.ToString("yyyy-MM-dd"),
        tickets = tickets.Select(t => new
        {
            t.Id, t.Type, t.Title, t.State, t.Project, t.Priority, t.Parent, iteration = t.Iteration, t.Tags,
            closedDate = t.ClosedDate?.ToString("yyyy-MM-dd"), resolvedDate = t.ResolvedDate?.ToString("yyyy-MM-dd"),
        }),
        children = children.ToDictionary(k => k.Key.ToString(), v => v.Value),
        predecessors = predecessors.ToDictionary(k => k.Key.ToString(), v => v.Value),
        blockers = blockers.ToDictionary(k => k.Key.ToString(), v => new { v.Value.Id, v.Value.Title, v.Value.State, v.Value.Owner }),
        sprints = sprints.Keys.ToDictionary(p => p, p => CurrentSprint(p) is { } c ? new
        {
            current = c.Name,
            endsIn = c.End is DateOnly e ? e.DayNumber - today.DayNumber : (int?)null,
            next = NextSprint(p)?.Name,
            nextStarts = NextSprint(p)?.Start?.ToString("yyyy-MM-dd"),
        } : null),
    };
    Console.WriteLine(JsonSerializer.Serialize(json, Util.JsonOptions));
    return;
}

// ── 8) terminal rendering ─────────────────────────────────────────────────────
Console.WriteLine($"{tickets.Count} tickets read (rendering comes in a later task)");

// ── types ─────────────────────────────────────────────────────────────────────
interface ISource
{
    Task<string> AdoPostAsync(string key, string pathAndQuery, object body);
    Task<string> AdoGetAsync(string key, string pathAndQuery);
    Task<string> GhAsync(string key, params string[] ghArgs);   // throws GhUnavailableException
}

sealed class LiveSource : ISource
{
    readonly HttpClient http;
    readonly string baseUrl;
    LiveSource(HttpClient http, string baseUrl) { this.http = http; this.baseUrl = baseUrl; }

    public static async Task<LiveSource> CreateAsync(string baseUrl, string? pat)
    {
        var http = new HttpClient();
        http.DefaultRequestHeaders.Authorization = !string.IsNullOrEmpty(pat)
            ? new AuthenticationHeaderValue("Basic", Convert.ToBase64String(Encoding.ASCII.GetBytes($":{pat}")))
            : new AuthenticationHeaderValue("Bearer", await Util.GetEntraTokenAsync());
        return new LiveSource(http, baseUrl);
    }

    public async Task<string> AdoPostAsync(string key, string pathAndQuery, object body)
    {
        var resp = await http.PostAsync(baseUrl + pathAndQuery,
            new StringContent(JsonSerializer.Serialize(body), Encoding.UTF8, "application/json"));
        await Util.EnsureOk(resp, key);
        return await resp.Content.ReadAsStringAsync();
    }

    public async Task<string> AdoGetAsync(string key, string pathAndQuery)
    {
        var resp = await http.GetAsync(baseUrl + pathAndQuery);
        await Util.EnsureOk(resp, key);
        return await resp.Content.ReadAsStringAsync();
    }

    public async Task<string> GhAsync(string key, params string[] ghArgs)
    {
        var psi = new ProcessStartInfo
        {
            FileName = "gh", RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8,
        };
        foreach (string a in ghArgs) psi.ArgumentList.Add(a);
        Process proc;
        try { proc = Process.Start(psi) ?? throw new GhUnavailableException("could not start gh"); }
        catch (System.ComponentModel.Win32Exception) { throw new GhUnavailableException("gh is not installed or not on PATH"); }
        using (proc)
        {
            var outTask = proc.StandardOutput.ReadToEndAsync();
            var errTask = proc.StandardError.ReadToEndAsync();
            await Task.WhenAll(outTask, errTask);
            await proc.WaitForExitAsync();
            if (proc.ExitCode != 0)
                throw new GhUnavailableException(Util.FirstLine(errTask.Result.Length > 0 ? errTask.Result : outTask.Result));
            return outTask.Result;
        }
    }
}

sealed class FixtureSource : ISource
{
    readonly string dir;
    public FixtureSource(string dir) { this.dir = dir; }

    string Read(string key)
    {
        string path = Path.Combine(dir, key + ".json");
        if (!File.Exists(path)) throw new HttpRequestException($"fixture file missing: {path}");
        return File.ReadAllText(path, Encoding.UTF8);
    }

    public Task<string> AdoPostAsync(string key, string pathAndQuery, object body) => Task.FromResult(Read(key));
    public Task<string> AdoGetAsync(string key, string pathAndQuery) => Task.FromResult(Read(key));
    public Task<string> GhAsync(string key, params string[] ghArgs)
    {
        string down = Path.Combine(dir, "gh-unavailable.txt");
        if (File.Exists(down)) throw new GhUnavailableException(File.ReadAllText(down, Encoding.UTF8).Trim());
        return Task.FromResult(Read(key));
    }
}

sealed class GhUnavailableException(string message) : Exception(message);

record Ticket(int Id, string Type, string Title, string State, string Project, int? Priority,
              int? Parent, string Iteration, string Tags, DateOnly? ClosedDate, DateOnly? ResolvedDate);
record Blocker(int Id, string Title, string State, string Owner);
record Sprint(string Name, string Path, DateOnly? Start, DateOnly? End, string TimeFrame);
record Review(string Login, string State, DateTime? At);
record Pr(string Repo, int Number, string Url, string Author, string Title, bool Draft, string State,
          DateOnly CreatedAt, DateOnly UpdatedAt, DateOnly? ClosedAt, bool Merged)
{
    public bool Stale { get; init; }
    public bool Detailed { get; init; }
    public string Branch { get; init; } = "";
    public string Body { get; init; } = "";
    public string ReviewDecision { get; init; } = "";
    public string[] Requested { get; init; } = [];
    public Review[] Reviews { get; init; } = [];
    public DateTime? LastCommit { get; init; }
    public bool ChecksBad { get; init; }
    public DateOnly? MergedAt { get; init; }
}
record Row(Ticket T, Pr? Pr, string Kind, List<Blocker> BlockedBy);
record ProjectBoard(string Name, Sprint? Current, Sprint? Next, List<Row> PickUp, List<Row> Waiting, List<Row> Blocked,
                    List<Ticket> Later, List<Ticket> Containers, List<Ticket> Resolved, List<Ticket> Closed, List<Ticket> ClosedThisSprint);
record RepoBlock(string Repo, List<Pr> Mine, List<Pr> WaitingOnMe, List<Pr> WaitingOnThem, List<Pr> Also);
record Cell(string Plain, string Render);

static class Util
{
    static readonly Regex AbRef = new(@"AB#(\d+)", RegexOptions.Compiled);
    static readonly Regex TitlePrefix = new(@"^\[Sprint [\d.]+\]\s*(?:[A-Za-z][A-Za-z ]*?\s*\(AB#\d+\):\s*)?", RegexOptions.Compiled);
    static readonly Regex SprintName = new(@"^Sprint (\d+)$", RegexOptions.Compiled);
    public static readonly JsonSerializerOptions JsonOptions = new()
    {
        WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    };

    public static bool Eq(string? a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);

    public static string Str(JsonElement e, string name)
    {
        if (e.ValueKind != JsonValueKind.Object || !e.TryGetProperty(name, out var el)) return "";
        return el.ValueKind switch
        {
            JsonValueKind.Object => el.TryGetProperty("displayName", out var dn) ? dn.GetString() ?? "" : "",
            JsonValueKind.String => el.GetString() ?? "",
            JsonValueKind.Null or JsonValueKind.Undefined => "",
            _ => el.ToString(),
        };
    }

    public static int? Int(JsonElement e, string name)
        => e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out var el) && el.ValueKind == JsonValueKind.Number
           ? el.GetInt32() : null;

    public static DateTime? DateTimeOf(JsonElement e, string name)
    {
        string s = Str(e, name);
        // gh prints 0001-01-01T00:00:00Z for a date that does not apply (closedAt of an open PR).
        return s.Length > 0 && !s.StartsWith("0001-", StringComparison.Ordinal)
               && DateTime.TryParse(s, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var d)
            ? d : null;
    }

    public static DateOnly? DateOnlyOf(JsonElement e, string name)
        => DateTimeOf(e, name) is DateTime d ? DateOnly.FromDateTime(d) : null;

    public static int[] WiqlIds(string json)
    {
        using var doc = JsonDocument.Parse(json);
        return doc.RootElement.GetProperty("workItems").EnumerateArray().Select(w => w.GetProperty("id").GetInt32()).ToArray();
    }

    public static string Slug(string s) => Regex.Replace(s.ToLowerInvariant(), "[^a-z0-9]+", "-").Trim('-');
    public static string FirstLine(string s) => (s.Split('\n').FirstOrDefault(l => l.Trim().Length > 0) ?? s).Trim();
    public static string CleanTitle(string title) => TitlePrefix.Replace(title, "");
    public static string Day(DateOnly d) => d.ToString("d MMM", CultureInfo.InvariantCulture);
    public static string Trunc(string s, int max) => s.Length <= max ? s : s[..(max - 1)] + "…";
    public static int ColW(string header, IEnumerable<string> vals) => Math.Max(header.Length, vals.DefaultIfEmpty("").Max(s => s.Length));

    public static string SprintLabel(string iterationPath)
    {
        int i = iterationPath.LastIndexOf('\\');
        if (i < 0) return "";
        string last = iterationPath[(i + 1)..];
        var m = SprintName.Match(last);
        return m.Success ? "S" + m.Groups[1].Value : (last.Length <= 6 ? last : last[..6]);
    }

    public static bool Mentions(Pr p, int id)
    {
        if (p.Branch.StartsWith(id + "-", StringComparison.Ordinal)) return true;
        foreach (Match m in AbRef.Matches(p.Title + "\n" + p.Body))
            if (int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture) == id) return true;
        return false;
    }

    public static bool CheckBad(JsonElement c)
    {
        string conclusion = Str(c, "conclusion"), status = Str(c, "status"), state = Str(c, "state");
        if (conclusion.Length > 0) return conclusion is not ("SUCCESS" or "NEUTRAL" or "SKIPPED");
        if (state.Length > 0) return state is not "SUCCESS";
        return status is "IN_PROGRESS" or "QUEUED" or "PENDING" or "WAITING" or "REQUESTED";
    }

    public static string Waiting(Pr p)
        => p.ReviewDecision == "APPROVED" ? "merge" : p.Requested.Length > 0 ? string.Join(", ", p.Requested) : "a reviewer";

    // The GitHub cell of a ticket row (D-004).
    public static string Cell(Pr? p, bool ghAvailable)
    {
        if (!ghAvailable) return "?";
        if (p is null) return "–";
        if (p.Merged || p.MergedAt is not null)
            return $"PR #{p.Number} merged" + ((p.MergedAt ?? p.ClosedAt) is DateOnly d ? " " + Day(d) : "");
        if (p.Stale) return $"PR #{p.Number} · stale";
        string s = p.Draft ? "draft"
            : p.ReviewDecision switch
            {
                "CHANGES_REQUESTED" => "changes requested · by " + string.Join(", ", p.Reviews.Where(r => r.State == "CHANGES_REQUESTED").Select(r => r.Login).DefaultIfEmpty("a reviewer")),
                "APPROVED" => "approved · waiting: merge",
                _ => "review required · waiting: " + Waiting(p),
            };
        return $"PR #{p.Number} · {s}" + (p.ChecksBad ? " · ✗ checks" : "");
    }

    public static int StateRank(string st) => st.ToLowerInvariant() switch
    {
        "active" or "doing" or "in progress" or "committed" => 0,
        "new" or "to do" or "approved" or "open" or "proposed" => 1,
        "design" or "ready" => 2,
        _ => 3,
    };
    public static string StateIcon(string st) => StateRank(st) switch { 0 => "▶", 1 => "○", 2 => "◇", _ => "•" };
    public static string StateColor(string st) => StateRank(st) switch { 0 => "32", 1 => "33", 2 => "36", _ => "37" };
    public static string TypeColor(string t) => t switch
    {
        "Bug" => "31", "User Story" => "32", "Epic" or "Feature" => "35",
        "Task" => "34", "Issue" => "33", "Test Case" => "36", _ => "37",
    };

    public static async Task<string> GetEntraTokenAsync()
    {
        const string adoResourceId = "499b84ac-1321-427f-aa17-267ca6975798"; // Azure DevOps (global constant)
        var psi = new ProcessStartInfo
        {
            FileName = OperatingSystem.IsWindows() ? "cmd.exe" : "az",
            RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false,
        };
        string azArgs = $"account get-access-token --resource {adoResourceId} --query accessToken -o tsv";
        psi.Arguments = OperatingSystem.IsWindows() ? $"/c az {azArgs}" : azArgs;
        using var proc = Process.Start(psi)
            ?? throw new InvalidOperationException("could not start az — is Azure CLI installed and 'az login' done?");
        string token = (await proc.StandardOutput.ReadToEndAsync()).Trim();
        string err = await proc.StandardError.ReadToEndAsync();
        await proc.WaitForExitAsync();
        if (proc.ExitCode != 0 || string.IsNullOrEmpty(token))
            throw new InvalidOperationException($"failed to get Entra token (az exit {proc.ExitCode}). Try 'az login'. {err.Trim()}");
        return token;
    }

    public static async Task EnsureOk(HttpResponseMessage resp, string what)
    {
        if (resp.IsSuccessStatusCode) return;
        throw new HttpRequestException($"{what} failed ({(int)resp.StatusCode} {resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}");
    }
}
```

Notes for the implementer: `PropertyNamingPolicy = CamelCase` turns the records' `Id`, `Type`, `ClosedDate` into `id`, `type`, `closedDate` in the JSON, which is what the test reads. Dictionary keys are strings (`"196"`) because JSON object keys are strings. The `--json` branch returns before the rendering section; the rendering line is a stand-in that Task 5 replaces.

- [ ] **Step 5: Run the test to verify it passes**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: PASS (1 test). The first `dotnet run` compiles the file (20-40 s); the test's timeout is 900 s.

- [ ] **Step 6: Run the real board once, read-only, to see the skeleton line**

Run: `$env:UseAppHost = "false"; $env:AZDO_ORG = "mackaygoodwin"; $env:NO_COLOR = "1"; dotnet run plugins/ado-backlog/scripts/my-work.cs`
Expected: a line such as `51 tickets read (rendering comes in a later task)` — the count is the number of tickets assigned to the person that are open or closed within 30 days (51 on 2026-12-04; a different day gives a different count). Any HTTP error names the call key (`links`, `iterations-elevate`): fix the query before going on.

- [ ] **Step 7: Commit**

```powershell
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/examples/my-work-fixture/wiql-mine.json plugins/ado-backlog/examples/my-work-fixture/batch-mine.json plugins/ado-backlog/examples/my-work-fixture/links.json plugins/ado-backlog/examples/my-work-fixture/batch-blockers.json plugins/ado-backlog/examples/my-work-fixture/iterations-acme.json
git commit -m "feat(ado-backlog): my-work reads parent, sprint, tags, child and predecessor links and the team iterations; a --fixture mode and the first test (ADR 0452)"
```

---

### Task 2: The GitHub read and the ticket ↔ pull request match

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (insert sections 3 and 4 between section 2 and section 7; extend the JSON)
- Modify: `plugins/ado-backlog/scripts/test_my_work.py`
- Create: `plugins/ado-backlog/examples/my-work-fixture/gh-user.json`, `gh-search-open.json`, `gh-search-merged.json`, `gh-pr-acme-shop-72.json`, `gh-pr-acme-shop-69.json`, `gh-pr-acme-shop-63.json`, `gh-pr-acme-shop-71.json`, `gh-pr-acme-shop-62.json`, `gh-pr-acme-shop-48.json`, `gh-pr-acme-shop-68.json`, `gh-pr-acme-shop-64.json`

**Interfaces:**
- Consumes: `src`, `tickets`, `today`, `staleBefore`, `Pr`, `Review`, `Util.Mentions`, `Util.CheckBad`, `Util.Cell`
- Produces: `string me`, `List<Pr> prs`, `string? ghProblem` (null = GitHub read), `Dictionary<int, Pr> matches`; JSON keys `matches`, `prs`, `github.available`, `github.reason`, `github.me`

- [ ] **Step 1: Write the GitHub fixture files**

`gh-user.json`:

```json
{"login":"me-dev","id":1}
```

`gh-search-open.json`:

```json
[
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":72,"url":"https://github.com/acme/shop/pull/72","author":{"login":"me-dev","type":"User"},"title":"feat(sync): raw keeps only the fields the sync reads (AB#394)","isDraft":false,"state":"open","createdAt":"2026-12-04T10:54:27Z","updatedAt":"2026-12-04T10:55:06Z","closedAt":"0001-01-01T00:00:00Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":69,"url":"https://github.com/acme/shop/pull/69","author":{"login":"dev-two","type":"User"},"title":"feat(switch): switch matches the design (AB#289)","isDraft":false,"state":"open","createdAt":"2026-11-28T02:00:00Z","updatedAt":"2026-12-04T07:59:01Z","closedAt":"0001-01-01T00:00:00Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":63,"url":"https://github.com/acme/shop/pull/63","author":{"login":"dev-two","type":"User"},"title":"feat(menu): collapsible menu (AB#168)","isDraft":false,"state":"open","createdAt":"2026-11-26T02:00:00Z","updatedAt":"2026-12-04T08:09:29Z","closedAt":"0001-01-01T00:00:00Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":71,"url":"https://github.com/acme/shop/pull/71","author":{"login":"lead-one","type":"User"},"title":"fix(config): per-environment database connection (AB#475)","isDraft":false,"state":"open","createdAt":"2026-12-04T05:00:00Z","updatedAt":"2026-12-04T05:10:00Z","closedAt":"0001-01-01T00:00:00Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":62,"url":"https://github.com/acme/shop/pull/62","author":{"login":"lead-one","type":"User"},"title":"feat(sync): 2-year historical importer (AB#319)","isDraft":false,"state":"open","createdAt":"2026-11-25T02:00:00Z","updatedAt":"2026-12-03T02:00:00Z","closedAt":"0001-01-01T00:00:00Z"},
{"repository":{"name":"tools","nameWithOwner":"me-dev/tools"},"number":13,"url":"https://github.com/me-dev/tools/pull/13","author":{"login":"me-dev","type":"User"},"title":"career-growth: market survey","isDraft":false,"state":"open","createdAt":"2026-08-30T02:00:00Z","updatedAt":"2026-09-01T02:00:00Z","closedAt":"0001-01-01T00:00:00Z"}
]
```

`gh-search-merged.json`:

```json
[
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":68,"url":"https://github.com/acme/shop/pull/68","author":{"login":"me-dev","type":"User"},"title":"feat(sync): deploy workflow (AB#406)","isDraft":false,"state":"closed","createdAt":"2026-12-02T02:00:00Z","updatedAt":"2026-12-03T07:53:18Z","closedAt":"2026-12-03T07:53:18Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":64,"url":"https://github.com/acme/shop/pull/64","author":{"login":"me-dev","type":"User"},"title":"feat(sync): sync job, rules tested first (AB#405)","isDraft":false,"state":"closed","createdAt":"2026-12-01T02:00:00Z","updatedAt":"2026-12-03T02:12:01Z","closedAt":"2026-12-03T02:12:01Z"},
{"repository":{"name":"shop","nameWithOwner":"acme/shop"},"number":48,"url":"https://github.com/acme/shop/pull/48","author":{"login":"me-dev","type":"User"},"title":"test(integration): update 5 stale integration tests","isDraft":false,"state":"closed","createdAt":"2026-11-28T02:00:00Z","updatedAt":"2026-12-01T08:15:24Z","closedAt":"2026-12-01T08:15:24Z"}
]
```

`gh-pr-acme-shop-72.json`:

```json
{"headRefName":"394-raw-allow-list","body":"Closes AB#394. The raw table keeps only the fields the sync reads.","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","reviewRequests":[{"login":"dev-two"},{"login":"lead-one"}],"latestReviews":[],"commits":[{"committedDate":"2026-12-04T10:51:59Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":null,"state":"OPEN"}
```

`gh-pr-acme-shop-69.json` (the person asked for changes after the last push: waiting on them):

```json
{"headRefName":"289-switch","body":"","isDraft":false,"reviewDecision":"CHANGES_REQUESTED","reviewRequests":[{"login":"lead-one"}],"latestReviews":[{"author":{"login":"me-dev"},"state":"CHANGES_REQUESTED","submittedAt":"2026-12-04T07:59:00Z"}],"commits":[{"committedDate":"2026-12-03T02:00:00Z"},{"committedDate":"2026-12-04T02:56:27Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":null,"state":"OPEN"}
```

`gh-pr-acme-shop-63.json` (the person commented after the last push: waiting on them):

```json
{"headRefName":"168-collapsible-menu","body":"","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","reviewRequests":[],"latestReviews":[{"author":{"login":"me-dev"},"state":"COMMENTED","submittedAt":"2026-12-04T08:09:29Z"}],"commits":[{"committedDate":"2026-12-04T06:58:04Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":null,"state":"OPEN"}
```

`gh-pr-acme-shop-71.json` (review requested of the person: waiting on me):

```json
{"headRefName":"475-fix-uat-db-config","body":"AB#475","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","reviewRequests":[{"login":"me-dev"}],"latestReviews":[],"commits":[{"committedDate":"2026-12-04T05:00:00Z"}],"statusCheckRollup":[{"conclusion":"FAILURE","status":"COMPLETED"}],"mergedAt":null,"state":"OPEN"}
```

`gh-pr-acme-shop-62.json` (the person only commented; no review: also):

```json
{"headRefName":"319-seed-sync","body":"AB#319","isDraft":false,"reviewDecision":"CHANGES_REQUESTED","reviewRequests":[],"latestReviews":[{"author":{"login":"dev-two"},"state":"CHANGES_REQUESTED","submittedAt":"2026-12-02T03:18:56Z"}],"commits":[{"committedDate":"2026-12-01T02:00:00Z"}],"statusCheckRollup":[],"mergedAt":null,"state":"OPEN"}
```

`gh-pr-acme-shop-48.json` (no `AB#` anywhere; the branch matches #408):

```json
{"headRefName":"408-fix-stale-integration-tests","body":"","isDraft":false,"reviewDecision":"APPROVED","reviewRequests":[],"latestReviews":[{"author":{"login":"lead-one"},"state":"APPROVED","submittedAt":"2026-12-01T08:00:00Z"}],"commits":[{"committedDate":"2026-11-30T02:00:00Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":"2026-12-01T08:15:24Z","state":"MERGED"}
```

`gh-pr-acme-shop-68.json`:

```json
{"headRefName":"406-ips-sync-deploy","body":"AB#406","isDraft":false,"reviewDecision":"APPROVED","reviewRequests":[],"latestReviews":[{"author":{"login":"lead-one"},"state":"APPROVED","submittedAt":"2026-12-03T07:00:00Z"}],"commits":[{"committedDate":"2026-12-03T02:00:00Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":"2026-12-03T07:53:18Z","state":"MERGED"}
```

`gh-pr-acme-shop-64.json`:

```json
{"headRefName":"405-ips-sync-program","body":"AB#405","isDraft":false,"reviewDecision":"APPROVED","reviewRequests":[],"latestReviews":[{"author":{"login":"lead-one"},"state":"APPROVED","submittedAt":"2026-12-03T02:00:00Z"}],"commits":[{"committedDate":"2026-12-02T02:00:00Z"}],"statusCheckRollup":[{"conclusion":"SUCCESS","status":"COMPLETED"}],"mergedAt":"2026-12-03T02:12:01Z","state":"MERGED"}
```

PR #13 is stale (updated 2026-09-01, more than 30 days before 2026-12-04), so it gets no `gh-pr-me-dev-tools-13.json`, and the program must not ask for one.

- [ ] **Step 2: Write the failing test**

Append to `plugins/ado-backlog/scripts/test_my_work.py`:

```python
def test_reads_pull_requests_and_matches_them_to_tickets(board):
    assert board["github"]["available"] is True
    assert board["github"]["me"] == "me-dev"
    prs = {p["number"]: p for p in board["prs"]}
    assert set(prs) == {72, 69, 63, 71, 62, 13, 68, 64, 48}
    assert prs[13]["stale"] is True and prs[13]["detailed"] is False
    assert prs[72]["detailed"] is True and prs[72]["branch"] == "394-raw-allow-list"
    assert prs[72]["requested"] == ["dev-two", "lead-one"]
    assert prs[71]["checksBad"] is True and prs[72]["checksBad"] is False
    assert prs[68]["merged"] is True and prs[68]["mergedAt"] == "2026-12-03"
    assert board["matches"] == {"394": 72, "406": 68, "405": 64, "408": 48}
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v -k pull_requests`
Expected: FAIL with `KeyError: 'github'`.

- [ ] **Step 4: Insert sections 3 and 4 and extend the JSON**

Insert between the end of section 2 (after the two `CurrentSprint`/`NextSprint` local functions) and the `// ── 7) JSON output` marker:

```csharp
// ── 3) GitHub: the pull requests that involve me (D-001, D-002) ───────────────
string me = "";
var prs = new List<Pr>();
string? ghProblem = null;   // null = GitHub was read; else the first line of the failure
try
{
    using (var u = JsonDocument.Parse(await src.GhAsync("gh-user", "api", "user")))
        me = Util.Str(u.RootElement, "login");
    const string searchFields = "repository,number,url,author,title,isDraft,state,createdAt,updatedAt,closedAt";
    var searches = new (string Key, string[] Extra)[]
    {
        ("gh-search-open", new string[] { "--involves=@me", "--state=open" }),
        ("gh-search-merged", new string[] { "--author=@me", "--merged", $"--merged-at=>={staleBefore:yyyy-MM-dd}" }),
    };
    foreach (var (key, extra) in searches)
    {
        var ghArgs = new List<string> { "search", "prs", "--limit", "100", "--json", searchFields };
        ghArgs.AddRange(extra);
        using var doc = JsonDocument.Parse(await src.GhAsync(key, ghArgs.ToArray()));
        foreach (var p in doc.RootElement.EnumerateArray())
        {
            string url = Util.Str(p, "url");
            if (prs.Any(x => x.Url == url)) continue;
            prs.Add(new Pr(
                Util.Str(p.GetProperty("repository"), "nameWithOwner"), p.GetProperty("number").GetInt32(), url,
                Util.Str(p.GetProperty("author"), "login"), Util.Str(p, "title"),
                p.TryGetProperty("isDraft", out var d) && d.ValueKind == JsonValueKind.True,
                Util.Str(p, "state"), Util.DateOnlyOf(p, "createdAt") ?? today, Util.DateOnlyOf(p, "updatedAt") ?? today,
                Util.DateOnlyOf(p, "closedAt"), Merged: key == "gh-search-merged"));
        }
    }
    for (int i = 0; i < prs.Count; i++)
    {
        var pr = prs[i];
        if (!pr.Merged && pr.UpdatedAt < staleBefore) { prs[i] = pr with { Stale = true }; continue; }
        using var doc = JsonDocument.Parse(await src.GhAsync($"gh-pr-{Util.Slug(pr.Repo)}-{pr.Number}", "pr", "view", pr.Url,
            "--json", "headRefName,body,isDraft,reviewDecision,reviewRequests,latestReviews,commits,statusCheckRollup,mergedAt,state"));
        var r = doc.RootElement;
        var reviews = r.TryGetProperty("latestReviews", out var lr) && lr.ValueKind == JsonValueKind.Array
            ? lr.EnumerateArray().Select(x => new Review(Util.Str(x.GetProperty("author"), "login"), Util.Str(x, "state"), Util.DateTimeOf(x, "submittedAt"))).ToArray()
            : [];
        string[] requested = r.TryGetProperty("reviewRequests", out var rr) && rr.ValueKind == JsonValueKind.Array
            ? rr.EnumerateArray().Select(x => Util.Str(x, "login") is { Length: > 0 } l ? l : Util.Str(x, "name")).Where(x => x.Length > 0).ToArray()
            : [];
        DateTime? lastCommit = r.TryGetProperty("commits", out var cs) && cs.ValueKind == JsonValueKind.Array && cs.GetArrayLength() > 0
            ? cs.EnumerateArray().Select(c => Util.DateTimeOf(c, "committedDate")).Max()
            : null;
        bool checksBad = r.TryGetProperty("statusCheckRollup", out var sc) && sc.ValueKind == JsonValueKind.Array
            && sc.EnumerateArray().Any(Util.CheckBad);
        prs[i] = pr with
        {
            Branch = Util.Str(r, "headRefName"), Body = Util.Str(r, "body"),
            Draft = r.TryGetProperty("isDraft", out var dd) && dd.ValueKind == JsonValueKind.True,
            ReviewDecision = Util.Str(r, "reviewDecision"), Requested = requested, Reviews = reviews,
            LastCommit = lastCommit, ChecksBad = checksBad, MergedAt = Util.DateOnlyOf(r, "mergedAt"), Detailed = true,
        };
    }
}
catch (GhUnavailableException e) { ghProblem = e.Message; prs.Clear(); }

// ── 4) ticket ↔ pull request (D-004) ──────────────────────────────────────────
var matches = new Dictionary<int, Pr>();
foreach (var t in tickets)
{
    var mine = prs.Where(p => p.Author == me && Util.Mentions(p, t.Id))
                  .OrderByDescending(p => p.CreatedAt).ThenByDescending(p => p.Number).FirstOrDefault();
    if (mine is not null) matches[t.Id] = mine;
}
```

In section 7, add these members to the anonymous `json` object, after `sprints = …`:

```csharp
        prs = prs.Select(p => new
        {
            p.Repo, p.Number, p.Url, p.Author, p.Title, p.Draft, p.State, p.Merged, p.Stale, p.Detailed, p.Branch,
            p.ReviewDecision, p.Requested, p.ChecksBad,
            createdAt = p.CreatedAt.ToString("yyyy-MM-dd"), updatedAt = p.UpdatedAt.ToString("yyyy-MM-dd"),
            mergedAt = (p.MergedAt ?? p.ClosedAt)?.ToString("yyyy-MM-dd"),
            lastCommit = p.LastCommit?.ToString("yyyy-MM-ddTHH:mm:ssZ"),
            reviews = p.Reviews.Select(r => new { r.Login, r.State, at = r.At?.ToString("yyyy-MM-ddTHH:mm:ssZ") }),
        }),
        matches = matches.ToDictionary(k => k.Key.ToString(), v => v.Value.Number),
        github = new { available = ghProblem is null, reason = ghProblem, me },
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: PASS (2 tests).

- [ ] **Step 6: Commit**

```powershell
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/examples/my-work-fixture/
git commit -m "feat(ado-backlog): my-work reads the pull requests that involve me through gh and matches them to tickets by AB#<id> or branch <id>- (ADR 0453, D-004)"
```

---

### Task 3: The blocks (classification), the finished lines and the JSON of the board

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (insert section 5 after section 4; extend the JSON)
- Modify: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `tickets`, `children`, `predecessors`, `blockers`, `sprints`, `matches`, `ghProblem`, `today`, `CurrentSprint`, `NextSprint`, `Row`, `ProjectBoard`
- Produces: `List<ProjectBoard> board`, local function `bool InCurrent(Ticket t)`; JSON key `projects`

- [ ] **Step 1: Write the failing test**

Append to the test file:

```python
def test_every_ticket_lands_in_one_block(board):
    acme = board["projects"][0]
    assert acme["name"] == "Acme"
    assert acme["sprint"] == {"current": "Sprint 3", "endsIn": 0, "next": "Sprint 4", "nextStarts": "2026-12-07"}
    assert [r["id"] for r in acme["pickUp"]] == [400, 399]
    assert [r["id"] for r in acme["waitingForReview"]] == [394]
    assert [r["id"] for r in acme["blocked"]] == [406]
    assert acme["later"] == [466]
    assert acme["containers"] == [141, 196]
    assert acme["resolvedWaiting"] == {"count": 2, "oldestId": 143, "oldestDate": "2026-10-29"}
    assert acme["closedThisSprint"] == [405, 408, 404, 402]


def test_rows_carry_the_github_cell_and_the_reason(board):
    acme = board["projects"][0]
    pick = {r["id"]: r for r in acme["pickUp"]}
    assert pick[400] == {"id": 400, "state": "New", "sprint": "S3", "type": "Task", "title": "Find the API endpoint", "github": "–"}
    wait = acme["waitingForReview"][0]
    assert wait["github"] == "PR #72 · review required · waiting: dev-two, lead-one"
    assert wait["pr"] == 72 and wait["waiting"] == ["dev-two", "lead-one"] and wait["since"] == "2026-12-04"
    blocked = acme["blocked"][0]
    assert blocked["github"] == "PR #68 merged 3 Dec"
    assert blocked["tag"] == "Blocked; Waiting on Lead"
    assert blocked["blockers"] == [{"id": 460, "title": "Release develop to Staging", "state": "Active", "owner": "Lead One"}]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v -k "block or cell"`
Expected: FAIL with `KeyError: 'projects'`.

- [ ] **Step 3: Insert section 5 and extend the JSON**

Insert after section 4 (before the `// ── 7) JSON output` marker):

```csharp
// ── 5) the blocks (ADR 0452 + amendment 1) ────────────────────────────────────
var doneStates = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
    { "Done", "Closed", "Resolved", "Removed", "Completed", "Inactive" };
bool InCurrent(Ticket t) => CurrentSprint(t.Project) is { } c && t.Iteration.Equals(c.Path, StringComparison.OrdinalIgnoreCase);

var board = new List<ProjectBoard>();
foreach (var grp in tickets.GroupBy(t => t.Project).OrderByDescending(g => g.Count()).ThenBy(g => g.Key))
{
    string project = grp.Key;
    var current = CurrentSprint(project);
    bool noSprints = sprints[project].Count == 0;
    var pickUp = new List<Row>(); var waiting = new List<Row>(); var blocked = new List<Row>();
    var later = new List<Ticket>(); var containers = new List<Ticket>();
    var resolved = new List<Ticket>(); var closed = new List<Ticket>();
    foreach (var t in grp)
    {
        matches.TryGetValue(t.Id, out var pr);
        if (Util.Eq(t.State, "Closed") || Util.Eq(t.State, "Removed")) { closed.Add(t); continue; }
        if (children.ContainsKey(t.Id)) { containers.Add(t); continue; }
        if (Util.Eq(t.State, "Resolved")) { resolved.Add(t); continue; }
        var blockedBy = (predecessors.GetValueOrDefault(t.Id) ?? [])
            .Select(id => blockers.GetValueOrDefault(id))
            .Where(b => b is not null && !doneStates.Contains(b.State)).Select(b => b!).ToList();
        bool tagBlocked = t.Tags.Split(';', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)
            .Any(x => Util.Eq(x, "Blocked"));
        if (tagBlocked || blockedBy.Count > 0) { blocked.Add(new Row(t, pr, "blocked", blockedBy)); continue; }
        bool prWaits = pr is { Detailed: true, Draft: false, Merged: false, MergedAt: null }
                       && pr.ReviewDecision is "REVIEW_REQUIRED" or "APPROVED" or "";
        if (prWaits) { waiting.Add(new Row(t, pr, "waiting-for-review", [])); continue; }
        bool active = Util.StateRank(t.State) == 0;
        bool noIteration = t.Iteration.IndexOf('\\') < 0;
        if (active || InCurrent(t) || (noSprints && noIteration)) pickUp.Add(new Row(t, pr, "pick-up", []));
        else later.Add(t);
    }
    pickUp = pickUp.OrderBy(r => InCurrent(r.T) ? 0 : 1).ThenBy(r => Util.StateRank(r.T.State))
                   .ThenBy(r => r.T.Priority ?? 99).ThenBy(r => r.T.Id).ToList();
    waiting = waiting.OrderBy(r => r.T.Id).ToList();
    blocked = blocked.OrderBy(r => r.T.Id).ToList();
    later = later.OrderBy(t => t.Iteration, StringComparer.OrdinalIgnoreCase).ThenBy(t => t.Id).ToList();
    containers = containers.OrderBy(t => t.Type switch { "Epic" => 0, "Feature" => 1, _ => 2 }).ThenBy(t => t.Id).ToList();
    DateOnly closedFrom = current?.Start ?? today.AddDays(-14);
    var closedThisSprint = closed.Where(t => t.ClosedDate is DateOnly d && d >= closedFrom)
                                 .OrderByDescending(t => t.ClosedDate).ThenByDescending(t => t.Id).ToList();
    board.Add(new ProjectBoard(project, current, NextSprint(project), pickUp, waiting, blocked, later, containers,
                               resolved.OrderBy(t => t.ResolvedDate ?? DateOnly.MaxValue).ThenBy(t => t.Id).ToList(),
                               closed.OrderByDescending(t => t.ClosedDate).ToList(), closedThisSprint));
}
```

In section 7, add after `github = …` (keep the earlier members):

```csharp
        projects = board.Select(b => new
        {
            name = b.Name,
            sprint = b.Current is null ? null : new
            {
                current = b.Current.Name,
                endsIn = b.Current.End is DateOnly e ? e.DayNumber - today.DayNumber : (int?)null,
                next = b.Next?.Name,
                nextStarts = b.Next?.Start?.ToString("yyyy-MM-dd"),
            },
            pickUp = b.PickUp.Select(r => RowJson(r)),
            waitingForReview = b.Waiting.Select(r => new
            {
                id = r.T.Id, state = r.T.State, sprint = Util.SprintLabel(r.T.Iteration), type = r.T.Type == "User Story" ? "US" : r.T.Type,
                title = Util.CleanTitle(r.T.Title), github = Util.Cell(r.Pr, ghProblem is null),
                pr = r.Pr!.Number, waiting = r.Pr.Requested, since = r.Pr.CreatedAt.ToString("yyyy-MM-dd"),
            }),
            blocked = b.Blocked.Select(r => new
            {
                id = r.T.Id, state = r.T.State, sprint = Util.SprintLabel(r.T.Iteration), type = r.T.Type == "User Story" ? "US" : r.T.Type,
                title = Util.CleanTitle(r.T.Title), github = Util.Cell(r.Pr, ghProblem is null),
                tag = r.T.Tags, blockers = r.BlockedBy.Select(x => new { x.Id, x.Title, x.State, x.Owner }),
            }),
            later = b.Later.Select(t => t.Id),
            containers = b.Containers.Select(t => t.Id),
            resolvedWaiting = new
            {
                count = b.Resolved.Count,
                oldestId = b.Resolved.FirstOrDefault()?.Id,
                oldestDate = b.Resolved.FirstOrDefault()?.ResolvedDate?.ToString("yyyy-MM-dd"),
            },
            closedThisSprint = b.ClosedThisSprint.Select(t => t.Id),
        }),
```

and add this local function just above the `if (jsonOut)` line (it needs `ghProblem`, so it lives in the top-level scope):

```csharp
object RowJson(Row r) => new
{
    id = r.T.Id, state = r.T.State, sprint = Util.SprintLabel(r.T.Iteration), type = r.T.Type == "User Story" ? "US" : r.T.Type,
    title = Util.CleanTitle(r.T.Title), github = Util.Cell(r.Pr, ghProblem is null),
};
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: PASS (4 tests). If `pickUp` comes out `[399, 400]`, the sort put Active before the current sprint: the first key must be `InCurrent`.

- [ ] **Step 5: Commit**

```powershell
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py
git commit -m "feat(ado-backlog): my-work classifies every ticket into pick up, waiting for review, blocked, later, containers, resolved or closed this sprint (ADR 0452, D-007)"
```

---

### Task 4: The GitHub block and the gh-unavailable path

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (insert section 6 after section 5; extend the JSON)
- Modify: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `prs`, `me`, `ghProblem`, `RepoBlock`
- Produces: `List<RepoBlock> ghRepos`, `List<Pr> stale`; JSON keys `github.repos`, `github.stale`

- [ ] **Step 1: Write the failing tests**

Append to the test file:

```python
def test_github_block_sorts_pull_requests_by_who_must_act(board):
    gh = board["github"]
    assert [r["name"] for r in gh["repos"]] == ["acme/shop"]
    shop = gh["repos"][0]
    assert shop["mine"] == [72]
    assert shop["waitingOnMe"] == [71]
    assert shop["waitingOnThem"] == [69, 63]
    assert shop["also"] == [62]
    assert gh["stale"] == [{"repo": "me-dev/tools", "numbers": [13]}]


def test_gh_unavailable_keeps_the_ado_board(tmp_path):
    fixture = tmp_path / "fixture"
    shutil.copytree(FIXTURE, fixture)
    (fixture / "gh-unavailable.txt").write_text("gh: command not found\n", encoding="utf-8")
    b = run(fixture)
    assert b["github"] == {"available": False, "reason": "gh: command not found", "me": "", "repos": [], "stale": []}
    assert b["matches"] == {}
    acme = b["projects"][0]
    assert [r["id"] for r in acme["pickUp"]] == [394, 400, 399]
    assert acme["waitingForReview"] == []
    assert acme["pickUp"][0]["github"] == "?"
    assert [r["id"] for r in acme["blocked"]] == [406]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v -k "github_block or unavailable"`
Expected: FAIL with `KeyError: 'repos'` (the first) and an assertion on `github` (the second: `repos`/`stale` missing).

- [ ] **Step 3: Insert section 6 and extend the JSON**

Insert after section 5 (before `object RowJson`):

```csharp
// ── 6) the GitHub block (D-001, D-002, D-008) ─────────────────────────────────
var ghRepos = new List<RepoBlock>();
var stale = new List<Pr>();
foreach (var g in prs.Where(p => !p.Merged).GroupBy(p => p.Repo).OrderByDescending(g => g.Count()).ThenBy(g => g.Key))
{
    var rb = new RepoBlock(g.Key, [], [], [], []);
    foreach (var p in g.OrderByDescending(p => p.Number))
    {
        if (p.Stale) { stale.Add(p); continue; }
        var myReview = p.Reviews.Where(r => r.Login == me).OrderByDescending(r => r.At).FirstOrDefault();
        bool pushedAfterMyReview = myReview?.At is DateTime at && p.LastCommit is DateTime lc && lc > at;
        if (p.Author == me) rb.Mine.Add(p);
        else if (p.Requested.Contains(me) || (myReview is not null && pushedAfterMyReview)) rb.WaitingOnMe.Add(p);
        else if (myReview is { State: "CHANGES_REQUESTED" or "COMMENTED" }) rb.WaitingOnThem.Add(p);
        else rb.Also.Add(p);
    }
    if (rb.Mine.Count + rb.WaitingOnMe.Count + rb.WaitingOnThem.Count + rb.Also.Count > 0) ghRepos.Add(rb);
}
```

In section 7, replace the `github = new { available = ghProblem is null, reason = ghProblem, me },` member with:

```csharp
        github = new
        {
            available = ghProblem is null, reason = ghProblem, me,
            repos = ghRepos.Select(r => new
            {
                name = r.Repo,
                mine = r.Mine.Select(p => p.Number), waitingOnMe = r.WaitingOnMe.Select(p => p.Number),
                waitingOnThem = r.WaitingOnThem.Select(p => p.Number), also = r.Also.Select(p => p.Number),
            }),
            stale = stale.GroupBy(p => p.Repo).OrderBy(g => g.Key)
                         .Select(g => new { repo = g.Key, numbers = g.Select(p => p.Number).OrderBy(n => n) }),
        },
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```powershell
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py
git commit -m "feat(ado-backlog): my-work's GitHub block sorts open pull requests into mine, waiting on me, waiting on them and stale; gh missing prints unavailable and keeps the board (ADR 0453, D-001, D-002, D-008)"
```

---

### Task 5: Terminal rendering

**Files:**
- Modify: `plugins/ado-backlog/scripts/my-work.cs` (replace section 8)
- Modify: `plugins/ado-backlog/scripts/test_my_work.py`

**Interfaces:**
- Consumes: `board`, `ghRepos`, `stale`, `ghProblem`, `me`, `rich`, `showDone`, `baseUrl`, `org`, `today`, `Util.*`, `Cell`

- [ ] **Step 1: Write the failing test**

Append to the test file:

```python
def test_table_names_every_block_and_the_pull_request(board):
    out = run(as_json=False)
    assert "My Work — fixture-org" in out
    assert "Sprint 3 · ends today · Sprint 4 starts Mon 7 Dec" in out
    assert "7 open: 2 pick up · 1 waiting for review · 1 blocked · 1 later · 2 containers" in out
    assert "PR #72 · review required · waiting: dev-two, lead-one" in out
    assert 'tag "Blocked; Waiting on Lead" · after #460 Release develop to Staging (Lead One, Active)' in out
    assert "later sprints: S4: 466" in out
    assert "containers you own: Epic 141 · User Story 196" in out
    assert "resolved, waiting for close: 2 (oldest #143, 29 Oct) · closed this sprint: 405 408 404 402" in out
    assert "mine, open ........ #72 394-raw-allow-list · review required · waiting: dev-two, lead-one" in out
    assert "waiting on me ..... #71 475-fix-uat-db-config (lead-one) · review requested · ✗ checks" in out
    assert "waiting on them ... #69 289-switch (dev-two) · changes requested, nothing pushed since; #63 168-collapsible-menu (dev-two) · commented, nothing pushed since" in out
    assert "also commented on / mentioned in: #62" in out
    assert "stale (>30 days) ... me-dev/tools #13" in out
    assert "\x1b[" not in out   # NO_COLOR=1: no escape codes
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v -k table`
Expected: FAIL — the output is the one stand-in line from Task 1.

- [ ] **Step 3: Replace section 8**

Replace the `// ── 8) terminal rendering` marker and its one `Console.WriteLine` with:

```csharp
// ── 8) terminal rendering ─────────────────────────────────────────────────────
string ttl = $" My Work — {org} ";
string dt = $" {today:yyyy-MM-dd} ";
int hw = Math.Max(ttl.Length + dt.Length, 58);
Console.WriteLine();
Console.WriteLine(Paint("1;36", "┌" + new string('─', hw) + "┐"));
Console.WriteLine(Paint("1;36", "│") + Bold(ttl) + new string(' ', hw - ttl.Length - dt.Length) + Dim(dt) + Paint("1;36", "│"));
Console.WriteLine(Paint("1;36", "└" + new string('─', hw) + "┘"));
if (ghProblem is not null) Console.WriteLine(Paint("33", $"  GitHub: unavailable ({ghProblem})"));

foreach (var b in board)
{
    int open = b.PickUp.Count + b.Waiting.Count + b.Blocked.Count + b.Later.Count + b.Containers.Count;
    Console.WriteLine();
    Console.WriteLine(Paint("1;37", $"▌ {b.Name}") + "  " + Dim($"{open} open: {b.PickUp.Count} pick up · {b.Waiting.Count} waiting for review · "
        + $"{b.Blocked.Count} blocked · {b.Later.Count} later · {b.Containers.Count} containers"));
    if (b.Current is not null) Console.WriteLine("  " + Dim(SprintLine(b)));
    Console.WriteLine(Bold("  pick up next"));
    if (b.PickUp.Count == 0) Console.WriteLine(Paint("32", "  nothing to pick up")); else PrintRows(b.PickUp);
    if (b.Waiting.Count > 0) { Console.WriteLine(Bold("  waiting for review")); PrintRows(b.Waiting); }
    if (b.Blocked.Count > 0) { Console.WriteLine(Bold("  blocked")); PrintRows(b.Blocked); }
    if (b.Later.Count > 0)
        Console.WriteLine("  " + Dim("later sprints: " + string.Join(" · ", b.Later.GroupBy(t => Util.SprintLabel(t.Iteration))
            .Select(g => (g.Key.Length > 0 ? g.Key + ": " : "") + string.Join(" ", g.Select(t => t.Id))))));
    if (b.Containers.Count > 0)
        Console.WriteLine("  " + Dim("containers you own: " + string.Join(" · ", b.Containers.GroupBy(t => t.Type)
            .Select(g => g.Key + " " + string.Join(" ", g.Select(t => t.Id))))));
    var oldest = b.Resolved.FirstOrDefault();
    string oldestText = oldest is null ? "" : $" (oldest #{oldest.Id}, {(oldest.ResolvedDate is DateOnly rd ? Util.Day(rd) : "no date")})";
    string closedText = b.ClosedThisSprint.Count == 0 ? "none" : string.Join(" ", b.ClosedThisSprint.Select(t => t.Id));
    Console.WriteLine("  " + Dim($"resolved, waiting for close: {b.Resolved.Count}{oldestText} · closed this sprint: {closedText}"));
    if (showDone)
    {
        if (b.Resolved.Count > 0) { Console.WriteLine(Dim($"  resolved ({b.Resolved.Count})")); PrintRows(b.Resolved.Select(t => new Row(t, matches.GetValueOrDefault(t.Id), "done", [])).ToList()); }
        if (b.Closed.Count > 0) { Console.WriteLine(Dim($"  closed ({b.Closed.Count})")); PrintRows(b.Closed.Select(t => new Row(t, matches.GetValueOrDefault(t.Id), "done", [])).ToList()); }
    }
}

if (ghProblem is null)
{
    Console.WriteLine();
    Console.WriteLine(Paint("1;37", "▌ GitHub"));
    foreach (var r in ghRepos)
    {
        Console.WriteLine($"  {r.Repo}");
        Console.WriteLine("    " + Dim("mine, open ........ ") + (r.Mine.Count == 0 ? Dim("none") : string.Join("; ", r.Mine.Select(PrLine))));
        Console.WriteLine("    " + Dim("waiting on me ..... ") + (r.WaitingOnMe.Count == 0 ? Dim("none")
            : string.Join("; ", r.WaitingOnMe.Select(p => $"#{p.Number} {p.Branch} ({p.Author}) · "
                + (p.Requested.Contains(me) ? "review requested" : "pushed after your review") + (p.ChecksBad ? " · ✗ checks" : "")))));
        Console.WriteLine("    " + Dim("waiting on them ... ") + (r.WaitingOnThem.Count == 0 ? Dim("none")
            : string.Join("; ", r.WaitingOnThem.Select(p => $"#{p.Number} {p.Branch} ({p.Author}) · {MyReviewWord(p)}, nothing pushed since"))));
        if (r.Also.Count > 0) Console.WriteLine("    " + Dim("also commented on / mentioned in: " + string.Join(" ", r.Also.Select(p => "#" + p.Number))));
    }
    if (stale.Count > 0)
        Console.WriteLine("  " + Dim("stale (>30 days) ... " + string.Join(" · ", stale.GroupBy(p => p.Repo).OrderBy(g => g.Key)
            .Select(g => g.Key + " " + string.Join(" ", g.OrderBy(p => p.Number).Select(p => "#" + p.Number))))));
}

// ── render helpers ──────────────────────────────────────────────────────────────
string SprintLine(ProjectBoard b)
{
    var c = b.Current!;
    string ends = c.End is DateOnly e
        ? (e.DayNumber - today.DayNumber) switch { < 0 => "ended", 0 => "ends today", 1 => "ends tomorrow", var n => $"ends in {n} days" }
        : "";
    string next = b.Next is { Start: DateOnly s } n ? $"{n.Name} starts {s.ToString("ddd d MMM", CultureInfo.InvariantCulture)}" : "";
    return string.Join(" · ", new[] { c.Name, ends, next }.Where(x => x.Length > 0));
}

string PrLine(Pr p) => Util.Cell(p, true).Replace($"PR #{p.Number} · ", $"#{p.Number} {p.Branch} · ");

string MyReviewWord(Pr p)
    => p.Reviews.Where(r => r.Login == me).OrderByDescending(r => r.At).FirstOrDefault()?.State == "CHANGES_REQUESTED"
       ? "changes requested" : "commented";

void PrintRows(List<Row> rows)
{
    const int titleCap = 40;
    string st(Row r) => $"{Util.StateIcon(r.T.State)} {r.T.State}";
    string sp(Row r) => Util.SprintLabel(r.T.Iteration);
    string ty(Row r) => r.T.Type == "User Story" ? "US" : r.T.Type;
    string ti(Row r) => Util.CleanTitle(r.T.Title);
    string gh(Row r) => Util.Cell(r.Pr, ghProblem is null);

    int wId = Util.ColW("#", rows.Select(r => r.T.Id.ToString()));
    int wSt = Util.ColW("State", rows.Select(st));
    int wSp = Util.ColW("Sp", rows.Select(sp));
    int wTy = Util.ColW("Type", rows.Select(ty));
    int wTi = Math.Min(titleCap, Util.ColW("Title", rows.Select(ti)));
    int wGh = Util.ColW("GitHub", rows.Select(gh));
    int[] ws = [wId, wSt, wSp, wTy, wTi, wGh];

    Console.WriteLine(Dim(Border("┌", "┬", "┐", ws)));
    Console.WriteLine(RowLine([
        new Cell("#", Bold("#")), new Cell("State", Bold("State")), new Cell("Sp", Bold("Sp")),
        new Cell("Type", Bold("Type")), new Cell("Title", Bold("Title")), new Cell("GitHub", Bold("GitHub"))], ws));
    Console.WriteLine(Dim(Border("├", "┼", "┤", ws)));
    foreach (var r in rows)
    {
        string idS = r.T.Id.ToString();
        string url = $"{baseUrl}/{Uri.EscapeDataString(r.T.Project)}/_workitems/edit/{r.T.Id}";
        string title = Util.Trunc(ti(r), wTi);
        string ghText = gh(r);
        string ghRender = r.Pr is not null && rich ? Link(r.Pr.Url, ghText) : ghText;
        Console.WriteLine(RowLine([
            new Cell(idS, rich ? Link(url, Paint("96", idS)) : idS),
            new Cell(st(r), Paint(Util.StateColor(r.T.State), st(r))),
            new Cell(sp(r), Dim(sp(r))),
            new Cell(ty(r), Paint(Util.TypeColor(r.T.Type), ty(r))),
            new Cell(title, title),
            new Cell(ghText, ghRender)], ws));
        string? second = r.Kind switch
        {
            "waiting-for-review" => $"waiting: {Util.Waiting(r.Pr!)} · since {Util.Day(r.Pr!.CreatedAt)}",
            "blocked" => string.Join(" · ", new[] { r.T.Tags.Length > 0 ? $"tag \"{r.T.Tags}\"" : "" }
                .Concat(r.BlockedBy.Select(x => $"after #{x.Id} {x.Title} ({x.Owner}, {x.State})")).Where(s => s.Length > 0)),
            _ => null,
        };
        if (second is not null) Console.WriteLine(Dim($"│ {new string(' ', wId)} │ {second}"));
    }
    Console.WriteLine(Dim(Border("└", "┴", "┘", ws)));
}

string Paint(string code, string s) => rich && s.Length > 0 ? $"\x1b[{code}m{s}\x1b[0m" : s;
string Bold(string s) => Paint("1", s);
string Dim(string s) => Paint("90", s);
string Link(string url, string text) => $"\x1b]8;;{url}\x1b\\{text}\x1b]8;;\x1b\\";

static string RowLine(Cell[] cells, int[] ws)
{
    var sb = new StringBuilder("│");
    for (int i = 0; i < cells.Length; i++)
        sb.Append(' ').Append(cells[i].Render)
          .Append(new string(' ', Math.Max(0, ws[i] - cells[i].Plain.Length))).Append(" │");
    return sb.ToString();
}

static string Border(string l, string m, string r, int[] ws)
    => l + string.Join(m, ws.Select(w => new string('─', w + 2))) + r;
```

The local functions sit after the statements that call them; C# allows that for local functions. `Paint`, `Bold`, `Dim`, `Link` capture `rich`, so they cannot be `static`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py -v`
Expected: PASS (7 tests). The "7 open" line counts the fixture's blocks: 2 pick up (400, 399) + 1 waiting (394) + 1 blocked (406) + 1 later (466) + 2 containers (141, 196).

- [ ] **Step 5: Run the real board, read-only, and look at it**

Run: `$env:UseAppHost = "false"; $env:AZDO_ORG = "mackaygoodwin"; dotnet run plugins/ado-backlog/scripts/my-work.cs`
Expected: the board of the spec's §2 mockup shape with live data; every ticket exactly once; the GitHub block lists the open pull requests of `mackaygoodwin/MG-Elevate` and a stale line. Click (Ctrl+click) a `#` and a `PR #n`: the browser opens the work item / the pull request. Then `$env:NO_COLOR = "1"` and run again: no escape codes.

- [ ] **Step 6: Commit**

```powershell
git add plugins/ado-backlog/scripts/my-work.cs plugins/ado-backlog/scripts/test_my_work.py
git commit -m "feat(ado-backlog): my-work renders the pick-up board, the sprint line, the finished lines and the GitHub block in the terminal (ADR 0452)"
```

---

### Task 6: SKILL.md, plugin docs, the /daily wording, versions, the generated tree and the personal mirror

**Files:**
- Modify: `plugins/ado-backlog/skills/my-work/SKILL.md` (replace the whole file)
- Modify: `plugins/ado-backlog/README.md:27,32`
- Modify: `plugins/ado-backlog/QUICKSTART.md:32`
- Modify: `plugins/dev-workflows/skills/daily/SKILL.md:76-78,120-122`
- Modify: `PLAYBOOK.md:18,34`
- Modify: `plugins/ado-backlog/.claude-plugin/plugin.json:4`, `.claude-plugin/marketplace.json:15`
- Regenerate: `skills/my-work/`

- [ ] **Step 1: Replace `plugins/ado-backlog/skills/my-work/SKILL.md`**

```markdown
---
name: my-work
description: >-
  The morning board: the Azure DevOps tickets assigned to you, pick-up work first (a leaf
  ticket, not blocked, in the current sprint or already Active), each with its GitHub pull
  request, then the tickets waiting for review, the blocked ones with their blocker, the later
  sprints, the containers you own, and a GitHub block of the pull requests waiting on you or on
  others. Use whenever the user asks "what's on my plate", "what should I work on next", "my
  work items / my tasks", "show my backlog", "read my task hub", "daily standup prep", or starts
  the day wanting their remaining work. The START station of the daily-work flow. Read-only —
  it lists, it never changes anything.
effort: max
---

# my-work

One board, one command. Every ticket assigned to you lands in exactly one block
(ADR 0452):

| block | rule |
|---|---|
| **pick up next** | no child ticket, not blocked, in the current sprint or already Active. Sorted: current sprint first, Active before New, then priority, then id. The first row is the do-next. |
| **waiting for review** | its pull request is open, not a draft, and awaits a review or is approved and not merged. Shows whom it waits on and since when. |
| **blocked** | tag `Blocked`, or a Predecessor ticket not yet done. Shows the tag text and the blocker (id, title, owner, state). |
| later sprints | a leaf in a future sprint, not started: ids only |
| containers you own | an Epic, Feature or Story with children: ids only |
| the finished lines | `resolved, waiting for close: n (oldest #id, date)` and `closed this sprint: ids` |

The **GitHub** column of a row says `PR #n · <state> · waiting: <reviewers>`, `PR #n merged
<date>`, `–` when the ticket has no pull request, or `?` when GitHub could not be read. A
pull request belongs to a ticket when its title or body says `AB#<id>` or its branch starts
with `<id>-` (D-004). `✗ checks` is appended when checks fail or still run.

The **GitHub block** at the end reads all of GitHub for the open pull requests that involve
you, no setting needed (D-001): *mine, open* · *waiting on me* (review requested of you, or the
author pushed after your last review) · *waiting on them* (you asked for changes or commented
and nothing was pushed since) · *also commented on / mentioned in*. A pull request with no
update for 30 days is *stale* and collapses to one line (D-002).

## Run it

Prerequisites: `az login` (or `$env:AZDO_PAT`), the .NET 10 SDK, and **`AZDO_ORG` set once**
in `~/.claude/settings.json` (D-006) — the organization is yours, not the project's:

```json
{ "env": { "AZDO_ORG": "<your-organization>" } }
```

`<your-organization>` is the bare name after `dev.azure.com/`, not a URL and not the Azure
tenant. The GitHub CLI (`gh auth login`) is optional: without it the board prints one line
`GitHub: unavailable (<reason>)`, the GitHub column shows `?`, and the Azure DevOps part is
complete (ADR 0453).

```powershell
$env:UseAppHost = "false"        # no apphost .exe is built; Windows cannot refuse to start one
dotnet run "${CLAUDE_PLUGIN_ROOT}/scripts/my-work.cs"
```

Run it from any folder: the board does not depend on the repository you are in. The `#` and
`PR #n` cells are clickable links (click / Ctrl+click in VS Code or Windows Terminal). Colors
and links switch off when the output is piped, or with `$env:NO_COLOR = "1"`.

## Options

- `$env:AZDO_SHOW_DONE = "true"` — also print the Resolved and Closed tables, not only the two lines.
- `$env:AZDO_INCLUDE_CLOSED = "true"` — read every Closed/Removed ticket, not only the last 30 days.
- `$env:AZDO_PAT = "..."` — a PAT (scope: Work Items = Read) instead of the az token; see **ado-auth**.
- `--json` — the classified board as JSON (what the tests read); `--fixture <dir>` and
  `--today yyyy-MM-dd` — offline runs against recorded answers (`examples/my-work-fixture/`).

## After listing

- The first row of **pick up next** is the do-next: hand it to **resolve-the-ticket** with its
  ticket URL when the user wants to start or continue it.
- A pull request under **waiting on me** goes to **review-pr**.
- A row under **blocked** names who must act; a row under **waiting for review** names the
  reviewers — say so, and do not propose that row as work to start.
- To turn a *findings source* (an audit, review or spreadsheet) into new work items, hand off
  to **findings-to-ado-backlog**. For 401/403/wrong-organization errors, see **ado-auth**.
```

- [ ] **Step 2: The plugin docs**

In `plugins/ado-backlog/README.md`, replace the `my-work` table row (line 27) with:

```markdown
| `my-work` | The morning board: *your* ADO tickets, pick-up work first, each with its GitHub pull request, plus the pull requests waiting on you (daily "what's on my plate"). |
```

and the command line (line 32) with:

```markdown
- **`/ado-backlog:my-work`** — the morning board: your tickets, pick-up work first, with their GitHub pull requests.
```

In `plugins/ado-backlog/QUICKSTART.md`, replace line 32 with:

```text
/ado-backlog:my-work                             # the morning board: pick up next, waiting for review, blocked, GitHub
```

- [ ] **Step 3: The `/daily` wording and the playbook**

In `plugins/dev-workflows/skills/daily/SKILL.md`, replace lines 76-78:

```markdown
picking a station. Invoke the **`my-work`** skill (`ado-backlog:my-work`: the board — your
Azure DevOps tickets with their GitHub pull requests; the `github-backlog` twin
`github-my-work` only for a project whose tickets are GitHub Issues, or when the user asks).
```

and lines 120-122:

```markdown
Then invoke the **`my-work`** skill from the ado-backlog plugin
(`ado-backlog:my-work`): the board — your Azure DevOps tickets with their GitHub pull
requests. Mention `github-backlog`'s `github-my-work` ONLY for a project whose tickets are
GitHub Issues, or when the user asks for it.
```

In `PLAYBOOK.md`, line 18 becomes:

```text
        START["☀️ 1. START<br/><b>ado-backlog:my-work</b><br/>the board: tickets + their PRs"]
```

and line 34 becomes:

```markdown
| 1. START | `/daily start` | `ado-backlog:my-work` — the board: your Azure DevOps tickets with their GitHub pull requests (`github-my-work` for a GitHub-Issues project) |
```

- [ ] **Step 4: Versions**

In `plugins/ado-backlog/.claude-plugin/plugin.json` line 4: `"version": "0.3.1",` → `"version": "0.4.0",`.
In `.claude-plugin/marketplace.json` line 15 (inside the `ado-backlog` entry only): `"version": "0.3.1",` → `"version": "0.4.0",`.
Check: `git grep -n '"version": "0.3.1"'` prints nothing afterwards.

- [ ] **Step 5: Regenerate the skills tree and check it**

Run: `python scripts/generate_skills_tree.py; python scripts/check_skills_tree.py`
Expected: the check prints `skills/ matches plugins/*/skills/` and exits 0. `git status --short skills/my-work` shows `skills/my-work/SKILL.md` and `skills/my-work/scripts/my-work.cs` modified (the fixture under `examples/` is not part of the skill, so the generator does not copy it; if it does, add those files too).

- [ ] **Step 6: Run the full test file once more**

Run: `$env:UseAppHost = "false"; python -m pytest plugins/ado-backlog/scripts/test_my_work.py plugins/ado-backlog/scripts/test_create_backlog_patch.py -v`
Expected: all PASS.

- [ ] **Step 7: Commit**

```powershell
git add plugins/ado-backlog/skills/my-work/SKILL.md plugins/ado-backlog/README.md plugins/ado-backlog/QUICKSTART.md plugins/dev-workflows/skills/daily/SKILL.md PLAYBOOK.md plugins/ado-backlog/.claude-plugin/plugin.json .claude-plugin/marketplace.json skills/my-work
git commit -m "docs(ado-backlog, dev-workflows): my-work is the morning board; /daily START and the playbook say so; ado-backlog 0.4.0; the skills tree"
```

- [ ] **Step 8: Commit the design records written during grilling**

These files were written before this plan and are still uncommitted:

```powershell
git add docs/adr/workflow-daily-work-0452-my-work-shows-pick-up-work-first-a-leaf-ticket-not-blocked-in-the-current-sprint-or-already-active.md docs/adr/workflow-daily-work-0453-my-work-reads-github-pull-requests-itself-through-gh-one-board-gh-missing-prints-unavailable-and-the-ado-part-still-prints.md docs/decisions.md docs/superpowers/specs/2026-12-04-my-work-board-design.md docs/superpowers/plans/2026-12-04-my-work-board.md
git add -p CONTEXT.md CLAUDE.md
```

For `CONTEXT.md` take only the hunk that adds `## my-work terms (ado-backlog plugin)` (five terms); for `CLAUDE.md` only the hunk that adds the `**Decision log:**` bullet. Other hunks in those two files belong to other uncommitted work: leave them unstaged.

```powershell
git commit -m "docs(ado-backlog): ADRs 0452-0453, the decision log (D-001 to D-009), the my-work glossary terms, the spec and the plan of the pick-up board"
```

- [ ] **Step 9: Refresh the personal mirror and set the organization once**

Run: `pwsh ./scripts/sync-personal-skills.ps1 -DryRun`, read the report, then `pwsh ./scripts/sync-personal-skills.ps1`. Expected: `~/.claude/skills/my-work/SKILL.md` and `scripts/my-work.cs` now equal the generated tree (`diff` prints nothing).

Then add to `~/.claude/settings.json` under `env` (keep the existing `CLAUDE_CODE_GIT_BASH_PATH` entry):

```json
"AZDO_ORG": "mackaygoodwin"
```

Open a new terminal and run `dotnet run "$HOME\.claude\skills\my-work\scripts\my-work.cs"` with `$env:UseAppHost = "false"`: the board prints without setting `AZDO_ORG` by hand. This settings change is on the person's machine, not in the repository.

---

## Self-review

**Spec coverage.** §1 why → Tasks 1-5 as a whole. §2 blocks and order → Task 3; the sprint line and "nothing to pick up" → Task 5; per-project groups → Task 3 (`board` per project). §3 reads → Task 1 (ADO) and Task 2 (GitHub, one `pr view` per non-stale PR, no view for a stale one). §4 match and cell → Task 2 (`Util.Mentions`, `matches`) and `Util.Cell` (Task 1 code, asserted in Task 3). §5 GitHub block lists, stale, "also" line → Tasks 4-5. §6 finished lines → Tasks 3 and 5. §7 `AZDO_ORG` in settings → Task 1 error text, Task 6 SKILL and Step 9; gh unavailable → Tasks 2, 4, 5. §8 columns, `US`, title prefix, cap 40 → Task 5 (`Util.CleanTitle`, `titleCap`). §9 files → Task 6. §10 tests → every task. §11 nothing added. §12 Scrum/Basic: the classification uses state names (`Closed`, `Removed`, `Resolved`) and the `doneStates` set for blockers, which covers Agile, Scrum (`Done`) and Basic (`Done`); a process whose completed state has another name shows those tickets in Pick up next — stated as a known limit, not a task.

**Placeholder scan.** The stand-in rendering line of Task 1 is replaced in Task 5 and named as such. No TBD/TODO. Every test has its code; every code step shows the code.

**Type consistency.** `Util.Cell(Pr?, bool)` is used in Tasks 3 and 5 with the same signature. `Row.Kind` values `"pick-up"`, `"waiting-for-review"`, `"blocked"`, `"done"` are the ones Task 5's `switch` reads. `ProjectBoard` has eleven members, filled in Task 3 in the declared order (`Name, Current, Next, PickUp, Waiting, Blocked, Later, Containers, Resolved, Closed, ClosedThisSprint`). JSON keys read by the tests: `tickets`, `children`, `predecessors`, `blockers`, `sprints` (Task 1), `prs`, `matches`, `github` (Task 2), `projects` (Task 3), `github.repos`, `github.stale` (Task 4). `CamelCase` naming turns `Id` into `id`, `ChecksBad` into `checksBad`, `MergedAt` is written explicitly as `mergedAt`.

**Value provenance.** Fixture ids, dates, branch names and the sprint window are reductions of the 2026-12-04 live board (names anonymized); `endsIn = 0` from finishDate 2026-12-04 = today; `closedThisSprint = [405, 408, 404, 402]` from ClosedDates 12-03, 12-01, 11-26, 11-26 on or after the sprint start 11-23, with 395 (11-20) excluded and ties broken by id descending (404 before 402); `pickUp = [400, 399]`: 400 is in the current sprint, 399 is Active in Sprint 4; the `gh`-unavailable order `[394, 400, 399]`: 394 and 400 are in the current sprint and Active ranks before New. `oldestDate 2026-10-29` from the ResolvedDate the live API returned for #143. The "7 open" count in Task 5 is 2+1+1+1+2 over the fixture's blocks. The gh search field list and `--merged-at` flag were run live on 2026-12-04; `gh search prs --json` offers no review field, which is why `pr view` follows.

**Recovery round-trip.** The `AZDO_ORG` error names `~/.claude/settings.json` and the `env` key with the bare name: adding `"AZDO_ORG": "mackaygoodwin"` there and opening a new terminal makes the next run find it (Task 6 Step 9 does exactly that). `GitHub: unavailable (gh is not installed or not on PATH)` tells the person what to install; `(gh: … not logged in …)` is `gh`'s own first line, and `gh auth login` is the fix the SKILL names.
