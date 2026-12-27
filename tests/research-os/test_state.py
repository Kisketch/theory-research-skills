#!/usr/bin/env python3
"""Self-test for state.py (one-command start, state card, cache prefix, quiet runs). Run: python tests/test_state.py"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "research-os"
S = SKILL / "scripts"
fails = 0


def run(cwd, *args, stdin=None, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin,
                       env={**os.environ, **(env or {})})
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


# the router stays short and points only at files that exist
sk = (SKILL / "SKILL.md").read_text()
expect("SKILL.md is a short router (under 9 KB) and the full text moved to references/workflow.md",
       len(sk.encode()) < 9000 and (SKILL / "references/workflow.md").exists() and "state.py start" in sk)
missing = [p for p in re.findall(r"`((?:\.\./[a-z-]+|references)/[A-Za-z0-9_./-]+\.md)", sk)
           if not (SKILL / p).exists()]
expect("every file the router names exists", not missing, ", ".join(missing))
expect("no date or running count in the router", not re.search(r"\b20\d\d-\d\d-\d\d\b", sk))

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    ST, R, L, B, G = T / "state.py", T / "rlog.py", T / "ledger.py", T / "bets.py", T / "goal.py"
    agents = {f.name: f.read_text() for f in (p / ".claude/agents").glob("*.md")}
    expect("subagents are tiered: reader on haiku, librarian on sonnet, blue and red teams on the main model",
           "model: haiku" in agents.get("reader.md", "") and "model: sonnet" in agents["librarian.md"]
           and "model: inherit" in agents["blue-team.md"] and "model: inherit" in agents["red-team.md"])
    hooks = json.loads((p / ".claude/settings.json").read_text())["hooks"]
    expect("a SessionStart hook runs state.py start", "state.py" in json.dumps(hooks.get("SessionStart")))
    rc, out = run(p, ST, "stable"); expect("a new project's stable prefix is clean", rc == 0, out)

    run(p, G, "set", "--goal", "settle the case n = 5", "--source", "test", "--done-when", "claim:C001")
    run(p, R, "step", "open", "S01", "--title", "small cases", "--goal", "n up to 5")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(p, R, "round", "open", "S01", "--goal", "brute force n = 4")
    run(p, R, "attempt", "S01.R01", "--method", "enumerate", "--result", "failed", "--why", "too many cases",
        "--lesson", "use the symmetry")
    rc, out = run(p, R, "round", "close", "S01.R01", "--summary", "enumeration is too slow; symmetry first",
                  "--next", "quotient by the symmetric group, then enumerate")
    expect("round close refreshes STATE.md", (p / "STATE.md").exists() and "quotient by" in (p / "STATE.md").read_text(), out)
    run(p, R, "round", "open", "S01", "--goal", "enumerate up to symmetry")
    run(p, B, "open", "B01", "--title", "a long shot", "--plan", "p", "--deliver", "d", "--upside", "u", "--p", "0.1",
        "--budget", "2", "--kill-if", "no progress after two rounds", "--milestone", "m")
    run(p, R, "round", "open", "S01", "--bet", "B01", "--goal", "g")
    rc, out = run(p, ST, "start")
    expect("start: one line per check, then the card", rc == 0 and "checks: 8/8 clean" in out and "environment" in out
           and "# STATE" in out, out)
    expect("the card gives the goal criterion, the open round and the next step from the last round",
           "claim:C001" in out and "S01.R02" in out and "quotient by the symmetric group" in out, out)
    expect("full check output goes to a file, not the conversation", (p / "log/start-report.txt").exists()
           and len(out) < 4000, out)
    expect("the card is the last thing printed (volatile state read last)", out.rstrip().endswith("SKILL.md."), out[-300:])

    rc, out = run(p, ST, "cost", "--skill", SKILL / "SKILL.md")
    m = re.search(r"saving at each session start: (\d+)%", out)
    expect("cost: the start reads less than the old routine", m and int(m.group(1)) > 0, out)

    c = p / "CLAUDE.md"
    good = c.read_text()
    c.write_text(good + "\nLast updated 2026-12-22: 14 claims so far.\n")
    rc, out = run(p, ST, "stable")
    expect("S1: a date in CLAUDE.md is flagged", rc == 1 and "[S1]" in out, out)
    expect("S2: CLAUDE.md changed since the session started", "[S2]" in out, out)
    c.write_text(good.replace("state.py start", "the checks"))
    rc, out = run(p, ST, "stable")
    expect("S3: CLAUDE.md that does not start with state.py start", "[S3]" in out, out)
    c.write_text(good)
    run(p, ST, "start")
    rc, out = run(p, ST, "stable"); expect("restored: stable again", rc == 0, out)

    (p / "code/noisy.py").write_text("print('\\n'.join(f'line {i}' for i in range(500)))\nprint('ERROR case 7 fails')\n"
                                     "print('summary: 1 failure')\n")
    rc, out = run(p, ST, "quiet", "--name", "noisy", "--", sys.executable, "code/noisy.py")
    expect("quiet: prints the failing line and the last line, keeps the rest in a file",
           "ERROR case 7" in out and "summary: 1 failure" in out and "line 250" not in out
           and (p / "log/out/noisy.txt").read_text().count("line ") == 500, out)

    rc, out = run(tmp, ST, "start", "--hook", stdin=json.dumps({"cwd": tmp}), env={"CLAUDE_PROJECT_DIR": tmp})
    expect("hook mode outside a project prints nothing and never fails", rc == 0 and not out.strip(), out)
    rc, out = run(p, ST, "start", "--hook", env={"CLAUDE_PROJECT_DIR": str(p)})
    expect("hook mode in a project prints the card", rc == 0 and "# STATE" in out, out)
    w = run(p, T / "guard_writes.py", stdin=json.dumps({"tool_name": "Write", "tool_input": {
        "file_path": str(p / "STATE.md"), "content": "x"}}), env={"CLAUDE_PROJECT_DIR": str(p)})[0]
    expect("STATE.md is generated: the hook blocks writing it by hand", w == 2)
    rc, out = run(p, T / "keep.py", "check"); expect("session files are caches, not kept files", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
