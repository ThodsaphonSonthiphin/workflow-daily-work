# open-pr never says a tool wrote the pull request, and reads it back to check

```mermaid
flowchart TD
    Q{"where does open-pr keep AI attribution<br/>out of a pull request?"} -->|chosen| C["the title and description it writes,<br/>every commit message of the branch (a finding<br/>with the reword for the author's rebase),<br/>and the pull request read back from GitHub<br/>after it is opened (a footer added there is removed)"]
    Q -->|rejected| A["only the title and description:<br/>a line in an old commit still reaches the base<br/>when the repository does not squash"]
    Q -->|rejected| B["the text and the commits, no read-back:<br/>a footer a harness or a hook adds at<br/>creation is never seen"]
    Q -->|rejected| D["keep the harness's default footer:<br/>the usual behaviour, and the one the person<br/>ruled out for commits, tickets and pull requests"]
```

- **Status:** accepted
- **Date:** 2026-12-18

Decided by Pon ("c"), 2026-12-18. It rejects the obvious option on purpose: a harness adds
a "Generated with" footer and a `Co-Authored-By` trailer by default, and a reader who does
not know this rule would put them back.

An attribution line reaches a pull request in three ways: the skill writes it, an old
commit of the branch carries it, or the harness adds it when the pull request is created.
Each has its own check.

- **The text the skill writes:** no "Generated with" footer, no co-author line of a tool,
  no "written by AI" in the title or the description. This beats a harness's own
  attribution instruction.
- **The branch's commits:** every commit message between the base and the head is read
  before the draft. A commit with an attribution line is a finding that lists the commits
  and gives the reword for the rebase the author runs. open-pr rewrites no history.
- **The read-back:** after the pull request is opened or edited, its title and body are
  read from GitHub and compared with the draft. A line that says a tool wrote it is removed
  with an edit, and the person is told. Any other difference is told to the person, not
  overwritten: it may be the person's own edit (ADR 0482).

In Claude Code the footer arrives as an instruction to the model (the attribution text in
the session's system reminder), so the check of the text before the command runs sees it.
The read-back covers what comes after that check: a hook or tool that changes the text,
an edit made another way. The skill reads the pull request back itself (step 8); no hook
does it (ADR 0482, D-045). Claude Code's `attribution` setting stops the instruction at
its source: Pon set `"commit": ""`, `"pr": ""` and `"sessionUrl": false` in
`~/.claude/settings.json` on 2026-12-18 (D-045).

**A repository that requires an AI disclosure.** When the target repository's own
contributing rules ask contributors to disclose AI use, open-pr stops and tells the person
that the two rules conflict; the person decides. It neither adds the disclosure on its own
nor leaves it out silently. Proposed by Claude with the question; Pon did not object.

**What stands in place of a label.** The description always carries the test evidence and
a "Not tested" line (D-028): what a reviewer needs is what was checked, not which tool
typed it.
