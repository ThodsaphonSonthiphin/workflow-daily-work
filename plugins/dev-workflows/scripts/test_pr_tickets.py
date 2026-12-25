"""Tests of pr_tickets.py, the one script that reads the tickets a pull request names
(ADRs 0420, 0491, 0492, D-067, D-071). No network: gh and the tracker are replaced."""
import importlib.util, json, pathlib

import pytest

SCRIPT = pathlib.Path(__file__).with_name("pr_tickets.py")
spec = importlib.util.spec_from_file_location("pr_tickets", SCRIPT)
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

LINK = "https://dev.azure.com/contoso/Shop/_workitems/edit/"


def items(text, whole=False):
    found, prose = pt.criteria(text, whole)
    return [(i["id"], i["text"]) for i in found], prose


# ---- the criteria in a ticket's text

def test_a_done_when_list_in_a_markdown_description():
    text = "Intro\n- not a criterion\n\n### Done when\n- [ ] the seed runs twice\n- [x] the log names the table\n\n### Notes\n- a note"
    assert items(text) == ([("AC-1", "the seed runs twice"), ("AC-2", "the log names the table")], False)


def test_html_becomes_the_same_list():
    html = "<div><b>Acceptance Criteria:</b><br></div><ol><li><div>both days&nbsp;count</div></li><li>an empty range is refused<ul><li>with a message</li></ul></li></ol>"
    found, prose = pt.criteria(pt.plain(html), False)
    assert [(i["id"], i["text"]) for i in found] == [("AC-1", "both days count"), ("AC-2", "an empty range is refused")]
    assert found[1]["children"] == [{"id": "AC-2.1", "text": "with a message"}] and not prose


@pytest.mark.parametrize("text", ["1. one\n2) two", "- one\n\n- two", "* one\n* two", "<ul><li>one</li><li>two</li></ul>",
                                  "AC1: one\nAC2: two", "**AC-1** one\n\n**AC-2** two", "<div>AC 1 - one</div><div>AC 2 - two</div>"])
def test_the_whole_criteria_field_in_its_forms(text):
    assert items(pt.plain(text), True) == ([("AC-1", "one"), ("AC-2", "two")], False)


def test_the_tickets_own_numbers_are_kept():
    assert items("AC2: two\nAC3: three", True)[0] == [("AC-2", "two"), ("AC-3", "three")]


def test_lines_of_an_own_number_belong_to_it():
    found, _ = pt.criteria("AC1: Filter\n- by day\n- by state\n\nAC2: Sort", True)
    assert [i["text"] for i in found] == ["Filter", "Sort"] and len(found[0]["children"]) == 2


def test_given_when_then_is_one_criterion():
    text = "- Given an order\n- When it is paid\n- Then the mail goes out\n- And the row is closed\n- Given no order\n- Then nothing goes out"
    assert [t for _, t in items(text, True)[0]] == [
        "Given an order When it is paid Then the mail goes out And the row is closed", "Given no order Then nothing goes out"]
    assert len(items("- When a, b\n- When c, d", True)[0]) == 2


def test_a_paragraph_is_named_as_not_countable():
    assert items("The page loads and the list is sorted.", True) == ([], True)
    assert items("**Done when:** the flow is on.", False) == ([], True)
    assert items("Just a story.", False) == ([], False)


def test_what_is_not_a_criterion_is_left_out():
    text = "## Acceptance criteria\n### Filter\n- a\n### Sort\n- b\n**Out of scope**\n- c\n## Links\n- d"
    assert [t for _, t in items(text)[0]] == ["a", "b"]
    assert [t for _, t in items("- a\n- ~~b~~\n```\n- c\n```\n**Notes**\n- d", True)[0]] == ["a"]


def test_a_wrapped_line_stays_with_its_criterion():
    assert items("- one\n  goes on\n- two\n\nA closing remark.", True)[0] == [("AC-1", "one goes on"), ("AC-2", "two")]


# ---- the names in a pull request

def names(title="", body="", commits=()):
    return {k: sorted(v["places"]) for k, v in pt.named(title, body, commits, "contoso/shop").items()}


def test_every_way_to_name_a_ticket_and_its_place():
    got = names("feat: filter (AB#812)", f"Work item: {LINK}815\nsee #7, other/repo#9 and https://github.com/contoso/shop/issues/8",
                ["AB#813 seed", "ab#812 again"])
    assert got == {"AB#812": ["commit", "title"], "AB#813": ["commit"], "AB#815": ["body"],
                   "#7": ["body"], "other/repo#9": ["body"], "#8": ["body"]}


def test_a_bare_number_that_the_pr_links_in_azure_devops_is_that_ticket():
    assert names("lint rules (#215)", LINK + "215") == {"AB#215": ["body", "title"]}


def test_what_only_looks_like_a_ticket():
    assert names("", "colour `#007a53`, &#39;x&#39;, page#12, <!-- AB#1 -->") == {}


def test_closing_words_are_kept():
    n = pt.named("", "Closes #7. Part of AB#812", [], "contoso/shop")
    assert n["#7"]["closes"] and not n["AB#812"]["closes"]


# ---- reading

class World:
    def __init__(self, pr, commits=(), issues=None, work=None, bodies="", files=None):
        self.pr, self.commits, self.issues, self.work = pr, commits, issues or {}, work or {}
        self.bodies, self.files, self.asked = bodies, files or {}, []

    def gh(self, *a):
        a = list(a)
        if a[:2] == ["pr", "view"]:
            if self.pr is None:
                raise pt.Unread("gh: HTTP 404")
            return json.dumps({"number": 14, "url": "https://github.com/contoso/shop/pull/14", "headRefOid": "abc", "title": "", "body": "", **self.pr})
        if a[:2] == ["pr", "list"]:
            return json.dumps([{"body": self.bodies}])
        path = next(x for x in a if x.startswith("repos/"))
        if "/pulls/" in path:
            return "\n".join(json.dumps({"sha": "s", "message": m}) for m in self.commits)
        if "/contents/" in path:
            if path.rsplit("/", 1)[1] in self.files:
                return self.files[path.rsplit("/", 1)[1]]
            raise pt.Unread("HTTP 404")
        n = path.split("/issues/")[1]
        if n in self.issues:
            v = self.issues[n]
            return "\n".join(json.dumps(x) for x in v) if isinstance(v, list) else json.dumps(v)
        raise pt.Unread("gh: Not Found (HTTP 404)")

    def ado(self, url):
        self.asked.append(url)
        if "/comments" in url:
            return {"comments": []}
        if "ids=" in url:
            ids = url.split("ids=")[1].split("&")[0].split(",")
            return {"value": [self.work[i] for i in ids if i in self.work]}
        n = url.split("/workitems/")[1].split("?")[0]
        if n not in self.work:
            raise pt.Unread("HTTP 404")
        if isinstance(self.work[n], Exception):
            raise self.work[n]
        return self.work[n]


def item(n, title="t", ac="", desc="", parent=None, children=(), **fields):
    rel = [("Reverse", parent)] if parent else []
    rel += [("Forward", c) for c in children]
    return {"id": n, "rev": 3, "fields": {"System.Title": title, "System.State": "Active", "System.WorkItemType": "Task",
                                          "System.TeamProject": "Shop", "System.Description": desc,
                                          "Microsoft.VSTS.Common.AcceptanceCriteria": ac, **fields},
            "relations": [{"rel": f"System.LinkTypes.Hierarchy-{r}", "url": f"https://dev.azure.com/contoso/_apis/wit/workItems/{i}"} for r, i in rel]}


def read(monkeypatch, tmp_path, world, *more):
    monkeypatch.setattr(pt, "gh", world.gh)
    monkeypatch.setattr(pt, "ado", world.ado)
    monkeypatch.setattr(pt, "auth", lambda: "Bearer x")
    monkeypatch.setattr(pt.tempfile, "gettempdir", lambda: str(tmp_path))
    out = []
    monkeypatch.setattr("builtins.print", lambda *a, **k: out.append(" ".join(map(str, a))))
    code = pt.main(["https://github.com/contoso/shop/pull/14", *more])
    assert out[0].startswith("ticket file: ")       # first: a long output is cut at its end
    return code, json.loads(pathlib.Path(out[0][13:]).read_text(encoding="utf-8")), "\n".join(out)


def test_a_ticket_is_read_with_its_family_and_kept(monkeypatch, tmp_path):
    w = World({"title": "seed (AB#812)", "body": LINK + "815"},
              work={"812": item(812, "Seed", ac="<ul><li>runs twice</li></ul>", parent=800, children=[820]),
                    "815": item(815, "Export"), "800": item(800, "Shop data", ac="- wide"), "820": item(820, "Child", desc="the child's text")})
    code, kept, out = read(monkeypatch, tmp_path, w)
    assert code == 0 and [n["key"] for n in kept["named"]] == ["AB#812", "AB#815"]
    assert kept["tickets"]["AB#812"]["criteria"]["items"][0]["text"] == "runs twice"
    assert kept["named"][0]["source"] == "AB#812" and kept["pr"]["repo"] == "contoso/shop" and kept["readAt"]
    for words in ("AC-1", "runs twice", "the child's text", "Shop data", "only in the body"):
        assert words in out


def test_the_parents_criteria_stand_in_for_a_ticket_without_any(monkeypatch, tmp_path):
    w = World({"title": "AB#812"}, work={"812": item(812, parent=800), "800": item(800, ac="- wide")}, bodies=LINK + "1")
    _, kept, _ = read(monkeypatch, tmp_path, w)
    assert kept["named"][0]["source"] == "AB#800"


def test_a_ticket_that_cannot_be_read_is_kept_with_the_reason(monkeypatch, tmp_path):
    w = World({"title": "AB#812 and AB#813", "body": LINK + "812"}, work={"812": pt.Unread("HTTP 401"), "813": item(813, ac="- a")})
    code, kept, out = read(monkeypatch, tmp_path, w)
    by = {n["key"]: n for n in kept["named"]}
    assert code == 0 and by["AB#812"]["why"] == "HTTP 401" and not by["AB#812"]["read"] and by["AB#813"]["read"]
    assert "could not be read" in out


def test_the_organisation_of_a_bare_number(monkeypatch, tmp_path):
    work = {"812": item(812, ac="- a")}
    for w, more in ((World({"title": "AB#812"}, work=work, bodies=LINK + "1"), ()),
                    (World({"title": "AB#812"}, work=work, files={"AGENTS.md": "board: https://dev.azure.com/contoso/Shop"}), ()),
                    (World({"title": "AB#812"}, work=work), ("--org", "contoso"))):
        _, kept, _ = read(monkeypatch, tmp_path, w, *more)
        assert kept["named"][0]["read"] and "dev.azure.com/contoso/" in w.asked[0]
    _, kept, out = read(monkeypatch, tmp_path, World({"title": "AB#812"}, work=work))
    assert not kept["named"][0]["read"] and "--org" in out


def test_a_pull_request_or_an_unknown_number_is_not_a_ticket(monkeypatch, tmp_path):
    w = World({"title": "x (#64)", "body": "after #65, fixes #7"},
              issues={"64": {"number": 64, "title": "p", "pull_request": {}},
                      "7": {"number": 7, "title": "Export", "state": "open", "body": "## Acceptance criteria\n- [ ] a file", "html_url": "u"},
                      "7/comments?per_page=100": [{"body": "also csv", "user": {"login": "dana"}}]})
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert [n["key"] for n in kept["named"]] == ["#7"] and len(kept["ignored"]) == 2
    assert kept["tickets"]["#7"]["criteria"]["items"][0]["text"] == "a file" and "also csv" in out


def test_no_ticket_and_no_pull_request(monkeypatch, tmp_path):
    code, kept, out = read(monkeypatch, tmp_path, World({"title": "tidy"}))
    assert code == 0 and kept["named"] == [] and "no ticket named" in out
    code, kept, _ = read(monkeypatch, tmp_path, World(None))
    assert code == 1 and "404" in kept["error"]


def test_a_sign_in_page_is_not_a_ticket_and_the_token_is_not_sent_on():
    assert pt.NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere") is None


def test_a_failed_sign_in_is_asked_for_once(monkeypatch):
    asked = []

    def tool(name, *a):
        asked.append(name)
        raise pt.Unread("az: Please run az login")

    monkeypatch.setattr(pt, "tool", tool)
    monkeypatch.setattr(pt, "_auth", [])
    monkeypatch.delenv("AZDO_PAT", raising=False)
    for _ in range(2):
        with pytest.raises(pt.Unread, match="az login"):
            pt.auth()
    assert asked == ["az"]


# ---- seen in real tickets, 2026-12-25

def test_a_checkbox_typed_inside_an_html_list_is_not_part_of_the_text():
    assert items(pt.plain("<ul><li>- [ ] one</li><li>[x] two</li></ul>"), True)[0] == [("AC-1", "one"), ("AC-2", "two")]


def test_escaped_characters_in_markdown_are_read():
    assert pt.plain("- the &quot;Case&quot; row") == '- the "Case" row'


def test_the_criteria_field_wins_and_the_other_list_is_named():
    c = pt.ticket_criteria([("- opens the rail", True), ("## Acceptance criteria\n- the rail opens\n- b", False)])
    assert [i["text"] for i in c["items"]] == ["opens the rail"] and c["also"] == 2
    assert pt.ticket_criteria([("", True), ("Done when:\n- b", False)]) == {
        "items": [{"id": "AC-1", "text": "b", "children": []}], "prose": False, "also": 0}
