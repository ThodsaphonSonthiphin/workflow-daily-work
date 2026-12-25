"""Tests of pr_tickets.py, the one script that reads the tickets a pull request names
(ADRs 0420, 0491, 0492, D-067, D-071). No network: gh and the tracker are replaced."""
import importlib.util, itertools, json, pathlib

import pytest

SCRIPT = pathlib.Path(__file__).with_name("pr_tickets.py")
spec = importlib.util.spec_from_file_location("pr_tickets", SCRIPT)
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

LINK = "https://dev.azure.com/contoso/Shop/_workitems/edit/"


def items(text, whole=False):
    found, rest, _ = pt.criteria(text, whole)
    return [(i["id"], i["text"]) for i in found], bool(rest) and not found


def texts(text, whole=False):
    return [t for _, t in items(text, whole)[0]]


def left(text, whole=False):
    """What the reviewer is told that nobody counts."""
    return pt.criteria(text, whole)[2]


# ---- the criteria in a ticket's text

def test_a_done_when_list_in_a_markdown_description():
    text = "Intro\n- not a criterion\n\n### Done when\n- [ ] the seed runs twice\n- [x] the log names the table\n\n### Notes\n- a note"
    assert items(text) == ([("AC-1", "the seed runs twice"), ("AC-2", "the log names the table")], False)


def test_html_becomes_the_same_list():
    html = "<div><b>Acceptance Criteria:</b><br></div><ol><li><div>both days&nbsp;count</div></li><li>an empty range is refused<ul><li>with a message</li></ul></li></ol>"
    found, rest, _ = pt.criteria(pt.plain(html), False)
    assert [(i["id"], i["text"]) for i in found] == [("AC-1", "both days count"), ("AC-2", "an empty range is refused")]
    assert found[1]["children"] == [{"id": "AC-2.1", "text": "with a message"}] and not rest


@pytest.mark.parametrize("text", ["1. one\n2) two", "- one\n\n- two", "* one\n* two", "<ul><li>one</li><li>two</li></ul>",
                                  "AC1: one\nAC2: two", "**AC-1** one\n\n**AC-2** two", "<div>AC 1 - one</div><div>AC 2 - two</div>"])
def test_the_whole_criteria_field_in_its_forms(text):
    assert items(pt.plain(text), True) == ([("AC-1", "one"), ("AC-2", "two")], False)


def test_the_tickets_own_numbers_are_kept():
    assert items("AC2: two\nAC3: three", True)[0] == [("AC-2", "two"), ("AC-3", "three")]


def test_lines_of_an_own_number_belong_to_it():
    found, *_ = pt.criteria("AC1: Filter\n- by day\n- by state\n\nAC2: Sort", True)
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


def test_done_when_inside_a_list_ends_with_its_own_item():
    assert items("- build it\n- Done when: x is seen\n- ship it") == ([("AC-1", "x is seen")], False)
    assert [t for _, t in items("1. Build\n2. **Done when:**\n   - a\n   - b\n3. Ship")[0]] == ["a", "b"]


@pytest.mark.parametrize("text", [
    "## Acceptance criteria\n- one\n\nThe export must also work offline.\n",
    "## Acceptance criteria\n- one\n\n| # | Criterion |\n|---|---|\n| 1 | also offline |",
    "## Acceptance criteria\n- one\n\n```gherkin\nGiven no network\nThen it is also offline\n```"])
def test_what_stands_beside_the_list_is_never_lost(text):
    """Nobody can count it, so it is shown: the reviewer adds the rows."""
    found, rest, _ = pt.criteria(text, False)
    assert [i["text"] for i in found] == ["one"] and "also" in rest and "offline" in rest


def test_a_scenario_in_a_code_block_is_not_nothing():
    text = "## Acceptance criteria\n\n```gherkin\nScenario: last day\n  Given an order\n  Then it is listed\n```"
    assert items(text) == ([], True)


def test_an_example_in_a_code_block_belongs_to_its_criterion():
    text = "## Acceptance criteria\n- [ ] prints this\n  ```json\n  {\"a\": 1}\n  ```\n- [ ] one line\n```{\"a\": 1}```\n- [ ] refuses"
    assert pt.criteria(text, False)[1] == "" and texts(text) == ["prints this", "one line", "refuses"]


@pytest.mark.parametrize("head", [
    "## ACs", "## AC (3 Dec)", "A/C:", "## DoD", "**User acceptance criteria**", "### Success criteria:", "Definition of done:", "## Acceptance",
    "## Functional acceptance criteria", "**Updated Acceptance Criteria:**", "## Acceptance-criteria", "## Acceptence Critera", "## Criteria",
    "## Conditions of satisfaction", "## Criteria for acceptance", "## Acceptance checklist", "## Exit criteria", "Done means:", "## What done looks like"])
def test_other_names_of_the_heading(head):
    assert texts(f"Intro\n\n{head}\n- one\n- two") == ["one", "two"]


@pytest.mark.parametrize("text", ["## ACS call flow\n- a call comes in", "ACS\n- a call comes in", "## AC adapter\n- 230 V",
                                  "Names:\n- ACS: Azure Communication Services", "## Acceptance of payments\n- by card"])
def test_a_name_that_only_begins_like_the_heading(text):
    """ACS is a product: a wrong list here would also push the parent's criteria out."""
    assert items(text) == ([], False)


def test_criteria_with_their_own_numbers_need_no_heading():
    text = "Seed the table.\n\nAC1: runs twice\nAC2: the log names it\n\n## Design\n- a"
    assert items(text) == ([("AC-1", "runs twice"), ("AC-2", "the log names it")], False)
    assert items("### AC1: Filter\nby day\n### AC2: Sort\n### Design\n- a")[0] == [("AC-1", "Filter by day"), ("AC-2", "Sort")]
    assert items("AC-3 is not part of this.")[0] == []
    assert items("AC1.1: days\nAC1.2: states", True)[0] == [("AC-1.1", "days"), ("AC-1.2", "states")]


def test_a_part_that_is_not_criteria_ends_where_the_next_part_begins():
    text = "## Acceptance criteria\n### List\n- a\n### Comments\n- b\n### Sorting\n- c\n## Design\n- d"
    assert texts(text) == ["a", "c"]
    assert texts("Acceptance criteria:\n- a\n\nOut of scope:\n- b\n\nNotes:\n- c") == ["a"]
    assert texts("Acceptance criteria:\n- a\n\nNotes:\n- b\n\nExport:\n- c") == ["a", "c"]
    found, rest, _ = pt.criteria("- a\n**Out of scope:** the export\n**Depends on:** #3", True)
    assert len(found) == 1 and rest == ""


@pytest.mark.parametrize("name", ["Technical details", "Assumptions", "Dependencies", "How to test", "Test data", "Implementation notes", "Risks", "Mockups"])
def test_a_part_with_a_usual_name_is_not_counted(name):
    for text in (f"## Acceptance criteria\n- a\n\n{name}:\n- x", f"- a\n\n**{name}**\n- x", f"- a\n### {name}\n- x"):
        assert texts(text, whole=text[0] == "-") == ["a"] and left(text, whole=text[0] == "-") == [name]


def test_every_part_that_is_left_out_is_named():
    """A feature can be called Comments, so nothing is left out in silence."""
    assert left("## Acceptance criteria\n### List\n- a\n### Comments\n- b\n### Attachments\n- c\n### Links\n\n### Sort\n- d\n## Notes\n- e") == ["Comments", "Attachments"]
    assert texts("## Acceptance criteria\n### Comments panel\n- a") == ["a"]
    assert left(pt.plain("<ul><li>a</li></ul><div>Screenshots:</div><img src='x'><div><br></div><ul><li>b</li></ul>"), True) == ["Screenshots"]
    assert left("- a\n\nLinks: both days count\n**Comments:** newest first", True) == ["Links: both days count", "Comments: newest first"]
    assert left("- a\n- b", True) == [] and left("Notes:\n- x\n\nDone when:\n- a") == []
    inside = "## Acceptance criteria\n- a\n### Comments\n- x\n\nNotes:\n- y\n\nExport:\n- z\n### Sort\n- b"
    assert texts(inside) == ["a", "b"] and left(inside) == ["Comments"]         # a label does not end the part that it stands in


def test_groups_in_bold_below_a_bold_heading():
    """A bold line can be a group of the criteria or the next part of the ticket; nobody can tell."""
    assert texts("**Acceptance criteria**\n\n**List**\n- a\n") == ["a"]        # nothing between them: a group
    text = "**Acceptance criteria**\n- a\n\n**Errors**\n- b\n- c\n\n**Out of scope**\n- d"
    assert texts(text) == ["a"] and left(text) == ["Errors", "Out of scope"]


@pytest.mark.parametrize("top", ["## Acceptance criteria", "**Acceptance criteria**", "Acceptance criteria:"])
def test_no_part_below_the_heading_is_lost_in_silence(top):
    """The rule of D-079, on every pair of parts: a line is counted, or the part that it stands in is named."""
    styles, names = {"### {}": 3, "**{}**": 7, "**{}:**": 7, "{}:": 8}, ("Filter", "Comments", "Notes", "Actual hours", "Context menu", "Out of scope")
    for (s1, l1), (s2, l2), n1, n2 in itertools.product(styles.items(), styles.items(), names, names):
        text = f"{top}\n- first\n\n{s1.format(n1)}\n- second\n\n{s2.format(n2)}\n- third\n\n## Design\n- no criterion"
        got, named = texts(text), left(text)
        assert "first" in got and "no criterion" not in got, text
        assert "second" in got or n1 in named, text
        assert "third" in got or n2 in named or n1 in named and l2 > l1, text       # it stands inside the first part


def test_the_heading_of_a_template_that_was_left_empty():
    text = "**Acceptance criteria**\n\n## Design\n- the table dbo.Orders\n\n## Links\n- the wiki"
    assert texts(text) == [] and left(text) == ["Design", "Links"]
    assert texts("**Acceptance criteria**\n\n### Filter\n- a") == [] and left("**Acceptance criteria**\n\n### Filter\n- a") == ["Filter"]


def test_a_line_with_its_own_number_counts_wherever_it_stands():
    assert items("## Filter\nAC1: days\n\n## Export\nAC2: a header\n### AC3: states\n## Design\n- x")[0] == [
        ("AC-1", "days"), ("AC-2", "a header"), ("AC-3", "states")]
    assert items("AC1: days\n\nNotes:\n- x\n\nAC2: states")[0] == [("AC-1", "days"), ("AC-2", "states")]
    field, _, named = pt.criteria("AC1: days\n\nNotes:\n- x\n\nAC2: states\n\n**Sort**\n- b", True)       # the field has no end
    assert [(i["id"], len(i["children"])) for i in field] == [("AC-1", 0), ("AC-2", 1)] and named == ["Notes"]
    again = pt.criteria("AC1: days\nAC2: states\n\n## Test plan\n- AC1: open the page", False)       # the same one again
    assert [(i["text"], i["children"]) for i in again[0]] == [("days", []), ("states", [])] and again[2] == ["Test plan"]
    assert items("AC1: days\n\n## Export\n- AC2: a header\n- AC3: states")[0] == [("AC-1", "days"), ("AC-2", "a header"), ("AC-3", "states")]
    assert len(pt.criteria("AC1: Filter\n- AC1.1: days\n- AC1.2: states", True)[0]) == 1
    assert texts("## Acceptance criteria\n- days\n\n## Test plan\n- AC1: open the page") == ["days"]


def test_an_own_number_in_a_part_about_something_else_is_no_criterion():
    """A test plan names the criteria that it tests, and "Out of scope" the ones that moved away."""
    for part in ("How to test", "Test plan", "Out of scope", "Notes"):
        for head in (f"## {part}\n", f"**{part}**\n"):
            for line in ("- AC1: open the list", "AC1: open the list"):
                alone = f"Seed the table.\n\n{head}{line}"
                assert texts(alone) == [] and left(alone) == [part], (head, line)
            later = f"## Acceptance criteria\n- AC1: days\n- AC2: states\n\n{head}- AC3: the export"
            assert texts(later) == ["days", "states"] and left(later) == [part], head
            inside = f"- AC1: days\n- AC2: states\n\n{head}AC3: the export"
            assert texts(inside, True) == ["days", "states"] and left(inside, True) == [part]


def test_a_label_has_no_end_so_a_line_with_the_next_number_goes_on():
    assert texts("AC1: days\n\nNotes:\n- x\n\nAC2: states") == ["days", "states"]
    assert texts("AC1: days\n\nHow to test:\n- AC2: open the list") == ["days"]
    assert texts("Figma:\nhttps://x/1\n\nAC1: days\nAC2: states") == ["days", "states"]        # a blank line ends its part
    for text in ("Seed it.\n\nHow to test:\nAC1: open the list", "How to test:\n\nAC1: open the list", "How to test:\nOpen it.\n\n- AC1: open the list"):
        assert texts(text) == [] and left(text) == ["How to test"], text
    close = "Figma:\nhttps://x/1\nAC1: days"        # no blank line: it may still belong to the label
    assert texts(close) == [] and left(close) == ["Figma"]
    again = "## Acceptance criteria\n- AC1: days\n- AC2: states\n\nNotes:\nAC1: agreed with Dana"       # about one that is there
    assert texts(again) == ["days", "states"] and left(again) == ["Notes"]
    plain = "## Acceptance criteria\n- days\n\nHow to test:\nOpen it.\n\nAC1: open the list"        # the test of the first one
    assert texts(plain) == ["days"] and left(plain) == ["How to test"]


@pytest.mark.parametrize("top", ["", "Seed it.\n\n", "## Acceptance criteria\n- days\n\n", "AC1: days\n\n", "**Acceptance criteria**\n- AC1: days\n\n"])
def test_no_line_with_its_own_number_is_lost_in_silence(top):
    """It is counted, or the part that it stands in is named."""
    styles, names = ("## {}", "### {}", "**{}**", "{}:"), ("Filter", "Notes", "How to test", "Out of scope")
    for s1, s2, n1, n2, m1, m2 in itertools.product(styles, styles, names, names, ("- ", ""), ("- ", "")):
        text = f"{top}{s1.format(n1)}\n{m1}AC2: second\n\n{s2.format(n2)}\n{m2}AC3: third"
        got, named = " ".join(texts(text)), left(text)
        assert "second" in got or n1 in named, text
        assert "third" in got or n2 in named or s2 == "{}:" and n1 in named, text       # a label may stand inside the first part


def test_a_test_plan_does_not_push_the_parents_criteria_out(monkeypatch, tmp_path):
    w = World({"title": "AB#812"}, bodies=LINK + "1", work={
        "812": item(812, desc="<p>Seed the table.</p><h2>How to test</h2><ul><li>AC1: open the list</li></ul>", parent=800), "800": item(800, ac="- wide")})
    assert read(monkeypatch, tmp_path, w)[1]["named"][0]["source"] == "AB#800"


def test_a_wrapped_line_that_reads_like_a_label_stays_with_its_criterion():
    found, _, named = pt.criteria("- the footer shows these\n  links:\n  - Help\n- both days count", True)
    assert [i["text"] for i in found] == ["the footer shows these links:", "both days count"] and named == []


def test_a_criterion_with_struck_words_is_not_struck():
    assert texts("- ~~Ten~~ twenty rows ~~by default~~\n- ~~gone~~\n- b", True) == ["~~Ten~~ twenty rows ~~by default~~", "b"]


def test_all_levels_of_a_list_are_kept():
    found, *_ = pt.criteria("- Filter\n  - by day\n    - the first day counts\n    - the last day counts\n      - in UTC\n  - by state", True)
    assert [c["text"] for c in found[0]["children"]] == ["by day: the first day counts; the last day counts: in UTC", "by state"]


def test_the_tickets_numbers_stay_when_one_line_has_none():
    assert items("- in Chrome too\n- AC1: days\n- AC2: states", True)[0] == [("AC-3", "in Chrome too"), ("AC-1", "days"), ("AC-2", "states")]
    assert [i for i, _ in items("AC1: a\nAC1: b", True)[0]] == ["AC-1", "AC-2"]


def test_a_bug_says_what_is_expected():
    bug = "**Steps:** open it\n\n**Expected:** both days count\n**Actual:** the last day is lost"
    line = pt.ticket_criteria([("", True), (bug, False)])
    assert line["prose"] and line["left"] == ["Actual: the last day is lost"]
    form = pt.ticket_criteria([("### Expected behavior\n\n- both days count\n\n### Actual behavior\n\n- one is lost", False)])
    assert [i["text"] for i in form["items"]] == ["both days count"]
    bold = pt.ticket_criteria([("**Expected**\n- both days count\n\n**Actual**\n- one is lost", False)])
    assert len(bold["items"]) == 1 and bold["left"] == ["Actual"]
    both = pt.ticket_criteria([("Expected result: x\n\n## Done when\n- a", False)])       # a real list wins
    assert [i["text"] for i in both["items"]] == ["a"] and not both["prose"] and not both["rest"]


def test_a_criterion_that_begins_like_the_heading_stays_a_criterion():
    assert texts("## Acceptance criteria\n- a\n- Acceptance tests: all green\n- b") == ["a", "Acceptance tests: all green", "b"]


def test_a_second_when_begins_a_new_criterion():
    text = "- When a, b\n- And c\n- When d, e\n- Given f\n- And g\n- When h\n- Then i\n- When j\n- Then k"
    assert texts(text, True) == ["When a, b And c", "When d, e", "Given f And g When h Then i", "When j Then k"]


@pytest.mark.parametrize("text", ["N/A", "TBD", "- n/a", "See the parent story", "_No response_", "None.", "- [ ] ", "As per the parent story.",
                                  "Same as the user story", "See parent story AB#800 for the list"])
def test_an_empty_answer_is_no_criterion(text):
    assert items(text, True) == ([], False)
    assert items(f"### Acceptance criteria\n\n{text}\n\n### Notes\nx") == ([], False)


def test_a_pointer_is_named_and_words_after_it_are_not_lost():
    assert left("As per the parent story.", True) == ["As per the parent story."] and left("N/A", True) == []
    assert texts("- a\n- See the description in the header\n- Per feature flag, off by default", True) == [
        "a", "See the description in the header", "Per feature flag, off by default"]      # what the person can do, and a rule
    assert (texts("- See the parent story\n- Per the feature", True), left("- See the parent story\n- Per the feature", True)) == (
        [], ["See the parent story", "Per the feature"])
    assert items("See the story, and the last day counts", True) == ([], True)


def test_a_heading_inside_the_criteria_field_does_not_end_it():
    assert texts("**Acceptance criteria**\n- a\n\n**Filter**\n- b\n### Sort\n- c", True) == ["a", "b", "c"]


def test_bullets_and_blocks_of_other_editors():
    assert texts("\u00b7 one\n\u2714 two\n\u2013 three", True) == ["one", "two", "three"]
    assert texts(pt.plain("<pre>- one\n- two</pre>"), True) == ["one", "two"]
    assert texts(pt.plain("<ul><li><div><br></div><div>one</div></li><li>two</li></ul>"), True) == ["one", "two"]
    assert texts(pt.plain("<p><b>AC1: Filter</b><br>Given an order</p>"), True) == ["Filter Given an order"]


def test_the_boxes_of_a_form_and_of_a_plan_are_not_criteria():
    def of(body):
        return pt.github_ticket("#7", {"number": 7, "body": body})["criteria"]

    def boxes(body):
        return [i["text"] for i in of(body)["items"]]

    assert boxes("- [ ] the page loads\n- [x] it is sorted") == ["the page loads", "it is sorted"]
    assert boxes("### Before\n- [X] I have searched the existing issues\n- [X] I agree to follow the Code of Conduct") == []
    assert boxes("- [ ] #11\n- [ ] #13 import\n- [ ] https://github.com/o/r/issues/4") == []
    assert boxes("### Kind\n- [x] Bug\n- [ ] New feature\n### Browser\n- [ ] Chrome") == []
    # one or two words: the kind of change, or a short criterion; nobody can tell, so they are named
    short = of("- [ ] CSV export\n- [ ] the filter keeps both days\n- [ ] Dark mode\n- [ ] I agree to the rules here")
    assert [i["text"] for i in short["items"]] == ["the filter keeps both days"] and short["left"] == ["CSV export", "Dark mode"]
    assert boxes("1. [ ] the page loads\n2. [ ] \n+ [ ] it is sorted") == ["the page loads", "it is sorted"]
    assert of("- [ ] PDF export")["left"] == ["PDF export"] and of("## Done when\n- [ ] a b c\n- [ ] PDF export")["left"] == []
    assert [i["text"] for i in of("- [x] Bug\n\n**Expected**\n- both days count")["items"]] == ["both days count"]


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


def test_the_text_below_the_first_line_of_a_commit_is_a_place_of_its_own():
    got = names(commits=["feat: filter (AB#813)\n\nThe same shape as AB#607 and AB#813."])
    assert got == {"AB#813": ["commit", "commit text"], "AB#607": ["commit text"]}


def test_the_name_of_a_branch_is_not_a_repository():
    assert names(commits=["Merge branch 'feature/AB#812' into 815-seed"]) == {"AB#812": ["commit"]}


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
            all_of_it = {"number": 14, "url": "https://github.com/contoso/shop/pull/14", "headRefOid": "abc", "title": "", "body": "", **self.pr}
            return json.dumps({k: v for k, v in all_of_it.items() if k in a[a.index("--json") + 1].split(",")})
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


def item(n, title="t", ac="", desc="", parent=None, children=(), formats=None, **fields):
    rel = [("Reverse", parent)] if parent else []
    rel += [("Forward", c) for c in children]
    return {"id": n, "rev": 3, "fields": {"System.Title": title, "System.State": "Active", "System.WorkItemType": "Task",
                                          "System.TeamProject": "Shop", "System.Description": desc,
                                          "Microsoft.VSTS.Common.AcceptanceCriteria": ac, **fields},
            "relations": [{"rel": f"System.LinkTypes.Hierarchy-{r}", "url": f"https://dev.azure.com/contoso/_apis/wit/workItems/{i}"} for r, i in rel],
            **({"multilineFieldsFormat": formats} if formats else {})}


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


def test_the_title_and_the_first_line_of_a_commit_always_count(monkeypatch, tmp_path):
    w = World({"title": "seed (AB#812)", "body": "AB#815"}, ["AB#813 x\n\nlike AB#814"], work={str(n): item(n, ac="- a") for n in range(812, 816)})
    out = read(monkeypatch, tmp_path, w, "--org", "contoso")[2]
    for key, place, says in (("AB#812", "title", "this PR fixes it"), ("AB#813", "commit", "this PR fixes it"),
                             ("AB#814", "commit text", "say if"), ("AB#815", "body", "say if")):
        assert f"{key} (named in: {place}) - {says}" in out


def test_a_second_number_beside_a_ticket_is_not_lost_without_a_word(monkeypatch, tmp_path):
    for text in ("AB#812, 813", "AB#812/813", "AB#812 and 813"):
        out = read(monkeypatch, tmp_path, World({"title": text}, work={"812": item(812, ac="- a")}), "--org", "contoso")[2]
        assert f"\u201c{text}\u201d: only AB#812 was read" in out
    out = read(monkeypatch, tmp_path, World({"title": "AB#812, AB#813 and 2 fixes"}, work={"812": item(812, ac="- a")}), "--org", "contoso")[2]
    assert "was read" not in out


def test_the_path_of_the_ticket_file_can_be_copied_into_json(monkeypatch, tmp_path):
    out = read(monkeypatch, tmp_path, World({"title": "x"}))[2]
    assert "\\" not in out.splitlines()[0]


def test_a_ticket_is_read_with_its_family_and_kept(monkeypatch, tmp_path):
    w = World({"title": "seed (AB#812)", "body": LINK + "815"},
              work={"812": item(812, "Seed", ac="<ul><li>runs twice</li></ul>", parent=800, children=[820]),
                    "815": item(815, "Export"), "800": item(800, "Shop data", ac="- wide"), "820": item(820, "Child", desc="the child's text")})
    code, kept, out = read(monkeypatch, tmp_path, w)
    assert code == 0 and [n["key"] for n in kept["named"]] == ["AB#812", "AB#815"]
    assert kept["tickets"]["AB#812"]["criteria"]["items"][0]["text"] == "runs twice"
    assert kept["named"][0]["source"] == "AB#812" and kept["pr"]["repo"] == "contoso/shop" and kept["readAt"]
    for words in ("AC-1", "runs twice", "the child's text", "Shop data", "say if this PR fixes it"):
        assert words in out


def test_the_parents_criteria_stand_in_for_a_ticket_without_any(monkeypatch, tmp_path):
    w = World({"title": "AB#812"}, work={"812": item(812, parent=800), "800": item(800, ac="- wide")}, bodies=LINK + "1")
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert kept["named"][0]["source"] == "AB#800" and "add a row for each thing that its own text asks for" in out


def test_a_parent_that_cannot_be_read_is_not_a_parent_without_criteria(monkeypatch, tmp_path):
    w = World({"title": "AB#812"}, work={"812": item(812, parent=800)}, bodies=LINK + "1")       # left out of the answer
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert "AB#800" in kept["named"][0]["missing"] and "parent AB#800 could not be read" in out and "no criteria found" not in out

    def ado(url):
        if "ids=" in url:
            raise pt.Unread("HTTP 503")
        return w.__class__.ado(w, url)

    w2 = World({"title": "AB#812"}, work=w.work, bodies=LINK + "1")
    w2.ado = ado
    _, kept, out = read(monkeypatch, tmp_path, w2)
    assert "HTTP 503" in kept["named"][0]["missing"] and "HTTP 503" in out
    w3 = World({"title": "AB#812"}, work={"812": item(812, ac="- a", parent=800)}, bodies=LINK + "1")
    assert not read(monkeypatch, tmp_path, w3)[1]["named"][0]["missing"]       # it has its own: the parent is not needed


def test_a_part_of_an_issue_that_cannot_be_read_is_named(monkeypatch, tmp_path):
    issue = {"number": 7, "title": "Export", "state": "open", "body": "Add it.", "html_url": "u"}
    w = World({"title": "x #7"}, issues={"7": issue})
    asked = w.gh

    def gh(*a):
        path = next((x for x in a if x.startswith("repos/")), "")
        if path.endswith("/parent") or "/comments" in path or "/sub_issues" in path:
            raise pt.Unread("gh: API rate limit exceeded (HTTP 403)")
        return asked(*a)

    w.gh = gh
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert "rate limit" in kept["named"][0]["missing"]
    assert "comments could not be read" in out and "sub-issues could not be read" in out
    _, kept, out = read(monkeypatch, tmp_path, World({"title": "x #7"}, issues={"7": issue}))      # 404: it has none
    assert not kept["named"][0]["missing"] and "could not be read" not in out


def test_text_beside_the_list_is_shown_to_the_reviewer(monkeypatch, tmp_path):
    w = World({"title": "AB#812"}, work={"812": item(812, ac="<ul><li>one</li></ul><div><br></div><div>It must also work offline.</div>")}, bodies=LINK + "1")
    _, _, out = read(monkeypatch, tmp_path, w)
    top = out.split("=====")[0]
    assert "It must also work offline." in top and "not in the list" in top
    long = {"key": "#7", "criteria": {"items": [{"id": "AC-1", "text": "a", "children": []}], "prose": False, "rest": "x" * 390, "left": [], "also": []},
            "parent": None, "children": [], "comments": [], "title": "", "type": "", "state": "", "url": "", "text": ""}
    kept = {"pr": {"repo": "contoso/shop", "number": 14, "title": ""}, "ignored": [], "tickets": {"#7": long},
            "named": [{"key": "#7", "places": ["title"], "closes": False, "read": True, "why": "", "source": "#7", "missing": ""}]}
    assert "x" * 300 + "\u2026\"" in pt.show(kept)        # a cut is shown


def test_a_pointer_to_the_parent_is_not_named_when_the_parents_criteria_are_used(monkeypatch, tmp_path):
    work = {"812": item(812, ac="As per the parent story.", desc="## Done when\n### Links\n- open", parent=800), "800": item(800, ac="- wide")}
    _, kept, out = read(monkeypatch, tmp_path, World({"title": "AB#812"}, bodies=LINK + "1", work=work))
    assert kept["named"][0]["source"] == "AB#800" and kept["tickets"]["AB#812"]["criteria"]["left"] == ["Links"]
    assert "\u201cAs per" not in out and "\u201cLinks\u201d" in out
    work["800"] = item(800)         # the parent has none either: then the pointer is all there is
    _, kept, out = read(monkeypatch, tmp_path, World({"title": "AB#812"}, bodies=LINK + "1", work=work))
    assert not kept["named"][0]["source"] and "\u201cAs per the parent story.\u201d" in out


def test_what_is_left_out_is_told_to_the_reviewer(monkeypatch, tmp_path):
    w = World({"title": "AB#812 AB#813 AB#814"}, bodies=LINK + "1", work={
        "812": item(812, ac="<ul><li>one</li></ul><div>Comments:</div><ul><li>two</li></ul>"),
        "813": item(813, desc="## Acceptance criteria\n### Links\n- open in a new tab", parent=800), "800": item(800, ac="- wide\n- high"),
        "814": item(814, ac="By the rules of the plan.", parent=800)})
    top = read(monkeypatch, tmp_path, w)[2].split("=====")[0]
    assert "left out of the count: \u201cComments\u201d - add a row" in top and "left out of the count: \u201cLinks\u201d - add a row" in top
    assert "its parent AB#800 lists 2 criteria" in top      # the paragraph may only point there


def test_a_ticket_that_cannot_be_read_is_kept_with_the_reason(monkeypatch, tmp_path):
    w = World({"title": "AB#812 and AB#813", "body": LINK + "812"}, work={"812": pt.Unread("HTTP 401"), "813": item(813, ac="- a")})
    code, kept, out = read(monkeypatch, tmp_path, w)
    by = {n["key"]: n for n in kept["named"]}
    assert code == 0 and by["AB#812"]["why"] == "HTTP 401" and not by["AB#812"]["read"] and by["AB#813"]["read"]
    assert "could not be read" in out


def test_an_answer_of_another_shape_does_not_stop_the_other_tickets(monkeypatch, tmp_path):
    w = World({"title": "AB#812 and AB#813", "body": LINK + "812"}, work={"812": {"id": 812, "fields": ["no"]}, "813": item(813, ac="- a")})
    code, kept, _ = read(monkeypatch, tmp_path, w)
    by = {n["key"]: n for n in kept["named"]}
    assert code == 0 and not by["AB#812"]["read"] and by["AB#812"]["why"] and by["AB#813"]["read"]


def test_the_organisation_of_a_bare_number(monkeypatch, tmp_path):
    work = {"812": item(812, ac="- a")}
    for w, more in ((World({"title": "AB#812"}, work=work, bodies=LINK + "1"), ()),
                    (World({"title": "AB#812"}, work=work, files={"AGENTS.md": "board: https://dev.azure.com/contoso/Shop"}), ()),
                    (World({"title": "AB#812"}, work=work), ("--org", "contoso"))):
        _, kept, _ = read(monkeypatch, tmp_path, w, *more)
        assert kept["named"][0]["read"] and "dev.azure.com/contoso/" in w.asked[0]
    _, kept, out = read(monkeypatch, tmp_path, World({"title": "AB#812"}, work=work))
    assert not kept["named"][0]["read"] and "--org" in out


def test_the_tickets_that_the_reviewer_must_sort_come_last(monkeypatch, tmp_path):
    w = World({"title": "x", "body": LINK + "815"}, commits=["feat: a\n\nlike AB#607", "feat: b (AB#812)"],
              work={str(n): item(n) for n in (607, 812, 815)})
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert kept["named"][0]["key"] == "AB#812" and out.count("say if this PR fixes it or only mentions it") == 2


def test_a_link_is_read_in_its_own_organisation(monkeypatch, tmp_path):
    w = World({"title": "AB#812", "body": f"{LINK}815 and https://fabrikam.visualstudio.com/Pay/_workitems/edit/9"},
              work={"812": item(812), "815": item(815), "9": item(9)})
    read(monkeypatch, tmp_path, w)
    asked = {u.split("/workitems/")[1].split("?")[0]: u.split("/")[3] for u in w.asked if "/workitems/" in u}
    assert asked == {"812": "contoso", "815": "contoso", "9": "fabrikam"}


def test_the_parent_of_an_issue_may_be_in_another_repository(monkeypatch, tmp_path):
    api = "https://api.github.com/repos/"
    w = World({"title": "x #7"}, issues={
        "7": {"number": 7, "title": "Export", "state": "open", "body": "", "html_url": "u", "repository_url": api + "contoso/shop"},
        "7/parent": {"number": 3, "title": "Plan", "state": "open", "body": "Done when:\n- a", "html_url": "u", "repository_url": api + "contoso/plans"}})
    _, kept, _ = read(monkeypatch, tmp_path, w)
    assert kept["named"][0]["source"] == "contoso/plans#3" and "#3" not in kept["tickets"]


def test_a_pull_request_or_an_unknown_number_is_not_a_ticket(monkeypatch, tmp_path):
    w = World({"title": "x (#64)", "body": "after #65, fixes #7"},
              issues={"64": {"number": 64, "title": "p", "pull_request": {}},
                      "7": {"number": 7, "title": "Export", "state": "open", "body": "## Acceptance criteria\n- [ ] a file", "html_url": "u"},
                      "7/comments?per_page=100": [{"body": "also csv", "user": {"login": "dana"}}]})
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert [n["key"] for n in kept["named"]] == ["#7"] and len(kept["ignored"]) == 2
    assert kept["tickets"]["#7"]["criteria"]["items"][0]["text"] == "a file" and "also csv" in out


def test_an_issue_that_is_only_linked_on_github_is_read(monkeypatch, tmp_path):
    """In the sidebar of the pull request: no text names it, and GitHub closes it at the merge."""
    issue = {"number": 7, "title": "Export", "state": "open", "body": "## Acceptance criteria\n- a file", "html_url": "u"}
    pr = {"title": "export", "closingIssuesReferences": [{"number": 7, "url": "https://github.com/contoso/shop/issues/7"},
                                                         {"number": 3, "url": "https://github.com/contoso/plans/issues/3"}]}
    w = World(pr, issues={"7": issue, "3": {**issue, "number": 3}})
    _, kept, out = read(monkeypatch, tmp_path, w)
    assert [(n["key"], n["places"], n["closes"], n["read"]) for n in kept["named"]] == [
        ("#7", ["linked issues"], True, True), ("contoso/plans#3", ["linked issues"], True, True)]
    assert "#7 (named in: linked issues) - say if this PR fixes it or only mentions it; the PR says it closes it" in out
    real = w.gh

    def old(*a):        # an older gh does not know the field
        if "closingIssuesReferences" in " ".join(a):
            raise pt.Unread('gh: Unknown JSON field: "closingIssuesReferences"')
        return real(*a)

    w.gh = old
    code, kept, out = read(monkeypatch, tmp_path, w)
    assert code == 0 and kept["named"] == [] and "linked" in out and "Unknown JSON field" in out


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
    assert [i["text"] for i in c["items"]] == ["opens the rail"] and c["also"] == ["the rail opens", "b"]
    assert pt.ticket_criteria([("", True), ("Done when:\n- b", False)]) == {
        "items": [{"id": "AC-1", "text": "b", "children": []}], "prose": False, "rest": "", "left": [], "also": []}


def test_a_line_of_the_other_list_is_named_once_and_only_when_it_is_another_one(monkeypatch, tmp_path):
    """Azure DevOps often shows one text as the description and as the repro steps."""
    same = "## Acceptance criteria\n- Two  approvals give 409.\n- the answer names who\n  - with the time\n- a test covers both"
    c = pt.ticket_criteria([("- two approvals give 409", True), (same, False), (same, False)])
    assert c["also"] == ["the answer names who: with the time", "a test covers both"]
    assert pt.ticket_criteria([("- a\n- b", True), ("Done when:\n- a\n- b", False)])["also"] == []
    for one, other in (("score > 80", "score >= 80"), ("below < 5", "below > 5"), ("from 5", "from -5"), ("90 %", "90")):
        assert pt.ticket_criteria([(f"- {one}", True), (f"Done when:\n- {other}", False)])["also"] == [other]
    formats = {"System.Description": "markdown"}
    w = World({"title": "AB#812"}, work={"812": item(812, ac="- two approvals give 409", desc=same, formats=formats)}, bodies=LINK + "1")
    top = read(monkeypatch, tmp_path, w)[2].split("=====")[0]
    assert "2 more criteria" in top and "\u201cthe answer names who: with the time\u201d" in top and "\u201ca test covers both\u201d" in top


PICTURE = '<img width="800" height="600" alt="image" src="https://github.com/user-attachments/assets/1" />'
LIST = "## Acceptance criteria\n\n- [ ] renders `<Row>`<br>in UTC\n- [ ] an empty range is refused\n\n" + PICTURE


def test_a_picture_or_a_tag_in_markdown_does_not_break_its_lines(monkeypatch, tmp_path):
    want = ["renders `<Row>` in UTC", "an empty range is refused"]
    assert [t for _, t in items(pt.plain(LIST, True))[0]] == want
    assert "[image: https://github.com/user-attachments/assets/1]" in pt.plain(LIST, True)
    issue = {"number": 7, "title": "Export", "state": "open", "body": LIST, "html_url": "u"}
    _, kept, _ = read(monkeypatch, tmp_path, World({"title": "x #7"}, issues={"7": issue}))
    assert [i["text"] for i in kept["tickets"]["#7"]["criteria"]["items"]] == want


def test_a_comment_of_the_template_is_not_a_criterion():
    text = "## Acceptance criteria\n<!--\n- [ ] write one here\n-->\n- [ ] a file"
    assert items(pt.plain(text, True)) == ([("AC-1", "a file")], False)


def test_azure_devops_says_which_format_a_field_has(monkeypatch, tmp_path):
    formats = {"System.Description": "markdown", "Microsoft.VSTS.Common.AcceptanceCriteria": "html"}
    w = World({"title": "AB#812"}, work={"812": item(812, desc=LIST, formats=formats), "813": item(813)})
    _, kept, _ = read(monkeypatch, tmp_path, w, "--org", "contoso")
    assert len(kept["tickets"]["AB#812"]["criteria"]["items"]) == 2
    w = World({"title": "AB#812"}, work={"812": item(812, ac="<div>- one</div><div>- two</div>", formats=formats)})
    _, kept, _ = read(monkeypatch, tmp_path, w, "--org", "contoso")
    assert len(kept["tickets"]["AB#812"]["criteria"]["items"]) == 2
