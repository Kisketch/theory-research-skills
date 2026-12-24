"""Thin per-tool adapters around the tool-independent core (`rinit.py adapt`, `rinit.py tools`).

The core of a research-os project works with any agent that can read a file and run a command: the rules in
AGENTS.md / CLAUDE.md, the tools in tools/research-os/ and the checks they run. Hooks and subagents make the
rules automatic; each tool configures them in its own place, so each gets a small adapter: its config files in
templates/adapters/<tool>/, all calling the one entry point tools/research-os/hook.py.

Claude Code and Codex are part of every project (templates/project/). Others are added on request:

    rinit.py adapt <project> --tool gemini [--tool cursor ...] [--dry-run]
    rinit.py tools                      # what each tool gets, and what falls back to the written rules

Adding never overwrites: a missing file is written; a hook config that exists gets the missing research-os hooks
merged in (the user's own hooks and settings stay); a generated agent or rule file that the user changed is left
as it is, with the new version beside it as <file>.new. `rinit.py upgrade` refreshes the adapters a project has.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADAPTERS = HERE.parent / "templates" / "adapters"
HOOK_FILES = {".gemini/settings.json", ".cursor/hooks.json"}

# What each tool reads, where, and what happens where it cannot run a check (references/agents.md).
TOOLS = {
    "claude":   {"name": "Claude Code", "skills": "~/.claude/skills/ or .claude/skills/", "rules": "CLAUDE.md",
                 "guard": "yes", "stop": "yes", "start": "yes", "agents": ".claude/agents/*.md", "files": "core"},
    "codex":    {"name": "Codex", "skills": "~/.agents/skills/ or .agents/skills/", "rules": "AGENTS.md",
                 "guard": "yes, after /hooks", "stop": "yes, after /hooks", "start": "yes, after /hooks",
                 "agents": ".codex/agents/*.toml", "files": "core"},
    "copilot":  {"name": "GitHub Copilot CLI", "skills": "~/.agents/skills/, ~/.copilot/skills/ or .agents/skills/",
                 "rules": "AGENTS.md", "guard": "yes (reads .claude/settings.json)", "stop": "yes (same)",
                 "start": "yes (same)", "agents": "not generated: reviews in a new session", "files": "core"},
    "gemini":   {"name": "Gemini CLI", "skills": "~/.agents/skills/ or .agents/skills/", "rules": "GEMINI.md",
                 "guard": "yes", "stop": "yes (AfterAgent)", "start": "yes", "agents": ".gemini/agents/*.md",
                 "files": "adapter"},
    "cursor":   {"name": "Cursor", "skills": "~/.agents/skills/ or .agents/skills/",
                 "rules": ".cursor/rules/research-os.mdc -> AGENTS.md", "guard": "yes", "stop": "yes (followup)",
                 "start": "no: the rule says to run state.py start", "agents": "no: reviews in a new session", "files": "adapter"},
    "opencode": {"name": "OpenCode", "skills": "~/.agents/skills/ or .agents/skills/", "rules": "AGENTS.md",
                 "guard": "yes (plugin)", "stop": "best effort (plugin)", "start": "no: the rule says to run state.py start",
                 "agents": ".opencode/agents/*.md", "files": "adapter"},
    "cline":    {"name": "Cline", "skills": "~/.cline/skills/ or .claude/skills/",
                 "rules": ".clinerules/research-os.md -> AGENTS.md", "guard": "yes (macOS, Linux)",
                 "stop": "no: the rule says to run goal.py check-stop", "start": "yes (TaskStart)",
                 "agents": "no: reviews in a new session", "files": "adapter"},
    "other":    {"name": "Any other agent (Windsurf, Aider, Zed, ...)", "skills": "point it at research-os/SKILL.md",
                 "rules": "AGENTS.md", "guard": "no: rules + `keep.py check`, `ledger.py check`",
                 "stop": "no: `goal.py check-stop` by rule", "start": "no: `state.py start` by rule",
                 "agents": "no", "files": "none"},
}


def available() -> list[str]:
    return sorted(p.name for p in ADAPTERS.iterdir() if p.is_dir())


def present(root: Path) -> list[str]:
    """Adapters a project already has (so upgrade refreshes them)."""
    marks = {"gemini": ".gemini/settings.json", "cursor": ".cursor/hooks.json", "opencode": ".opencode/plugins/research-os.js",
             "cline": ".clinerules/research-os.md"}
    return [t for t, m in marks.items() if (root / m).exists()]


def merge_hooks(old: dict, new: dict) -> tuple[dict, list[str]]:
    """Add the template's research-os hook entries the config lacks; update ones that call our tools in an older way."""
    changed = []
    hooks = old.setdefault("hooks", {})
    for event, entries in new.get("hooks", {}).items():
        cur = hooks.setdefault(event, [])
        for e in entries:
            cmds = [h.get("command", "") for h in e.get("hooks", [])] or [e.get("command", "")]
            for cmd in cmds:
                script = re.search(r"tools/research-os/(\w+\.py)\"?( \S+)?", cmd)
                key = script.group(0) if script else cmd
                text = json.dumps(cur)
                if json.dumps(cmd)[1:-1] in text:
                    continue
                hit = False
                for ce in cur:
                    for h in (ce.get("hooks", []) if "hooks" in ce else [ce]):
                        if key and key.split('"')[0] in h.get("command", "") and "tools/research-os/" in h.get("command", ""):
                            h["command"], hit = cmd, True
                if hit:
                    changed.append(f"{event}: research-os hook updated")
                else:
                    cur.append(e)
                    changed.append(f"{event}: research-os hook added")
    return old, changed


def install(root: Path, tools: list[str], dry: bool = False, note=print) -> int:
    bad = [t for t in tools if t not in available()]
    if bad:
        note(f"adapt: no adapter for {', '.join(bad)}; available: {', '.join(available())} "
             "(Claude Code, Codex and Copilot CLI need none: their files are in every project)")
        return 2
    if not (root / "RESEARCH.md").exists():
        note(f"adapt: {root} is not a research-os project (no RESEARCH.md); run `rinit.py new` or `adopt` first")
        return 2
    for t in tools:
        base = ADAPTERS / t
        for src in sorted(base.rglob("*")):
            if not src.is_file():
                continue
            rel = str(src.relative_to(base))
            dst = root / rel
            if dst.exists() and dst.read_bytes() == src.read_bytes():
                continue
            if not dst.exists():
                note(f"  {t}: added {rel}")
                if not dry:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                continue
            if rel in HOOK_FILES:
                try:
                    old = json.loads(dst.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    note(f"  {t}: {rel} is not valid JSON; left as it is, the research-os version is {rel}.new")
                    if not dry:
                        shutil.copy2(src, root / (rel + ".new"))
                    continue
                merged, changed = merge_hooks(old, json.loads(src.read_text(encoding="utf-8")))
                for c in changed:
                    note(f"  {t}: {rel}: {c}")
                if changed and not dry:
                    dst.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
                continue
            if "generated from .claude/agents" in dst.read_text(encoding="utf-8", errors="replace") and \
                    "generated from .claude/agents" in src.read_text(encoding="utf-8") and not (root / (rel + ".edited")).exists():
                note(f"  {t}: replaced {rel} (generated file, newer version)")
                if not dry:
                    shutil.copy2(src, dst)
                continue
            note(f"  {t}: kept your {rel}; the research-os version is {rel}.new, merge by hand")
            if not dry:
                shutil.copy2(src, root / (rel + ".new"))
    if not dry:
        note("adapt: done. " + "; ".join(next_steps(t) for t in tools))
    return 0


def next_steps(t: str) -> str:
    return {"gemini": "Gemini CLI: install the skill in ~/.agents/skills/, start `gemini` in the project root; it asks "
                      "before running a project hook the first time",
            "cursor": "Cursor: install the skill in ~/.agents/skills/; open the project; if Cursor also loads Claude "
                      "Code hooks (third-party hooks), turn that off so the checks do not run twice",
            "opencode": "OpenCode: install the skill in ~/.agents/skills/, start `opencode` in the project root",
            "cline": "Cline: install the skill in ~/.cline/skills/; hooks run on macOS and Linux"}.get(t, t)


def table() -> str:
    head = "| Tool | Skill folder | Rules read | Write guard | Goal stop gate | State card | Subagents |"
    rows = [head, "|---|---|---|---|---|---|---|"]
    for t in TOOLS.values():
        rows.append(f"| {t['name']} | {t['skills']} | {t['rules']} | {t['guard']} | {t['stop']} | {t['start']} | {t['agents']} |")
    return "\n".join(rows)
