#!/usr/bin/env python
"""pr_tickets.py - read every ticket a pull request names, with its criteria (ADRs 0420, 0492).

It reads the pull request through `gh`, finds the tickets it names and where (title, commit, body,
the issues linked to it on GitHub), reads each one with its parent and its children, and gives each
listed criterion an id (AC-1, AC-2 ...). Everything is kept in one file in the temp folder: the
criteria gate reads that file, so it is also the proof that a ticket was opened. It only reads:
nothing is changed.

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
import itertools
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
        self.lines, self.now, self.depth, self.skip, self.pre = [], "", 0, 0, False

    def empty(self):
        return not re.sub(r"^\s*-\s*$|\*\*|~~", "", self.now).strip()

    def end_line(self, always=False):
        if always or not self.empty():
            self.lines.append(self.now)
            self.now = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "br":
            if "-" not in self.now or not self.empty():     # a bullet waits for its text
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
            self.pre = self.pre or tag == "pre"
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
            self.pre = self.pre and tag != "pre"
            if tag in ("ul", "ol"):
                self.depth = max(self.depth - 1, 0)
                if not self.depth:
                    self.lines.append("")

    def handle_data(self, data):
        if self.skip:
            return
        for i, part in enumerate(data.split("\n") if self.pre else [data]):
            if i:
                self.end_line(always=True)
            part = re.sub(r"\s+", " ", part)
            self.now += part if self.now else part.lstrip()


def plain(text, markdown=False):
    """The text of a field as Markdown. HTML is turned into it. A text known as Markdown keeps its
    lines, also with a tag in it: GitHub writes a pasted picture as <img>."""
    text = str(text or "").replace("\r\n", "\n")
    if markdown:
        for tag, instead in ((r"(?s)<!--.*?-->", ""), (r"(?i)<br\s*/?>", " "),
                             (r"(?i)<img\b[^>]*?\bsrc=[\"']([^\"']*)[\"'][^>]*>", r"[image: \1]")):
            text = re.sub(tag, instead, text)
    if markdown or not re.search(r"(?i)</?(div|p|ul|ol|li|br|h[1-6]|span|table|b|strong|img|pre)\b[^>]*>", text):
        return html.unescape(text).replace("\xa0", " ").strip()
    p = _Text()
    p.feed(text)
    p.close()
    p.end_line()
    return "\n".join(re.sub(r"\*\*\s*\*\*|~~\s*~~", "", s).replace("\xa0", " ").rstrip() for s in p.lines).strip()


# ---- the criteria -------------------------------------------------------------------------------

# the names of the part of a ticket that holds its criteria: how one begins, and the whole of one
WANTED = (r"(?:the\s+)?(?:(?:functional|updated|additional|business|story|user|new|revised|main|final)\s+)*"
          r"(?:accept[ae]nce[\s-]+(?:criteri(?:a|on)|critera|tests?|conditions?|checklist)|(?:success|exit|completion|done)\s+criteria|"
          r"criteria\s+for\s+acceptance|conditions?\s+of\s+(?:satisfaction|acceptance)|done\s+(?:when|means)|"
          r"what\s+done\s+looks\s+like|definition\s+of\s+done|dod)")
WHOLE = r"(?:acceptance|criteria|(?-i:A/?Cs?|acs?))"        # ACS is a product
# the names of the other parts, in the same two ways: a feature can be called Comments
NOT = (r"(?:(?:out\s+of|not\s+in)\s+scope|non[- ]goals?|notes?|background|context|open\s+questions?|assumptions?|dependenc(?:y|ies)|"
       r"risks?|actual|(?:technical|implementation|design|release|dev(?:eloper)?)\s+(?:notes?|details?)|"
       r"(?:how|steps)\s+to\s+(?:test|reproduce)|(?:test|repro)\s+(?:steps?|data|plan))")
NAME = r"(?:links?|references?|comments?|attachments?|screenshots?|mock-?ups?|questions?|tasks?|examples?|files?|api|estimates?|priority)"
OTHER = re.compile(rf"(?i)(?:{NOT}\b|{NAME}$)")
LABEL = re.compile(rf"(?i)^[\s*_]*((?:{NOT}|{NAME}|depends\s+on|related|figma|designs?)\b[^:]{{0,25}}):[\s*_]*(.*)$")
ITEM = re.compile(r"^(\s*)(?:[-*+\u2022\u00b7\u25aa\u25cf\u2013\u2610\u2611\u2705\u2714\u2713]|\d{1,2}[.)]|[a-z][.)])\s+(?:\[[ xX]?\]\s*)?(\S.*)$")
OWN = re.compile(r"(?i)^[\s#*_]*AC[\s-]?(\d{1,3}(?:\.\d{1,2})?)\b[\s:.)*_\u2013-]*(.*)$")
NUMBERED = re.compile(r"(?i)^[\s#*_-]*AC[\s-]?(\d{1,3}(?:\.\d{1,2})?)\s*(?:[:.)\u2013-]|\*\*|__)[\s*_]*\S")
STEP = re.compile(r"(?i)^[*_]*(given|when|then|and|but)\b")
EMPTY = re.compile(r"(?i)(?:n ?a|none|nil|tb[dc]|no response)?")
POINTER = re.compile(r"(?i)[\W_]*(?:see|as\s+(?:per|in)|same\s+as(?:\s+in)?|per|refer\s+to)\s+"
                     r"(?:the\s+)?(?:parent|user\s+story|story|feature|description)\b[^,;:]{0,60}")


def _names(begins, whole):
    """How that part begins: (the name of a heading, a line that ends with a colon or goes on after one)."""
    return (re.compile(rf"(?i)(?:{begins}\b|{whole}\W*(?:\(.*)?$)"),
            re.compile(rf"(?i)^[\W\d_]*(?:{begins}|{whole})\s*(?:\([^)]*\))?[*_\s]*(:?)[*_\s]*(.*)$"))


CRITERIA = _names(WANTED, WHOLE)
EXPECTED = _names(r"expected\s+(?:results?|behaviou?rs?|outcomes?)", "expected")


def _heading(line):
    """(level, name) of a heading; a line that is only bold is a heading of level 7."""
    if m := re.match(r"^\s{0,3}(#{1,6})\s+(.*)$", line):
        return len(m[1]), re.sub(r"^[\W\d_]+|[\W_]+$", "", m[2])
    if m := re.match(r"^\s*(\*\*|__)(?!\s)(.+?)\1\s*:?\s*$", line):
        return 7, re.sub(r"^[\W\d_]+|[\W_]+$", "", m[2])
    return None


def _indent(item):
    return len(item[1].expandtabs(4))


def _section(text, whole, names):
    """The lines that hold criteria, and by name every part beside them that is left out."""
    on, level, hidden, edge, empty, lines, left, part, numbers = whole, 0, 0, None, True, [], [], "", set()
    here = before = ""      # the last heading or label, and the line before this one
    for line in text.splitlines():
        item, empty = ITEM.match(line), empty and not "".join(lines[-1:]).strip()
        if edge is not None and item and _indent(item) <= edge:
            on, edge = whole, None          # "- Done when: x" ends where its own list item ends
        head = None if on and OWN.match(line) else _heading(line)
        start = None if on and item else names[1].match(line)
        label = None if head or item or line[:2].isspace() else LABEL.match(line)       # indented: a list item goes on
        own = NUMBERED.match(line)
        here = head[1] if head else label[1] if label and not label[2] else here
        # "AC1: x" needs no heading. In a part such as a test plan it only names a criterion. The part of a
        # label has no end, so there the next number goes on, or the first one after a blank line
        apart = own and (hidden or not on) and own[1] not in numbers
        goes_on = numbers or empty and (not hidden or not part and not before.strip())
        counts = apart and goes_on and (not hidden or hidden == 8 and not item)
        if head and names[0].match(head[1]) or not head and start and (start[1] or not start[2]):
            on, level, hidden = True, 0 if whole else head[0] if head else 7, 0
            edge = _indent(item) if item and not head else None
            lines += ["", ("- " if item else "") + start[2]] if not head and start[2] else [""]
        elif counts:
            on, level, hidden = True, 0 if whole else head[0] if head else 8, 0
            numbers.add(own[1])
            lines += ["", line]
        elif head and head[0] <= level and (head[0] < 7 or not empty):
            if level > 6:       # a bold heading has no level: this is the next part of the ticket, or a group of the criteria
                left.append(head[1])
            on, hidden = False, head[0] if OTHER.match(head[1]) else 0
        elif head and OTHER.match(head[1]) and not (hidden and head[0] > hidden):
            hidden, part = head[0], head[1]
        elif head and not (hidden and head[0] > hidden):
            hidden = 0
            lines.append("")
        elif on and not hidden and label and label[2]:      # "Depends on: #3" is left out alone
            left.append(re.sub(r"[*_\s]+", " ", line).strip())
        elif label and not label[2]:
            hidden, part = (hidden, part) if 0 < hidden < 8 else (8, label[1])
        elif hidden == 8 and re.match(r"^\s*\w[^:]{1,60}:\s*$", line):
            hidden = 0
        elif on and not hidden:
            if own:
                numbers.add(own[1])
            lines.append(line)
        elif part and line.strip():
            left += [part] if on else []
            part = ""
        if apart and not counts and here not in left:
            left.append(here or line.strip())
        before = line
    return lines, left


def _items(lines):
    """The list as [text, children, own number], and the lines that are in no item of it."""
    top, stack, rest, fence, example, blank, steps = [], [], [], False, False, False, set()
    for line in lines:
        if fence or "```" in line:
            if not fence:
                example = bool(stack) and (not blank or line[0] in " \t")
            if not example:
                rest, stack = [*rest, line], []
            fence, blank = fence ^ bool(line.count("```") % 2), False
            continue
        if not line.strip():
            blank = True
            continue
        own, m = OWN.match(line), ITEM.match(line)
        if own:
            node = [own[2].strip(), [], own[1]]
            top.append(node)
            stack, steps = [(-1, node)], set()
        elif m:
            indent, inside = _indent(m), OWN.match(m[2])
            while stack and (stack[-1][0] >= indent or stack[-1][0] < 0 and inside and "." not in inside[1]):
                stack.pop()         # "- AC2: x" does not belong to the line "AC1: y" above it; "- AC1.1: x" does
            node = [inside[2].strip() if inside else m[2].strip(), [], inside[1] if inside else None]
            step = STEP.match(node[0])
            word = step[1].lower() if step else ""
            if not stack:
                if steps and (word in ("then", "and", "but") or word == "when" and not steps & {"when", "then"}):
                    steps.add(word)         # the steps of one scenario are one criterion
                    top[-1][0] += " " + node[0]
                    stack, blank = [(indent, top[-1])], False
                    continue
                steps = {word} - {""}
                top.append(node)
            else:
                stack[-1][1][1].append(node)
            stack.append((indent, node))
        elif stack and (not blank or line[0] in " \t" or stack[0][0] == -1):
            stack[-1][1][0] = (stack[-1][1][0] + " " + line.strip()).strip()
        else:
            rest, stack = [*rest, line], []
        blank = False
    return top, rest


def _clean(text):
    text = re.sub(r"^(?:[-*+]\s+)?\[[ xX]?\]\s*", "", text)
    return text.replace("**", "", 1) if text.count("**") % 2 else text


def _empty(text):
    """Nothing, or a word that says so: N/A, TBD, _No response_."""
    return bool(EMPTY.fullmatch(" ".join(re.findall(r"[^\W_]+", text))))


def _whole(node):
    """The text of a list item with all that stands below it."""
    below = "; ".join(_whole(n) for n in node[1])
    return _clean(node[0]) + (f": {below}" if below else "")


def criteria(text, whole, names=CRITERIA):
    """(items, rest, left) of a text. whole: all of it is criteria (the field); otherwise only what
    stands under a heading such as Acceptance Criteria or Done when, or has its own number (AC1:).
    rest: the text there that is in no list, and left: the names of the parts that do not look like
    criteria. Nobody can count those two, so the reviewer is told of them."""
    lines, left = _section(text, whole, names)
    top, rest = _items(lines)
    top = [n for n in top if n[1] or not re.fullmatch(r"~~((?!~~).)*~~", n[0]) and not _empty(_clean(n[0]))]
    if all(not n[1] and POINTER.fullmatch(_clean(n[0])) for n in top):      # "- as per the parent story" is an empty answer
        left, top = [*left, *(_clean(n[0]) for n in top)], []
    own = [re.sub(r"^0+(?=\d)", "", n[2] or "") for n in top]
    given = [x for x in own if x]
    if len(set(given)) < len(given) or "." in "".join(given) and any(n[1] for n in top):
        own, given = [""] * len(top), []
    free = itertools.count(max([int(x.split(".")[0]) for x in given], default=0) + 1)
    out = []
    for n, number in zip(top, own):
        key = f"AC-{number or next(free)}"
        out.append({"id": key, "text": _clean(n[0]) or "(no text)",
                    "children": [{"id": f"{key}.{j}", "text": _whole(c) or "(no text)"} for j, c in enumerate(n[1], 1)]})
    rest = " ".join(" ".join(x.split()) for x in rest if re.search(r"\w", x) and not x.rstrip().endswith(":"))
    if POINTER.fullmatch(rest):         # "see the parent story": the parent's criteria count
        left, rest = [*left, rest], ""
    return out, "" if _empty(rest) else rest, left


def ticket_criteria(parts):
    """The criteria of a ticket from its texts, [(text, whole)]: the first text that has a list
    wins, because the criteria field and the description often hold two versions of one list.
    prose: there are criteria, but no list. rest, left: as in criteria(). also: the lines of the
    other lists that the first one does not have, each once."""
    got = [criteria(text, whole) for text, whole in parts]
    if not any(found or rest for found, rest, _ in got):        # a bug may only say what it expects
        got += [criteria(text, False, EXPECTED) for text, _ in parts]
    lists, rest = [found for found, _, _ in got if found], " ".join(r for _, r, _ in got if r)
    known, *more = [{" ".join(re.findall(r"\w+|[<>=\u2264\u2265%]|-(?=\d)", t)).lower(): t for i in found for t in [
        i["text"] + (": " + "; ".join(c["text"] for c in i["children"]) if i["children"] else "")]} for found in lists or [[]]]
    return {"items": lists[0] if lists else [], "prose": bool(rest) and not lists, "rest": rest[:400] if lists else "",
            "left": list(dict.fromkeys(x[:80] for _, _, left in got for x in left)),
            "also": list({k: t for x in more for k, t in x.items() if k not in known}.values())}


# ---- the names in the pull request --------------------------------------------------------------

ADO_LINK = re.compile(r"(?i)https?://(?:dev\.azure\.com/([\w.-]+)|([\w-]+)\.visualstudio\.com)/"
                      r"[^\s)>\]\"']*?(?:_workitems/edit/|[?&]workitem=)(\d+)")
NAMES = re.compile(r"(?i)" + ADO_LINK.pattern.replace("(?i)", "") +
                   r"|(?<!\w)AB#(\d+)\b"
                   r"|https?://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)"
                   r"|(?<![\w/.-])([\w.-]+/(?!AB#)[\w.-]+)#(\d+)\b"
                   r"|(?<![\w/#&])#([1-9]\d{0,6})\b")
BESIDE = re.compile(r"(?i)(?<!\w)(AB#\d+)(?:\s*(?:[,/&]|and)\s*\d{2,7}\b)+")      # "AB#812, 813": is that one too?
CLOSES = re.compile(r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b\s*:?\s*\[?$")


def named(title, body, commits, repo, linked=()):
    """{key: {places, closes, sure, org}} for everything in the PR that reads like a ticket.
    linked: the addresses of the issues that GitHub closes with it."""
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    found, texts = {}, [("title", title or ""), ("body", body)]
    for c in commits:
        first, _, rest = c.partition("\n")
        texts += [("commit", first), ("commit text", rest)]
    texts += [("linked issues", f"closes {url}") for url in linked]
    for place, text in texts:
        for m in NAMES.finditer(text):
            org1, org2, link, ab, r1, n1, r2, n2, bare = m.groups()
            if link or ab:
                key = f"AB#{int(link or ab)}"
            elif bare:
                key = f"#{bare}"
            else:
                r, n = (r1, n1) if r1 else (r2, n2)
                key = f"#{n}" if r.lower() == repo.lower() else f"{r}#{n}"
            e = found.setdefault(key, {"places": set(), "closes": False, "sure": False, "org": None})
            e["org"] = e["org"] or org1 or org2         # a link says in which organization its ticket is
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
    f, formats = w.get("fields") or {}, w.get("multilineFieldsFormat") or {}

    def text(field):
        return plain(f.get(field), str(formats.get(field)).lower() == "markdown")

    texts, ac = [(name, text(field)) for name, field in TEXT_FIELDS], text(AC_FIELD)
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
            "parent": (ids["Reverse"] or [None])[0], "children": ids["Forward"], "comments": [], "unread": ""}


def read_ado(org, key):
    """The ticket and its family: [ticket, parent, child ...]."""
    base = f"https://dev.azure.com/{org}"
    t = ado_ticket(org, ado(f"{base}/_apis/wit/workitems/{key[3:]}?$expand=relations&{API}"))
    try:
        project = urllib.request.quote(t["project"])
        got = ado(f"{base}/{project}/_apis/wit/workItems/{key[3:]}/comments?api-version=7.0-preview.3")
        t["comments"] = [f"{(c.get('createdBy') or {}).get('displayName', '')}: {plain(c.get('text'), c.get('format') == 'markdown')}"
                         for c in got.get("comments") or []]
    except Unread as e:
        t["comments"] = [f"(the comments could not be read: {e})"]
    family = [k[3:] for k in [t["parent"], *t["children"]] if k]
    out, why = [t], "it is not in the answer: deleted, or no access"
    for i in range(0, len(family), 200):
        try:
            got = ado(f"{base}/_apis/wit/workitems?ids={','.join(family[i:i + 200])}&errorPolicy=omit&{API}")
            out += [ado_ticket(org, w) for w in got.get("value") or [] if w]
        except Unread as e:
            why = str(e)
            t["comments"].append(f"(parent and children could not be read: {e})")
    if t["parent"] and t["parent"] not in [x["key"] for x in out]:
        t["unread"] = f"its parent {t['parent']} could not be read: {why}"
    return out


def rows(text):
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def issue_key(w, r, repo):
    """The key of an issue; its parent or a sub-issue may be in another repository."""
    r = "/".join(str(w.get("repository_url") or r).split("/")[-2:])
    return f"{'' if r.lower() == repo.lower() else r}#{w['number']}"


BOX = r"(?m)^[ \t]*(?:[-*+]|\d{1,2}[.)])[ \t]+\[[ xX]\][ \t]+"
# the boxes of an issue form ("I have searched ..."), and of a plan whose lines are other issues
FORM = re.compile(BOX + r"(?i:I(?:\s+have|'ve)\s+(?:searched|read|checked|verified|looked)|"
                  r"I\s+(?:agree|confirm|acknowledge|understand)|(?:https://github\.com/\S+/(?:issues|pull)/|[\w./-]*#)\d+)\b")
SHORT = re.compile(BOX + r"(\S+(?:\s+\S+)?)\s*$")       # "Bug", "CSV export": the kind of change, or a criterion


def github_ticket(key, w):
    body = plain(w.get("body"), True)
    boxes = [] if any(criteria(body, False)) else [x for x in re.findall(BOX + ".*$", body) if not FORM.match(x)]
    short = [x for x in boxes if SHORT.match(x)]
    found = ticket_criteria([("\n".join(x for x in boxes if x not in short), True) if len(boxes) > len(short) else (body, False)])
    found["left"] += [SHORT.match(x)[1] for x in short]
    return {"key": key, "title": w.get("title", ""), "type": "Issue", "state": w.get("state", ""), "rev": w.get("updated_at"),
            "assigned": ", ".join(a.get("login", "") for a in w.get("assignees") or []), "url": w.get("html_url", ""),
            "text": body, "criteria": found, "parent": None, "children": [], "comments": [], "unread": ""}


def read_github(repo, key):
    r, n = key.split("#")
    r = r or repo
    w = json.loads(gh("api", f"repos/{r}/issues/{n}"))
    if "pull_request" in w:
        return None
    t = github_ticket(key, w)
    out = [t]

    def more(path, name):
        try:
            return rows(gh("api", "--paginate", f"repos/{r}/issues/{n}/{path}", "--jq", ".[]"))
        except (Unread, ValueError) as e:
            if "404" not in str(e):
                t["comments"].append(f"({name} could not be read: {e})")
            return []

    t["comments"] += [f"{(c.get('user') or {}).get('login', '')}: {plain(c.get('body'), True)}"
                      for c in more("comments?per_page=100", "the comments")]
    kids = [github_ticket(issue_key(c, r, repo), c) for c in more("sub_issues?per_page=100", "the sub-issues")]
    t["children"] = [k["key"] for k in kids]
    try:
        up = json.loads(gh("api", f"repos/{r}/issues/{n}/parent"))
        parent = github_ticket(issue_key(up, r, repo), up)
        t["parent"] = parent["key"]
        kids.insert(0, parent)
    except (Unread, ValueError, KeyError) as e:
        if "404" not in str(e):     # that is GitHub's answer when an issue has no parent
            t["unread"] = f"its parent could not be read: {e}"
    return out + kids


# ---- all of it ----------------------------------------------------------------------------------

def always(n):
    """Named in the title or in the first line of a commit: the PR fixes it (D-067). Elsewhere it
    is often only a mention ("the same shape as #33"), so the reviewer sorts it (D-075)."""
    return "title" in n["places"] or "commit" in n["places"]


def has_criteria(t):
    return bool(t and (t["criteria"]["items"] or t["criteria"]["prose"]))


def read_all(repo, number, org):
    def view(fields):
        return json.loads(gh("pr", "view", str(number), "-R", repo, "--json", fields))

    fields, notes = "number,title,body,url,headRefOid", []
    try:
        pr = view(fields + ",closingIssuesReferences")
    except Unread as e:         # an older gh does not know the field; when it is the pull request, this fails too
        pr = view(fields)
        notes = [f"the issues that are linked to it on GitHub could not be read: {e}"]
    commits = [c["message"] for c in rows(gh("api", "--paginate", f"repos/{repo}/pulls/{number}/commits?per_page=100",
                                             "--jq", ".[] | {sha: .sha, message: .commit.message}"))]
    kept = {"pr": {"repo": repo, "number": pr["number"], "url": pr["url"], "title": pr["title"], "head": pr["headRefOid"]},
            "named": [], "tickets": {}, "ignored": [], "notes": notes}
    notes += [f"\u201c{m[0]}\u201d: only {m[1]} was read. When a number beside it is a ticket too, read it yourself and name it in the report"
              for m in {m[0]: m for t in (pr["title"], pr["body"] or "", *commits) for m in BESIDE.finditer(t)}.values()]
    names = named(pr["title"], pr["body"], commits, repo, [x["url"] for x in pr.get("closingIssuesReferences") or []])
    bare = [e for k, e in names.items() if k.startswith("AB#") and not e["org"]]
    if bare:
        org = org or find_org([pr["body"] or "", *commits], repo)
        for e in bare:
            e["org"] = org
    if any(e["org"] for e in names.values()):
        try:
            auth()          # once, before the threads
        except Unread:
            pass            # each ticket then says why

    def one(key):
        try:
            if not key.startswith("AB#"):
                return read_github(repo, key), ""
            if not names[key]["org"]:
                return [], "the Azure DevOps organization is not known: run this again with --org <organization>"
            return read_ado(names[key]["org"], key), ""
        except Exception as e:      # one ticket never stops the others
            return [], str(e) if isinstance(e, Unread) else f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(6) as pool:
        got = dict(zip(names, pool.map(one, names)))
    order = ("title", "commit", "commit text", "body", "linked issues")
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
                              "read": bool(family), "why": why, "source": None, "missing": ""})
    for n in kept["named"]:
        t = kept["tickets"].get(n["key"]) if n["read"] else None
        if t:
            n["source"] = next((x["key"] for x in (t, kept["tickets"].get(t["parent"])) if has_criteria(x)), None)
            if not n["source"] and t["parent"] not in kept["tickets"]:
                n["missing"] = t["unread"]
            if n["source"] and n["source"] != n["key"]:         # "as per the parent story" was followed
                t["criteria"]["left"] = [x for x in t["criteria"]["left"] if not POINTER.fullmatch(x)]
    kept["named"].sort(key=lambda n: not always(n))
    return kept


def show(kept):
    pr = kept["pr"]
    out = [f"{pr['repo']}#{pr['number']} {pr['title']}", ""]
    if not kept["named"]:
        out.append("no ticket named: the report says so, and has no Criteria table")
    for n in kept["named"]:
        say = f"{n['key']} (named in: {', '.join(n['places'])})"
        say += " - this PR fixes it" if always(n) else " - say if this PR fixes it or only mentions it"
        if n["closes"]:
            say += "; the PR says it closes it"
        out.append(say)
        if not n["read"]:
            out.append(f"  could not be read: {n['why']}")
        elif n["missing"]:
            out.append(f"  it has no criteria of its own, and {n['missing']}. Run this again")
        elif not n["source"]:
            out.append("  no criteria found in it or in its parent: split the rows yourself from its text")
        else:
            c = kept["tickets"][n["source"]]["criteria"]
            if n["source"] != n["key"]:
                out.append(f"  it has no criteria of its own: those of its parent {n['source']} count; add a row for each thing that its own text asks for")
            if c["also"]:
                out.append(f"  its description lists {len(c['also'])} more criteria: add a row for each that is not a copy of one below: "
                           + "; ".join(f"\u201c{x}\u201d" for x in c["also"]))
            up = kept["tickets"].get(kept["tickets"][n["source"]]["parent"])
            if c["prose"]:
                out.append("  the criteria are a paragraph: split the rows yourself")
                if up and up["criteria"]["items"]:
                    out.append(f"  its parent {up['key']} lists {len(up['criteria']['items'])} criteria: they count too when this text points there")
            for i in c["items"]:
                out.append(f"  {i['id']}  {i['text']}")
                out += [f"    {x['id']}  {x['text']}" for x in i["children"]]
            if c["rest"]:
                out.append(f"  not in the list, so nobody counts it: \"{c['rest'][:300]}{chr(8230) if len(c['rest']) > 300 else ''}\" - add a row for each criterion in it")
        left = [x for k in dict.fromkeys((n["key"], n["source"])) if k in kept["tickets"] for x in kept["tickets"][k]["criteria"]["left"]]
        if left:
            out.append("  left out of the count: " + ", ".join(f"\u201c{x}\u201d" for x in left) + " - add a row for each criterion that stands there")
    out += [f"not a ticket - {x}" for x in kept["ignored"]] + (kept.get("notes") or [])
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
    print(f"ticket file: {path.replace(os.sep, '/')}")     # it is copied into the JSON of the rows, where a backslash is an escape
    print(kept.get("error") or show(kept))
    print("--- end ---")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
