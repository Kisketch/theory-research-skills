#!/usr/bin/env python3
"""One hook entry point for every agent tool: translate its hook input, run the research-os check, answer in its format.

    hook.py pre-tool      --tool gemini|cursor|cline|opencode|claude|codex|copilot|generic
    hook.py stop          --tool ...
    hook.py session-start --tool ...

The checks are the tool-independent core: `guard_writes.py` (what may be written or deleted), `stop_gate.py`
(the goal contract) and `state.py start` (the state card). They speak one format, the one Claude Code and
Codex use: {"tool_name": "Bash" | "Edit" | "Write" | "apply_patch", "tool_input": {...}, "cwd": ...}. Each agent
tool sends its own JSON on stdin and expects its own answer; this script does the translation both ways, so a
new tool needs only a few lines here and a config file in templates/adapters/ (references/agents.md).

Translation in:
- gemini: run_shell_command -> Bash; write_file, replace -> Write / Edit (`file_path`).
- cursor: a `command` field (beforeShellExecution, or a shell tool in preToolUse) -> Bash; a file path field -> Write.
- cline: {"preToolUse": {"tool": ..., "parameters": {...}}}: execute_command -> Bash; write_to_file,
  replace_in_file and other write tools -> Write (`path`).
- opencode: {"tool": ..., "args": {...}} from the plugin: bash -> Bash; write, edit, patch -> Write (`filePath`).
- claude, codex, copilot (Claude-format hooks): passed through unchanged.
- generic: any JSON with a command or a file path is checked the same way; anything else passes.

Answers out: a blocked step exits 2 with the reason on stderr (Claude Code, Codex, Gemini CLI, Cursor, Copilot
and the OpenCode plugin all read that); Cursor also gets {"permission": "deny", ...}; Cline gets
{"cancel": true, ...}. The stop gate's {"decision": "block", "reason"} is passed on as it is (Claude Code, Codex,
Gemini's AfterAgent and Copilot read it), as {"followup_message": reason} for Cursor's stop hook, and as the
reason for the OpenCode plugin. The state card is printed for Claude Code and Codex, sent as additionalContext
for Gemini, and as contextModification for Cline's TaskStart.

The hook never blocks because of its own failure: unreadable input, a missing project or a crashed check lets the
step through (exit 0) and says so on stderr, so a broken hook cannot lock the agent out of the project.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHELL = {"Bash", "bash", "shell", "Shell", "run_shell_command", "execute_command", "exec_command", "local_shell",
         "powershell", "terminal", "run_terminal_cmd"}
PATH_KEYS = ("file_path", "filePath", "path", "target_file", "targetFile", "notebook_path", "absolute_path")


def find_root(start: Path) -> Path | None:
    for d in (start, *start.parents):
        if (d / "RESEARCH.md").exists():
            return d
    return None


def first_path(d: dict) -> str | None:
    for k in PATH_KEYS:
        v = d.get(k)
        if isinstance(v, str) and v:
            return v
    return None


def normalize(tool: str, data: dict) -> tuple[dict | None, Path]:
    """Return (Claude-format input or None when nothing to check, the session's working folder)."""
    cwd = data.get("cwd") or data.get("directory") or ""
    roots = data.get("workspace_roots") or data.get("workspaceRoots") or []
    if not cwd and roots:
        cwd = roots[0]
    cwd = Path(cwd or os.getcwd())
    if tool in ("claude", "codex", "copilot") and "tool_name" in data:
        return data, cwd
    name, args = "", {}
    if tool == "cline":
        p = data.get("preToolUse") or {}
        name, args = p.get("tool", ""), p.get("parameters") or {}
    elif tool == "opencode":
        name, args = data.get("tool", ""), data.get("args") or {}
    elif tool == "cursor" and "command" in data and "tool_name" not in data:
        name, args = "Shell", {"command": data["command"]}
    else:
        name = data.get("tool_name") or data.get("toolName") or data.get("tool") or ""
        args = data.get("tool_input") or data.get("toolArgs") or data.get("args") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {"command": args}
    if not isinstance(args, dict):
        args = {}
    if name in ("apply_patch", "patch") and isinstance(args.get("command") or args.get("patch") or args.get("patchText"), str):
        return {"tool_name": "apply_patch", "tool_input": {"command": args.get("command") or args.get("patch")
                                                             or args.get("patchText")}, "cwd": str(cwd)}, cwd
    cmd = args.get("command") or args.get("cmd")
    if name in SHELL or (cmd and not first_path(args)):
        if isinstance(cmd, list):
            cmd = " ".join(map(str, cmd))
        return ({"tool_name": "Bash", "tool_input": {"command": str(cmd)}, "cwd": str(cwd)} if cmd else None), cwd
    path = first_path(args)
    if path:
        p = Path(path)
        p = p if p.is_absolute() else cwd / p
        if "delete" in name.lower() or "remove" in name.lower():
            return {"tool_name": "Bash", "tool_input": {"command": f"rm '{p}'"}, "cwd": str(cwd)}, cwd
        if any(w in name.lower() for w in ("write", "edit", "replace", "create", "insert", "diff", "str_replace")) \
                or name in ("Write", "Edit", "MultiEdit"):
            return {"tool_name": "Write", "tool_input": {"file_path": str(p)}, "cwd": str(cwd)}, cwd
    return None, cwd


def run(script: str, root: Path, stdin: str, *args) -> subprocess.CompletedProcess:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    return subprocess.run([sys.executable, str(HERE / script), *args], input=stdin, capture_output=True, text=True,
                          cwd=root, env=env, timeout=110)


def pre_tool(tool: str, data: dict) -> int:
    claude, cwd = normalize(tool, data)
    root = find_root(cwd)
    r = run("guard_writes.py", root, json.dumps(claude)) if claude is not None and root is not None else None
    if r is None or r.returncode != 2:
        if tool == "cline":
            print(json.dumps({"cancel": False}))
        return 0
    reason = r.stderr.strip() or "blocked by the research-os write guard"
    if tool == "cline":
        print(json.dumps({"cancel": True, "errorMessage": reason, "contextModification": reason}))
        return 0
    if tool == "cursor":
        print(json.dumps({"permission": "deny", "user_message": reason, "agent_message": reason}))
    sys.stderr.write(reason + "\n")
    return 2


def stop(tool: str, data: dict) -> int:
    _, cwd = normalize(tool, data)
    root = find_root(cwd)
    if root is None:
        return 0
    sid = data.get("session_id") or data.get("conversation_id") or data.get("sessionID") or data.get("taskId") or ""
    active = bool(data.get("stop_hook_active") or (data.get("loop_count") or 0) > 0)
    r = run("stop_gate.py", root, json.dumps({"session_id": sid, "stop_hook_active": active, "cwd": str(root)}))
    try:
        dec = json.loads(r.stdout.strip().splitlines()[0]) if r.stdout.strip().startswith("{") else {}
    except (json.JSONDecodeError, IndexError):
        dec = {}
    if dec.get("decision") != "block":
        if tool == "cursor":
            print("{}")
        return 0
    if tool == "cursor":
        print(json.dumps({"followup_message": dec.get("reason", "")}))
    elif tool == "cline":
        print(json.dumps({"contextModification": dec.get("reason", "")}))
    else:
        print(json.dumps(dec))
    return 0


def session_start(tool: str, data: dict) -> int:
    _, cwd = normalize(tool, data)
    root = find_root(cwd)
    text = run("state.py", root, "", "--root", str(root), "start", "--hook").stdout.strip() if root else ""
    if not text:
        if tool == "cline":
            print(json.dumps({"cancel": False}))
        return 0
    if tool == "gemini":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
    elif tool == "cline":
        print(json.dumps({"contextModification": text}))
    else:
        print(text)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("event", choices=["pre-tool", "stop", "session-start"])
    ap.add_argument("--tool", default="generic",
                    choices=["claude", "codex", "copilot", "gemini", "cursor", "cline", "opencode", "generic"])
    a = ap.parse_args(argv)
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        if not isinstance(data, dict):
            data = {}
    except json.JSONDecodeError:
        sys.stderr.write("research-os hook: input is not JSON; nothing checked\n")
        return 0
    try:
        return {"pre-tool": pre_tool, "stop": stop, "session-start": session_start}[a.event](a.tool, data)
    except Exception as e:  # noqa: BLE001  a hook must never lock the agent out
        sys.stderr.write(f"research-os hook: {a.event} failed ({e}); nothing checked\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
