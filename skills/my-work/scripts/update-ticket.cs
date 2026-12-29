#!/usr/bin/env dotnet
// update-ticket.cs
// .NET 10 file-based program - change EXISTING Azure DevOps work items: add or remove a tag, add a comment,
// add or remove a Predecessor link, add a Related link, set State, replace the Description or the Acceptance
// Criteria (ADR 0476). The only way the skills change an existing ticket; the tracker gate asks the person before
// a real run. Dry run unless AZDO_DRY_RUN is the literal "false".
//
//   dotnet run update-ticket.cs -- <input.json> [--fixture <dir>] [--json]
//
// Input: { "org"?: "...", "operations": [ { "ticket": 430, "rev": 4, "op": "remove-tag", "tag": "Blocked",
//          "comment"?: "...", "format"?: "markdown" }, ... ] }   op: add-tag | remove-tag | add-comment | edit-comment
//          | add-predecessor | remove-predecessor | add-related | set-state | set-description | set-acceptance-criteria
// A comment is plain text: escaped, line breaks become <br>, sent as HTML. With "format": "markdown" it is sent as
// written, as Markdown (ADR 0480); a plain comment that looks like Markdown is warned about.
// edit-comment takes "commentId": <id> and "comment": the new text (and "format"), and replaces that comment's text.
// add-predecessor and remove-predecessor take "predecessor": <id>; add-related takes "related": <id>. A link the
// ticket already has is reported and not sent again.
// set-description and set-acceptance-criteria replace the whole field with HTML: "html": "<p>...</p>", or
// "htmlFile": "<path>" (a path relative to the input file's folder). One of the two, not both; once per ticket.
// Every operation carries the revision the draft was made at; a ticket whose revision differs stops the run
// before anything is written (exit 2). Exit 1: bad input. Exit 3: a write failed.
// set-state to an in-progress State is refused while a Predecessor of the ticket is not done (exit 4, ADRs 0493, 0498):
// the Predecessors' States are read from the board at that moment, in a dry run too.
// --fixture <dir>: read item-<id>.json (and comment-<id>-<commentId>.json, states-<type>.json), record every request, send nothing
// (the tests); comment-answer-<id>.json, when there, is the tracker's answer to a comment write.

#:property JsonSerializerIsReflectionEnabledByDefault=true
#:property PublishAot=false

using System.Diagnostics;
using System.Net;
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

string[] known = ["add-tag", "remove-tag", "add-comment", "edit-comment", "add-predecessor", "remove-predecessor", "add-related",
    "set-state", "set-description", "set-acceptance-criteria"];
// the link each add-* operation makes: a Predecessor is the reverse end of a Dependency link (as remove-predecessor reads it)
var linkTypes = new Dictionary<string, string> { ["add-predecessor"] = "System.LinkTypes.Dependency-Reverse",
    ["add-related"] = "System.LinkTypes.Related" };
var textFields = new Dictionary<string, string> { ["set-description"] = "System.Description",
    ["set-acceptance-criteria"] = "Microsoft.VSTS.Common.AcceptanceCriteria" };
string inputDir = Path.GetDirectoryName(Path.GetFullPath(inputPath))!;
var ops = new List<Op>();
var seen = new HashSet<(string, int, string)>();
foreach (var n in root?["operations"]?.AsArray() ?? [])
{
    string op = n?["op"]?.GetValue<string>() ?? "";
    int? ticket = n?["ticket"]?.GetValue<int>(), rev = n?["rev"]?.GetValue<int>();
    string? html = n?["html"]?.GetValue<string>(), htmlFile = n?["htmlFile"]?.GetValue<string>();
    string? htmlBad = null;
    if (textFields.ContainsKey(op))
    {
        if (html is not null && htmlFile is not null) htmlBad = $"#{ticket}: {op} takes \"html\" or \"htmlFile\", not both";
        else if (htmlFile is not null)
        {
            string p = Path.IsPathRooted(htmlFile) ? htmlFile : Path.Combine(inputDir, htmlFile);
            try { html = File.ReadAllText(p, Encoding.UTF8); }
            catch (Exception e) { htmlBad = $"#{ticket}: {op} cannot read htmlFile {p}: {e.Message}"; }
        }
        if (htmlBad is null && string.IsNullOrWhiteSpace(html)) htmlBad = $"#{ticket}: {op} needs \"html\" or \"htmlFile\" with text in it";
    }
    string? format = n?["format"]?.GetValue<string>();
    var o = new Op(ticket ?? 0, rev ?? -1, op, n?["tag"]?.GetValue<string>(), n?["comment"]?.GetValue<string>(),
                   n?["predecessor"]?.GetValue<int>(), n?["state"]?.GetValue<string>(), html, n?["related"]?.GetValue<int>(),
                   string.Equals(format, "markdown", StringComparison.OrdinalIgnoreCase), n?["commentId"]?.GetValue<int>());
    string? bad = !known.Contains(op) ? $"unknown op '{op}' (known: {string.Join(", ", known)})"
        : ticket is null ? "an operation has no \"ticket\""
        : rev is null ? $"#{ticket}: no \"rev\" - the revision the draft was made at"
        : op is "add-tag" or "remove-tag" && string.IsNullOrWhiteSpace(o.Tag) ? $"#{ticket}: {op} needs \"tag\""
        : op is "add-comment" or "edit-comment" && string.IsNullOrWhiteSpace(o.Comment) ? $"#{ticket}: {op} needs \"comment\""
        : op == "edit-comment" && o.CommentId is null ? $"#{ticket}: edit-comment needs \"commentId\""
        : format is not null && !o.Markdown ? $"#{ticket}: \"format\" is \"markdown\" or left out (got \"{format}\")"
        : format is not null && o.Comment is null ? $"#{ticket}: \"format\" is for a \"comment\"; {op} has none"
        : op is "remove-predecessor" or "add-predecessor" && o.Predecessor is null ? $"#{ticket}: {op} needs \"predecessor\""
        : op == "add-related" && o.Related is null ? $"#{ticket}: add-related needs \"related\""
        : (op == "add-related" ? o.Related : op == "add-predecessor" ? o.Predecessor : null) == ticket
            ? $"#{ticket}: {op} cannot link a ticket to itself"
        : op == "set-state" && string.IsNullOrWhiteSpace(o.State) ? $"#{ticket}: set-state needs \"state\""
        : htmlBad;
    if (bad is not null) return Fail(1, bad);
    // a field is replaced once per ticket: two set-description operations on one ticket are a duplicate, whatever their HTML
    string target = op switch { "add-tag" or "remove-tag" => o.Tag!.Trim().ToLowerInvariant(),
        "remove-predecessor" or "add-predecessor" => o.Predecessor.ToString()!, "add-related" => o.Related.ToString()!,
        "set-state" => o.State!.Trim(), "set-description" or "set-acceptance-criteria" => textFields[op],
        "edit-comment" => o.CommentId.ToString()!, _ => o.Comment!.Replace("\r\n", "\n") };
    if (!seen.Add((op, o.Ticket, target))) return Fail(1, $"#{ticket}: the same {op} twice ({target}); give each operation once");
    ops.Add(o);
}
if (ops.Count == 0) return Fail(1, "the input has no operations");
var both = ops.Where(o => o.Name == "add-predecessor")
    .FirstOrDefault(a => ops.Any(r => r.Name == "remove-predecessor" && r.Ticket == a.Ticket && r.Predecessor == a.Predecessor));
if (both is not null) return Fail(1, $"#{both.Ticket}: add-predecessor and remove-predecessor of #{both.Predecessor} in one run; give one of them");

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
var moved = ops.Select(o => (id: o.Ticket, now: items[o.Ticket]["rev"]!.GetValue<int>(), draft: o.Rev))
    .Where(x => x.now != x.draft).Distinct().ToList();
if (moved.Count > 0)
    return Fail(2, string.Join("; ", moved.Select(m => $"#{m.id} moved: revision {m.now}, the draft was made at {m.draft}"))
                   + ". Nothing was written. Read the ticket again and redo the draft.");

// a ticket is not started before its Predecessors are done (ADRs 0493, 0498): a set-state to an in-progress State reads
// each Predecessor's State from the board, now, and stops the run while one is still open
var stateCategories = new Dictionary<(string, string), Dictionary<string, string>>();
foreach (var o in ops.Where(o => o.Name == "set-state"))
{
    var item = items[o.Ticket];
    var preds = (item["relations"]?.AsArray() ?? [])
        .Where(r => r?["rel"]?.GetValue<string>() == "System.LinkTypes.Dependency-Reverse")
        .Select(r => r?["url"]?.GetValue<string>() ?? "").Select(u => u[(u.LastIndexOf('/') + 1)..])
        .Where(t => int.TryParse(t, out _)).Select(int.Parse).Distinct().ToList();
    if (preds.Count == 0) continue;
    var f = item["fields"]!;
    var cats = await Categories(f["System.TeamProject"]!.GetValue<string>(), f["System.WorkItemType"]?.GetValue<string>() ?? "");
    string target = o.State!.Trim();
    if (!cats.TryGetValue(target, out var targetCat) || targetCat != "InProgress" || IsNamedResolved(target)) continue;
    var open = new List<string>();
    foreach (int pid in preds)
    {
        string path = $"/_apis/wit/workitems/{pid}?fields=System.State,System.WorkItemType,System.TeamProject&api-version=7.1";
        requests.Add(new { method = "GET", path, body = "" });
        string? text = null;
        if (fixtureDir is not null)
        {
            string fp = Path.Combine(fixtureDir, $"item-{pid}.json");
            if (File.Exists(fp)) text = File.ReadAllText(fp, Encoding.UTF8);
        }
        else
        {
            var resp = await http!.GetAsync(baseUrl + path);
            if (resp.StatusCode != HttpStatusCode.NotFound) text = await (await Ok(resp, $"read Predecessor #{pid}")).Content.ReadAsStringAsync();
        }
        if (text is null) continue; // a Predecessor that no longer exists holds nothing
        var pf = JsonNode.Parse(text)!["fields"]!;
        string pState = pf["System.State"]?.GetValue<string>() ?? "";
        var pCats = await Categories(pf["System.TeamProject"]?.GetValue<string>() ?? f["System.TeamProject"]!.GetValue<string>(),
                                     pf["System.WorkItemType"]?.GetValue<string>() ?? "");
        pCats.TryGetValue(pState, out var pCat);
        bool finished = pCat is "Resolved" or "Completed" or "Removed" || IsNamedResolved(pState);
        if (!finished) open.Add($"#{pid} ({pState})");
    }
    if (open.Count > 0)
        return Fail(4, $"#{o.Ticket} cannot be set to {target}: its Predecessor{(open.Count > 1 ? "s" : "")} {string.Join(", ", open)} "
                       + $"{(open.Count > 1 ? "are" : "is")} not done. Nothing was written. Finish {(open.Count > 1 ? "them" : "it")} first, "
                       + "or remove the Predecessor link when the order has changed.");
}

// each comment edit-comment replaces must be on its ticket and not deleted
var oldComments = new Dictionary<(int, int), JsonNode>();
foreach (var o in ops.Where(o => o.Name == "edit-comment"))
{
    string project = items[o.Ticket]["fields"]!["System.TeamProject"]!.GetValue<string>();
    string path = $"/{Uri.EscapeDataString(project)}/_apis/wit/workItems/{o.Ticket}/comments/{o.CommentId}?api-version=7.1-preview.4";
    requests.Add(new { method = "GET", path, body = "" });
    string? text = null;
    if (fixtureDir is not null)
    {
        string fp = Path.Combine(fixtureDir, $"comment-{o.Ticket}-{o.CommentId}.json");
        if (File.Exists(fp)) text = File.ReadAllText(fp, Encoding.UTF8);
    }
    else
    {
        var resp = await http!.GetAsync(baseUrl + path);
        if (resp.StatusCode != HttpStatusCode.NotFound) text = await (await Ok(resp, $"read comment {o.CommentId} of #{o.Ticket}")).Content.ReadAsStringAsync();
    }
    var c = text is null ? null : JsonNode.Parse(text);
    if (c is null || c["isDeleted"]?.GetValue<bool>() == true) return Fail(1, $"#{o.Ticket} has no comment {o.CommentId}. Nothing was written.");
    oldComments[(o.Ticket, o.CommentId!.Value)] = c;
}

// 2) the changes, one PATCH per ticket plus its comments
var changes = new List<Change>();
var patches = new Dictionary<int, JsonArray>();
var comments = new List<(int Id, string Project, string Text, bool Markdown, int? CommentId)>();
var warnings = new List<string>();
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
            case "add-predecessor" or "add-related":
                int to = (o.Name == "add-related" ? o.Related : o.Predecessor)!.Value;
                string rel = linkTypes[o.Name], kind = o.Name == "add-related" ? "Related" : "Predecessor";
                // a link the ticket already has is not sent again (the tracker would refuse the whole PATCH)
                bool has = (item["relations"]?.AsArray() ?? []).Any(r => r?["rel"]?.GetValue<string>() == rel
                    && (r?["url"]?.GetValue<string>() ?? "").EndsWith("/" + to, StringComparison.Ordinal));
                changes.Add(new Change(g.Key, o.Name, has ? $"{kind} #{to} (already there, not sent)" : "", $"{kind} #{to}"));
                if (!has)
                    patch.Add(new JsonObject { ["op"] = "add", ["path"] = "/relations/-", ["value"] = new JsonObject {
                        ["rel"] = rel, ["url"] = $"{baseUrl}/_apis/wit/workItems/{to}" } });
                break;
            case "add-comment":
                changes.Add(new Change(g.Key, o.Name, "", o.Comment));
                break;
            case "edit-comment":
                changes.Add(new Change(g.Key, o.Name, oldComments[(g.Key, o.CommentId!.Value)]["text"]?.GetValue<string>() ?? "", o.Comment));
                break;
            case "set-description" or "set-acceptance-criteria":
                string field = textFields[o.Name];
                changes.Add(new Change(g.Key, o.Name, f[field]?.GetValue<string>() ?? "", o.Html));
                patch.Add(new JsonObject { ["op"] = "add", ["path"] = $"/fields/{field}", ["value"] = o.Html });
                break;
        }
        if (o.Comment is not null)
        {
            comments.Add((g.Key, project, o.Comment, o.Markdown, o.CommentId));
            string? looks = o.Markdown ? null : LooksLikeMarkdown(o.Comment);
            if (looks is not null)
                warnings.Add($"#{g.Key} {o.Name}: the comment looks like Markdown ({looks}) but is sent as plain text;"
                             + " add \"format\": \"markdown\" to show it as Markdown");
        }
    }
    string originalTags = f["System.Tags"]?.GetValue<string>() ?? "";
    if (tags != originalTags) patch.Insert(1, new JsonObject { ["op"] = "replace", ["path"] = "/fields/System.Tags", ["value"] = tags });
    foreach (int i in removeIdx.OrderByDescending(i => i)) patch.Add(new JsonObject { ["op"] = "remove", ["path"] = $"/relations/{i}" });
    if (patch.Count > 1) patches[g.Key] = patch;
}

var planned = new List<Planned>();
foreach (var id in ops.Select(o => o.Ticket).Distinct())
{
    if (patches.TryGetValue(id, out var patch))
        planned.Add(new Planned("PATCH", $"/_apis/wit/workitems/{id}?api-version=7.1", patch.ToJsonString(), id, null, false));
    foreach (var (_, project, text, markdown, commentId) in comments.Where(c => c.Id == id))
    {
        string lf = text.Replace("\r\n", "\n");
        string sent = markdown ? lf : WebUtility.HtmlEncode(lf).Replace("\n", "<br>");
        string path = $"/{Uri.EscapeDataString(project)}/_apis/wit/workItems/{id}/comments"
            + (commentId is null ? "" : $"/{commentId}") + (markdown ? "?format=markdown&" : "?") + "api-version=7.1-preview.4";
        planned.Add(new Planned(commentId is null ? "POST" : "PATCH", path, new JsonObject { ["text"] = sent }.ToJsonString(), id, text, markdown));
    }
}

foreach (var c in changes) Console.Error.WriteLine($"#{c.ticket} {c.op}: \"{c.before}\" -> \"{c.after}\"");
foreach (var p in planned)
{
    Console.Error.WriteLine($"{p.method} {baseUrl}{p.path}\n  {p.body}");
    if (p.raw is not null)
        Console.Error.WriteLine($"  comment text: {p.raw}\n  " + (p.markdown ? "sent as Markdown, as written" : $"sent as HTML: {JsonNode.Parse(p.body)!["text"]}"));
}
foreach (var w in warnings) Console.Error.WriteLine($"warning: {w}");
if (!real)
{
    Console.Error.WriteLine("DRY RUN - nothing was written. Set AZDO_DRY_RUN=false to write.");
    return Done("dry-run");
}

// 3) write, ticket by ticket: its PATCH, then its comments
var done = new List<object>();
foreach (var p in planned)
{
    requests.Add(new { method = p.method, path = p.path, body = p.body });
    string? failure = null;
    string? answer = null;
    bool itemPatch = p.raw is null; // the work item's JSON Patch; every other request is a comment
    if (http is null)
    {
        string answerFile = Path.Combine(fixtureDir!, itemPatch ? $"patch-{p.ticket}.json" : $"comment-answer-{p.ticket}.json");
        if (itemPatch && File.Exists(Path.Combine(fixtureDir!, $"fail-{p.ticket}.txt"))) failure = "failed (fixture fail file)";
        else if (File.Exists(answerFile)) answer = File.ReadAllText(answerFile, Encoding.UTF8);
    }
    else
    {
        string url = baseUrl + p.path;
        var content = new StringContent(p.body, Encoding.UTF8, itemPatch ? "application/json-patch+json" : "application/json");
        var resp = p.method == "PATCH" ? await http.PatchAsync(url, content) : await http.PostAsync(url, content);
        string respText = await resp.Content.ReadAsStringAsync();
        if (!resp.IsSuccessStatusCode) failure = $"failed ({(int)resp.StatusCode}): {respText}";
        else answer = respText;
    }
    if (failure is not null)
    {
        Console.Error.WriteLine($"#{p.ticket}: {p.method} {failure}");
        ReportDone(done);
        if (itemPatch)
        {
            // the failed PATCH wrote nothing, so a changed revision means someone else moved the ticket
            string rp = $"/_apis/wit/workitems/{p.ticket}?$expand=relations&api-version=7.1";
            string t = fixtureDir is not null ? File.ReadAllText(Path.Combine(fixtureDir, $"item-{p.ticket}.json"), Encoding.UTF8)
                : await (await http!.GetAsync(baseUrl + rp)).Content.ReadAsStringAsync();
            int now = JsonNode.Parse(t)?["rev"]?.GetValue<int>() ?? -1, draft = ops.First(o => o.Ticket == p.ticket).Rev;
            if (now != draft) { Console.Error.WriteLine($"#{p.ticket} moved: revision {now}, the draft was made at {draft}"); Emit("real", done); return 2; }
        }
        Emit("real", done);
        return 3;
    }
    done.Add(new { method = p.method, path = p.path, body = p.body });
    // a Markdown comment the tracker stored as HTML would show its Markdown as text, as on the comment that led to ADR 0480
    string? stored = !itemPatch && p.markdown && answer is not null ? JsonNode.Parse(answer)?["format"]?.ToString() : null;
    if (stored is not null && !string.Equals(stored, "markdown", StringComparison.OrdinalIgnoreCase))
    {
        Console.Error.WriteLine($"the tracker did not take the Markdown format of the comment on #{p.ticket} (it stored \"{stored}\")");
        ReportDone(done);
        Emit("real", done);
        return 3;
    }
    if (itemPatch && answer is not null && patches[p.ticket].Any(x => x?["path"]?.GetValue<string>() == "/fields/System.Tags"))
    {
        string want = patches[p.ticket].First(x => x?["path"]?.GetValue<string>() == "/fields/System.Tags")!["value"]!.GetValue<string>();
        string got = JsonNode.Parse(answer)?["fields"]?["System.Tags"]?.GetValue<string>() ?? "";
        if (!TagSet(want).SetEquals(TagSet(got)))
        {
            Console.Error.WriteLine($"the tracker did not take the tag change on #{p.ticket} (wanted \"{want}\", it has \"{got}\")");
            ReportDone(done);
            Emit("real", done);
            return 3;
        }
    }
}
Console.Error.WriteLine("written.");
Emit("real", done);
return 0;

int Done(string mode) { Emit(mode, null); return 0; }

void Emit(string mode, List<object>? doneList)
{
    if (!jsonOut) return;
    Console.WriteLine(JsonSerializer.Serialize(new { mode, changes, planned = planned.Select(p => new { p.method, url = baseUrl + p.path, p.body }), requests, warnings, done = doneList },
        new JsonSerializerOptions { WriteIndented = true, DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
}

void ReportDone(List<object> doneList)
{
    Console.Error.WriteLine(doneList.Count == 0 ? "Nothing had been written before the failure."
        : "Written before the failure: " + string.Join("; ", doneList.Select(d => JsonSerializer.Serialize(d))));
}

static HashSet<string> TagSet(string t) =>
    t.Split(';', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries).ToHashSet(StringComparer.OrdinalIgnoreCase);

// State name -> category (Proposed, InProgress, Resolved, Completed, Removed) of one work item type; read once per type
async Task<Dictionary<string, string>> Categories(string project, string type)
{
    if (stateCategories.TryGetValue((project, type), out var known)) return known;
    var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    string path = $"/{Uri.EscapeDataString(project)}/_apis/wit/workitemtypes/{Uri.EscapeDataString(type)}/states?api-version=7.1";
    requests.Add(new { method = "GET", path, body = "" });
    string? text = null;
    if (fixtureDir is not null)
    {
        string fp = Path.Combine(fixtureDir, $"states-{type}.json");
        if (File.Exists(fp)) text = File.ReadAllText(fp, Encoding.UTF8);
    }
    else text = await (await Ok(await http!.GetAsync(baseUrl + path), $"read the States of {type}")).Content.ReadAsStringAsync();
    foreach (var st in (text is null ? null : JsonNode.Parse(text)?["value"]?.AsArray()) ?? [])
        if (st?["name"]?.GetValue<string>() is { } stName) map[stName] = st["category"]?.GetValue<string>() ?? "";
    return stateCategories[(project, type)] = map;
}

// the State named Resolved counts as done whatever its category (ADR 0330)
static bool IsNamedResolved(string state) => string.Equals(state.Trim(), "Resolved", StringComparison.OrdinalIgnoreCase);

static int Fail(int code, string message) { Console.Error.WriteLine(message); return code; }

// what makes a plain comment look like Markdown: a heading, a table's separator row or a code fence at a line's start
static string? LooksLikeMarkdown(string text)
{
    foreach (var line in text.Replace("\r\n", "\n").Split('\n'))
    {
        string t = line.TrimStart();
        if (System.Text.RegularExpressions.Regex.IsMatch(t, @"^#{1,6} \S")) return "a \"#\" heading";
        if (System.Text.RegularExpressions.Regex.IsMatch(t, @"^\|?\s*:?-{3,}:?\s*\|")) return "a table's \"|---|\" row";
        if (t.StartsWith("```", StringComparison.Ordinal)) return "a \"```\" code fence";
    }
    return null;
}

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

record Op(int Ticket, int Rev, string Name, string? Tag, string? Comment, int? Predecessor, string? State, string? Html, int? Related,
          bool Markdown, int? CommentId);
record Planned(string method, string path, string body, int ticket, string? raw, bool markdown);
record Change(int ticket, string op, string before, string? after);
