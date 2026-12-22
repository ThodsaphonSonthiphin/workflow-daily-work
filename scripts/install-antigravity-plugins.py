#!/usr/bin/env python3
"""Install workflow-daily-work plugins globally as native Google Antigravity plugins.

Stages each plugin into ~/.gemini/config/plugins/<name>/ with:
  - a valid Antigravity plugin.json manifest,
  - skills/, references/, scripts/, examples/, README.md, and LICENSE*,
  - ${CLAUDE_PLUGIN_ROOT}/... paths in staged Markdown rewritten to real absolute paths,
  - untouched Claude Code hook scripts + Antigravity hook adapters & hooks.json
    (from plugins/<name>/.antigravity/hooks* when present).

The source repository and any Claude Code installation are never modified.

Usage:
    python scripts/install-antigravity-plugins.py
    python scripts/install-antigravity-plugins.py --include-media
    python scripts/install-antigravity-plugins.py --plugins dev-workflows ado-backlog
    python scripts/install-antigravity-plugins.py --dest /tmp/test-plugins
    python scripts/install-antigravity-plugins.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO_PLUGINS = REPO_ROOT / "plugins"
DEFAULT_DEST = Path.home() / ".gemini" / "config" / "plugins"

REPO_URL = "https://github.com/ThodsaphonSonthiphin/workflow-daily-work"
AUTHOR = {
    "name": "ThodsaphonSonthiphin",
    "url": "https://github.com/ThodsaphonSonthiphin",
}

DEFAULT_PLUGIN_ORDER = (
    "dev-workflows",
    "ado-backlog",
    "github-backlog",
    "decision-map",
    "react-workflows",
)

PLUGIN_META = {
    "dev-workflows": {
        "displayName": "Dev Workflows",
        "description": (
            "Daily engineering workflow toolkit: design, debugging, PR review, "
            "system study, documentation, and communication skills anchored by /daily."
        ),
        "suggestedPrompts": [
            "Start my daily dev workflow menu",
            "Grill my plan then write an implementation plan",
            "Review my current pull request",
        ],
    },
    "ado-backlog": {
        "displayName": "ADO Backlog Toolkit",
        "description": (
            "Turn findings from any source into an Azure DevOps backlog with "
            "dry-run gating, ticket write-back, and my-work prioritization."
        ),
        "suggestedPrompts": [
            "Check my Azure DevOps auth and setup",
            "Pick my next Azure DevOps work item with my-work",
            "Turn findings from a file into an Azure DevOps backlog",
        ],
    },
    "github-backlog": {
        "displayName": "GitHub Backlog Toolkit",
        "description": (
            "Turn findings from any input into GitHub Issues with labels, "
            "milestones, visual dry-run gating, and link write-back."
        ),
        "suggestedPrompts": [
            "Check my GitHub backlog auth and setup",
            "Show my assigned GitHub issues and priorities",
            "Turn findings from a file into GitHub Issues",
        ],
    },
    "decision-map": {
        "displayName": "Decision Map",
        "description": (
            "Plan multi-session engineering efforts as a map of decision tickets "
            "(local markdown or GitHub Issues) and resolve one per session."
        ),
        "suggestedPrompts": [
            "Chart a decision map for this initiative",
            "Work the next open ticket on my decision map",
            "Lint my current decision map for gaps",
        ],
    },
    "react-workflows": {
        "displayName": "React Workflows",
        "description": (
            "Opt-in React/TSX component structure conventions (UI, hook, types, "
            "Redux slice) and pre-code planning flowcharts."
        ),
        "suggestedPrompts": [
            "Plan and structure a new React/TSX component",
            "Refactor this React component to separate UI, hook, and types",
            "Audit this React folder against react-structure conventions",
        ],
    },
    "media-workflows": {
        "displayName": "Media Workflows",
        "description": (
            "Opt-in macOS vlog editing workflows (cut-vlog for Edits beat sync "
            "and trip-vlog for SPAutoCut)."
        ),
        "suggestedPrompts": [
            "Cut a vlog on the beat with cut-vlog",
            "Process a trip footage folder with trip-vlog",
        ],
    },
}

COPY_SUBDIRS = ("skills", "references", "scripts", "examples")
REAL_REF_RE = re.compile(r"\$\{CLAUDE_(?:PLUGIN_ROOT|SKILL_DIR)\}/[A-Za-z0-9_]")
SINGLE_QUOTED_YAML_LINE_RE = re.compile(r"^([a-zA-Z0-9_-]+:\s*)'(.*)'\s*$")


def _ignore(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if n == "__pycache__" or n.endswith((".pyc", ".pyo"))}


def _fwd(p: Path) -> str:
    return str(p).replace("\\", "/")


def build_manifest(plugin_name: str, src_dir: Path) -> dict:
    src_manifest_path = src_dir / ".claude-plugin" / "plugin.json"
    src_manifest = json.loads(src_manifest_path.read_text(encoding="utf-8"))
    meta = PLUGIN_META[plugin_name]
    return {
        "name": plugin_name,
        "displayName": meta["displayName"],
        "version": src_manifest.get("version", "1.0.0"),
        "description": meta["description"],
        "author": AUTHOR,
        "homepage": REPO_URL,
        "repository": REPO_URL,
        "suggestedPrompts": meta["suggestedPrompts"],
    }


def sanitize_single_quoted_frontmatter(text: str) -> str:
    """Escape unescaped single quotes inside single-quoted YAML frontmatter scalars.

    Antigravity uses a strict YAML parser for SKILL.md frontmatter; an unescaped
    apostrophe inside `'...'` (such as `ticket's`) causes the skill to be dropped.
    This only adjusts the staged copy; source SKILL.md files stay untouched.
    """
    if not text.startswith("---"):
        return text
    end = text.find("\n---", 3)
    if end == -1:
        return text
    head = text[3:end]
    tail = text[end:]
    fixed_lines = []
    changed = False
    for line in head.splitlines():
        m = SINGLE_QUOTED_YAML_LINE_RE.match(line)
        if m:
            prefix, inner = m.group(1), m.group(2)
            # Replace single apostrophes that are not already doubled ('')
            escaped = re.sub(r"(?<!')'(?!')", "''", inner)
            if escaped != inner:
                line = f"{prefix}'{escaped}'"
                changed = True
        fixed_lines.append(line)
    if not changed:
        return text
    return "---" + "\n".join(fixed_lines) + tail


def rewrite_markdown(dest_dir: Path) -> tuple[int, list[str]]:
    base_fwd = _fwd(dest_dir)
    replacements = {
        "${CLAUDE_PLUGIN_ROOT}/references/": f"{base_fwd}/references/",
        "${CLAUDE_PLUGIN_ROOT}/scripts/": f"{base_fwd}/scripts/",
        "${CLAUDE_PLUGIN_ROOT}/skills/": f"{base_fwd}/skills/",
    }
    total_rewrites = 0
    leftovers: list[str] = []

    for sub in ("skills", "references"):
        sub_dir = dest_dir / sub
        if not sub_dir.is_dir():
            continue
        for md in sub_dir.rglob("*.md"):
            text = md.read_text(encoding="utf-8")
            new_text = text
            for old, new in replacements.items():
                c = new_text.count(old)
                if c:
                    new_text = new_text.replace(old, new)
                    total_rewrites += c
            if md.name == "SKILL.md":
                new_text = sanitize_single_quoted_frontmatter(new_text)
            if new_text != text:
                md.write_text(new_text, encoding="utf-8", newline="\n")
            if REAL_REF_RE.search(new_text):
                leftovers.append(str(md))
    return total_rewrites, leftovers


def verify_paths(dest_dir: Path) -> list[str]:
    base_fwd = _fwd(dest_dir)
    pat = re.compile(re.escape(base_fwd) + r"/([A-Za-z0-9_./-]+)")
    missing: list[str] = []
    for sub in ("skills", "references"):
        sub_dir = dest_dir / sub
        if not sub_dir.is_dir():
            continue
        for md in sub_dir.rglob("*.md"):
            text = md.read_text(encoding="utf-8")
            for m in pat.finditer(text):
                rel = m.group(1).rstrip(".,;:)")
                target = dest_dir / rel
                if not target.exists():
                    missing.append(f"{md.relative_to(dest_dir)} -> {rel}")
    return missing


def stage_hooks(src_dir: Path, dest_dir: Path) -> bool:
    """Copy untouched Claude hook scripts + Antigravity adapters and hooks.json."""
    agy_dir = src_dir / ".antigravity"
    agy_hooks_json = agy_dir / "hooks.json"
    if not agy_hooks_json.is_file():
        return False

    dest_hooks = dest_dir / "hooks"
    dest_hooks.mkdir(parents=True, exist_ok=True)

    # 1. Copy untouched original Claude hook scripts (.py only)
    src_hooks = src_dir / "hooks"
    if src_hooks.is_dir():
        for py_file in sorted(src_hooks.glob("*.py")):
            shutil.copy2(py_file, dest_hooks / py_file.name)

    # 2. Copy Antigravity adapter scripts
    agy_hooks_dir = agy_dir / "hooks"
    if agy_hooks_dir.is_dir():
        for py_file in sorted(agy_hooks_dir.glob("*.py")):
            shutil.copy2(py_file, dest_hooks / py_file.name)

    # 3. Copy Antigravity plugin-root hooks.json and validate JSON
    dest_hooks_json = dest_dir / "hooks.json"
    shutil.copy2(agy_hooks_json, dest_hooks_json)
    json.loads(dest_hooks_json.read_text(encoding="utf-8"))
    return True


def install_plugins(plugin_names: list[str], dest_root: Path, dry_run: bool = False) -> tuple[list[dict], bool]:
    if not dry_run:
        dest_root.mkdir(parents=True, exist_ok=True)

    summary = []
    had_errors = False

    for plugin_name in plugin_names:
        src_dir = REPO_PLUGINS / plugin_name
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Plugin not found: {src_dir}")
        dest_dir = dest_root / plugin_name

        if dry_run:
            skills_count = len(
                [p for p in (src_dir / "skills").iterdir() if (p / "SKILL.md").is_file()]
            )
            has_hooks = (src_dir / ".antigravity" / "hooks.json").is_file()
            summary.append({
                "plugin": plugin_name,
                "dest": str(dest_dir),
                "skills": skills_count,
                "hooks": has_hooks,
                "dryRun": True,
            })
            continue

        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        dest_dir.mkdir(parents=True)

        manifest = build_manifest(plugin_name, src_dir)
        (dest_dir / "plugin.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
        )

        for fname in sorted(p.name for p in src_dir.iterdir() if p.is_file()):
            if fname == "README.md" or fname.startswith("LICENSE"):
                shutil.copy2(src_dir / fname, dest_dir / fname)

        for sub in COPY_SUBDIRS:
            sub_src = src_dir / sub
            if sub_src.is_dir():
                shutil.copytree(sub_src, dest_dir / sub, ignore=_ignore)

        rewrites, leftovers = rewrite_markdown(dest_dir)
        missing = verify_paths(dest_dir)
        has_hooks = stage_hooks(src_dir, dest_dir)

        skills_count = len(
            [p for p in (dest_dir / "skills").iterdir() if (p / "SKILL.md").is_file()]
        )
        parsed = json.loads((dest_dir / "plugin.json").read_text(encoding="utf-8"))
        assert parsed["name"] == plugin_name

        summary.append({
            "plugin": plugin_name,
            "version": manifest["version"],
            "skills": skills_count,
            "hooks": has_hooks,
            "rewrites": rewrites,
            "leftovers": leftovers,
            "missing_refs": missing,
        })
        if leftovers or missing:
            had_errors = True

    return summary, had_errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Install workflow-daily-work as native global Antigravity plugins."
    )
    ap.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help="Target Antigravity plugins directory (default: ~/.gemini/config/plugins)",
    )
    ap.add_argument(
        "--plugins",
        nargs="+",
        choices=list(PLUGIN_META.keys()),
        help="Specific plugins to install (default: all 5 non-Mac plugins)",
    )
    ap.add_argument(
        "--include-media",
        action="store_true",
        help="Also install media-workflows (macOS only)",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be installed without writing anything",
    )
    args = ap.parse_args(argv)

    if args.plugins:
        selected = list(args.plugins)
    else:
        selected = list(DEFAULT_PLUGIN_ORDER)
        if args.include_media:
            selected.append("media-workflows")

    summary, had_errors = install_plugins(selected, args.dest.expanduser().resolve(), args.dry_run)
    print(json.dumps(summary, indent=2))
    return 1 if had_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
