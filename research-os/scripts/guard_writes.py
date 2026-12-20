#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keep the record honest.

Blocks direct edits to the parts of a research-os project that only the tools may
write: results/, log/events.jsonl, ledger/claims.jsonl, knowledge/entries.jsonl,
knowledge/HANDBOOK.md and data/raw/ (once a file
exists there). Exit code 2 blocks the tool call and shows the reason to the agent.

Limits: Bash commands are checked by pattern, so an unusual command can slip
through; `ledger.py check` and `rlog.py check` catch hand edits afterwards.
"""
import json
import os
import re
import sys
from pathlib import Path

PROTECTED = ("results/", "log/events.jsonl", "ledger/claims.jsonl", "knowledge/entries.jsonl",
             "knowledge/HANDBOOK.md")
TOOLS_OK = re.compile(r"(rlog|ledger|kb|bets|goal|generalize|paper_claims)\.py")
WRITE_BASH = re.compile(r"(>|>>|\btee\b|\bcp\b|\bmv\b|\brm\b|\bsed\s+-i|\btruncate\b|\bdd\b|\bln\b)")


def block(msg):
    sys.stderr.write(f"research-os guard: {msg}\n")
    sys.exit(2)


def rel(path, root):
    try:
        return str(Path(path).resolve().relative_to(root))
    except Exception:
        return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()
    tool, ti = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        r = rel(ti.get("file_path") or ti.get("notebook_path") or "", root)
        if r is None:
            return 0
        if any(r == p or r.startswith(p) for p in PROTECTED):
            block(f"{r} is written only by the research-os tools. Use `ledger.py promote` for results "
                  "and `rlog.py` for the log, `kb.py` for the knowledge base; add a correction instead of editing history.")
        if r.startswith("data/raw/") and (root / r).exists():
            block(f"{r} is raw data and read-only after import. Write derived files to data/derived/.")
    elif tool == "Bash":
        cmd = ti.get("command", "")
        if TOOLS_OK.search(cmd):
            return 0
        if WRITE_BASH.search(cmd) and any(p in cmd for p in PROTECTED):
            block("this command looks like it writes to results/, the log or the ledger directly. "
                  "Use rlog.py / ledger.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
