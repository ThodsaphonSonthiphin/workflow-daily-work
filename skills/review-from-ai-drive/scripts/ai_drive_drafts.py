"""The Drafts of the AI Driver that wait for the user, against GitHub as it is now. Reads only.

    python -I -X utf8 ai_drive_drafts.py                 every Draft that waits
    python -I -X utf8 ai_drive_drafts.py 62 64           only these pull requests, also when they do not wait

Each Draft ends with one NEXT line. The Driver's folder is AI_DRIVER_HOME, as for the Driver itself.
"""
import difflib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("AI_DRIVER_HOME", r"C:\runbook\ai-driver"))     # the Driver's own default
WAITING = "waiting for Pon to read the draft"       # the Driver's word for this state
SAME_BODY = 0.9             # a posted summary this close to the Draft's is the Draft, perhaps edited
SAME_COMMENT = 0.5          # a comment on the same line with this much of the same words
LONG = 25                   # line comments
WEIGHTS = ("blocker", "major", "nit")
MAIN = ("develop", "main", "master")        # a pull request from one of these is a release, not a base


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def gh(*args: str):
    done = subprocess.run(["gh", *args], capture_output=True, encoding="utf-8", timeout=60)
    if done.returncode:
        raise RuntimeError(f"gh {' '.join(args)}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def pages(path: str) -> list:
    return [item for page in gh("api", "--paginate", "--slurp", path) for item in page]


def newest(root: Path, number: int) -> Path | None:
    """The folder of the last review of this pull request, as the Driver chooses it."""
    found = [p.parent for p in root.glob(f"{number}-*/pr.json") if (p.parent / "state.json").exists()]
    return max(found, key=lambda f: load(f / "pr.json").get("started") or 0, default=None)


def waiting(root: Path) -> list[int]:
    numbers = {int(p.parent.name.split("-")[0]) for p in root.glob("[0-9]*-*/pr.json")}
    return sorted(n for n in numbers
                  if (f := newest(root, n)) and load(f / "state.json")["state"] == WAITING)


def alike(one: str, other: str) -> float:
    return difflib.SequenceMatcher(None, one.split(), other.split(), autojunk=False).ratio()


def places(comments: list[dict]) -> dict[tuple, str]:
    return {(c["path"], c.get("line") or c.get("original_line")): c["body"] for c in comments}


def submitted(review: dict) -> float:
    return datetime.fromisoformat(review["submitted_at"].replace("Z", "+00:00")).timestamp()


def posted(draft: dict, pr: dict, mine: list[dict], comments: list[dict]) -> tuple[dict, dict] | None:
    """The review on GitHub that is this Draft, perhaps with other words, and its comments; the newest.
    One from before the Driver's review began is an earlier review, not this Draft."""
    want = places(draft["comments"])
    for review in reversed(mine):
        if (review["state"] == "PENDING" or review["commit_id"] != pr["head"]
                or submitted(review) < (pr.get("started") or 0)):
            continue
        there = places([c for c in comments if c["pull_request_review_id"] == review["id"]])
        same = [k for k in there.keys() & want.keys() if alike(there[k], want[k]) >= SAME_COMMENT]
        if alike(review["body"] or "", draft["body"]) >= SAME_BODY or len(same) * 2 > len(want) > 0:
            return review, there
    return None


def next_step(state: dict, pr: dict, now: dict, mine: list[dict], found: bool) -> str:
    if state["state"] != WAITING:
        return "nothing: no Draft waits for this PR"
    if state.get("sending"):
        return "finish the send that was begun: the same button on the Driver page; do not discard"
    if found:
        return "discard the Draft in the AI Driver; never send it, GitHub has this review already"
    if now["state"] != "OPEN":
        return "discard the Draft: the PR is not open any more"
    if now["headRefOid"] != pr["head"]:
        return f"review again in the AI Driver: new commits ({pr['head'][:7]} -> {now['headRefOid'][:7]})"
    if now["baseRefName"] != pr["base"]:
        return f"discard, then review again: the base changed ({pr['base']} -> {now['baseRefName']})"
    if any(r["state"] == "PENDING" for r in mine):
        return ("finish or delete the user's own unfinished review on GitHub first; the Driver refuses to send "
                "until then")
    return f"recheck the Draft (head is still {pr['head'][:7]})"


def report(root: Path, repo: str, me: str, number: int) -> str:
    folder = newest(root, number)
    if not folder:
        return f"PR {number}: the Driver has no review of it."
    pr, state = load(folder / "pr.json"), load(folder / "state.json")
    payload = load(folder / "payload.json") if (folder / "payload.json").exists() else {}
    draft = payload.get("review")
    with ThreadPoolExecutor() as pool:
        asked = pool.submit(pages, f"repos/{repo}/pulls/{number}/reviews?per_page=100")
        written = pool.submit(pages, f"repos/{repo}/pulls/{number}/comments?per_page=100")
        under = pool.submit(gh, "pr", "list", "-R", repo, "--state", "open", "--head", pr["base"],
                            "--json", "number")
        now = gh("pr", "view", str(number), "-R", repo, "--json", "state,headRefOid,baseRefName,mergeable")
        reviews, comments, below = asked.result(), written.result(), under.result()

    said = [f"PR {number}  {pr['title']}  ({pr['author']})", f"  folder: {folder}",
            f"  Driver state: {state['state']}"]
    if draft:
        texts = [c["body"] for c in draft["comments"]] + draft["body"].splitlines()
        count = {w: sum(t.lstrip("- ").startswith(f"**{w}**") for t in texts) for w in WEIGHTS}
        lines, replies = len(draft["comments"]), payload.get("replies") or []
        said.append(f"  Draft: {draft['event']}, {lines} line comments{' (LONG)' if lines > LONG else ''}, "
                    f"{len(replies)} thread replies; all findings, also those in the summary: "
                    + ", ".join(f"{count[w]} {w}" for w in WEIGHTS))
        if (folder / "draft.json").stat().st_mtime > (folder / "payload.json").stat().st_mtime:
            said.append("  CAREFUL: the Draft changed after it was last shown: run python -m driver draft "
                        f"{number}, then this again")
    elif state["state"] == WAITING:
        said.append(f"  CAREFUL: the Draft was never shown, so it was not compared with GitHub: run python -m "
                    f"driver draft {number}, then this again")

    mine = [r for r in reviews if (r["user"] or {}).get("login") == me]
    others = [f"{(r['user'] or {}).get('login')} {r['state']}" for r in reviews
              if r not in mine and (r["body"] or r["state"] != "COMMENTED")]
    said.append(f"  GitHub: {now['state']}, mergeable {now['mergeable']}, other reviews: {', '.join(others) or 'none'}")
    if below and pr["base"] not in MAIN:
        said.append(f"  built on open PR {', '.join(str(b['number']) for b in below)} ({pr['base']})")

    found = posted(draft, pr, mine, comments) if draft else None
    if found:
        review, there = found
        want = places(draft["comments"])
        changed = sorted((k for k in there.keys() & want.keys() if there[k].split() != want[k].split()), key=str)
        left = sorted(want.keys() - there.keys(), key=str)
        said.append(f"  ALREADY POSTED by {me} at {review['submitted_at']} ({review['state']}): {review['html_url']}")
        said.append(f"    {len(there)} line comments there, {len(want)} in the Draft, {len(changed)} with other words, "
                    f"{len(left)} only in the Draft")
        said += [f"      other words: {path}:{line}" for path, line in changed]
        said += [f"      only in the Draft: {path}:{line}" for path, line in left]
        if payload.get("replies") and state["state"] == WAITING:
            said.append("    CAREFUL: the Draft also holds thread replies: check on GitHub that they are there "
                        "before it is discarded")
    return "\n".join([*said, f"  NEXT: {next_step(state, pr, now, mine, bool(found))}"])


def main(args: list[str]) -> int:
    try:
        settings = load(HOME / "config.json")
        root, repo = Path(settings["pr_folder"]), settings["pr_repo"]
        numbers = [int(a) for a in args] or waiting(root)
        if not numbers:
            print("No Draft waits for the user.")
            return 0
        me = gh("api", "user")["login"]
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"Cannot check the Drafts: {type(error).__name__}: {error}", file=sys.stderr)
        return 2

    def one(number: int) -> tuple[bool, str]:
        try:
            return True, report(root, repo, me, number)
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as error:
            return False, f"PR {number}: NOT CHECKED, {type(error).__name__}: {error}"
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(one, numbers))
    print("\n\n".join([f"{repo}, clone {settings.get('pr_clone', 'not set')}", *(text for _, text in done)]))
    return 0 if all(good for good, _ in done) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
