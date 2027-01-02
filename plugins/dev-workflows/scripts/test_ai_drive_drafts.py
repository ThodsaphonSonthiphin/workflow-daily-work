"""Tests of ai_drive_drafts.py, which compares the AI Driver's Drafts with GitHub. No network: gh is replaced."""
import importlib.util, json, os, pathlib

import pytest

SCRIPT = pathlib.Path(__file__).with_name("ai_drive_drafts.py")
spec = importlib.util.spec_from_file_location("ai_drive_drafts", SCRIPT)
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)

HEAD, NEW = "a" * 40, "b" * 40
BEGAN = 1_800_000_000                       # 2027-01-15T08:00:00Z
AFTER, BEFORE = "2027-01-15T09:00:00Z", "2027-01-15T07:00:00Z"
BODY = "Rework: the seed runs twice and the second run doubles every row of the table.\n\n- **blocker** `Branch`: conflicts."
ONE = {"path": "shop/seed.py", "line": 12, "body": "**blocker**: a second run adds every row again, run with two firms"}
TWO = {"path": "shop/log.py", "line": 4, "body": "**nit**: the log does not name the table"}


@pytest.fixture
def driver(tmp_path, monkeypatch):
    """A Driver folder with one Draft for PR 62, and a GitHub that the test can change."""
    class World:
        root = tmp_path / "prs"
        view = {"state": "OPEN", "headRefOid": HEAD, "baseRefName": "develop", "mergeable": "MERGEABLE"}
        reviews, comments, under = [], [], []

        def draft(self, number=62, name="aaaaaaa", began=BEGAN, state=ad.WAITING, replies=(), base="develop", **more):
            folder = self.root / f"{number}-{name}"
            folder.mkdir(parents=True)
            files = {"draft.json": {}, "state.json": {"state": state} | more,
                     "pr.json": {"number": number, "title": "Seed", "author": "dana", "head": HEAD, "base": base,
                                 "started": began},
                     "payload.json": {"review": {"commit_id": HEAD, "event": "REQUEST_CHANGES", "body": BODY,
                                                 "comments": [ONE, TWO]}, "replies": list(replies)}}
            for file, text in files.items():
                (folder / file).write_text(json.dumps(text), encoding="utf-8")
                os.utime(folder / file, (began, began))
            return folder

        def post(self, body=BODY, comments=(ONE, TWO), at=AFTER, state="CHANGES_REQUESTED", who="pon", commit=HEAD):
            number = len(self.reviews) + 1
            self.reviews = [*self.reviews, {"id": number, "user": {"login": who}, "state": state, "body": body,
                                            "commit_id": commit, "submitted_at": at, "html_url": f"https://x/{number}"}]
            self.comments = [*self.comments, *({**c, "pull_request_review_id": number} for c in comments)]

        def gh(self, *args):
            if args[:2] == ("api", "user"):
                return {"login": "pon"}
            if args[:2] == ("pr", "view"):
                return self.view
            if args[:2] == ("pr", "list"):
                return self.under
            return [self.reviews if "/reviews" in args[-1] else self.comments]

        def says(self, number=62):
            return ad.report(self.root, "contoso/shop", "pon", number)

        def next(self, number=62):
            return self.says(number).split("NEXT: ")[1]

    world = World()
    world.root.mkdir()
    monkeypatch.setattr(ad, "gh", world.gh)
    monkeypatch.setattr(ad, "HOME", tmp_path)
    (tmp_path / "config.json").write_text(json.dumps({"pr_folder": str(world.root), "pr_repo": "contoso/shop"}))
    return world


def test_a_draft_that_nobody_sent_is_rechecked(driver):
    driver.draft()
    said = driver.says()
    assert "2 line comments, 0 thread replies" in said and "2 blocker, 0 major, 1 nit" in said and "(dana)" in said
    assert driver.next() == "recheck the Draft (head is still aaaaaaa)" and "ALREADY" not in said


def test_the_same_review_on_github_is_found(driver):
    driver.draft()
    driver.post()
    assert "ALREADY POSTED by pon" in driver.says() and driver.next().startswith("discard the Draft in the AI Driver; never")


def test_a_review_that_was_edited_before_it_was_posted_is_found_and_the_differences_are_named(driver):
    driver.draft()
    driver.post(body="Another summary altogether", comments=(ONE, TWO | {"body": "**nit**: the log does not name its table"}))
    said = driver.says()
    assert "ALREADY POSTED" in said and "other words: shop/log.py:4" in said and "other words: shop/seed.py" not in said


def test_a_review_with_other_line_comments_is_found_by_its_summary(driver):
    driver.draft()
    driver.post(comments=())
    said = driver.says()
    assert "ALREADY POSTED" in said and "2 only in the Draft" in said


@pytest.mark.parametrize("other", [
    {"at": BEFORE},                                         # an earlier review of the same commit
    {"who": "sam"},                                         # somebody else's
    {"commit": NEW},                                        # of another commit
    {"body": "Looks fine to me", "comments": ()},           # another text
    {"body": "", "comments": (ONE | {"body": "why this number?"}, TWO | {"body": "typo"})},     # the same lines only
])
def test_another_review_is_not_taken_for_the_draft(driver, other):
    driver.draft()
    driver.post(**other)
    assert "ALREADY" not in driver.says() and driver.next().startswith("recheck")


def test_a_send_that_was_begun_is_finished_and_not_discarded(driver):
    driver.draft(sending="REQUEST_CHANGES", posted="https://x/1")
    driver.post()
    assert driver.next().startswith("finish the send")


@pytest.mark.parametrize("change, words", [
    ({"state": "MERGED"}, "discard the Draft: the PR is not open"),
    ({"headRefOid": NEW}, "review again in the AI Driver: new commits (aaaaaaa -> bbbbbbb)"),
    ({"baseRefName": "main"}, "discard, then review again: the base changed (develop -> main)"),
])
def test_github_moved(driver, change, words):
    driver.draft()
    driver.view = driver.view | change
    assert driver.next().startswith(words)


def test_an_unfinished_review_of_the_user_comes_first(driver):
    driver.draft()
    driver.post(state="PENDING", at=None)
    assert driver.next().startswith("finish or delete the user's own unfinished review")


def test_replies_are_named_before_a_discard(driver):
    driver.draft(replies=[{"body": "done"}])
    driver.post()
    assert "check on GitHub that they are there" in driver.says()


def test_what_it_is_built_on(driver):
    driver.draft(base="wave-1")
    driver.view = driver.view | {"baseRefName": "wave-1"}
    driver.under = [{"number": 61}]
    assert "built on open PR 61 (wave-1)" in driver.says()


def test_a_release_from_develop_is_not_a_base(driver):
    driver.draft()
    driver.under = [{"number": 70}]
    assert "built on" not in driver.says()


def test_a_draft_that_changed_or_was_never_shown_says_so(driver):
    folder = driver.draft()
    os.utime(folder / "draft.json", (BEGAN + 60, BEGAN + 60))
    assert "changed after it was last shown" in driver.says()
    (folder / "payload.json").unlink()
    assert "was never shown" in driver.says()


def test_the_newest_review_counts_and_only_waiting_ones_are_listed(driver):
    driver.draft(name="old", began=BEGAN - 100)
    driver.draft(name="new", state="done")
    driver.draft(number=64)
    assert ad.newest(driver.root, 62).name == "62-new" and ad.waiting(driver.root) == [64]
    assert driver.next().startswith("nothing")


def test_one_that_fails_does_not_hide_the_others(driver, monkeypatch, capsys):
    driver.draft()
    (driver.draft(number=64) / "pr.json").write_text('{"started": 1}')
    assert ad.main(["62", "64"]) == 1
    said = capsys.readouterr().out
    assert "NEXT: recheck" in said and "PR 64: NOT CHECKED, KeyError" in said


def test_no_driver_on_this_machine(driver, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ad, "HOME", tmp_path / "nowhere")
    assert ad.main([]) == 2 and "Cannot check the Drafts" in capsys.readouterr().err


def test_nothing_waits(driver, capsys):
    assert ad.main([]) == 0 and "No Draft waits" in capsys.readouterr().out
