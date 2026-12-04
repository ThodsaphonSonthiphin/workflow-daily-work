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
    catch (HttpRequestException e) when (e.StatusCode == System.Net.HttpStatusCode.NotFound) { /* a project with no team iterations: no sprint column, no sprint line */ }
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
        requests = src.Requests.Select(r => new { r.Key, path = r.Path, body = r.Body }),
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
    IReadOnlyList<(string Key, string Path, string Body)> Requests { get; }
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
        throw new HttpRequestException($"{what} failed ({(int)resp.StatusCode} {resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}", null, resp.StatusCode);
    }
}
