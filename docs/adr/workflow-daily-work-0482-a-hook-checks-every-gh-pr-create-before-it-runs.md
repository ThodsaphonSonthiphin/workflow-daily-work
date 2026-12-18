# A hook checks every `gh pr create` before it runs

```mermaid
flowchart TD
    Q{"what makes open-pr's rules hold<br/>every time a pull request is opened?"} -->|chosen| A["a PreToolUse hook checks every gh pr create<br/>and gh pr edit on the machine, denies a failed<br/>check and answers ask when all pass;<br/>the read-back after opening is a step of the skill"]
    Q -->|rejected| B["the skill's wording alone: a session that<br/>does not load the skill, or skips a step,<br/>opens the pull request anyway"]
    Q -->|rejected| C["a hook that acts only while the skill is loaded:<br/>the way past the rules is not to call the skill"]
    Q -->|rejected| D["also deny git rebase and git push --force:<br/>a rule of the whole machine, not of this skill;<br/>its own hook and its own ticket"]
    Q -->|rejected| F["also a PostToolUse and a Stop hook that read the<br/>pull request back and hold the turn while it says<br/>a tool wrote it: they re-check text the PreToolUse<br/>hook already checked; the footer is turned off at<br/>its source by Claude Code's attribution setting"]
    Q -->|rejected| E["the Stop hook holds the turn on any difference<br/>from the draft, marked due when PreToolUse asks:<br/>a declined edit, an unreadable GitHub or the<br/>person's own edit held the turn and re-sent<br/>an edit the person had refused"]
```

- **Status:** accepted
- **Date:** 2026-12-18
- **Builds on:** ADR 0456 (a direct create is stopped), ADR 0458 (a failed check stops with no override), ADR 0459 (the gate installs with the skills), ADR 0481 (no attribution, read back)

Decided by Pon, 2026-12-18: "สกิลต้องมี hook บังคับทุกส่วนที่สำคัญ", then "รับกลุ่ม 1 และ 2 จับ gh pr create ทุกครั้ง".

## Before the command runs (PreToolUse)

On every `gh pr create` and `gh pr edit`, whether or not open-pr was loaded. A failed check
denies the command with its reason; an error in the hook denies too (fail closed).

| check | from |
|---|---|
| the description comes from a file (`--body-file`): no `--fill`, no body on the command line, so the hook can read it | this ADR |
| the title and the description carry no AI attribution | ADR 0481 |
| no keyword that changes a ticket's State stands before `AB#<id>` or `#<id>` | D-029 |
| the required parts are there: Work item, Depends on, Tests, Not tested, What needs your approval | D-028 |
| the branch on the remote is this clone's head commit (`--head` opens the pull request from the remote's copy), and the base's tip is in it, so it is not behind its base and not in conflict with it; the hook measures this with git itself | D-030 |
| the skill's check record exists for this head commit, holds no blocker the skill declared, and its title, description and base are the ones the command sends | D-031, D-040 |
| in a tracker project, the Work item line names a ticket (`AB#<id>` for an `ado-*` folder, `#<id>` for a `gh-*` one); a `#<n>` elsewhere does not count | D-041 |

A `gh pr` command the hook cannot read is denied too: a value or an argument held in a
shell variable or a PowerShell splat. It reads the shapes a command takes (a bash `\`
line continuation, `--flag="value"`, a quoted flag name, `gh pr -R <repo> <verb>`, a
wrapper such as `env`, `command` or `time`, a command handed to another shell as
`bash -lc "..."`) and fails closed on what it cannot parse.

When every check passes the hook answers "ask": the harness asks the person, with the
title, the base and ready or draft (D-035). In auto mode the harness shows that prompt
(Claude Code hooks reference: "a PreToolUse hook's "ask" normally sends the tool call to the
permission prompt, and the classifier doesn't decide it"; the page lists exceptions); in a
non-interactive `-p` run an ask is a denial. Its behaviour under `bypassPermissions` is not
documented and was not measured. The hook never answers "allow".

## After the pull request is opened: no hook (D-045)

The pull request is read back by open-pr itself (step 8, ADR 0481), not by a hook. A hook
that read it back at the end of the turn was built and dropped on 2026-12-18. The
PreToolUse hook has already checked the text before the command runs, so such a hook
re-checks text that was checked; it can only see a change made on GitHub afterwards, and in
MG-Elevate's last 12 pull requests every change to a description was its author's own. The
footer it was meant to catch comes from Claude Code's instruction to the model, which is
turned off at its source in `~/.claude/settings.json` (`"attribution": {"commit": "",
"pr": "", "sessionUrl": false}`). Its first version also held the turn when nothing was
wrong: it was due as soon as PreToolUse asked, so a declined edit, a declined create on a
reused branch and a GitHub error each held the turn three times and told Claude to send
the edit again.

`--install` removes a PostToolUse or Stop entry of this gate that an older install left in
`~/.claude/settings.json`, and the script does nothing when such an entry calls it.

## What no hook checks

These stay rules of the skill, and the hook does not claim them:

- whether the pull request on GitHub still holds the draft after it was opened (the skill reads it back);
- whether a test count was really measured: the hook sees that the line is there, not that it is true;
- whether the opening paragraph and the check table say what the ticket asks;
- a secret in the diff: only known shapes could be matched, so the hook does not pretend to guard it;
- whether the findings in the check record are complete: the skill writes them, and the hook refuses only a blocker the skill declared;
- a command the hook cannot see as one: a script file, `eval`, an alias. The hook guards against slips, not against someone set on getting past it.
