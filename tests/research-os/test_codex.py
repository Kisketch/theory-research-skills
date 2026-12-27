#!/usr/bin/env python3
"""Self-test for running research-os under Codex and for cross_review.py. Run: python tests/research-os/test_codex.py

Codex itself is not needed: the hooks are run the way Codex runs them (the command from .codex/hooks.json in a
POSIX shell, the session cwd as working directory, one JSON object on stdin, no CLAUDE_PROJECT_DIR), and the
second-opinion reviewer is a stand-in script.
"""
import json, os, shutil, stat, subprocess, sys, tempfile, tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "research-os"
fails = 0
ENV = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(cwd, *args, stdin=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin, env=ENV)
    return r.returncode, r.stdout + r.stderr


def codex_hook(project, event, cwd, payload):
    """Run every hook of `event` from .codex/hooks.json as Codex does; return (exit, output) of the last."""
    hooks = json.loads((project / ".codex/hooks.json").read_text())["hooks"][event]
    rc, out = 0, ""
    for group in hooks:
        for h in group["hooks"]:
            r = subprocess.run(["sh", "-c", h["command"]], cwd=cwd, capture_output=True, text=True,
                               input=json.dumps({"cwd": str(cwd), "hook_event_name": event, **payload}), env=ENV)
            rc, out = r.returncode, r.stdout + r.stderr
    return rc, out


# ---------------------------------------------------------------- generated agents are in sync
rc, out = subprocess.run([sys.executable, str(REPO / "extras/maintainer/gen_agents.py"), "--check"],
                         capture_output=True, text=True).returncode, ""
expect("the Codex agents are generated from the current Claude agents (gen_agents.py --check)", rc == 0)
yml = (SKILL / "agents/openai.yaml").read_text()
expect("the skill has Codex metadata (agents/openai.yaml) with implicit invocation on",
       "display_name" in yml and "allow_implicit_invocation: true" in yml)
expect("references/codex.md exists and the router points to it", (SKILL / "references/codex.md").exists()
       and "references/codex.md" in (SKILL / "SKILL.md").read_text())

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, SKILL / "scripts/rinit.py", "new", p, "--title", "t")
    sub = p / "plan"
    T = p / "tools/research-os"

    # ------------------------------------------------------------ files Codex reads
    hooks = json.loads((p / ".codex/hooks.json").read_text())["hooks"]
    expect("a new project has .codex/hooks.json with the write guard, the stop gate and the session start",
           set(hooks) == {"PreToolUse", "Stop", "SessionStart"}
           and "guard_writes.py" in json.dumps(hooks["PreToolUse"]) and "stop_gate.py" in json.dumps(hooks["Stop"])
           and "state.py" in json.dumps(hooks["SessionStart"]))
    expect("the PreToolUse matcher covers Codex's Bash and apply_patch",
           all(x in hooks["PreToolUse"][0]["matcher"] for x in ("Bash", "apply_patch")))
    agents = {f.stem: tomllib.loads(f.read_text()) for f in (p / ".codex/agents").glob("*.toml")}
    expect("six Codex subagents, each with name, description and developer_instructions",
           set(agents) == {"reader", "librarian", "red-team", "blue-team", "synthesizer", "recheck"}
           and all(a.get("name") and a.get("description") and a.get("developer_instructions") for a in agents.values()))
    expect("tiers become reasoning effort, no model name is pinned",
           agents["reader"].get("model_reasoning_effort") == "low" and "model" not in agents["reader"]
           and "model_reasoning_effort" not in agents["blue-team"]
           and agents["recheck"].get("model_reasoning_effort") == "medium")
    ag = (p / "AGENTS.md").read_text()
    expect("AGENTS.md has the Codex notes ($research-os, /hooks, .codex/agents)",
           "$research-os" in ag and "/hooks" in ag and ".codex/agents" in ag)
    expect("cross_review.py and watch.py are copied into the project", (T / "cross_review.py").exists()
           and (T / "watch.py").exists())

    # ------------------------------------------------------------ write guard as Codex calls it, from a subfolder
    (p / "formal").mkdir(exist_ok=True)
    (p / "formal/Main.lean").write_text("theorem t : True := trivial\n")
    patch_del = "*** Begin Patch\n*** Delete File: ../formal/Main.lean\n*** End Patch\n"
    rc, out = codex_hook(p, "PreToolUse", sub, {"tool_name": "apply_patch", "tool_input": {"command": patch_del}})
    expect("apply_patch deleting a Lean file is blocked (exit 2), path relative to a subfolder", rc == 2 and
           "Main.lean" in out, out)
    patch_res = "*** Begin Patch\n*** Add File: results/C001.md\n+fake\n*** End Patch\n"
    rc, out = codex_hook(p, "PreToolUse", p, {"tool_name": "apply_patch", "tool_input": {"command": patch_res}})
    expect("apply_patch writing results/ is blocked", rc == 2 and "results/" in out, out)
    patch_ok = ("*** Begin Patch\n*** Update File: plan/plan.md\n@@\n+step\n*** Add File: scratch/note.md\n+x\n"
                "*** Delete File: formal/.lake/build/x.olean\n*** End Patch\n")
    rc, out = codex_hook(p, "PreToolUse", p, {"tool_name": "apply_patch", "tool_input": {"command": patch_ok}})
    expect("apply_patch editing the plan, adding a scratch note and deleting a build cache passes", rc == 0, out)
    patch_mv = "*** Begin Patch\n*** Update File: scratch/a.md\n*** Move to: STATE.md\n*** End Patch\n"
    rc, out = codex_hook(p, "PreToolUse", p, {"tool_name": "apply_patch", "tool_input": {"command": patch_mv}})
    expect("apply_patch moving a file onto STATE.md is blocked", rc == 2, out)
    rc, out = codex_hook(p, "PreToolUse", sub, {"tool_name": "Bash", "tool_input": {"command": "rm ../formal/Main.lean"}})
    expect("Bash `rm` of a Lean file from a subfolder is blocked", rc == 2, out)
    rc, out = codex_hook(p, "PreToolUse", p, {"tool_name": "Bash", "tool_input": {"command": "ls formal"}})
    expect("a harmless Bash command passes", rc == 0, out)
    rc, out = codex_hook(p, "PreToolUse", p, {"tool_name": "Edit", "tool_input": {"file_path": str(p / "methodology/prior/TABLE.md")}})
    expect("the generated comparison table is written only by kb.py", rc == 2, out)

    # ------------------------------------------------------------ session start and stop gate
    rc, out = codex_hook(p, "SessionStart", sub, {"source": "startup"})
    expect("the SessionStart hook prints the state card from a subfolder", rc == 0 and "research-os state" in out, out)
    run(p, T / "goal.py", "set", "--goal", "prove it", "--source", "user msg", "--done-when", "file:results/x.md")
    rc, out = codex_hook(p, "Stop", sub, {"stop_hook_active": False, "session_id": "c1"})
    try:
        dec = json.loads(out.strip().splitlines()[0])
    except Exception:
        dec = {}
    expect("the Stop hook sends Codex back with a reason while the goal is unmet", dec.get("decision") == "block"
           and dec.get("reason"), out)

    # ------------------------------------------------------------ upgrade adds and merges the Codex files
    shutil.rmtree(p / ".codex")
    rc, out = run(tmp, SKILL / "scripts/rinit.py", "upgrade", p)
    expect("upgrade adds .codex/ to a project made before it existed", (p / ".codex/hooks.json").exists()
           and (p / ".codex/agents/reader.toml").exists(), out)
    hj = json.loads((p / ".codex/hooks.json").read_text())
    del hj["hooks"]["Stop"]
    hj["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"}]})
    (p / ".codex/hooks.json").write_text(json.dumps(hj))
    rc, out = run(tmp, SKILL / "scripts/rinit.py", "upgrade", p)
    hj = json.loads((p / ".codex/hooks.json").read_text())
    expect("upgrade puts a missing Codex hook back and keeps the user's own",
           "stop_gate.py" in json.dumps(hj["hooks"].get("Stop")) and "echo mine" in json.dumps(hj), out)

    # ------------------------------------------------------------ cross_review.py
    X = T / "cross_review.py"
    (p / "evidence/C001").mkdir(parents=True, exist_ok=True)
    proof = p / "evidence/C001/proof.tex"
    proof.write_text("Proof. By induction on n. The step uses Lemma 2 for n >= 1.\n")
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "evidence/C001/proof.tex")
    expect("without [cross_review] enabled or --yes nothing is sent", rc == 2 and "--yes" in out, out)
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "evidence/C001/proof.tex", "--dry-run")
    expect("--dry-run shows the size and the read-only codex command", rc == 0 and "codex exec" in out
           and "read-only" in out and "bytes" in out, out)
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "/etc/hostname", "--yes")
    expect("a file outside the project is refused", rc != 0 and "outside the project" in out, out)
    fake = Path(tmp) / "fake-codex"
    fake.write_text("#!/usr/bin/env python3\nimport sys\np=sys.stdin.read()\nargs=sys.argv\n"
                    "o=args[args.index('-o')+1] if '-o' in args else None\n"
                    "rev='1. [major] step n=0: Lemma 2 needs n >= 1, base case not covered.\\n"
                    "2. [minor] notation.\\nVERDICT: issues found\\n'\n"
                    "assert 'FILE evidence/C001/proof.tex' in p and 'Lemma 2' in p\n"
                    "open(o,'w').write(rev) if o else print(rev)\n")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "evidence/C001/proof.tex", "--yes", "--bin", fake)
    reps = sorted((p / "redteam/cross").glob("XR*.md"))
    rep = reps[0].read_text() if reps else ""
    expect("a review is written to redteam/cross/XR001-proof-codex.md with counts, verdict and file hash",
           rc == 0 and reps and reps[0].name == "XR001-proof-codex.md" and "1 major" in rep and "issues found" in rep
           and "evidence/C001/proof.tex `" in rep and "not evidence" in rep, out + rep)
    rc, out = run(p, X, "list")
    expect("list shows the report", "XR001-proof-codex.md" in out and "changed since" not in out, out)
    proof.write_text(proof.read_text() + "Base case n = 0 checked directly.\n")
    rc, out = run(p, X, "list")
    expect("list marks a report whose file changed since the review", "changed since: evidence/C001/proof.tex" in out, out)
    pol = (p / "policy.toml").read_text().replace("max_bytes = 200000", "max_bytes = 10")
    (p / "policy.toml").write_text(pol.replace("enabled = false\nwith", "enabled = true\nwith"))
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "evidence/C001/proof.tex", "--bin", fake)
    expect("more than [cross_review] max_bytes is refused", rc != 0 and "max_bytes" in out, out)
    (p / "policy.toml").write_text((p / "policy.toml").read_text().replace("max_bytes = 10", "max_bytes = 200000"))
    rc, out = run(p, X, "run", "--kind", "proof", "--target", "evidence/C001/proof.tex", "--bin",
                  Path(tmp) / "no-such-codex")
    expect("a missing reviewer command is reported, nothing written", rc == 3 and "not installed" in out and len(list((p / "redteam/cross").glob("XR*.md"))) == 1, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
