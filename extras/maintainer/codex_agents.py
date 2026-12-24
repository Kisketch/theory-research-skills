#!/usr/bin/env python3
"""Write the Codex subagents (templates/project/.codex/agents/*.toml) from the Claude ones (.claude/agents/*.md).

The Claude files are the source; run this whenever one of them changes. tests/research-os/test_codex.py fails
while the two sets differ.

    python extras/maintainer/codex_agents.py [--check]

Mapping: name, description and the body (as developer_instructions) are copied unchanged. Claude's model tiers
become a reasoning effort only (haiku -> low, sonnet -> medium, inherit -> the parent's), because Codex model
names change from release to release and the project's own config should pick the model. Codex agent files
cannot narrow tools or the sandbox; the instructions say what each agent may write.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "research-os/templates/project/.claude/agents"
DST = REPO / "research-os/templates/project/.codex/agents"
EFFORT = {"haiku": "low", "sonnet": "medium"}
HEAD = ("This file is generated from .claude/agents/{name}.md by research-os "
        "(extras/maintainer/codex_agents.py). Edit the .md file, then regenerate.")
NOTE = ("You run as a Codex subagent of a research-os project. The research-os skill folder (modules, references) "
        "is the path written in tools/research-os/SKILL_PATH. Codex cannot limit your tools: write only what the "
        "instructions below allow.\n\n")


def convert(md: str) -> tuple[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", md, re.S)
    if not m:
        raise SystemExit("agent file without front matter")
    meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
    body = NOTE + m.group(2).strip() + "\n"
    if "'''" in body:
        raise SystemExit(f"{meta['name']}: body contains ''' and cannot go into a TOML literal string")
    lines = [f"# {HEAD.format(name=meta['name'])}",
             f"name = {toml_str(meta['name'])}",
             f"description = {toml_str(meta['description'])}"]
    if meta.get("model") in EFFORT:
        lines.append(f'model_reasoning_effort = "{EFFORT[meta["model"]]}"')
    lines.append("developer_instructions = '''\n" + body + "'''")
    return meta["name"], "\n".join(lines) + "\n"


def toml_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main(argv):
    check = "--check" in argv
    DST.mkdir(parents=True, exist_ok=True)
    want = {}
    for f in sorted(SRC.glob("*.md")):
        name, text = convert(f.read_text(encoding="utf-8"))
        want[f"{name}.toml"] = text
    have = {f.name: f.read_text(encoding="utf-8") for f in DST.glob("*.toml")}
    if check:
        bad = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
        print("codex agents in sync" if not bad else "out of sync: " + ", ".join(bad))
        return 1 if bad else 0
    for k, v in want.items():
        (DST / k).write_text(v, encoding="utf-8")
    for k in set(have) - set(want):
        print(f"note: {k} has no .md source; left in place, remove it by hand if it is obsolete")
    print(f"wrote {len(want)} Codex agent file(s) to {DST.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
