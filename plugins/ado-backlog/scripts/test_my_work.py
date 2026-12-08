"""Offline tests of my-work.cs against the recorded fixture in examples/my-work-fixture.

--fixture <dir> replaces every az / Azure DevOps / gh answer with <dir>/<key>.json, so no
auth and no network call happens. --json prints the classified board. --today pins the date.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

import pytest

pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET 10 SDK")

SCRIPT = pathlib.Path(__file__).with_name("my-work.cs")
FIXTURE = pathlib.Path(__file__).resolve().parent.parent / "examples" / "my-work-fixture"
TODAY = "2026-12-04"
EMPTY_HOME = tempfile.mkdtemp(prefix="my-work-home-")


def run(fixture=FIXTURE, as_json=True, env_extra=None, extra_args=(), cwd=None, claude_home=None):
    # UseAppHost=false: no apphost .exe is built, so Windows cannot refuse to start one (ADR 0439).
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


def test_fixture_run_records_the_requests_it_makes(board):
    by_key = {r["key"]: r for r in board["requests"]}
    wiql = by_key["wiql-mine"]
    assert wiql["path"] == "/_apis/wit/wiql?api-version=7.1"
    assert "[System.AssignedTo] = @Me" in wiql["body"]
    assert "[Microsoft.VSTS.Common.ClosedDate] >= @Today - 30" in wiql["body"]
    assert "[System.State] NOT IN ('Closed','Removed','Done','Completed','Inactive')" in wiql["body"]
    links = by_key["links"]["body"]
    assert "System.LinkTypes.Hierarchy-Forward" in links and "System.LinkTypes.Dependency-Reverse" in links
    assert "MODE (MustContain)" in links
    assert by_key["batch-mine"]["path"] == "/_apis/wit/workitemsbatch?api-version=7.1"
    assert by_key["iterations-acme"]["path"] == "/Acme/_apis/work/teamsettings/iterations?api-version=7.1"
    assert by_key["gh-user"]["path"] == "gh api user"
    assert by_key["gh-search-open"]["path"] == (
        "gh search prs --limit 100 --json repository,number,url,author,title,isDraft,state,createdAt,updatedAt,closedAt "
        "--involves=@me --state=open")
    assert by_key["gh-search-review-requested"]["path"] == (
        "gh search prs --limit 100 --json repository,number,url,author,title,isDraft,state,createdAt,updatedAt,closedAt "
        "--review-requested=@me --state=open")
    assert by_key["gh-search-merged"]["path"] == (
        "gh search prs --limit 100 --json repository,number,url,author,title,isDraft,state,createdAt,updatedAt,closedAt "
        "--author=@me --merged --merged-at=>=2026-11-04")
    assert by_key["gh-pr-acme-shop-72"]["path"] == (
        "gh pr view https://github.com/acme/shop/pull/72 "
        "--json headRefName,body,isDraft,reviewDecision,reviewRequests,latestReviews,commits,statusCheckRollup,mergedAt,state")
    assert "gh-pr-me-dev-tools-13" not in by_key


def test_reads_pull_requests_and_matches_them_to_tickets(board):
    assert board["github"]["available"] is True
    assert board["github"]["me"] == "me-dev"
    prs = {p["number"]: p for p in board["prs"]}
    assert set(prs) == {72, 69, 63, 71, 62, 13, 68, 64, 60, 48}
    assert prs[13]["stale"] is True and prs[13]["detailed"] is False
    assert prs[72]["detailed"] is True and prs[72]["branch"] == "394-raw-fields"
    assert prs[72]["requested"] == ["dev-two", "lead-one"]
    assert prs[71]["checksBad"] is True and prs[72]["checksBad"] is False
    assert prs[68]["merged"] is True and prs[68]["mergedAt"] == "2026-12-03"
    assert board["matches"] == {"394": 72, "406": 68, "405": 64, "408": 48}


def test_every_ticket_lands_in_one_block(board):
    acme = board["projects"][0]
    assert acme["name"] == "Acme"
    assert acme["sprint"] == {"current": "Sprint 3", "endsIn": 0, "next": "Sprint 4", "nextStarts": "2026-12-07"}
    assert [r["id"] for r in acme["pickUp"]] == [399, 400]
    assert [r["id"] for r in acme["waitingForReview"]] == [394]
    assert [r["id"] for r in acme["blocked"]] == [406]
    assert acme["later"] == [466]
    assert acme["containers"] == [141, 196]
    assert acme["resolvedWaiting"] == {"count": 2, "oldestId": 143, "oldestDate": "2026-10-29"}
    assert acme["closedThisSprint"] == [405, 408, 404, 402]


def test_rows_carry_the_github_cell_and_the_reason(board):
    acme = board["projects"][0]
    pick = {r["id"]: r for r in acme["pickUp"]}
    assert pick[400] == {"id": 400, "state": "New", "sprint": "S3", "type": "Task",
                         "title": "Find the API endpoint", "github": "–", "unblocks": []}
    wait = acme["waitingForReview"][0]
    assert wait["github"] == "PR #72 · review required · waiting: dev-two, lead-one"
    assert wait["pr"] == 72 and wait["waiting"] == ["dev-two", "lead-one"] and wait["since"] == "2026-12-04"
    blocked = acme["blocked"][0]
    assert blocked["github"] == "PR #68 merged 3 Dec"
    assert blocked["tag"] == "Blocked; Waiting on Lead"
    assert blocked["blockers"] == [{"id": 460, "title": "Release develop to Staging", "state": "Active", "owner": "Lead One"}]


def mutate_fixture(tmp_path, file, change):
    """Copy the fixture to tmp_path and apply `change` to the parsed JSON of one file."""
    fixture = tmp_path / "fixture"
    shutil.copytree(FIXTURE, fixture)
    path = fixture / file
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    return fixture


@pytest.mark.parametrize("change", [
    pytest.param(lambda d: d.update(reviewDecision="CHANGES_REQUESTED"), id="changes-requested"),
    pytest.param(lambda d: d.update(isDraft=True), id="draft"),
    pytest.param(lambda d: d.update(mergedAt="2026-12-04T11:00:00Z", state="MERGED"), id="merged"),
])
def test_a_pull_request_that_needs_work_sends_the_ticket_back_to_pick_up(tmp_path, change):
    fixture = mutate_fixture(tmp_path, "gh-pr-acme-shop-72.json", change)
    acme = run(fixture)["projects"][0]
    assert acme["waitingForReview"] == []
    assert 394 in [r["id"] for r in acme["pickUp"]]
    assert [r["id"] for r in acme["pickUp"]] == [394, 399, 400]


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
    assert [r["id"] for r in acme["pickUp"]] == [394, 399, 400]
    assert acme["waitingForReview"] == []
    assert acme["pickUp"][0]["github"] == "?"
    assert [r["id"] for r in acme["blocked"]] == [406]


def test_stale_pull_requests_keep_the_block_order(tmp_path):
    def add_three(prs):
        def pr(repo, number, updated):
            return {"repository": {"name": repo.split("/")[1], "nameWithOwner": repo}, "number": number,
                    "url": f"https://github.com/{repo}/pull/{number}", "author": {"login": "me-dev", "type": "User"},
                    "title": "old", "isDraft": False, "state": "open", "createdAt": updated, "updatedAt": updated,
                    "closedAt": "0001-01-01T00:00:00Z"}
        prs.append(pr("me-dev/exercise", 2, "2026-07-01T00:00:00Z"))
        prs.append(pr("me-dev/tools", 2, "2026-06-01T00:00:00Z"))
        prs.append(pr("me-dev/tools", 5, "2026-08-01T00:00:00Z"))
    fixture = mutate_fixture(tmp_path, "gh-search-open.json", add_three)
    gh = run(fixture)["github"]
    assert gh["stale"] == [{"repo": "me-dev/tools", "numbers": [13, 5, 2]}, {"repo": "me-dev/exercise", "numbers": [2]}]
    assert [r["name"] for r in gh["repos"]] == ["acme/shop"]


def test_table_names_every_block_and_the_pull_request(board):
    out = run(as_json=False)
    assert "My Work — fixture-org" in out
    assert "Sprint 3 · ends today · Sprint 4 starts Mon 7 Dec" in out
    assert "7 open: 2 pick up · 1 waiting for review · 1 blocked · 1 later · 2 containers" in out
    assert "│ PR #72 · review required · waiting: d… │" in out   # the cell fits the line; the next line names both
    assert "waiting: dev-two, lead-one · since 4 Dec" in out
    assert 'tag "Blocked; Waiting on Lead" since 4 Dec · after #460 Release develop to Staging (Lead One, Active)' in out
    assert "later sprints: S4: 466" in out
    assert "containers you own: Epic 141 · User Story 196" in out
    assert "resolved, waiting for close: 2 (oldest #143, 29 Oct) · closed this sprint: 405 408 404 402" in out
    assert "mine, open ........ #72 394-raw-fields · review required · waiting: dev-two, lead-one" in out
    assert "waiting on me ..... #71 475-fix-uat-db-config (lead-one) · review requested · ✗ checks" in out
    assert "waiting on them ... #69 289-switch (dev-two) · changes requested, nothing pushed since" in out
    assert "\n" + " " * 24 + "#63 168-collapsible-menu (dev-two) · commented, nothing pushed since" in out
    assert "also commented on / mentioned in: #62" in out
    assert "stale (>30 days) ... me-dev/tools #13" in out
    assert "\x1b[" not in out   # stdout is redirected, so colors and links are off whatever NO_COLOR says
    assert max(len(line) for line in out.splitlines()) < 110   # spec §8


def test_show_done_prints_the_resolved_and_closed_tables():
    out = run(as_json=False, env_extra={"AZDO_SHOW_DONE": "true"})
    assert "resolved (2)" in out
    assert "closed (5)" in out
    assert "Provision the solution" in out          # #143, a resolved row
    assert "Create the schema" in out               # #395, closed before the sprint, still in the closed table


def test_gh_unavailable_prints_one_line_and_no_github_block(tmp_path):
    fixture = tmp_path / "fixture"
    shutil.copytree(FIXTURE, fixture)
    (fixture / "gh-unavailable.txt").write_text("gh: command not found\n", encoding="utf-8")
    out = run(fixture, as_json=False)
    assert "GitHub: unavailable (gh: command not found)" in out
    assert "▌ GitHub" not in out
    assert "│ ?      │" in out                      # every GitHub cell is ?
    assert "\n  waiting for review" not in out     # 394 fell to pick up: no such block (the counts line still says 0)


def test_a_long_title_is_capped_at_40_characters(tmp_path):
    long_title = "[Sprint 2.7] Task (AB#196): " + "Find the API endpoint of the appointment service and document it"
    def rename_400(batch):
        for wi in batch["value"]:
            if wi["id"] == 400:
                wi["fields"]["System.Title"] = long_title
    fixture = mutate_fixture(tmp_path, "batch-mine.json", rename_400)
    out = run(fixture, as_json=False)
    assert "Find the API endpoint of the appointmen… │" in out   # 39 characters and the ellipsis = 40
    assert "Find the API endpoint of the appointment service" not in out


def set_field(ticket_id, field, value):
    def change(batch):
        for wi in batch["value"]:
            if wi["id"] == ticket_id:
                wi["fields"][field] = value
    return change


def test_a_done_ticket_is_finished_work(tmp_path):
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(400, "System.State", "Done"))
    acme = run(fixture)["projects"][0]
    assert 400 not in [r["id"] for r in acme["pickUp"]]
    assert [r["id"] for r in acme["pickUp"]] == [399]
    assert 400 not in acme["closedThisSprint"]   # no ClosedDate


def test_the_blocked_tag_alone_blocks(tmp_path):
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(399, "System.Tags", "Blocked"))
    acme = run(fixture)["projects"][0]
    assert 399 in [r["id"] for r in acme["blocked"]]
    assert [r["id"] for r in acme["pickUp"]] == [400]


def test_a_predecessor_alone_blocks(tmp_path):
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(406, "System.Tags", ""))
    acme = run(fixture)["projects"][0]
    blocked = {r["id"]: r for r in acme["blocked"]}
    assert 406 in blocked
    assert [b["id"] for b in blocked[406]["blockers"]] == [460]


def test_an_approved_pull_request_waits_for_merge(tmp_path):
    fixture = mutate_fixture(tmp_path, "gh-pr-acme-shop-72.json",
                             lambda d: d.update(reviewDecision="APPROVED", reviewRequests=[]))
    acme = run(fixture)["projects"][0]
    assert [r["id"] for r in acme["waitingForReview"]] == [394]
    assert acme["waitingForReview"][0]["github"] == "PR #72 · approved · waiting: merge"


def test_another_authors_pull_request_does_not_match_my_ticket(tmp_path):
    def add_80(prs):
        prs.append({"repository": {"name": "shop", "nameWithOwner": "acme/shop"}, "number": 80,
                    "url": "https://github.com/acme/shop/pull/80", "author": {"login": "dev-two", "type": "User"},
                    "title": "fix: AB#394 follow-up", "isDraft": False, "state": "open",
                    "createdAt": "2026-12-04T12:00:00Z", "updatedAt": "2026-12-04T12:00:00Z",
                    "closedAt": "0001-01-01T00:00:00Z"})
    fixture = mutate_fixture(tmp_path, "gh-search-open.json", add_80)
    (fixture / "gh-pr-acme-shop-80.json").write_text(json.dumps({
        "headRefName": "394-follow-up", "body": "AB#394", "isDraft": False, "reviewDecision": "REVIEW_REQUIRED",
        "reviewRequests": [], "latestReviews": [], "commits": [{"committedDate": "2026-12-04T12:00:00Z"}],
        "statusCheckRollup": [], "mergedAt": None, "state": "OPEN"}), encoding="utf-8")
    b = run(fixture)
    assert b["matches"]["394"] == 72
    shop = {r["name"]: r for r in b["github"]["repos"]}["acme/shop"]
    assert 80 in shop["also"]


def test_ab_reference_matches_the_whole_number(tmp_path):
    fixture = mutate_fixture(tmp_path, "gh-pr-acme-shop-72.json",
                             lambda d: d.update(headRefName="feature-x", body="AB#3940"))
    search = fixture / "gh-search-open.json"   # the title of #72 says (AB#394) too: make it AB#3940 as well
    prs = json.loads(search.read_text(encoding="utf-8"))
    for p in prs:
        if p["number"] == 72:
            p["title"] = p["title"].replace("(AB#394)", "(AB#3940)")
    search.write_text(json.dumps(prs), encoding="utf-8")
    assert "394" not in run(fixture)["matches"]


def test_a_push_after_my_review_waits_on_me(tmp_path):
    fixture = mutate_fixture(tmp_path, "gh-pr-acme-shop-69.json",
                             lambda d: d["commits"].append({"committedDate": "2026-12-04T09:00:00Z"}))
    shop = {r["name"]: r for r in run(fixture)["github"]["repos"]}["acme/shop"]
    assert 69 in shop["waitingOnMe"]
    assert 69 not in shop["waitingOnThem"]
    out = run(fixture, as_json=False)
    assert "#69 289-switch (dev-two) · pushed after your review" in out


@pytest.mark.parametrize("change", [
    pytest.param(lambda d: d["commits"].append({"committedDate": "2026-12-04T09:00:00Z"}), id="pushed-after-review"),
    pytest.param(lambda d: d.update(reviewRequests=[{"login": "me-dev"}]), id="review-requested"),
])
def test_a_draft_never_waits_on_me(tmp_path, change):
    # D-023: a draft is not waiting on review, even after a push or a review request; it is
    # listed under also, marked draft, so rule 2 of the pick cannot take it.
    fixture = mutate_fixture(tmp_path, "gh-pr-acme-shop-69.json", lambda d: (change(d), d.update(isDraft=True)))
    shop = {r["name"]: r for r in run(fixture)["github"]["repos"]}["acme/shop"]
    assert 69 not in shop["waitingOnMe"]
    assert 69 not in shop["waitingOnThem"]
    assert 69 in shop["also"]
    out = run(fixture, as_json=False)
    assert "#69 (draft)" in out
    assert "#69 289-switch (dev-two) · pushed after your review" not in out


def test_every_ticket_carries_its_revision(board):
    by_id = {t["id"]: t for t in board["tickets"]}
    assert by_id[406]["rev"] == 9
    assert by_id[400]["rev"] == 5


def test_active_work_of_an_earlier_sprint_sorts_above_new_work(tmp_path):
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(399, "System.IterationPath", "Acme\\Sprint 2"))
    acme = run(fixture)["projects"][0]
    assert [r["id"] for r in acme["pickUp"]] == [399, 400]
    assert {r["id"]: r for r in acme["pickUp"]}[399]["sprint"] == "S2"


def test_active_work_of_the_current_sprint_sorts_first(tmp_path):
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


def link_after(fixture, ticket, *predecessors):
    """`ticket` waits on each predecessor: a Dependency-Reverse link plus the blockers entry the board reads."""
    links = json.loads((fixture / "links.json").read_text(encoding="utf-8"))
    blockers = json.loads((fixture / "batch-blockers.json").read_text(encoding="utf-8"))
    mine = {w["id"]: w for w in json.loads((fixture / "batch-mine.json").read_text(encoding="utf-8"))["value"]}
    for p in predecessors:
        links["workItemRelations"].append(
            {"rel": "System.LinkTypes.Dependency-Reverse", "source": {"id": ticket}, "target": {"id": p}})
        if p in mine and not any(b["id"] == p for b in blockers["value"]):
            f = mine[p]["fields"]
            blockers["value"].append({"id": p, "fields": {"System.Id": p, "System.Title": f["System.Title"],
                                      "System.State": f["System.State"],
                                      "System.AssignedTo": {"displayName": "Me Person"}}})
    (fixture / "links.json").write_text(json.dumps(links), encoding="utf-8")
    (fixture / "batch-blockers.json").write_text(json.dumps(blockers), encoding="utf-8")


def test_a_predecessor_does_not_unblock_a_ticket_that_also_waits_on_someone_else(tmp_path):
    # 399 waits on my 400 and on 460 (Lead One's): finishing 400 does not unblock it
    fixture = mutate_fixture(tmp_path, "batch-mine.json", lambda d: None)
    link_after(fixture, 399, 400, 460)
    acme = run(fixture)["projects"][0]
    assert 399 in [r["id"] for r in acme["blocked"]]
    assert {r["id"]: r for r in acme["pickUp"]}[400]["unblocks"] == []
    assert "unblocks" not in run(fixture, as_json=False)


def test_a_predecessor_does_not_unblock_a_ticket_tagged_blocked(tmp_path):
    fixture = mutate_fixture(tmp_path, "batch-mine.json", set_field(399, "System.Tags", "Blocked"))
    link_after(fixture, 399, 400)
    acme = run(fixture)["projects"][0]
    assert 399 in [r["id"] for r in acme["blocked"]]
    assert {r["id"]: r for r in acme["pickUp"]}[400]["unblocks"] == []


def test_a_ticket_that_unblocks_another_wins_a_tie(tmp_path):
    # 400 becomes Active in 399's sprint and priority: state, sprint and priority tie, id order alone gives [399, 400] (394 waits for review).
    # 466 (mine) waits only on 400, so 400 sorts above 399.
    def change(d):
        set_field(400, "System.State", "Active")(d)
        set_field(400, "System.IterationPath", "Acme" + chr(92) + "Sprint 4")(d)
    fixture = mutate_fixture(tmp_path, "batch-mine.json", change)
    link_after(fixture, 466, 400)
    acme = run(fixture)["projects"][0]
    assert [r["id"] for r in acme["pickUp"]] == [400, 399]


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


LONG_COMMENT = "Blocked: Lead One must release develop to Staging (#460) before we can test the sync, "                "and the release window is only open on Thursday evenings."


def with_long_comment(data):
    data["comments"][0]["text"] = f"<div>{LONG_COMMENT}</div>"


def test_a_long_comment_is_cut_on_the_row_and_whole_in_the_json(tmp_path):
    assert len(LONG_COMMENT) > 90
    fixture = mutate_fixture(tmp_path, "comments-406.json", with_long_comment)
    row = run(fixture)["projects"][0]["blocked"][0]
    assert row["comment"] == LONG_COMMENT
    line = next(l for l in run(fixture, as_json=False).splitlines() if "last comment" in l)
    shown = line[line.index("last comment"):]
    assert shown.endswith("…") and len(shown) == 90
    assert shown[:-1] == f"last comment 4 Dec: {LONG_COMMENT}"[:89]


def tag_update(uid, old, new, date):
    fields = {"System.ChangedDate": {"newValue": date}}
    tags = {"newValue": new}
    if old is not None:
        tags["oldValue"] = old
    fields["System.Tags"] = tags
    return {"id": uid, "rev": uid, "fields": fields}


def test_a_later_tag_edit_that_keeps_blocked_does_not_move_the_date(tmp_path):
    def change(data):
        data["value"].append(tag_update(4, "Blocked; Waiting on Lead", "Blocked; Waiting on Lead; Me", "2026-12-05T03:00:00Z"))
    fixture = mutate_fixture(tmp_path, "updates-406.json", change)
    assert run(fixture)["projects"][0]["blocked"][0]["tagAdded"] == "2026-12-04"


def test_a_tag_removed_and_added_again_dates_from_the_last_add(tmp_path):
    def change(data):
        data["value"].append(tag_update(4, "Blocked; Waiting on Lead", "Waiting on Lead", "2026-12-05T03:00:00Z"))
        data["value"].append(tag_update(5, "Waiting on Lead", "Blocked; Waiting on Lead", "2026-12-06T04:00:00Z"))
    fixture = mutate_fixture(tmp_path, "updates-406.json", change)
    assert run(fixture)["projects"][0]["blocked"][0]["tagAdded"] == "2026-12-06"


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


def test_a_blank_line_in_a_crlf_file_does_not_hide_the_real_line(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "a.md").write_text("x", encoding="utf-8")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_bytes(b"Knowledge base:\r\nPick-up order:\r\n")
    home = _home_with(tmp_path, f"Knowledge base: {kb}\nPick-up order: sprint\n")
    b = run(claude_home=home, cwd=proj)
    assert b["knowledgeBase"]["folder"] == str(kb)
    assert b["pickUpOrder"] == "sprint"


def test_a_line_in_a_folder_above_one_with_git_is_found(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "a.md").write_text("x", encoding="utf-8")
    top = tmp_path / "top"
    sub = top / "sub"
    (sub / ".git").mkdir(parents=True)
    (top / "CLAUDE.md").write_text(f"Knowledge base: {kb}\n", encoding="utf-8")
    assert run(cwd=sub)["knowledgeBase"]["folder"] == str(kb)


def test_a_placeholder_value_is_skipped_for_the_next_file(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "a.md").write_text("x", encoding="utf-8")
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text("Knowledge base: <folder>\n", encoding="utf-8")
    home = _home_with(tmp_path, f"Knowledge base: {kb}\n")
    assert run(claude_home=home, cwd=proj)["knowledgeBase"]["folder"] == str(kb)


def test_an_empty_knowledge_base_folder_is_reported(tmp_path):
    kb = tmp_path / "kb"
    kb.mkdir()
    home = _home_with(tmp_path, f"Knowledge base: {kb}\n")
    assert run(claude_home=home)["knowledgeBase"]["unavailable"] == "the folder is empty"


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


def _blocked_406(board):
    return next(r for p in board["projects"] for r in p["blocked"] if r["id"] == 406)


def _edit(src, name, fn):
    path = src / name
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_a_second_run_reads_only_what_moved_and_says_so(tmp_path):
    root = tmp_path / "temp"
    first = run(extra_args=("--full", "--temp-root", str(root)))
    second = tmp_path / "second"
    shutil.copytree(FIXTURE, second)

    def close_400(batch):
        for wi in batch["value"]:
            if wi["id"] == 400:
                wi["fields"].update({"System.State": "Closed", "System.Rev": 6,
                                     "Microsoft.VSTS.Common.ClosedDate": "2026-12-04T05:00:00Z"})

    def touch_69(search):
        for p in search:
            if p["number"] == 69:
                p["updatedAt"] = "2026-12-04T12:00:00Z"

    _edit(second, "batch-mine.json", close_400)
    _edit(second, "gh-search-open.json", touch_69)

    b = run(second, extra_args=("--full", "--temp-root", str(root)))
    keys = [r["key"] for r in b["requests"]]
    assert "batch-rev" not in keys and keys.count("batch-mine") == 1
    assert "updates-406" not in keys and "comments-406" not in keys     # 406 did not move
    assert _blocked_406(b) == _blocked_406(first)                       # the reused Blocked row is the same
    views = sorted(k for k in keys if k.startswith("gh-pr-"))
    assert views == ["gh-pr-acme-shop-69"]                                # only the PR that moved
    assert b["prs"] and {p["number"] for p in b["prs"]} == {72, 69, 63, 71, 62, 13, 68, 64, 60, 48}
    assert "#400 closed" in b["since"]
    assert [t["id"] for t in b["tickets"]] == [t["id"] for t in first["tickets"]]
    day = root / "my-work" / "fixture-org" / TODAY
    reused = [json.loads(l) for l in (day / "readings.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(r["key"] == "gh-pr-acme-shop-72" and r["reused"] for r in reused)
    assert any(r["key"] == "updates-406" and r["reused"] for r in reused)


def test_a_ticket_whose_revision_changed_reads_its_updates_and_comments_again(tmp_path):
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    second = tmp_path / "second"
    shutil.copytree(FIXTURE, second)

    def bump_406(batch):
        for wi in batch["value"]:
            if wi["id"] == 406:
                wi["fields"]["System.Rev"] += 1

    _edit(second, "batch-mine.json", bump_406)
    b = run(second, extra_args=("--full", "--temp-root", str(root)))
    keys = [r["key"] for r in b["requests"]]
    assert "updates-406" in keys and "comments-406" in keys


def test_a_pull_request_whose_checks_were_running_is_viewed_again(tmp_path):
    root = tmp_path / "temp"
    first = tmp_path / "first"
    shutil.copytree(FIXTURE, first)
    view = first / "gh-pr-acme-shop-72.json"
    data = json.loads(view.read_text(encoding="utf-8"))
    data["statusCheckRollup"] = [{"status": "IN_PROGRESS", "conclusion": ""}]
    view.write_text(json.dumps(data), encoding="utf-8")
    run(first, extra_args=("--full", "--temp-root", str(root)))
    b = run(extra_args=("--full", "--temp-root", str(root)))
    keys = [r["key"] for r in b["requests"]]
    assert "gh-pr-acme-shop-72" in keys                      # updatedAt did not change, the checks had not finished
    assert "gh-pr-acme-shop-69" not in keys                  # finished checks: reused


def test_since_names_no_pull_request_change_when_github_was_not_read_in_one_run(tmp_path):
    root = tmp_path / "temp"
    down = tmp_path / "down"
    shutil.copytree(FIXTURE, down)
    (down / "gh-unavailable.txt").write_text("gh is not installed", encoding="utf-8")
    first = run(down, extra_args=("--full", "--temp-root", str(root)))
    assert first["github"]["available"] is False
    b = run(extra_args=("--full", "--temp-root", str(root)))
    assert b["github"]["available"] is True
    text = " ".join(b["since"])
    assert "GitHub not read at" in text
    assert "merged" not in text and "Waiting for review" not in text


def test_the_since_line_prints_under_the_header(tmp_path):
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    out = run(as_json=False, extra_args=("--full", "--temp-root", str(root)), env_extra={})
    lines = out.splitlines()
    close = next(i for i, l in enumerate(lines) if l.startswith("└"))
    assert re.fullmatch(r"  since \d\d:\d\d: no change", lines[close + 1])


@pytest.mark.parametrize("damaged", [
    "{not json",
    "{}",
    '{"generatedAt": "2026-12-04T08:00:00+07:00", "tickets": [{"id": 406, "rev": 9}]}',
    '{"generatedAt": "2026-12-04T08:00:00+07:00", "tickets": [], "projects": [{"pickUp": []}]}',
    '{"generatedAt": "2026-12-04T08:00:00+07:00", "tickets": [{"id": "406"}], "projects": []}',
    '{"generatedAt": "yesterday", "tickets": [], "projects": [], "prs": []}',
])
def test_a_damaged_previous_board_is_a_fresh_read(tmp_path, damaged):
    # final fix wave F7: an unreadable or old-format raw/board.json must not fail the run
    root = tmp_path / "temp"
    run(extra_args=("--full", "--temp-root", str(root)))
    day = root / "my-work" / "fixture-org" / TODAY
    (day / "raw" / "board.json").write_text(damaged, encoding="utf-8")
    readings = day / "readings.jsonl"
    before = len(readings.read_text(encoding="utf-8").splitlines())
    out = run(as_json=False, extra_args=("--full", "--temp-root", str(root)))
    lines = out.splitlines()
    close = next(i for i, l in enumerate(lines) if l.startswith("└"))
    assert lines[close + 1] == "  since: the previous board could not be read; this is a fresh read"
    assert "pick up next" in out
    second = [json.loads(l) for l in readings.read_text(encoding="utf-8").splitlines()[before:]]
    assert second and not any(r["reused"] for r in second)
