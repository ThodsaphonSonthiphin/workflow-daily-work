# workflow-daily-work

[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin%20marketplace-6d4aff?style=flat-square)](https://code.claude.com)
[![Antigravity](https://img.shields.io/badge/Antigravity-plugins%20%2B%20hooks-4285f4?style=flat-square)](#also-runs-on-antigravity)

A **Claude Code plugin marketplace** for the working day of a software engineer: design a
change, debug it, review it, study a system nobody documented, plan an effort too large
for one sitting, and file what you find as real tracker items. Each step is a named skill
you invoke on purpose — not a prompt you rewrite every morning.

Nothing reaches your tracker without a dry run and your explicit approval.

```mermaid
flowchart LR
    DAY(["your working day"]) --> DW["<b>dev-workflows</b><br/>/daily — design, debug, review,<br/>study, document, report"]

    DW -->|"findings to file"| ADO["<b>ado-backlog</b>"]
    DW -->|"findings to file"| GHB["<b>github-backlog</b>"]
    DW -->|"too big for one session"| DM["<b>decision-map</b>"]
    DAY -.->|"React repos only"| RW["<b>react-workflows</b>"]
    DAY -.->|"Mac only"| MW["<b>media-workflows</b><br/>/media-workflows:cut-vlog<br/>/media-workflows:trip-vlog"]

    ADO --> BOARD[("Azure DevOps<br/>work items")]
    GHB --> ISSUES[("GitHub Issues")]
    DM -->|"one decision per session"| DW
```

## The plugins

Each one installs on its own. Start with `dev-workflows`.

| Plugin | What it does | Start with | Requires |
|---|---|---|---|
| **dev-workflows** | The daily-work arc — design, debugging, review, system study, documents, communication. | `/dev-workflows:daily` | Python 3, the `superpowers` plugin |
| **ado-backlog** | Findings from any source — spreadsheet, audit doc, pasted list — become an **Azure DevOps** backlog, dry-run gated, with ticket links written back to the source. | `/ado-backlog:run <file>` | Azure CLI, .NET 10 SDK, Python 3 + `openpyxl` |
| **github-backlog** | The same pipeline against **GitHub Issues** — labels, a milestone, a tracking issue, write-back. | `/github-backlog:run <file>` | `gh` CLI, Python 3 + `openpyxl` |
| **decision-map** | Plan an effort too big for one agent session as a map of decision tickets, and resolve exactly one per session. Markdown in your repo or a Map home, or GitHub Issues. | `/decision-map:chart` | Python 3 (`gh` for the GitHub backend) |
| **react-workflows** | Opt-in React/TSX structure conventions. Install it only on React repos so it stays quiet during backend work. | no command — it triggers on React/TSX work | nothing |
| **media-workflows** | Opt-in. A day's footage in Meta's Edits app becomes a vlog cut on the beat of a song you pick — your style rules first, a shot plan to approve, every edit checked. Or a trip folder becomes one 9:16 and one 16:9 video per day with SPAutoCut, QA checked, with one push when it ends. Install it only on a Mac that edits video. | `/media-workflows:cut-vlog <edits project name>`, `/media-workflows:trip-vlog <trip folder>` | `cut-vlog`: a Mac with Edits and its MCP server, `ffmpeg`, Python 3.10+; `trip-vlog`: an SPAutoCut checkout, `exiftool`, `rosmo360` |

**[PLAYBOOK.md](PLAYBOOK.md) is the map of when to reach for what.** It is the page to
read second. The only command worth memorising is `/dev-workflows:daily` — typing
`/daily` finds it via autocomplete.

## Install

```text
# in Claude Code
/plugin marketplace add ThodsaphonSonthiphin/workflow-daily-work
/plugin install dev-workflows@workflow-daily-work
```

Or install the skills on their own — no marketplace, no plugin, files you own and can
edit. This works on Claude Code and on any other agent skills.sh supports:

```text
# everything
npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --all

# just one
npx skills@latest add ThodsaphonSonthiphin/workflow-daily-work --skill grill-then-plan
```

The two routes are alternatives, not steps — [INSTALL.md](INSTALL.md) explains which to
pick and what each one leaves out.

Then add whichever backlog or planning plugin you need:

```text
/plugin install ado-backlog@workflow-daily-work
/plugin install github-backlog@workflow-daily-work
/plugin install decision-map@workflow-daily-work
/plugin install react-workflows@workflow-daily-work    # React repos only
/plugin install media-workflows@workflow-daily-work    # a Mac that edits video with Edits
```

**Per-plugin setup**, once per machine:

| Plugin | Do this | Then verify |
|---|---|---|
| `dev-workflows` | Install the upstream `superpowers` plugin — several skills hand off to it, and a missing install fails quietly rather than loudly: `/plugin marketplace add anthropics/claude-plugins-official` then `/plugin install superpowers@claude-plugins-official`. | Ask for a plan and confirm the handoff lands. |
| `ado-backlog` | `pip install openpyxl`, `az login`, and set `AZDO_ORG` / `AZDO_PROJECT` to **bare names** (`Cartagena365`, `GlassHull`) — not URLs. An `AZDO_PAT` is the fallback if Entra tokens are unavailable. | `/ado-backlog:setup-check` |
| `github-backlog` | `pip install openpyxl`, `gh auth login`, and set `GH_OWNER` / `GH_REPO`. | `/github-backlog:setup-check` |

> CLI equivalents exist for every step: `claude plugin marketplace add …`,
> `claude plugin install …`. Add `--scope project` to install for a whole team (writes
> `.claude/settings.json`). Installing mid-session? `/reload-plugins` activates without a
> restart.

## A worked example

```text
/ado-backlog:run "C:\path\to\audit.xlsx"
```

The pipeline asks which columns hold what, which severities are in scope, and who to
assign to. It then shows a **dry run** — every work item it intends to create, validated
against your project's process — and stops. On your approval it creates the items and
writes each ticket link back into the source file.

Full toolkit, including its Safety gates section in full:
[`plugins/ado-backlog/README.md`](plugins/ado-backlog/README.md).
One-page cheat sheet: [`plugins/ado-backlog/QUICKSTART.md`](plugins/ado-backlog/QUICKSTART.md).

## Documentation

| Read | For |
|---|---|
| [PLAYBOOK.md](PLAYBOOK.md) | The daily arc — what to reach for, when. Start here. |
| [CONTEXT.md](CONTEXT.md) | The glossary. What "Organization", "Skill", "Decision map" mean here. |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the pipeline is built, and the recipe for adding a skill. |
| [docs/adr/](docs/adr/) | Accepted design decisions, with the trade-off each one made. |
| [CLAUDE.md](CLAUDE.md) / [AGENTS.md](AGENTS.md) | Conventions an agent or a new contributor must follow in this repo. |

Each plugin also carries its own `README.md`, and the backlog plugins carry a
`QUICKSTART.md`.

## Also runs on Antigravity

The plugins run on **Google Antigravity** as well, from this same source tree. Antigravity
does not read the Claude Code marketplace, so install them globally as native Antigravity
plugins under `~/.gemini/config/plugins/` with the bundled installer:

```bash
# install all 5 cross-platform plugins (dev-workflows, ado-backlog, github-backlog,
# decision-map, react-workflows) plus ported Antigravity hooks into ~/.gemini/config/plugins/
python scripts/install-antigravity-plugins.py

# optional: also include media-workflows (macOS only), pick specific plugins, or preview
python scripts/install-antigravity-plugins.py --include-media
python scripts/install-antigravity-plugins.py --plugins dev-workflows ado-backlog
python scripts/install-antigravity-plugins.py --dry-run

# verify the staged plugins and all 6 hook adapters end-to-end
python scripts/test_antigravity_port.py
```

What the installer stages (without modifying the Claude-native source tree or `~/.claude/`):

- **Native plugin bundles**: valid Antigravity `plugin.json` manifests with each plugin's
  `skills/`, `references/`, `scripts/`, `examples/`, and licenses, so each plugin can be
  toggled on/off independently in Antigravity Customizations.
- **Rewritten paths**: every `${CLAUDE_PLUGIN_ROOT}/...` reference in staged Markdown is
  rewritten to a real absolute path inside the installed plugin directory.
- **Ported hooks (non-invasive adapters)**: copies the original Claude hook scripts
  untouched alongside Antigravity `hooks.json` and `agy-*.py` adapters for `dev-workflows`
  (`SessionStart`, `tracker-gate`, `sitting-page-gate`, `pr-gate`, `commit-log`) and
  `ado-backlog` (`my-work-gate` `Stop` hook).

Re-run `python scripts/install-antigravity-plugins.py` after every update.

For the standalone `dev-workflows` skills-only installer (`~/.gemini/config/skills/` or
project `.agents/skills/`), see
[`plugins/dev-workflows/.antigravity/INSTALL.md`](plugins/dev-workflows/.antigravity/INSTALL.md).

Keeping personal copies of these skills under `~/.claude/skills/`?
[`docs/personal-skills-mirror.md`](docs/personal-skills-mirror.md) covers the sync script.

## License and attribution

MIT — see [LICENSE](LICENSE).

`dev-workflows` vendors a small number of skills from other MIT-licensed projects, each
with its licence kept alongside the copies:

- [obra/superpowers](https://github.com/obra/superpowers) — six review and planning
  skills, **modified** so that review steps route to this plugin's own review engine.
  See [`plugins/dev-workflows/LICENSE-superpowers`](plugins/dev-workflows/LICENSE-superpowers).
- [mattpocock/skills](https://github.com/mattpocock/skills) — vendored verbatim.
  See [`plugins/dev-workflows/LICENSE-mattpocock-skills`](plugins/dev-workflows/LICENSE-mattpocock-skills).
