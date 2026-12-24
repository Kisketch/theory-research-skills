#!/usr/bin/env python3
"""Self-test for the tool-independent core and the per-tool adapters (Gemini CLI, Cursor, Cline, OpenCode,
Copilot CLI through the Claude-format hooks). Run: python tests/research-os/test_adapters.py

No agent tool is needed: each hook is run the way its tool runs it (its command from the tool's config file in a
POSIX shell, the tool's JSON on stdin), and the OpenCode plugin is loaded in Node with a stand-in client.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "research-os"
fails = 0
BASE_ENV = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR")}


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def py(cwd, *args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, env=BASE_ENV)
    return r.returncode, r.stdout + r.stderr


def sh(cmd, cwd, payload, env=None):
    r = subprocess.run(["sh", "-c", cmd], cwd=cwd, capture_output=True, text=True, input=json.dumps(payload),
                       env={**BASE_ENV, **(env or {})})
    return r.returncode, r.stdout, r.stderr


def first_json(out):
    try:
        return json.loads(out.strip().splitlines()[0])
    except Exception:
        return {}


rc = subprocess.run([sys.executable, str(REPO / "extras/maintainer/gen_agents.py"), "--check"],
                    capture_output=True, text=True).returncode
expect("Codex, Gemini CLI and OpenCode subagents are generated from the current Claude agents", rc == 0)
rc, out = py(REPO, SKILL / "scripts/rinit.py", "tools")
expect("`rinit.py tools` lists every tool with what falls back to the written rules",
       rc == 0 and all(t in out for t in ("Gemini CLI", "Cursor", "OpenCode", "Cline", "Copilot", "Any other agent")), out)
expect("references/agents.md exists and the router points to it", (SKILL / "references/agents.md").exists()
       and "references/agents.md" in (SKILL / "SKILL.md").read_text())

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    rc, out = py(tmp, SKILL / "scripts/rinit.py", "new", p, "--title", "t", "--tool", "gemini", "--tool", "cursor",
                 "--tool", "opencode", "--tool", "cline")
    expect("`rinit.py new --tool ...` adds the adapters", rc == 0 and all((p / f).exists() for f in (
        ".gemini/settings.json", ".gemini/agents/reader.md", ".cursor/hooks.json", ".cursor/rules/research-os.mdc",
        ".opencode/plugins/research-os.js", ".opencode/agents/blue-team.md", ".clinerules/research-os.md",
        ".clinerules/hooks/PreToolUse", ".clinerules/hooks/TaskStart")), out)
    expect("Cline hook scripts are executable", all(os.access(p / ".clinerules/hooks" / n, os.X_OK)
                                                     for n in ("PreToolUse", "TaskStart")))
    expect("hook.py is copied into the project", (p / "tools/research-os/hook.py").exists())
    (p / "formal").mkdir(exist_ok=True)
    (p / "formal/Main.lean").write_text("theorem t : True := trivial\n")
    sub = p / "plan"
    T = p / "tools/research-os"
    py(p, T / "goal.py", "set", "--goal", "prove it", "--source", "user msg", "--done-when", "file:results/x.md")

    # ------------------------------------------------------------ Claude-format hooks without CLAUDE_PROJECT_DIR (Copilot CLI)
    ch = json.loads((p / ".claude/settings.json").read_text())["hooks"]
    guard = ch["PreToolUse"][0]["hooks"][0]["command"]
    rc, o, e = sh(guard, sub, {"tool_name": "Bash", "tool_input": {"command": "rm ../formal/Main.lean"}, "cwd": str(sub)})
    expect("Claude-format guard works without CLAUDE_PROJECT_DIR from a subfolder (as Copilot CLI runs it)", rc == 2, e)
    rc, o, e = sh(guard, tmp, {"tool_name": "Bash", "tool_input": {"command": "rm x"}})
    expect("outside a research-os project the hook lets everything through (fails open)", rc == 0, e)
    stopc = ch["Stop"][0]["hooks"][0]["command"]
    rc, o, e = sh(stopc, sub, {"stop_hook_active": False, "session_id": "cp1"})
    expect("Claude-format stop gate sends the agent back without CLAUDE_PROJECT_DIR", first_json(o).get("decision") == "block", o + e)

    # ------------------------------------------------------------ Gemini CLI
    gh = json.loads((p / ".gemini/settings.json").read_text())["hooks"]
    gcmd = gh["BeforeTool"][0]["hooks"][0]["command"]
    genv = {"GEMINI_PROJECT_DIR": str(p)}
    rc, o, e = sh(gcmd, p, {"tool_name": "write_file", "tool_input": {"file_path": "results/C1.md", "content": "x"},
                            "cwd": str(p), "hook_event_name": "BeforeTool"}, genv)
    expect("Gemini: write_file into results/ is blocked (exit 2, reason on stderr)", rc == 2 and "results/" in e, o + e)
    rc, o, e = sh(gcmd, p, {"tool_name": "run_shell_command", "tool_input": {"command": "rm formal/Main.lean"}, "cwd": str(p)}, genv)
    expect("Gemini: run_shell_command deleting a Lean file is blocked", rc == 2, o + e)
    rc, o, e = sh(gcmd, p, {"tool_name": "replace", "tool_input": {"file_path": str(p / "plan/plan.md")}, "cwd": str(p)}, genv)
    expect("Gemini: replace on the plan passes", rc == 0, o + e)
    rc, o, e = sh(gh["AfterAgent"][0]["hooks"][0]["command"], p, {"session_id": "g1", "stop_hook_active": False, "cwd": str(p)}, genv)
    expect("Gemini: AfterAgent answers decision block with the unmet criteria", first_json(o).get("decision") == "block"
           and first_json(o).get("reason"), o + e)
    rc, o, e = sh(gh["SessionStart"][0]["hooks"][0]["command"], p, {"session_id": "g1", "cwd": str(p)}, genv)
    ctx = first_json(o).get("hookSpecificOutput", {}).get("additionalContext", "")
    expect("Gemini: SessionStart sends the state card as additionalContext", "research-os state" in ctx, o + e)

    # ------------------------------------------------------------ Cursor
    cu = json.loads((p / ".cursor/hooks.json").read_text())["hooks"]
    rc, o, e = sh(cu["beforeShellExecution"][0]["command"], p,
                  {"command": "rm -rf formal", "cwd": str(p), "workspace_roots": [str(p)], "hook_event_name": "beforeShellExecution"})
    expect("Cursor: beforeShellExecution `rm -rf formal` is denied (exit 2 and permission deny)", rc == 2
           and first_json(o).get("permission") == "deny", o + e)
    rc, o, e = sh(cu["preToolUse"][0]["command"], p, {"tool_name": "Write", "tool_input": {"file_path": str(p / "STATE.md")},
                                                       "workspace_roots": [str(p)]})
    expect("Cursor: preToolUse Write to STATE.md is denied", rc == 2, o + e)
    rc, o, e = sh(cu["preToolUse"][0]["command"], p, {"tool_name": "Read", "tool_input": {"file_path": str(p / "STATE.md")},
                                                       "workspace_roots": [str(p)]})
    expect("Cursor: preToolUse Read passes", rc == 0, o + e)
    rc, o, e = sh(cu["stop"][0]["command"], p, {"conversation_id": "c1", "loop_count": 0, "workspace_roots": [str(p)]})
    expect("Cursor: stop answers followup_message with the unmet criteria", first_json(o).get("followup_message"), o + e)

    # ------------------------------------------------------------ Cline
    pre = str(p / ".clinerules/hooks/PreToolUse")
    rc, o, e = sh(f'"{pre}"', p, {"preToolUse": {"tool": "write_to_file", "parameters": {"path": "results/a.md"}},
                                  "workspaceRoots": [str(p)], "hookName": "PreToolUse"})
    expect("Cline: write_to_file into results/ is cancelled ({\"cancel\": true} with the reason)",
           rc == 0 and first_json(o).get("cancel") is True and first_json(o).get("errorMessage"), o + e)
    rc, o, e = sh(f'"{pre}"', p, {"preToolUse": {"tool": "read_file", "parameters": {"path": "STATE.md"}}, "workspaceRoots": [str(p)]})
    expect("Cline: read_file is let through ({\"cancel\": false})", first_json(o) == {"cancel": False}, o + e)
    rc, o, e = sh(f'"{p / ".clinerules/hooks/TaskStart"}"', p, {"taskStart": {}, "workspaceRoots": [str(p)]})
    expect("Cline: TaskStart adds the state card as contextModification", "research-os state" in first_json(o).get("contextModification", ""), o + e)

    # ------------------------------------------------------------ OpenCode plugin, loaded in Node
    node = shutil.which("node")
    # a fresh project: the stop gate lets an agent go after 3 refusals in a row with no new work (max_idle_blocks)
    p = Path(tmp) / "proj-oc"
    py(tmp, SKILL / "scripts/rinit.py", "new", p, "--title", "t", "--tool", "opencode")
    py(p, p / "tools/research-os/goal.py", "set", "--goal", "prove it", "--source", "user msg", "--done-when", "file:results/x.md")
    if node:
        harness = Path(tmp) / "h.mjs"
        harness.write_text(f"""
import {{ ResearchOS }} from {json.dumps(str(p / ".opencode/plugins/research-os.js"))};
const sent = [];
const client = {{ session: {{ prompt: async (a) => {{ sent.push(a); }} }} }};
const h = await ResearchOS({{ client, directory: {json.dumps(str(p))} }});
const res = {{}};
try {{ await h["tool.execute.before"]({{ tool: "write" }}, {{ args: {{ filePath: {json.dumps(str(p / "results/a.md"))} }} }}); res.write = "allowed"; }}
catch (e) {{ res.write = "blocked: " + e.message; }}
try {{ await h["tool.execute.before"]({{ tool: "bash" }}, {{ args: {{ command: "ls" }} }}); res.ls = "allowed"; }}
catch (e) {{ res.ls = "blocked"; }}
await h.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "o1" }} }} }});
res.prompt = sent.length ? sent[0].body.parts[0].text : "";
console.log(JSON.stringify(res));
""")
        r = subprocess.run([node, str(harness)], capture_output=True, text=True, env=BASE_ENV)
        res = first_json(r.stdout)
        expect("OpenCode: the plugin blocks a write into results/ by throwing", res.get("write", "").startswith("blocked"), r.stdout + r.stderr)
        expect("OpenCode: the plugin lets `ls` through", res.get("ls") == "allowed", r.stdout + r.stderr)
        expect("OpenCode: on session.idle with the goal unmet it sends the criteria as the next prompt", res.get("prompt"), r.stdout + r.stderr)
    else:
        print("skip OpenCode plugin (node not installed)")

    # ------------------------------------------------------------ hook.py never locks the agent out
    p = Path(tmp) / "proj"
    H = T / "hook.py"
    r = subprocess.run([sys.executable, str(H), "pre-tool", "--tool", "generic"], input="not json", capture_output=True, text=True)
    expect("input that is not JSON lets the step through", r.returncode == 0)
    r = subprocess.run([sys.executable, str(H), "pre-tool", "--tool", "generic"], cwd=p, capture_output=True, text=True,
                       input=json.dumps({"tool": "mystery_delete", "args": {"path": str(p / "formal/Main.lean")}, "cwd": str(p)}))
    expect("an unknown tool that deletes a kept file is still blocked (generic reading)", r.returncode == 2, r.stderr)

    # ------------------------------------------------------------ adapt: merge, no duplicates, generated files
    q = Path(tmp) / "q"
    py(tmp, SKILL / "scripts/rinit.py", "new", q, "--title", "q")
    (q / ".gemini").mkdir()
    (q / ".gemini/settings.json").write_text(json.dumps({"ui": {"theme": "dark"}, "hooks": {"BeforeTool": [
        {"matcher": "write_file", "hooks": [{"type": "command", "command": "echo mine"}]}]}}))
    rc, out = py(tmp, SKILL / "scripts/rinit.py", "adapt", q, "--tool", "gemini")
    gs = json.loads((q / ".gemini/settings.json").read_text())
    expect("adapt merges the research-os hooks into an existing .gemini/settings.json and keeps the user's",
           rc == 0 and gs["ui"]["theme"] == "dark" and "echo mine" in json.dumps(gs) and "hook.py" in json.dumps(gs["hooks"]["BeforeTool"])
           and "AfterAgent" in gs["hooks"], out)
    py(tmp, SKILL / "scripts/rinit.py", "adapt", q, "--tool", "gemini")
    expect("running adapt again adds nothing twice", json.dumps(json.loads((q / ".gemini/settings.json").read_text())).count("pre-tool --tool gemini") == 1)
    (q / ".gemini/agents/reader.md").write_text("my own reader\n")
    rc, out = py(tmp, SKILL / "scripts/rinit.py", "adapt", q, "--tool", "gemini")
    expect("a subagent file the user wrote is kept and the new one goes beside it as .new",
           (q / ".gemini/agents/reader.md").read_text() == "my own reader\n" and (q / ".gemini/agents/reader.md.new").exists(), out)
    rc, out = py(tmp, SKILL / "scripts/rinit.py", "adapt", q, "--tool", "windsurf")
    expect("an unknown tool is refused with the list of adapters", rc == 2 and "available" in out, out)

    # ------------------------------------------------------------ upgrade: old hook commands are replaced, not doubled
    old = json.loads((q / ".claude/settings.json").read_text())
    old["hooks"]["PreToolUse"][0]["hooks"][0]["command"] = 'python3 "$CLAUDE_PROJECT_DIR/tools/research-os/guard_writes.py"'
    old["hooks"]["Stop"][0]["hooks"][0]["command"] = 'python3 "$CLAUDE_PROJECT_DIR/tools/research-os/stop_gate.py"'
    (q / ".claude/settings.json").write_text(json.dumps(old))
    cu_old = {"version": 1, "hooks": {"stop": [{"command": "python3 tools/research-os/hook.py stop --tool cursor"}]}}
    (q / ".cursor").mkdir()
    (q / ".cursor/hooks.json").write_text(json.dumps(cu_old))
    rc, out = py(tmp, SKILL / "scripts/rinit.py", "upgrade", q)
    new = (q / ".claude/settings.json").read_text()
    expect("upgrade replaces an older research-os hook command instead of adding a second one",
           new.count("guard_writes.py") == 1 and new.count("stop_gate.py") == 1 and "[ -f \\\"$f\\\" ] || exit 0" in new, out + new)
    cj = (q / ".cursor/hooks.json").read_text()
    expect("upgrade refreshes the adapters a project has (Cursor's stop hook updated, others added)",
           cj.count("hook.py") == 3 and "RESEARCH.md" in cj, out + cj)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
