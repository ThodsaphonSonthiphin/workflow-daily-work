#!/usr/bin/env python
"""pr_tickets.py - read every ticket a pull request names, with its criteria (ADRs 0420, 0492).

It reads the pull request through `gh`, finds the tickets it names and where (title, commit,
body), reads each one with its parent and its children, and gives each listed criterion an id
(AC-1, AC-2 ...). Everything is kept in one file in the temp folder: the criteria gate reads that
file, so it is also the proof that a ticket was opened. It only reads: nothing is changed.

  Azure DevOps   AB#812, a dev.azure.com or visualstudio.com link
  GitHub         #7, owner/repo#7, a link to an issue; a number that is a pull request, or that
                 GitHub does not know, is not a ticket

Standard library only: it runs as `python -I`. It needs `gh` signed in, and for Azure DevOps `az`
signed in or AZDO_PAT.

Usage: python -I pr_tickets.py <pull request URL | owner/repo#number> [--org <Azure DevOps organization>]
"""
import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

ADO_RESOURCE = "499b84ac-1321-427f-aa17-267ca6975798"
API = "api-version=7.0"
AC_FIELD = "Microsoft.VSTS.Common.AcceptanceCriteria"
TEXT_FIELDS = (("Description", "System.Description"), ("Repro steps", "Microsoft.VSTS.TCM.ReproSteps"))


class Unread(Exception):
    """Something could not be read; the text says why."""


# ---- the two sources ----------------------------------------------------------------------------

def tool(name, *args):
    path = shutil.which(name)
    if not path:
        raise Unread(f"{name} is not installed")
    try:
        p = subprocess.run([path, *args], capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:
        raise Unread(f"{name} gave no answer in 90 seconds") from None
    if p.returncode:
        raise Unread(f"{name}: " + " ".join(p.stderr.decode("utf-8", "replace").split())[:300])
    return p.stdout.decode("utf-8", "replace")


def gh(*args):
    return tool("gh", *args)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is the sign-in page; and the token must not follow it to another host."""

    def redirect_request(self, *_):
        return None


_auth = []


def auth():
    """The sign-in to Azure DevOps, asked for once, also when it fails."""
    if not _auth:
        try:
            _auth.append("Bearer " + tool("az", "account", "get-access-token", "--resource", ADO_RESOURCE,
                                          "--query", "accessToken", "-o", "tsv").strip())
        except Unread as e:
            pat = os.environ.get("AZDO_PAT")
            _auth.append("Basic " + base64.b64encode((":" + pat).encode()).decode() if pat else
                         Unread(f"no sign-in to Azure DevOps ({e})"))
    if isinstance(_auth[0], Unread):
        raise _auth[0]
    return _auth[0]


def ado(url):
    req = urllib.request.Request(url, headers={"Authorization": auth(), "Accept": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=60) as r:
            if r.status != 200:
                raise Unread(f"HTTP {r.status}: the sign-in was not accepted")
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise Unread(f"HTTP {e.code}" + (": the sign-in was not accepted" if e.code in (302, 401, 403) else "")) from None
    except (OSError, ValueError) as e:
        raise Unread(f"{type(e).__name__}: {e}") from None


# ---- the text of a ticket -----------------------------------------------------------------------

class _Text(HTMLParser):
    """HTML to the Markdown that criteria() reads."""
    BLOCKS = {"p", "div", "tr", "table", "ul", "ol", "blockquote", "pre", "section"}
    MARKS = {"b": "**", "strong": "**", "s": "~~", "strike": "~~", "del": "~~"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.now, self.depth, self.skip = [], "", 0, 0

    def end_line(self, always=False):
        if always or re.sub(r"^\s*-\s*$|\*\*|~~", "", self.now).strip():
            self.lines.append(self.now)
            self.now = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "br":
            self.end_line(always=True)
        elif re.fullmatch(r"h[1-6]", tag):
            self.end_line()
            self.now = "#" * int(tag[1]) + " "
        elif tag == "li":
            self.end_line()
            self.now = "  " * max(self.depth - 1, 0) + "- "
        elif tag in self.BLOCKS:
            self.end_line()
            self.depth += tag in ("ul", "ol")
        elif tag in ("td", "th"):
            self.now += " | "
        elif tag == "img":
            self.now += f"[image: {a.get('src', '')}]"
        elif tag in self.MARKS:
            self.now += self.MARKS[tag]

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(self.skip - 1, 0)
        elif tag in self.MARKS:
            self.now += self.MARKS[tag]
        elif tag in self.BLOCKS or tag == "li" or re.fullmatch(r"h[1-6]", tag):
            self.end_line()
            if tag in ("ul", "ol"):
                self.depth = max(self.depth - 1, 0)
                if not self.depth:
                    self.lines.append("")

    def handle_data(self, data):
        if not self.skip:
            data = re.sub(r"\s+", " ", data)
            self.now += data if self.now.strip() else data.lstrip() if not self.now else data


def plain(text):
    """The text of a field: HTML is turned into Markdown, Markdown stays as it is."""
    text = str(text or "").replace("\r\n", "\n")
    if not re.search(r"(?i)</?(div|p|ul|ol|li|br|h[1-6]|span|table|b|strong|img)\b[^>]*>", text):
        return html.unescape(text).replace("\xa0", " ").strip()
    p = _Text()
    p.feed(text)
    p.close()
    p.end_line()
    return "\n".join(re.sub(r"\*\*\s*\*\*|~~\s*~~", "", s).replace("\xa0", " ").rstrip() for s in p.lines).strip()


# ---- the criteria -------------------------------------------------------------------------------

WANTED = r"(?:the\s+)?(?:acceptance\s+(?:criteria|criterion|tests?)|ac|done\s+when|definition\s+of\s+done)"
OTHER = re.compile(r"(?i)(?:out\s+of\s+scope|not\s+in\s+scope|non[- ]goals?|notes?|links?|background|context|references?|"
                   r"open\s+questions?|comments?|attachments?|screenshots?)\b")
ITEM = re.compile(r"^(\s*)(?:[-*+•▪●☐☑✅]|\d{1,2}[.)]|[a-z][.)])\s+(?:\[[ xX]?\]\s*)?(\S.*)$")
OWN = re.compile(r"(?i)^[\s#*_]*AC[\s-]?(\d{1,3})\b[\s:.)*_–-]*(.*)$")
STEP = re.compile(r"(?i)^[*_]*(given|when|then|and|but)\b")


def _heading(line):
    """(level, name) of a heading; a line that is only bold is a heading of level 7."""
    if m := re.match(r"^\s{0,3}(#{1,6})\s+(.*)$", line):
        return len(m[1]), re.sub(r"^[\W\d_]+|[\W_]+$", "", m[2])
    if m := re.match(r"^\s*(\*\*|__)(?!\s)(.+?)\1\s*:?\s*$", line):
        return 7, re.sub(r"^[\W\d_]+|[\W_]+$", "", m[2])
    return None


def _items(lines):
    """The list items of a section as [text, children]; and is there any other text."""
    top, stack, prose, fence, blank, last = [], [], False, False, False, ""
    for line in lines:
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if not line.strip():
            blank = True
            continue
        own, m = OWN.match(line), ITEM.match(line)
        if own:
            node = [own[2].strip(), [], own[1]]
            top.append(node)
            stack, last = [(-1, node)], ""
        elif m:
            indent = len(m[1].expandtabs(4))
            while stack and stack[-1][0] >= indent:
                stack.pop()
            inside = OWN.match(m[2])
            node = [inside[2].strip() if inside else m[2].strip(), [], inside[1] if inside else None]
            step = STEP.match(node[0])
            word = step[1].lower() if step else ""
            if not stack:
                joins = top and last and (word in ("then", "and", "but") or word == "when" and last in ("given", "and"))
                last = word
                if joins:
                    top[-1][0] += " " + node[0]
                    stack = [(indent, top[-1])]
                    blank = False
                    continue
                top.append(node)
            else:
                stack[-1][1][1].append(node)
            stack.append((indent, node))
        elif stack and (not blank or line[0] in " \t" or stack[0][0] == -1):
            stack[-1][1][0] = (stack[-1][1][0] + " " + line.strip()).strip()
        else:
            prose, stack = True, []
        blank = False
    return top, prose


def criteria(text, whole):
    """(items, prose) of a text. whole: all of it is criteria (the field); otherwise only what
    stands under a heading such as Acceptance Criteria or Done when. prose: there are criteria
    that are not a list, so nobody can count them."""
    on, level, lines, seen = whole, 0, [], whole and bool(text.strip())
    for line in text.splitlines():
        head = None if OWN.match(line) and on else _heading(line)
        start = re.match(rf"(?i)^[\W\d_]*({WANTED})\s*(?:\([^)]*\))?[*_\s]*(:?)[*_\s]*(.*)$", line)
        if head and re.match(rf"(?i){WANTED}\b", head[1]) or not head and start and (start[2] or not start[3]):
            on, level, seen = True, head[0] if head else 7, True
            if not head and start[3]:
                lines += ["", start[3]]
            else:
                lines.append("")
            continue
        if head:
            if OTHER.match(head[1]):
                on, level = False, level or 8
            elif whole:
                on = True
            elif head[0] <= level:
                on = False
            if on:
                lines.append("")
            continue
        if on:
            lines.append(line)
    top, prose = _items(lines)
    top = [n for n in top if not re.fullmatch(r"~~.*~~", n[0])]
    own = [n[2] for n in top]
    keep = all(own) and len(set(own)) == len(own)
    def clean(t):
        return re.sub(r"^(?:[-*+]\s+)?\[[ xX]?\]\s*", "", t) or "(no text)"

    out = []
    for i, n in enumerate(top, 1):
        key = f"AC-{int(n[2]) if keep else i}"
        out.append({"id": key, "text": clean(n[0]),
                    "children": [{"id": f"{key}.{j}", "text": clean(c[0])} for j, c in enumerate(n[1], 1)]})
    return out, seen and prose and not out


def ticket_criteria(parts):
    """The criteria of a ticket from its texts, [(text, whole)]: the first text that has a list
    wins, because the criteria field and the description often hold two versions of one list.
    also: how many criteria the other texts list."""
    got = [criteria(text, whole) for text, whole in parts]
    lists = [found for found, _ in got if found]
    return {"items": lists[0] if lists else [], "prose": not lists and any(p for _, p in got),
            "also": sum(len(x) for x in lists[1:])}


# ---- the names in the pull request --------------------------------------------------------------

ADO_LINK = re.compile(r"(?i)https?://(?:dev\.azure\.com/([\w.-]+)|([\w-]+)\.visualstudio\.com)/"
                      r"[^\s)>\]\"']*?(?:_workitems/edit/|[?&]workitem=)(\d+)")
NAMES = re.compile(r"(?i)" + ADO_LINK.pattern.replace("(?i)", "") +
                   r"|(?<!\w)AB#(\d+)\b"
                   r"|https?://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)"
                   r"|(?<![\w/.-])([\w.-]+/[\w.-]+)#(\d+)\b"
                   r"|(?<![\w/#&])#([1-9]\d{0,6})\b")
CLOSES = re.compile(r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b\s*:?\s*\[?$")


def named(title, body, commits, repo):
    """{key: {places, closes, sure}} for everything in the PR that reads like a ticket."""
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    found = {}
    for place, text in [("title", title or "")] + [("commit", c) for c in commits] + [("body", body)]:
        for m in NAMES.finditer(text):
            org1, org2, link, ab, r1, n1, r2, n2, bare = m.groups()
            if link or ab:
                key = f"AB#{int(link or ab)}"
            elif bare:
                key = f"#{bare}"
            else:
                r, n = (r1, n1) if r1 else (r2, n2)
                key = f"#{n}" if r.lower() == repo.lower() else f"{r}#{n}"
            e = found.setdefault(key, {"places": set(), "closes": False, "sure": False})
            e["places"].add(place)
            e["sure"] = e["sure"] or not bare
            e["closes"] = e["closes"] or bool(CLOSES.search(text[:m.start()][-20:]))
    for key in [k for k in found if k.startswith("#") and "AB" + k in found]:   # "(#215)" beside a link to 215
        bare = found.pop(key)
        found["AB" + key]["places"] |= bare["places"]
        found["AB" + key]["closes"] = found["AB" + key]["closes"] or bare["closes"]
    return found


def orgs(text):
    return [a or b for a, b in re.findall(r"(?i)https?://(?:dev\.azure\.com/([\w-]+)|([\w-]+)\.visualstudio\.com)", text or "")]


def find_org(texts, repo):
    """The Azure DevOps organization of a bare AB# number; the first place that names one."""
    for t in texts:
        if orgs(t):
            return orgs(t)[0]
    try:
        for p in json.loads(gh("pr", "list", "-R", repo, "--state", "all", "--search", "dev.azure.com in:body",
                               "--json", "body", "--limit", "20")):
            if orgs(p.get("body")):
                return orgs(p["body"])[0]
    except (Unread, ValueError):
        pass
    for name in ("CLAUDE.md", "AGENTS.md"):
        try:
            text = gh("api", f"repos/{repo}/contents/{name}", "-H", "Accept: application/vnd.github.raw")
        except Unread:
            continue
        if orgs(text):
            return orgs(text)[0]
    return None


# ---- one ticket ---------------------------------------------------------------------------------

def ado_ticket(org, w):
    f = w.get("fields") or {}
    texts = [(name, plain(f.get(field))) for name, field in TEXT_FIELDS]
    ac = plain(f.get(AC_FIELD))
    who = (f.get("System.AssignedTo") or {}).get("displayName", "") if isinstance(f.get("System.AssignedTo"), dict) else ""
    ids = {"Reverse": [], "Forward": []}
    for r in w.get("relations") or []:
        if m := re.fullmatch(r"System\.LinkTypes\.Hierarchy-(Reverse|Forward)", str(r.get("rel"))):
            ids[m[1]].append("AB#" + r["url"].rsplit("/", 1)[1])
    return {"key": f"AB#{w['id']}", "title": f.get("System.Title", ""), "type": f.get("System.WorkItemType", ""),
            "state": f.get("System.State", ""), "assigned": who, "rev": w.get("rev"),
            "project": f.get("System.TeamProject", ""),
            "url": f"https://dev.azure.com/{org}/{f.get('System.TeamProject', '')}/_workitems/edit/{w['id']}".replace(" ", "%20"),
            "text": "\n\n".join(f"{n}:\n{t}" for n, t in [*texts, ("Acceptance Criteria", ac)] if t),
            "criteria": ticket_criteria([(ac, True)] + [(t, False) for _, t in texts]),
            "parent": (ids["Reverse"] or [None])[0], "children": ids["Forward"], "comments": []}


def read_ado(org, key):
    """The ticket and its family: [ticket, parent, child ...]."""
    base = f"https://dev.azure.com/{org}"
    t = ado_ticket(org, ado(f"{base}/_apis/wit/workitems/{key[3:]}?$expand=relations&{API}"))
    try:
        project = urllib.request.quote(t["project"])
        got = ado(f"{base}/{project}/_apis/wit/workItems/{key[3:]}/comments?api-version=7.0-preview.3")
        t["comments"] = [f"{(c.get('createdBy') or {}).get('displayName', '')}: {plain(c.get('text'))}"
                         for c in got.get("comments") or []]
    except Unread as e:
        t["comments"] = [f"(the comments could not be read: {e})"]
    family = [k[3:] for k in [t["parent"], *t["children"]] if k]
    out = [t]
    for i in range(0, len(family), 200):
        try:
            got = ado(f"{base}/_apis/wit/workitems?ids={','.join(family[i:i + 200])}&errorPolicy=omit&{API}")
            out += [ado_ticket(org, w) for w in got.get("value") or [] if w]
        except Unread as e:
            t["comments"].append(f"(parent and children could not be read: {e})")
    return out


def rows(text):
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def github_ticket(key, w):
    body = plain(w.get("body"))
    return {"key": key, "title": w.get("title", ""), "type": "Issue", "state": w.get("state", ""), "rev": w.get("updated_at"),
            "assigned": ", ".join(a.get("login", "") for a in w.get("assignees") or []), "url": w.get("html_url", ""),
            "text": body, "criteria": ticket_criteria([(body, False)] if criteria(body, False) != ([], False) or
                                                      not re.search(r"(?m)^\s*[-*]\s+\[[ xX]\]", body) else
                                                      [("\n".join(re.findall(r"(?m)^\s*[-*]\s+\[[ xX]\].*$", body)), True)]),
            "parent": None, "children": [], "comments": []}


def read_github(repo, key):
    r, n = key.split("#")
    r = r or repo
    w = json.loads(gh("api", f"repos/{r}/issues/{n}"))
    if "pull_request" in w:
        return None
    t = github_ticket(key, w)
    out = [t]

    def more(path):
        try:
            return rows(gh("api", "--paginate", f"repos/{r}/issues/{n}/{path}", "--jq", ".[]"))
        except (Unread, ValueError):
            return []

    t["comments"] = [f"{(c.get('user') or {}).get('login', '')}: {c.get('body', '')}" for c in more("comments?per_page=100")]
    kids = [github_ticket(f"{key.split('#')[0]}#{c['number']}", c) for c in more("sub_issues?per_page=100")]
    t["children"] = [k["key"] for k in kids]
    try:
        up = json.loads(gh("api", f"repos/{r}/issues/{n}/parent"))
        parent = github_ticket(f"{key.split('#')[0]}#{up['number']}", up)
        t["parent"] = parent["key"]
        kids.insert(0, parent)
    except (Unread, ValueError, KeyError):
        pass        # GitHub answers 404 when an issue has no parent
    return out + kids


# ---- all of it ----------------------------------------------------------------------------------

def has_criteria(t):
    return bool(t and (t["criteria"]["items"] or t["criteria"]["prose"]))


def read_all(repo, number, org):
    pr = json.loads(gh("pr", "view", str(number), "-R", repo, "--json", "number,title,body,url,headRefOid"))
    commits = [c["message"] for c in rows(gh("api", "--paginate", f"repos/{repo}/pulls/{number}/commits?per_page=100",
                                             "--jq", ".[] | {sha: .sha, message: .commit.message}"))]
    kept = {"pr": {"repo": repo, "number": pr["number"], "url": pr["url"], "title": pr["title"], "head": pr["headRefOid"]},
            "named": [], "tickets": {}, "ignored": []}
    names = named(pr["title"], pr["body"], commits, repo)
    if any(k.startswith("AB#") for k in names):
        org = org or find_org([pr["body"] or "", *commits], repo)
        if org:
            try:
                auth()          # once, before the threads
            except Unread:
                pass            # each ticket then says why

    def one(key):
        try:
            if not key.startswith("AB#"):
                return read_github(repo, key), ""
            if not org:
                return [], "the Azure DevOps organization is not known: run this again with --org <organization>"
            return read_ado(org, key), ""
        except (Unread, ValueError, KeyError) as e:
            return [], str(e) if isinstance(e, Unread) else f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(6) as pool:
        got = dict(zip(names, pool.map(one, names)))
    order = ("title", "commit", "body")
    for key, e in names.items():
        family, why = got[key]
        if family is None:
            kept["ignored"].append(f"{key}: a pull request")
            continue
        if not e["sure"] and not family and "404" in why:
            kept["ignored"].append(f"{key}: GitHub knows no issue with this number")
            continue
        for t in family:
            if t["key"] == key or t["key"] not in kept["tickets"]:
                kept["tickets"][t["key"]] = t
        kept["named"].append({"key": key, "places": [p for p in order if p in e["places"]], "closes": e["closes"],
                              "read": bool(family), "why": why, "source": None})
    for n in kept["named"]:
        t = kept["tickets"].get(n["key"]) if n["read"] else None
        if t:
            n["source"] = next((x["key"] for x in (t, kept["tickets"].get(t["parent"])) if has_criteria(x)), None)
    kept["named"].sort(key=lambda n: n["places"] == ["body"])
    return kept


def show(kept):
    pr = kept["pr"]
    out = [f"{pr['repo']}#{pr['number']} {pr['title']}", ""]
    if not kept["named"]:
        out.append("no ticket named: the report says so, and has no Criteria table")
    for n in kept["named"]:
        say = f"{n['key']} (named in: {', '.join(n['places'])})"
        if n["places"] == ["body"]:
            say += " - only in the body: say if this PR fixes it or only mentions it"
        else:
            say += " - this PR fixes it"
        if n["closes"]:
            say += "; the PR says it closes it"
        out.append(say)
        if not n["read"]:
            out.append(f"  could not be read: {n['why']}")
        elif not n["source"]:
            out.append("  no criteria found in it or in its parent: split the rows yourself from its text")
        else:
            c = kept["tickets"][n["source"]]["criteria"]
            if n["source"] != n["key"]:
                out.append(f"  it has no criteria of its own: those of its parent {n['source']} count")
            if c["also"]:
                out.append(f"  its description lists {c['also']} more criteria: add a row for each that is not a copy of one below")
            if c["prose"]:
                out.append("  the criteria are a paragraph: split the rows yourself")
            for i in c["items"]:
                out.append(f"  {i['id']}  {i['text']}")
                out += [f"    {x['id']}  {x['text']}" for x in i["children"]]
    out += [f"not a ticket - {x}" for x in kept["ignored"]]
    for t in kept["tickets"].values():
        out += ["", f"===== {t['key']} [{t['type']}, {t['state']}] {t['title']}", t["url"]]
        out += [f"parent: {t['parent'] or 'none'}; children: {', '.join(t['children']) or 'none'}"] if t["parent"] or t["children"] else []
        out += [t["text"] or "(no text)"]
        out += ["--- comments", *t["comments"]] if t["comments"] else []
    return "\n".join(out)


def target(text):
    m = re.search(r"github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)", text) or re.fullmatch(r"([\w.-]+/[\w.-]+)#(\d+)", text.strip())
    if not m:
        raise SystemExit("pr_tickets: give the pull request as its URL or as owner/repo#number")
    return m[1], int(m[2])


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="pr_tickets.py")
    ap.add_argument("pr")
    ap.add_argument("--org", help="the Azure DevOps organization of a bare AB# number")
    a = ap.parse_args(argv)
    repo, number = target(a.pr)
    code = 0
    try:
        kept = read_all(repo, number, a.org)
    except (Unread, ValueError, KeyError) as e:
        code, kept = 1, {"pr": {"repo": repo, "number": number, "title": ""}, "named": [], "tickets": {}, "ignored": [],
                         "error": f"the pull request could not be read: {e}"}
    kept["readAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    folder = os.path.join(tempfile.gettempdir(), "criteria-table")      # the record goes there too
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"tickets-{repo.replace('/', '-')}-{number}-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-{os.getpid()}.json")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(kept, fh, indent=1, ensure_ascii=False)
    print(f"ticket file: {path}")
    print(kept.get("error") or show(kept))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
