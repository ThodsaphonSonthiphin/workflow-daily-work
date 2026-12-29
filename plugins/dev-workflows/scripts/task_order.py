#!/usr/bin/env python
"""
task_order.py - rank the Tasks that are ready (ADRs 0493, 0499, 0500, 0501).

resolve-the-ticket prints this script's order and reason lines; it works no order out
itself. The rank is a proposal: nothing enforces it (ADR 0493, decision 5).

  python task_order.py <tasks.json> [--json]     Tasks read from the board
  python task_order.py --table <task-table.md> [--json]
                                                 the plan, before the Tasks exist

tasks.json:
  { "tasks": [ { "id": 479, "key": "t0", "title": "Create the shared table",
                 "status": "new" | "active" | "done" | "removed",
                 "after": [478, "t1"],            ids or keys of its Predecessors
                 "tags": ["order:wait"],          order:wait | order:first-run | order:risk
                 "outside": false } ] }           true: a Predecessor that is not ranked

--table reads the `## Tasks` table of a Task table file (ADR 0496) and its `First run:`
line (ADR 0500); every Task is "new" and the row order stands in for the id.

A Task is ready when it is new and every Task it comes after is done. Ready Tasks are
ordered by, the first that differs deciding:
  1. order:wait        someone else must act - start it so the wait runs beside the work
  2. order:first-run   it is on the first path that runs
  3. blocks            how many Tasks come after it, through the whole chain - more first
  4. chain             the longest chain after it - longer first
  5. order:risk        nobody knows yet whether it can be done
  6. id                lower first (with --table: the row order)

Exit 0: ranked. Exit 1: bad input (an unknown Task named in "after", a cycle, no Tasks).
Standard library only.
"""

import json
import re
import sys

WAIT, FIRST, RISK = "order:wait", "order:first-run", "order:risk"
STATUSES = ("new", "active", "done", "removed")
KEY = re.compile(r"`([^`]+)`")
NONE_CELLS = {"-", "—", "–", "none", "n/a"}
FIRST_RUN = re.compile(r"^First run:[ \t]*(.*)$", re.M | re.I)


class BadInput(Exception):
    pass


def name(t):
    """`t0` #479, `t0`, or #479."""
    key, tid = t.get("key"), t.get("id")
    if key and tid is not None:
        return f"`{key}` #{tid}"
    return f"`{key}`" if key else f"#{tid}"


def tasks_section(text):
    """The text under the `## Tasks` heading, up to the next heading; None when absent."""
    m = re.search(r"^##[ \t]+Tasks[ \t]*$", text, re.M)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{1,2}[ \t]+\S", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def read_table(text):
    """Tasks of a Task table file's `## Tasks` table, as this script's task dicts."""
    section = tasks_section(text.replace("\r\n", "\n"))
    if section is None:
        raise BadInput("the file has no `## Tasks` table")
    fm = FIRST_RUN.search(text)
    first = set(KEY.findall(fm.group(1))) if fm else set()
    tasks = []
    for raw in section.split("\n"):
        s = raw.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells[0].lower() == "task" or all(set(c) <= set("-: ") for c in cells):
            continue
        keys = KEY.findall(cells[0])
        if not keys or len(cells) < 3:
            raise BadInput(f"malformed `## Tasks` row: {s}")
        after = [] if cells[2].lower() in NONE_CELLS else KEY.findall(cells[2])
        if not after and cells[2].lower() not in NONE_CELLS:
            raise BadInput(f"`{keys[0]}` has no After cell: write `-` for none")
        tags = [FIRST] if keys[0] in first else []
        tags += [t for t in (WAIT, RISK) if len(cells) > 3 and t in cells[3]]
        tasks.append({"key": keys[0], "title": cells[1], "status": "new",
                      "after": after, "tags": tags, "_row": len(tasks)})
    return tasks


def _index(tasks):
    """ref (key, or id as int) -> position; a ref used twice is bad input."""
    idx = {}
    for i, t in enumerate(tasks):
        if not isinstance(t, dict) or (not t.get("key") and t.get("id") is None):
            raise BadInput(f"task {i + 1} has neither a key nor an id")
        if t.get("status", "new") not in STATUSES:
            raise BadInput(f"{name(t)}: status must be one of {', '.join(STATUSES)}")
        for ref in (t.get("key"), t.get("id")):
            if ref is None or ref == "":
                continue
            if ref in idx:
                raise BadInput(f"{ref} names two Tasks")
            idx[ref] = i
    return idx


def rank(tasks):
    """{"ready": [...], "waiting": [...]} - see the module text. Raises BadInput."""
    if not tasks:
        raise BadInput("no Tasks to rank")
    idx = _index(tasks)
    n = len(tasks)
    before = [[] for _ in range(n)]   # i comes after before[i]
    after = [[] for _ in range(n)]    # after[i] come after i
    for i, t in enumerate(tasks):
        for ref in t.get("after") or []:
            if ref not in idx:
                raise BadInput(f"{name(t)} comes after {ref}, which is not in the list")
            j = idx[ref]
            if j == i:
                raise BadInput(f"{name(t)} comes after itself")
            if j not in before[i]:
                before[i].append(j)
                after[j].append(i)

    # a cycle: depth-first, three colours
    colour = [0] * n
    for start in range(n):
        if colour[start]:
            continue
        stack = [(start, iter(after[start]))]
        colour[start] = 1
        path = [start]
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                colour[node] = 2
                stack.pop()
                path.pop()
            elif colour[nxt] == 1:
                loop = path[path.index(nxt):] + [nxt]
                raise BadInput("the Tasks form a cycle: "
                               + " -> ".join(name(tasks[k]) for k in loop))
            elif colour[nxt] == 0:
                colour[nxt] = 1
                stack.append((nxt, iter(after[nxt])))
                path.append(nxt)

    status = [t.get("status", "new") for t in tasks]
    live = [s in ("new", "active") and not tasks[i].get("outside") for i, s in enumerate(status)]

    def downstream(i):
        seen, todo = set(), list(after[i])
        while todo:
            k = todo.pop()
            if k not in seen:
                seen.add(k)
                todo.extend(after[k])
        return sorted(k for k in seen if live[k])

    depth_memo = {}

    def depth(i):
        if i not in depth_memo:
            depth_memo[i] = max((1 + depth(k) for k in after[i] if live[k]), default=0)
        return depth_memo[i]

    def order_key(i):
        t = tasks[i]
        tid = t.get("id")
        return (t.get("_row", 0), tid if isinstance(tid, int) else 0, str(t.get("key") or ""))

    ready, waiting = [], []
    for i, t in enumerate(tasks):
        if status[i] != "new" or t.get("outside"):
            continue
        open_before = [k for k in before[i] if status[k] not in ("done", "removed")]
        if open_before:
            waiting.append({"task": name(t), "waits_on": [name(tasks[k]) for k in open_before]})
            continue
        tags = set(t.get("tags") or [])
        down = downstream(i)
        ready.append({"i": i, "wait": WAIT in tags, "first": FIRST in tags, "risk": RISK in tags,
                      "blocks": down, "chain": depth(i)})

    ready.sort(key=lambda r: (not r["wait"], not r["first"], -len(r["blocks"]), -r["chain"],
                              not r["risk"], order_key(r["i"])))

    out = []
    for pos, r in enumerate(ready):
        t = tasks[r["i"]]
        nxt = ready[pos + 1] if pos + 1 < len(ready) else None
        out.append({"rank": pos + 1, "task": name(t), "id": t.get("id"), "key": t.get("key"),
                    "title": t.get("title", ""), "blocks": [name(tasks[k]) for k in r["blocks"]],
                    "chain": r["chain"], "reason": _reason(r, nxt, tasks)})
    return {"ready": out, "waiting": waiting}


def _reason(r, nxt, tasks):
    """Why this Task is placed before the next one: the first criterion that differs."""
    blocks = [name(tasks[k]) for k in r["blocks"]]
    count = (f"{len(blocks)} Task{'s' if len(blocks) != 1 else ''} come"
             f"{'' if len(blocks) != 1 else 's'} after it ({', '.join(blocks)})") if blocks \
        else "no Task comes after it"
    if nxt is None:
        return "the only ready Task" if not r["wait"] and not r["first"] and not blocks \
            else _own(r, count)
    if r["wait"] != nxt["wait"]:
        return "someone else must act (order:wait) - start it so the wait runs beside the work"
    if r["first"] != nxt["first"]:
        return "it is on the first path that runs (order:first-run)"
    if len(r["blocks"]) != len(nxt["blocks"]):
        return count
    if r["chain"] != nxt["chain"]:
        return f"the chain after it is longer ({r['chain']} deep)"
    if r["risk"] != nxt["risk"]:
        return "nobody knows yet whether it can be done (order:risk)"
    return f"equal to the next by every rule - the lower id is first; {count}"


def _own(r, count):
    if r["wait"]:
        return "someone else must act (order:wait)"
    if r["first"]:
        return "it is on the first path that runs (order:first-run)"
    return count


def render(result):
    lines = []
    if result["ready"]:
        lines.append("Ready, in order:")
        for r in result["ready"]:
            title = f" {r['title']}" if r["title"] else ""
            lines.append(f" {r['rank']}. {r['task']}{title} - {r['reason']}")
    else:
        lines.append("No Task is ready.")
    if result["waiting"]:
        lines.append("Not ready:")
        for w in result["waiting"]:
            lines.append(f" {w['task']} comes after {', '.join(w['waits_on'])}")
    return "\n".join(lines)


def main(argv):
    args = [a for a in argv if a != "--json"]
    as_json = "--json" in argv
    try:
        if len(args) == 2 and args[0] == "--table":
            with open(args[1], encoding="utf-8-sig") as fh:
                tasks = read_table(fh.read())
        elif len(args) == 1:
            with open(args[0], encoding="utf-8-sig") as fh:
                data = json.load(fh)
            tasks = data.get("tasks") if isinstance(data, dict) else None
            if not isinstance(tasks, list):
                raise BadInput('the input has no "tasks" list')
        else:
            print(__doc__.strip(), file=sys.stderr)
            return 1
        result = rank(tasks)
    except (BadInput, OSError, ValueError) as e:
        print(f"task_order: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2) if as_json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
