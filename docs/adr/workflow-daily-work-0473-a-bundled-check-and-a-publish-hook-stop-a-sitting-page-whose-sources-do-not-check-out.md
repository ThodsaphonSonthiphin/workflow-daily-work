# A bundled check and a publish hook stop a Sitting page whose sources do not check out

```mermaid
flowchart TD
    Q{"how is a Sitting page kept from<br/>stating what no source says?"} -->|chosen| A["a: the page carries a JSON block of the sitting;<br/>check-sitting-page.py checks it before every publish;<br/>a PreToolUse hook on the artifact publish tools<br/>denies a sitting page that fails, with no override"]
    Q -->|rejected| B["b: the script alone, run because the skill says so -<br/>a skipped step is itself the failure,<br/>and nothing would catch it"]
    Q -->|rejected| C["c: prose rules in SKILL.md only, as today -<br/>a wrong path:line or an unmarked guess<br/>reaches the person unseen"]
```

Status: accepted (Pon, 2026-12-06, "a", on Claude's recommendation).

The page draws facts as pictures (ADRs 0467-0469), and a picture looks certain. A *cited* mark
with a line number nobody opened, a shape with no number, or an *assumed* step that never
reaches the note's client questions would teach the person something false. ADR 0067 holds here:
a rule a model must follow is checked by a runnable lint, not by prose.

What the check does, on the sitting's JSON block (one per page, in the shape er-diagram's model
uses, ADR 0398: every node and numbered arrow, its mark or marks, its place, and for *cited* a
short quote taken word for word from the source):

- every node and every numbered arrow in the Mermaid text has an entry in the block, and every
  entry is drawn; numbers run without gaps;
- each shape's line style is the weakest of its marks (ADR 0469);
- each *cited* entry's file exists and its quote appears within the cited lines;
- each *assumed* entry has a line under the note's *Questions for the client or BA*;
- every picture has its legend on the page;
- a flow line carries no reason words (because, so that, เพราะ, เพื่อ) - a coarse check that
  warns, it does not stop.

What it cannot check, and the page does not claim: that a quote that exists means what the line
says, whether the verdict on an answer is right, or whether *general knowledge* is true. Those
stay with the person reading.

Consequences:
- The skill ships `scripts/check-sitting-page.py`; the skill runs it before every publish, and a
  failure is fixed (read the source again, or lower the mark to *assumed*) before the page goes
  out. In Antigravity, which has no hook, that instruction is the only guard.
- A source not on disk (a ticket read through an API, a person in the chat) is saved as text
  under the note's folder first, and the entry cites the saved copy as its evidence beside its
  human place (`#197 comment 3`). Where it cannot be saved, the check warns and does not stop.
- A PreToolUse hook on `publish_version` and `publish_files` runs the check on any page that
  carries the sitting block, and denies the call when it fails, with no override (as ADR 0458).
  Pages without the block pass untouched: the requirement holds only where a Sitting page is
  published. `edit_version` on an artifact a Business note's `page` column names is denied, since
  the hook cannot see the whole page it would make; a sitting page is republished whole. Before
  the sitting's first row is written the note does not yet name the page, so in that one gap the
  skill's own rule (never `edit_version` a Sitting page) is the only guard.
- The note's `page` column is not checked: its row is written after the card is published
  (SKILL.md step ⑥), so at publish time the check could see only earlier rows.
- When the skill, in Claude Code, finds the hook not installed, it says so in one line with the
  install command and runs the sitting in the chat with no page (ADR 0463's no-page path), as
  ADR 0459's self-check stops before a tracker write.
- The hook is registered both in the plugin's `hooks.json` and by an install script into
  `~/.claude/settings.json`, and the skill checks it is installed, as ADR 0459 does for the
  tracker gate (on `main`: the hook script's `--install` mode, a small
  `scripts/install-*.ps1`, and a step in `scripts/sync-personal-skills.ps1`).
