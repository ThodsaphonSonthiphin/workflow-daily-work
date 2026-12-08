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
var changes = new List<Change>();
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
                changes.Add(new Change(g.Key, o.Name, tags, after));
                tags = after;
                break;
            case "set-state":
                changes.Add(new Change(g.Key, o.Name, f["System.State"]?.GetValue<string>() ?? "", o.State));
                patch.Add(new JsonObject { ["op"] = "add", ["path"] = "/fields/System.State", ["value"] = o.State });
                break;
            case "remove-predecessor":
                var rels = item["relations"]?.AsArray() ?? [];
                int idx = -1;
                for (int k = 0; k < rels.Count; k++)
                    if (rels[k]?["rel"]?.GetValue<string>() == "System.LinkTypes.Dependency-Reverse"
                        && (rels[k]?["url"]?.GetValue<string>() ?? "").EndsWith("/" + o.Predecessor, StringComparison.Ordinal)) { idx = k; break; }
                if (idx < 0) return Fail(1, $"#{g.Key} has no Predecessor link to #{o.Predecessor}");
                removeIdx.Add(idx);
                changes.Add(new Change(g.Key, o.Name, $"after #{o.Predecessor}", ""));
                break;
            case "add-comment":
                changes.Add(new Change(g.Key, o.Name, "", o.Comment));
                break;
        }
        if (o.Comment is not null) comments.Add((g.Key, project, o.Comment));
    }
    string originalTags = f["System.Tags"]?.GetValue<string>() ?? "";
    if (tags != originalTags) patch.Insert(1, new JsonObject { ["op"] = "add", ["path"] = "/fields/System.Tags", ["value"] = tags });
    foreach (int i in removeIdx.OrderByDescending(i => i)) patch.Add(new JsonObject { ["op"] = "remove", ["path"] = $"/relations/{i}" });
    if (patch.Count > 1) patches[g.Key] = patch;
}

var planned = new List<Planned>();
foreach (var (id, patch) in patches)
    planned.Add(new Planned("PATCH", $"/_apis/wit/workitems/{id}?api-version=7.1", patch.ToJsonString(), id));
foreach (var (id, project, text) in comments)
    planned.Add(new Planned("POST", $"/{Uri.EscapeDataString(project)}/_apis/wit/workItems/{id}/comments?api-version=7.1-preview.4",
        new JsonObject { ["text"] = text }.ToJsonString(), id));

foreach (var c in changes) Console.Error.WriteLine($"#{c.ticket} {c.op}: \"{c.before}\" -> \"{c.after}\"");
foreach (var p in planned) Console.Error.WriteLine($"{p.method} {baseUrl}{p.path}\n  {p.body}");
if (!real)
{
    Console.Error.WriteLine("DRY RUN - nothing was written. Set AZDO_DRY_RUN=false to write.");
    return Done("dry-run");
}

// 3) write
foreach (var p in planned)
{
    requests.Add(new { method = p.method, path = p.path, body = p.body });
    if (http is null) continue;
    string url = baseUrl + p.path;
    var resp = p.method == "PATCH"
        ? await http.PatchAsync(url, new StringContent(p.body, Encoding.UTF8, "application/json-patch+json"))
        : await http.PostAsync(url, new StringContent(p.body, Encoding.UTF8, "application/json"));
    if (!resp.IsSuccessStatusCode)
        return Fail(3, $"#{p.ticket}: {(p.method == "PATCH" ? "PATCH" : "comment")} failed ({(int)resp.StatusCode}): {await resp.Content.ReadAsStringAsync()}");
}
Console.Error.WriteLine("written.");
return Done("real");

int Done(string mode)
{
    if (jsonOut)
        Console.WriteLine(JsonSerializer.Serialize(new { mode, changes, planned = planned.Select(p => new { p.method, url = baseUrl + p.path, p.body }), requests },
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
record Planned(string method, string path, string body, int ticket);
record Change(int ticket, string op, string before, string? after);
