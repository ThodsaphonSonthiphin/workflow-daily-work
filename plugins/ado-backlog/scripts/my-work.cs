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
//   --full                keep the day folder <temp>/my-work/<org>/<date>: readings.jsonl, raw answers, the board
//   --temp-root <dir>     the folder that holds my-work/ (default: the system temp folder)
//   --json-out <file>     also write the board JSON to <file> while the table prints
//
// Colors and clickable links are emitted only when output is a real terminal (auto-off when piped).

#:property JsonSerializerIsReflectionEnabledByDefault=true
// Build warnings (IL2026/IL3050 from PublishAot) would land on stdout in front of the --json output.
#:property PublishAot=false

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
string? claudeHome = null;
bool full = false;
string tempRoot = Path.GetTempPath();
string? jsonOutFile = null;
for (int i = 0; i < args.Length; i++)
{
    switch (args[i])
    {
        case "--fixture": fixtureDir = args[++i]; break;
        case "--json": jsonOut = true; break;
        case "--today": today = DateOnly.ParseExact(args[++i], "yyyy-MM-dd", CultureInfo.InvariantCulture); break;
        case "--claude-home": claudeHome = args[++i]; break;
        case "--full": full = true; break;
        case "--temp-root": tempRoot = args[++i]; break;
        case "--json-out": jsonOutFile = args[++i]; break;
        default: throw new ArgumentException($"unknown argument '{args[i]}' (known: --fixture <dir>, --json, --today yyyy-MM-dd, --claude-home <dir>, --full, --temp-root <dir>, --json-out <file>)");
    }
}
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;   // dates print as yyyy-MM-dd on every machine (th-TH would give a Buddhist-era year)
var settingLines = Util.ReadSettingLines(Directory.GetCurrentDirectory(),
    claudeHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
string? pickUpOrder = settingLines.GetValueOrDefault("Pick-up order");
Kb kb = Util.KnowledgeBaseState(settingLines.GetValueOrDefault("Knowledge base"), today);
string[] finishedStates = ["Closed", "Removed", "Done", "Completed", "Inactive"];   // the end states of the Agile, Scrum and Basic processes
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

// ── 2) Azure DevOps: tickets, links, blockers, sprints ────────────────────────
string closedWindow = includeClosed ? ""
    : " AND ([System.State] NOT IN (" + string.Join(",", finishedStates.Select(s => $"'{s}'")) + ") OR [Microsoft.VSTS.Common.ClosedDate] >= @Today - 30)";
string wiql = "SELECT [System.Id] FROM WorkItems WHERE [System.AssignedTo] = @Me" + closedWindow
            + " ORDER BY [System.ChangedDate] DESC";
int[] ids = Util.WiqlIds(await src.AdoPostAsync("wiql-mine", $"/_apis/wit/wiql?api-version={Api}", new { query = wiql }));
if (ids.Length == 0 && !jsonOut) { Console.WriteLine("No work items are assigned to you. 🎉"); return; }

string[] fields =
[
    "System.Id", "System.WorkItemType", "System.Title", "System.State", "System.TeamProject",
    "Microsoft.VSTS.Common.Priority", "System.Parent", "System.IterationPath", "System.Tags",
    "Microsoft.VSTS.Common.ClosedDate", "Microsoft.VSTS.Common.ResolvedDate", "System.Rev",
];
var tickets = new List<Ticket>();
// the board of the run before, same day: a ticket whose revision did not move is not read again (ADR 0477).
// Everything this run reads from it is read here, once: a damaged or old-format board is a first run.
JsonDocument? prevBoard = null;
bool prevUnreadable = false;
var prevPrTimes = new Dictionary<string, string>();
var prevRev = new Dictionary<int, int>();
Dictionary<int, string> prevBlock = [], prevState = [];
HashSet<int> prevMerged = [];
bool prevGh = false;
DateTimeOffset prevGenerated = default;
if (day is not null && day.Reused("board") is string prevText)
{
    try
    {
        prevBoard = JsonDocument.Parse(prevText);
        var root = prevBoard.RootElement;
        if (root.TryGetProperty("prs", out var pps))
            foreach (var p in pps.EnumerateArray()) prevPrTimes[Util.Str(p, "url")] = Util.Str(p, "updatedAtTime");
        prevRev = root.GetProperty("tickets").EnumerateArray()
            .ToDictionary(t => t.GetProperty("id").GetInt32(), t => t.TryGetProperty("rev", out var r) ? r.GetInt32() : -1);
        (prevBlock, prevState) = Util.BlockMap(root);
        prevMerged = Util.MergedPrs(root);
        prevGh = Util.GhAvailable(root);
        prevGenerated = DateTimeOffset.Parse(Util.Str(root, "generatedAt"), CultureInfo.InvariantCulture);
    }
    catch (Exception)   // unparsable, or a field missing or of another type: no reuse, no since comparison
    {
        prevBoard?.Dispose();
        prevBoard = null;
        prevUnreadable = true;
        prevPrTimes.Clear();
        prevRev.Clear();
    }
}

int chunkNo = 0;
foreach (int[] chunk in ids.Chunk(200))
{
    string key = chunkNo == 0 ? "batch-mine" : $"batch-mine-{chunkNo}";
    chunkNo++;
    using var doc = JsonDocument.Parse(await src.AdoPostAsync(key, $"/_apis/wit/workitemsbatch?api-version={Api}",
        new { ids = chunk, fields, errorPolicy = "Omit" }));
    foreach (var wi in doc.RootElement.GetProperty("value").EnumerateArray())
    {
        if (wi.ValueKind != JsonValueKind.Object) continue;
        day?.SaveRaw($"ticket-{wi.GetProperty("id").GetInt32()}", wi.GetRawText());
        tickets.Add(Util.TicketFrom(wi));
    }
}
{   // ADO does not promise the order of a batch: keep the order of the query
    var order = ids.Select((id, i) => (id, i)).ToDictionary(x => x.id, x => x.i);
    tickets = tickets.OrderBy(t => order.GetValueOrDefault(t.Id, int.MaxValue)).ToList();
}
// a ticket whose revision is the one of the board before: its updates and comments are not read again (ADR 0477)
var unchanged = new HashSet<int>();
foreach (var t in tickets) if (prevRev.TryGetValue(t.Id, out int pr) && pr == t.Rev) unchanged.Add(t.Id);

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
        if (wi.ValueKind != JsonValueKind.Object) continue;
        var f = wi.GetProperty("fields");
        int id =wi.GetProperty("id").GetInt32();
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
    catch (HttpRequestException e) when (e.StatusCode == System.Net.HttpStatusCode.NotFound) { /* a project with no team iterations: no sprint column, no sprint line */ }
    sprints[project] = list;
}
Sprint? CurrentSprint(string project) => sprints[project].FirstOrDefault(s => s.TimeFrame == "current");
Sprint? NextSprint(string project) => sprints[project].Where(s => s.TimeFrame == "future").OrderBy(s => s.Start).FirstOrDefault();

// ── 2b) Blocked tickets: when the tag was added, the latest comment (D-016) ──
var blockInfo = new Dictionary<int, BlockInfo>();
foreach (var t in tickets.Where(t => Util.HasTag(t.Tags, "Blocked") && !finishedStates.Any(s => Util.Eq(t.State, s))))
    blockInfo[t.Id] = await ReadBlockInfo(t);

async Task<string> AdoGetOrReuse(string key, string path, bool canReuse)
{
    if (canReuse && day?.Reused(key) is string t) { day.Log("ado", key, "reused: " + path, t, true); return t; }
    return await src.AdoGetAsync(key, path);
}

async Task<BlockInfo> ReadBlockInfo(Ticket t)
{
    // a ticket whose revision did not move, with both reads kept: nothing to ask again
    bool canReuse = unchanged.Contains(t.Id) && day?.Reused($"updates-{t.Id}") is not null && day.Reused($"comments-{t.Id}") is not null;
    DateOnly? tagAdded = null, commentDate = null;
    string comment = "", commentBy = "";
    string project = Uri.EscapeDataString(t.Project);
    try
    {
        using var u = JsonDocument.Parse(await AdoGetOrReuse($"updates-{t.Id}",
            $"/{project}/_apis/wit/workItems/{t.Id}/updates?api-version={Api}", canReuse));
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
        using var c = JsonDocument.Parse(await AdoGetOrReuse($"comments-{t.Id}",
            $"/{project}/_apis/wit/workItems/{t.Id}/comments?$top=1&order=desc&api-version=7.1-preview.4", canReuse));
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

// ── 3) GitHub: the pull requests that involve me (D-001, D-002) ───────────────
string me = "";
var prs = new List<Pr>();
string? ghProblem = null;   // null = GitHub was read; else the first line of the failure
try
{
    const string searchFields = "repository,number,url,author,title,isDraft,state,createdAt,updatedAt,closedAt";
    var searches = new (string Key, string[] Extra)[]
    {
        ("gh-search-open", new string[] { "--involves=@me", "--state=open" }),
        ("gh-search-review-requested", new string[] { "--review-requested=@me", "--state=open" }),
        ("gh-search-merged", new string[] { "--author=@me", "--merged", $"--merged-at=>={staleBefore:yyyy-MM-dd}" }),
    };
    // the user and the three searches do not depend on each other: one batch, read at the same time
    var firstCalls = new List<(string Key, string[] Args)> { ("gh-user", new[] { "api", "user" }) };
    foreach (var (key, extra) in searches)
        firstCalls.Add((key, new[] { "search", "prs", "--limit", "100", "--json", searchFields }.Concat(extra).ToArray()));
    string[] firstTexts = await src.GhManyAsync(firstCalls);
    using (var u = JsonDocument.Parse(firstTexts[0]))
        me = Util.Str(u.RootElement, "login");
    for (int si = 0; si < searches.Length; si++)
    {
        string key = searches[si].Key;
        using var doc = JsonDocument.Parse(firstTexts[si + 1]);
        foreach (var p in doc.RootElement.EnumerateArray())
        {
            string url = Util.Str(p, "url");
            if (prs.Any(x => x.Url == url)) continue;
            prs.Add(new Pr(
                Util.Str(p.GetProperty("repository"), "nameWithOwner"), p.GetProperty("number").GetInt32(), url,
                Util.Str(p.GetProperty("author"), "login"), Util.Str(p, "title"),
                p.TryGetProperty("isDraft", out var d) && d.ValueKind == JsonValueKind.True,
                Util.Str(p, "state"), Util.DateOnlyOf(p, "createdAt") ?? today, Util.DateOnlyOf(p, "updatedAt") ?? today,
                Util.DateOnlyOf(p, "closedAt"), Merged: key == "gh-search-merged") { UpdatedAtTime = Util.DateTimeOf(p, "updatedAt") });
        }
    }
    // the views do not depend on each other: the ones to read go out as one batch, at the same time
    var viewTexts = new string?[prs.Count];
    var viewCalls = new List<(string Key, string[] Args)>();
    var viewIndex = new List<int>();
    for (int i = 0; i < prs.Count; i++)
    {
        var pr = prs[i];
        if (!pr.Merged && pr.UpdatedAt < staleBefore) { prs[i] = pr with { Stale = true }; continue; }
        string viewKey = $"gh-pr-{Util.Slug(pr.Repo)}-{pr.Number}";
        string iso = pr.UpdatedAtTime?.ToString("o") ?? "";
        if (day is not null && prevPrTimes.GetValueOrDefault(pr.Url) == iso && day.Reused(viewKey) is string vt
            && Util.ChecksFinished(vt))
        {
            viewTexts[i] = Reuse(viewKey, vt);
            continue;
        }
        viewCalls.Add((viewKey, new[] { "pr", "view", pr.Url,
            "--json", "headRefName,body,isDraft,reviewDecision,reviewRequests,latestReviews,commits,statusCheckRollup,mergedAt,state" }));
        viewIndex.Add(i);
    }
    string[] fetched = await src.GhManyAsync(viewCalls);
    for (int k = 0; k < fetched.Length; k++) viewTexts[viewIndex[k]] = fetched[k];
    for (int i = 0; i < prs.Count; i++)
    {
        if (viewTexts[i] is not string viewText) continue;   // stale: no view
        var pr = prs[i];
        using var doc = JsonDocument.Parse(viewText);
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

string Reuse(string key, string text) { day!.Log("github", key, "reused: updatedAt unchanged", text, true); return text; }

// ── 4) ticket ↔ pull request (D-004) ──────────────────────────────────────────
var matches = new Dictionary<int, Pr>();
foreach (var t in tickets)
{
    var mine = prs.Where(p => p.Author == me && Util.Mentions(p, t.Id))
                  .OrderByDescending(p => p.CreatedAt).ThenByDescending(p => p.Number).FirstOrDefault();
    if (mine is not null) matches[t.Id] = mine;
}

// ── 5) the blocks (ADR 0452 + amendment 1) ────────────────────────────────────
var doneStates = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
    { "Done", "Closed", "Resolved", "Removed", "Completed", "Inactive" };
bool InCurrent(Ticket t) => CurrentSprint(t.Project) is { } c && t.Iteration.Equals(c.Path, StringComparison.OrdinalIgnoreCase);

var mineIds = new HashSet<int>(tickets.Select(t => t.Id));
var unblocksAll = new Dictionary<int, List<int>>();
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
        if (finishedStates.Any(s => Util.Eq(t.State, s))) { closed.Add(t); continue; }
        if (children.ContainsKey(t.Id)) { containers.Add(t); continue; }
        if (Util.Eq(t.State, "Resolved")) { resolved.Add(t); continue; }
        var blockedBy = (predecessors.GetValueOrDefault(t.Id) ?? [])
            .Select(id => blockers.GetValueOrDefault(id))
            .Where(b => b is not null && !doneStates.Contains(b.State)).Select(b => b!).ToList();
        bool tagBlocked = Util.HasTag(t.Tags, "Blocked");
        if (tagBlocked || blockedBy.Count > 0) { blocked.Add(new Row(t, pr, "blocked", blockedBy)); continue; }
        bool prWaits = pr is { Detailed: true, Draft: false, Merged: false, MergedAt: null }
                       && pr.ReviewDecision is "REVIEW_REQUIRED" or "APPROVED" or "";
        if (prWaits) { waiting.Add(new Row(t, pr, "waiting-for-review", [])); continue; }
        bool active = Util.StateRank(t.State) == 0;
        bool noIteration = t.Iteration.IndexOf('\\') < 0;
        if (active || InCurrent(t) || (noSprints && noIteration)) pickUp.Add(new Row(t, pr, "pick-up", []));
        else later.Add(t);
    }
    // a ticket counts only when every open predecessor is mine and it has no Blocked tag (ADR 0474)
    foreach (var r in blocked.Where(r => r.BlockedBy.Count > 0 && !Util.HasTag(r.T.Tags, "Blocked")
                                         && r.BlockedBy.All(b => mineIds.Contains(b.Id))))
        foreach (var b in r.BlockedBy)
        {
            if (!unblocksAll.TryGetValue(b.Id, out var l)) unblocksAll[b.Id] = l = new List<int>();
            if (!l.Contains(r.T.Id)) l.Add(r.T.Id);
        }
    pickUp = pickUp.OrderBy(r => Util.StateRank(r.T.State)).ThenBy(r => InCurrent(r.T) ? 0 : 1)
                   .ThenBy(r => r.T.Priority ?? 99)
                   .ThenByDescending(r => unblocksAll.GetValueOrDefault(r.T.Id)?.Count ?? 0)
                   .ThenBy(r => r.T.Id).ToList();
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

// ── 6) the GitHub block (D-001, D-002, D-008) ─────────────────────────────────
var ghRepos = new List<RepoBlock>();
var stale = new List<Pr>();
foreach (var g in prs.Where(p => !p.Merged && p.MergedAt is null).GroupBy(p => p.Repo).OrderByDescending(g => g.Count()).ThenBy(g => g.Key))
{
    var rb = new RepoBlock(g.Key, [], [], [], []);
    foreach (var p in g.OrderByDescending(p => p.Number))
    {
        if (p.Stale) { stale.Add(p); continue; }
        var myReview = p.Reviews.Where(r => r.Login == me).OrderByDescending(r => r.At).FirstOrDefault();
        bool pushedAfterMyReview = myReview?.At is DateTime at && p.LastCommit is DateTime lc && lc > at;
        if (p.Author == me) rb.Mine.Add(p);
        else if (p.Draft) rb.Also.Add(p);   // D-023: a draft waits on nobody's review, even after a push or a request
        else if (p.Requested.Contains(me) || (myReview is not null && pushedAfterMyReview)) rb.WaitingOnMe.Add(p);
        else if (myReview is { State: "CHANGES_REQUESTED" or "COMMENTED" }) rb.WaitingOnThem.Add(p);
        else rb.Also.Add(p);
    }
    if (rb.Mine.Count + rb.WaitingOnMe.Count + rb.WaitingOnThem.Count + rb.Also.Count > 0) ghRepos.Add(rb);
}

// ── 7) JSON output ────────────────────────────────────────────────────────────
object RowJson(Row r) => new
{
    id = r.T.Id, state = r.T.State, sprint = Util.SprintLabel(r.T.Iteration), type = r.T.Type == "User Story" ? "US" : r.T.Type,
    title = Util.CleanTitle(r.T.Title), github = Util.Cell(r.Pr, ghProblem is null),
    unblocks = (IEnumerable<int>?)unblocksAll.GetValueOrDefault(r.T.Id)?.OrderBy(x => x) ?? Array.Empty<int>(),
};

var since = new List<string>();      // "#400 closed", "PR #57 merged", ...; [] on a first run
string sinceTime = "";               // HH:mm of the run before

object BuildJson() => new
{
        org,
        generatedAt = DateTimeOffset.Now.ToString("o"),
        dayFolder = full ? dayDir : null,
        since,
        date = today.ToString("yyyy-MM-dd"),
        tickets = tickets.Select(t => new
        {
            t.Id, t.Type, t.Title, t.State, t.Project, t.Priority, t.Parent, iteration = t.Iteration, t.Tags, rev = t.Rev,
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
        prs = prs.Select(p => new
        {
            p.Repo, p.Number, p.Url, p.Author, p.Title, p.Draft, p.State, p.Merged, p.Stale, p.Detailed, p.Branch,
            p.ReviewDecision, p.Requested, p.ChecksBad,
            createdAt = p.CreatedAt.ToString("yyyy-MM-dd"), updatedAt = p.UpdatedAt.ToString("yyyy-MM-dd"),
            updatedAtTime = p.UpdatedAtTime?.ToString("o"),
            mergedAt = (p.MergedAt ?? p.ClosedAt)?.ToString("yyyy-MM-dd"),
            lastCommit = p.LastCommit?.ToString("yyyy-MM-ddTHH:mm:ssZ"),
            reviews = p.Reviews.Select(r => new { r.Login, r.State, at = r.At?.ToString("yyyy-MM-ddTHH:mm:ssZ") }),
        }),
        matches = matches.ToDictionary(k => k.Key.ToString(), v => v.Value.Number),
        github = new
        {
            available = ghProblem is null, reason = ghProblem, me,
            repos = ghRepos.Select(r => new
            {
                name = r.Repo,
                mine = r.Mine.Select(p => p.Number), waitingOnMe = r.WaitingOnMe.Select(p => p.Number),
                waitingOnThem = r.WaitingOnThem.Select(p => p.Number), also = r.Also.Select(p => p.Number),
            }),
            stale = stale.GroupBy(p => p.Repo).Select(g => new { repo = g.Key, numbers = g.Select(p => p.Number) }),
        },
        knowledgeBase = new { folder = kb.Folder, commit = kb.Commit, lastChange = kb.LastChange?.ToString("yyyy-MM-dd"), workingDaysAgo = kb.WorkingDaysAgo, unavailable = kb.Unavailable },
        pickUpOrder,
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
                tagAdded = blockInfo.GetValueOrDefault(r.T.Id)?.TagAdded?.ToString("yyyy-MM-dd"),
                comment = blockInfo.GetValueOrDefault(r.T.Id)?.Comment ?? "",
                commentDate = blockInfo.GetValueOrDefault(r.T.Id)?.CommentDate?.ToString("yyyy-MM-dd"),
                commentBy = blockInfo.GetValueOrDefault(r.T.Id)?.CommentBy ?? "",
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
        requests = src.Requests.Select(r => new { r.Key, path = r.Path, body = r.Body }),
};

if (prevBoard is not null)
{
    using var cur = JsonDocument.Parse(JsonSerializer.Serialize(BuildJson(), Util.JsonOptions));
    var (pb, pst) = (prevBlock, prevState);
    var (cb, cst) = Util.BlockMap(cur.RootElement);
    bool curGh = Util.GhAvailable(cur.RootElement);
    bool bothGh = prevGh && curGh;   // a board that did not read GitHub says nothing about pull requests
    foreach (var (id, state) in cst.OrderBy(k => k.Key))
    {
        if (!pst.TryGetValue(id, out var was)) { since.Add($"#{id} new"); continue; }
        if (!Util.Eq(was, state) && (finishedStates.Any(s => Util.Eq(state, s)) || Util.Eq(state, "Resolved")))
            since.Add($"#{id} {(Util.Eq(state, "Resolved") ? "resolved" : "closed")}");
        else if (cb.GetValueOrDefault(id) is { Length: > 0 } nb && nb != pb.GetValueOrDefault(id)
                 && (bothGh || (nb != "Waiting for review" && pb.GetValueOrDefault(id) != "Waiting for review")))
            since.Add($"#{id} now in {nb}");
    }
    if (bothGh)
        foreach (int n in Util.MergedPrs(cur.RootElement).Except(prevMerged).OrderBy(n => n)) since.Add($"PR #{n} merged");
    else
        since.Add("GitHub not read at " + (prevGh
            ? DateTimeOffset.Parse(Util.Str(cur.RootElement, "generatedAt"), CultureInfo.InvariantCulture)
            : prevGenerated).ToString("HH:mm"));
    sinceTime = prevGenerated.ToString("HH:mm");
}

string boardJson = JsonSerializer.Serialize(BuildJson(), Util.JsonOptions);
if (full)
{
    string bj = Path.Combine(dayDir, "raw", "board.json");
    if (File.Exists(bj)) File.Move(bj, Path.Combine(dayDir, "raw", "board.prev.json"), overwrite: true);
    File.WriteAllText(bj, boardJson, new UTF8Encoding(false));
}
if (jsonOutFile is not null) File.WriteAllText(jsonOutFile, boardJson, new UTF8Encoding(false));
if (jsonOut) { Console.WriteLine(boardJson); return; }

// ── 8) terminal rendering ─────────────────────────────────────────────────────
string ttl = $" My Work — {org} ";
string dt = $" {today:yyyy-MM-dd} ";
int hw = Math.Max(ttl.Length + dt.Length, 58);
Console.WriteLine();
Console.WriteLine(Paint("1;36", "┌" + new string('─', hw) + "┐"));
Console.WriteLine(Paint("1;36", "│") + Bold(ttl) + new string(' ', hw - ttl.Length - dt.Length) + Dim(dt) + Paint("1;36", "│"));
Console.WriteLine(Paint("1;36", "└" + new string('─', hw) + "┘"));
if (prevBoard is not null)
    Console.WriteLine(Dim(Util.Trunc($"  since {sinceTime}: " + (since.Count == 0 ? "no change" : string.Join(" · ", since)), 109)));   // D-008
else if (prevUnreadable)
    Console.WriteLine(Dim("  since: the previous board could not be read; this is a fresh read"));
if (ghProblem is not null) Console.WriteLine(Paint("33", $"  GitHub: unavailable ({ghProblem})"));
if (kb.Folder is not null)
    Console.WriteLine(kb.Unavailable is not null
        ? Paint("33", $"  Knowledge base: unavailable ({kb.Unavailable})")
        : kb.WorkingDaysAgo > 1
            ? Paint("33", $"  ⚠ Knowledge base: last change {kb.LastChange:yyyy-MM-dd} ({kb.WorkingDaysAgo} working days ago)")
            : Dim($"  Knowledge base: last change {kb.LastChange:yyyy-MM-dd} ({kb.WorkingDaysAgo} working days ago)"));
if (pickUpOrder is not null) Console.WriteLine(Dim(Util.Trunc($"  Pick-up order: {pickUpOrder}", 109)));   // D-008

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
    // One pull request per line: the first on the label line, the others under it (4 + 20 = 24 columns in).
    string Lines(IEnumerable<string> items) => string.Join("\n" + new string(' ', 24), items);
    foreach (var r in ghRepos)
    {
        Console.WriteLine($"  {r.Repo}");
        Console.WriteLine("    " + Dim("mine, open ........ ") + (r.Mine.Count == 0 ? Dim("none") : Lines(r.Mine.Select(PrLine))));
        Console.WriteLine("    " + Dim("waiting on me ..... ") + (r.WaitingOnMe.Count == 0 ? Dim("none")
            : Lines(r.WaitingOnMe.Select(p => $"#{p.Number} {p.Branch} ({p.Author}) · "
                + (p.Requested.Contains(me) ? "review requested" : "pushed after your review") + (p.ChecksBad ? " · ✗ checks" : "")))));
        Console.WriteLine("    " + Dim("waiting on them ... ") + (r.WaitingOnThem.Count == 0 ? Dim("none")
            : Lines(r.WaitingOnThem.Select(p => $"#{p.Number} {p.Branch} ({p.Author}) · {MyReviewWord(p)}, nothing pushed since"))));
        if (r.Also.Count > 0) Console.WriteLine("    " + Dim("also commented on / mentioned in: " + string.Join(" ", r.Also.Select(p => "#" + p.Number + (p.Draft ? " (draft)" : "")))));
    }
    if (stale.Count > 0)
        Console.WriteLine("  " + Dim("stale (>30 days) ... " + string.Join(" · ", stale.GroupBy(p => p.Repo)
            .Select(g => g.Key + " " + string.Join(" ", g.Select(p => "#" + p.Number))))));
}

if (full) { Console.WriteLine(); Console.WriteLine($"  day folder: {dayDir}"); }

// ── render helpers ──────────────────────────────────────────────────────────────
string SprintLine(ProjectBoard b)
{
    var c = b.Current!;
    string ends = c.End is DateOnly e
        ? (e.DayNumber - today.DayNumber) switch { < 0 => "ended", 0 => "ends today", 1 => "ends tomorrow", var d => $"ends in {d} days" }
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
    string gh(Row r) => Util.Trunc(Util.Cell(r.Pr, ghProblem is null), 48);

    int wId = Util.ColW("#", rows.Select(r => r.T.Id.ToString()));
    int wSt = Util.ColW("State", rows.Select(st));
    int wSp = Util.ColW("Sp", rows.Select(sp));
    int wTy = Util.ColW("Type", rows.Select(ty));
    int wTi = Math.Min(titleCap, Util.ColW("Title", rows.Select(ti)));
    int wGh = Util.ColW("GitHub", rows.Select(gh));
    // Spec §8, under 110 columns: the GitHub cell gets what the other columns leave of 109
    // (a waiting row's second line still names every reviewer in full).
    int ghRoom = 109 - (1 + new[] { wId, wSt, wSp, wTy, wTi }.Sum(w => w + 3) + 3);
    wGh = Math.Max("GitHub".Length, Math.Min(wGh, ghRoom));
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
        string ghText = Util.Trunc(gh(r), wGh);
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
            "blocked" => string.Join(" · ", new[] {
                    r.T.Tags.Length > 0 ? $"tag \"{r.T.Tags}\"" + (blockInfo.GetValueOrDefault(r.T.Id)?.TagAdded is DateOnly ta ? $" since {Util.Day(ta)}" : "") : "" }
                .Concat(r.BlockedBy.Select(x => $"after #{x.Id} {x.Title} ({x.Owner}, {x.State})")).Where(s => s.Length > 0)),
            "pick-up" when unblocksAll.TryGetValue(r.T.Id, out var ub) =>
                "unblocks " + string.Join(" ", ub.OrderBy(x => x).Select(x => "#" + x)),
            _ => null,
        };
        if (second is not null) Console.WriteLine(Dim($"│ {new string(' ', wId)} │ {second}"));
        if (r.Kind == "blocked" && blockInfo.GetValueOrDefault(r.T.Id) is { Comment.Length: > 0 } bi)
            Console.WriteLine(Dim($"│ {new string(' ', wId)} │ " + Util.Trunc(
                $"last comment {(bi.CommentDate is DateOnly cd ? Util.Day(cd) : "")}: {bi.Comment}", 90)));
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

// ── types ─────────────────────────────────────────────────────────────────────
interface ISource
{
    Task<string> AdoPostAsync(string key, string pathAndQuery, object body);
    Task<string> AdoGetAsync(string key, string pathAndQuery);
    Task<string> GhAsync(string key, params string[] ghArgs);   // throws GhUnavailableException
    // calls that do not depend on each other; the answers come back in the order of the calls
    Task<string[]> GhManyAsync(IReadOnlyList<(string Key, string[] Args)> calls);
    IReadOnlyList<(string Key, string Path, string Body)> Requests { get; }
}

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

    public async Task<string[]> GhManyAsync(IReadOnlyList<(string Key, string[] Args)> calls)
    {
        string[] texts = await inner.GhManyAsync(calls);
        for (int i = 0; i < calls.Count; i++)   // saved and logged in the order of the calls, whatever order they finished in
        {
            SaveRaw(calls[i].Key, texts[i]);
            Log("github", calls[i].Key, "gh " + string.Join(" ", calls[i].Args), texts[i], false);
        }
        return texts;
    }
}

sealed class LiveSource : ISource
{
    readonly HttpClient http;
    readonly string baseUrl;
    LiveSource(HttpClient http, string baseUrl) { this.http = http; this.baseUrl = baseUrl; }

    static readonly (string Key, string Path, string Body)[] NoRequests = [];
    public IReadOnlyList<(string Key, string Path, string Body)> Requests => NoRequests;   // records nothing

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

    const int GhAtOnce = 8;   // gh processes running at the same time

    public async Task<string[]> GhManyAsync(IReadOnlyList<(string Key, string[] Args)> calls)
    {
        using var gate = new SemaphoreSlim(GhAtOnce);
        return await Task.WhenAll(calls.Select(async c =>
        {
            await gate.WaitAsync();
            try { return await GhAsync(c.Key, c.Args); }
            finally { gate.Release(); }
        }));
    }
}

sealed class FixtureSource : ISource
{
    readonly string dir;
    public FixtureSource(string dir) { this.dir = dir; }
    static readonly JsonSerializerOptions Recorded = new() { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };   // readable bodies, no >
    public List<(string Key, string Path, string Body)> Requests { get; } = new();
    IReadOnlyList<(string Key, string Path, string Body)> ISource.Requests => Requests;

    string Read(string key)
    {
        string path = Path.Combine(dir, key + ".json");
        if (!File.Exists(path)) throw new HttpRequestException($"fixture file missing: {path}", null, System.Net.HttpStatusCode.NotFound);
        return File.ReadAllText(path, Encoding.UTF8);
    }

    public Task<string> AdoPostAsync(string key, string pathAndQuery, object body)
    {
        Requests.Add((key, pathAndQuery, body is null ? "" : JsonSerializer.Serialize(body, Recorded)));
        return Task.FromResult(Read(key));
    }

    public Task<string> AdoGetAsync(string key, string pathAndQuery)
    {
        Requests.Add((key, pathAndQuery, ""));
        return Task.FromResult(Read(key));
    }

    public Task<string> GhAsync(string key, params string[] ghArgs)
    {
        Requests.Add((key, "gh " + string.Join(" ", ghArgs), ""));
        string down = Path.Combine(dir, "gh-unavailable.txt");
        if (File.Exists(down)) throw new GhUnavailableException(File.ReadAllText(down, Encoding.UTF8).Trim());
        return Task.FromResult(Read(key));
    }

    public async Task<string[]> GhManyAsync(IReadOnlyList<(string Key, string[] Args)> calls)
    {
        var texts = new string[calls.Count];
        for (int i = 0; i < calls.Count; i++) texts[i] = await GhAsync(calls[i].Key, calls[i].Args);   // one by one: the recorded order is the order of the calls
        return texts;
    }
}

sealed class GhUnavailableException(string message) : Exception(message);

record Ticket(int Id, string Type, string Title, string State, string Project, int? Priority,
              int? Parent, string Iteration, string Tags, DateOnly? ClosedDate, DateOnly? ResolvedDate, int Rev);
record BlockInfo(DateOnly? TagAdded, string Comment, DateOnly? CommentDate, string CommentBy);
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
    public DateTime? UpdatedAtTime { get; init; }
}
record Row(Ticket T, Pr? Pr, string Kind, List<Blocker> BlockedBy);
record ProjectBoard(string Name, Sprint? Current, Sprint? Next, List<Row> PickUp, List<Row> Waiting, List<Row> Blocked,
                    List<Ticket> Later, List<Ticket> Containers, List<Ticket> Resolved, List<Ticket> Closed, List<Ticket> ClosedThisSprint);
record RepoBlock(string Repo, List<Pr> Mine, List<Pr> WaitingOnMe, List<Pr> WaitingOnThem, List<Pr> Also);
record Cell(string Plain, string Render);
record Kb(string? Folder, string? Commit, DateOnly? LastChange, int? WorkingDaysAgo, string? Unavailable);

static class Util
{
    public static Ticket TicketFrom(JsonElement wi)
    {
        var f = wi.GetProperty("fields");
        return new Ticket(
            wi.GetProperty("id").GetInt32(),
            Str(f, "System.WorkItemType"), Str(f, "System.Title"), Str(f, "System.State"),
            Str(f, "System.TeamProject"), Int(f, "Microsoft.VSTS.Common.Priority"),
            Int(f, "System.Parent"), Str(f, "System.IterationPath"), Str(f, "System.Tags"),
            DateOnlyOf(f, "Microsoft.VSTS.Common.ClosedDate"), DateOnlyOf(f, "Microsoft.VSTS.Common.ResolvedDate"),
            Int(f, "System.Rev") ?? 0);
    }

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

    public static bool GhAvailable(JsonElement root)
        => root.TryGetProperty("github", out var g) && g.TryGetProperty("available", out var a) && a.ValueKind == JsonValueKind.True;

    public static HashSet<int> MergedPrs(JsonElement root)
        => root.TryGetProperty("prs", out var prs)
            ? prs.EnumerateArray().Where(p => p.TryGetProperty("merged", out var m) && m.ValueKind == JsonValueKind.True
                                              || Str(p, "mergedAt").Length > 0 && Str(p, "state") != "OPEN" && Str(p, "state") != "open")
                 .Select(p => p.GetProperty("number").GetInt32()).ToHashSet()
            : [];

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

    public static bool HasTag(string tags, string tag)
        => tags.Split(';', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries).Any(x => Eq(x, tag));
    public static string PlainText(string html)
        => Regex.Replace(System.Net.WebUtility.HtmlDecode(Regex.Replace(html, "<[^>]+>", " ")), @"\s+", " ").Trim()
                .Replace(" .", ".").Replace(" ,", ",");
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
    static readonly string[] SettingNames = ["Knowledge base", "Pick-up order"];

    // CLAUDE.md / AGENTS.md from the current folder up through every parent to the drive
    // root (as the Runbooks: reader does), then <home>/.claude/CLAUDE.md; for each name the first file that has the line wins.
    public static Dictionary<string, string> ReadSettingLines(string cwd, string home)
    {
        var files = new List<string>();
        for (var d = new DirectoryInfo(cwd); d is not null; d = d.Parent)
        {
            files.Add(Path.Combine(d.FullName, "CLAUDE.md"));
            files.Add(Path.Combine(d.FullName, "AGENTS.md"));
        }
        files.Add(Path.Combine(home, ".claude", "CLAUDE.md"));
        var found = new Dictionary<string, string>();
        foreach (string f in files.Where(File.Exists))
        {
            string text = File.ReadAllText(f, Encoding.UTF8);
            foreach (string name in SettingNames.Where(n => !found.ContainsKey(n)))
            {
                var m = Regex.Match(text, @"^[ \t>*-]*" + Regex.Escape(name) + @":[ \t]*(\S.*?)[ \t]*\r?$", RegexOptions.Multiline);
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
            if (int.TryParse(m.Groups[1].Value, NumberStyles.None, CultureInfo.InvariantCulture, out int n) && n == id) return true;
        return false;
    }

    // true when no check of a saved `gh pr view` is still pending, queued or in progress
    public static bool ChecksFinished(string viewText)
    {
        using var d = JsonDocument.Parse(viewText);
        if (!d.RootElement.TryGetProperty("statusCheckRollup", out var sc) || sc.ValueKind != JsonValueKind.Array) return true;
        return !sc.EnumerateArray().Any(c =>
            Str(c, "conclusion").Length == 0
            && (Str(c, "status") is "IN_PROGRESS" or "QUEUED" or "PENDING" or "WAITING" or "REQUESTED"
                || Str(c, "state") is "PENDING" or "EXPECTED"));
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
        throw new HttpRequestException($"{what} failed ({(int)resp.StatusCode} {resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}", null, resp.StatusCode);
    }
}
