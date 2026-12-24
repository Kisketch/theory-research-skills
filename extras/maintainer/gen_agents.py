#!/usr/bin/env python3
"""Write every tool's subagent files from the Claude ones (templates/project/.claude/agents/*.md).

The Claude files are the one source; run this whenever one of them changes. tests/research-os/test_codex.py and
tests/research-os/test_adapters.py fail while any generated file differs.

    python extras/maintainer/gen_agents.py [--check]

Targets:
- Codex: templates/project/.codex/agents/<name>.toml (name, description, developer_instructions; haiku -> low
  reasoning effort, sonnet -> medium, inherit -> the parent's; no model name, since those change).
- Gemini CLI: templates/adapters/gemini/.gemini/agents/<name>.md (Markdown with YAML front matter: name,
  description, tools mapped to Gemini's tool names, model: inherit).
- OpenCode: templates/adapters/opencode/.opencode/agents/<name>.md (description, mode: subagent; the model is
  inherited from the parent session).
Codex and OpenCode files cannot narrow tools the way Claude's `tools:` line does; the instructions say what each
agent may write, and the write guard blocks what no agent may write.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TPL = REPO / "research-os/templates"
SRC = TPL / "project/.claude/agents"
EFFORT = {"haiku": "low", "sonnet": "medium"}
GEMINI_TOOLS = {"Read": ["read_file", "read_many_files", "list_directory"], "Grep": ["grep_search"], "Glob": ["glob"],
                "Bash": ["run_shell_command"], "WebFetch": ["web_fetch"], "Write": ["write_file", "replace"]}
HEAD = "generated from .claude/agents/{name}.md by research-os (extras/maintainer/gen_agents.py); edit the .md file, then regenerate"
NOTE = ("You run as a {tool} subagent of a research-os project. The research-os skill folder (modules, references) "
        "is the path written in tools/research-os/SKILL_PATH.{limit}\n\n")
NOLIMIT = " This tool cannot limit your tools: write only what the instructions below allow."


def parse(md: str):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", md, re.S)
    if not m:
        raise SystemExit("agent file without front matter")
    meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
    return meta, m.group(2).strip() + "\n"


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def codex(meta, body):
    text = NOTE.format(tool="Codex", limit=NOLIMIT) + body
    if "'''" in text:
        raise SystemExit(f"{meta['name']}: body contains ''' and cannot go into a TOML literal string")
    lines = [f"# This file is {HEAD.format(name=meta['name'])}.", f"name = {q(meta['name'])}",
             f"description = {q(meta['description'])}"]
    if meta.get("model") in EFFORT:
        lines.append(f'model_reasoning_effort = "{EFFORT[meta["model"]]}"')
    lines.append("developer_instructions = '''\n" + text + "'''")
    return "\n".join(lines) + "\n"


def gemini(meta, body):
    tools = [t for c in meta.get("tools", "").split(",") for t in GEMINI_TOOLS.get(c.strip(), [])]
    fm = ["---", f"name: {meta['name']}", f"description: {q(meta['description'])}", "tools:"]
    fm += [f"  - {t}" for t in dict.fromkeys(tools)] + ["model: inherit", "---", f"<!-- {HEAD.format(name=meta['name'])} -->", ""]
    return "\n".join(fm) + NOTE.format(tool="Gemini CLI", limit="") + body


def opencode(meta, body):
    fm = ["---", f"description: {q(meta['description'])}", "mode: subagent", "---",
          f"<!-- {HEAD.format(name=meta['name'])} -->", ""]
    return "\n".join(fm) + NOTE.format(tool="OpenCode", limit=NOLIMIT) + body


TARGETS = {
    TPL / "project/.codex/agents": (codex, ".toml"),
    TPL / "adapters/gemini/.gemini/agents": (gemini, ".md"),
    TPL / "adapters/opencode/.opencode/agents": (opencode, ".md"),
}


def main(argv):
    check = "--check" in argv
    bad = []
    for dst, (fn, ext) in TARGETS.items():
        want = {}
        for f in sorted(SRC.glob("*.md")):
            meta, body = parse(f.read_text(encoding="utf-8"))
            want[meta["name"] + ext] = fn(meta, body)
        have = {f.name: f.read_text(encoding="utf-8") for f in dst.glob("*" + ext)} if dst.exists() else {}
        if check:
            bad += [f"{dst.relative_to(TPL)}/{k}" for k in sorted(set(want) | set(have)) if want.get(k) != have.get(k)]
            continue
        dst.mkdir(parents=True, exist_ok=True)
        for k, v in want.items():
            (dst / k).write_text(v, encoding="utf-8")
        for k in set(have) - set(want):
            print(f"note: {dst.relative_to(TPL)}/{k} has no .md source; remove it by hand if it is obsolete")
        print(f"wrote {len(want)} file(s) to {dst.relative_to(REPO)}")
    if check:
        print("agents in sync" if not bad else "out of sync: " + ", ".join(bad))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
