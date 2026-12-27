#!/usr/bin/env python3
"""The research folder as a methodology: what is kept, how a result gets written, prior work searched once.

    python run_demo.py /tmp/methodology-demo

Builds a small project (a made-up question about sums of reciprocals, so the steps are easy to follow) and
walks through what the folder rules do. Each step prints the command and what the tools answered. Nothing
here contacts the network.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[3] / "research-os"
dest = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/methodology-demo").resolve()
if dest.exists():
    shutil.rmtree(dest)
py = sys.executable


def sh(*args, ok=(0,), quiet=False, stdin=None, env=None):
    shown = " ".join("python" if str(a) == py else (f'"{a}"' if " " in str(a) else str(a)) for a in args)
    shown = shown.replace(str(dest) + "/", "")
    print(f"$ {shown}")
    r = subprocess.run([str(a) for a in args], cwd=dest if dest.exists() else None, capture_output=True, text=True,
                       input=stdin, env={**os.environ, **(env or {})})
    out = (r.stdout + r.stderr).strip()
    if out and not quiet:
        print("  " + out.replace("\n", "\n  "))
    if r.returncode not in ok:
        sys.exit(f"unexpected exit {r.returncode}")
    return out


def head(t):
    print(f"\n## {t}\n")


subprocess.run([py, SKILL / "scripts/rinit.py", "new", dest, "--title", "Sums of reciprocals of squares"], check=True,
               capture_output=True)
T = dest / "tools/research-os"
LOG, LED, KB, KEEP = (py, T / "rlog.py"), (py, T / "ledger.py"), (py, T / "kb.py"), (py, T / "keep.py")

head("1. The folder")
print("  " + "\n  ".join(sorted(p.name + ("/" if p.is_dir() else "") for p in dest.iterdir()
                                if p.name not in (".git", "tools", ".claude", ".gitignore"))))

head("2. Work that makes files: a Lean proof, a figure, a simulation run")
(dest / "formal/Basel.lean").write_text("-- partial sums of 1/n^2 stay below 2\n"
                                         "theorem two_pos : (0 : Nat) < 2 := by decide\n", encoding="utf-8")
(dest / "formal/.lake/build/lib").mkdir(parents=True)
(dest / "formal/.lake/build/lib/Basel.olean").write_bytes(b"\0" * 4096)
(dest / "scratch/figures/partial-sums.png").write_bytes(b"\x89PNG demo")
(dest / "code/partial_sums.py").write_text(
    "import os, pathlib\nN = int(os.environ.get('SEED', '1000'))\ns = sum(1 / n**2 for n in range(1, N + 1))\n"
    "pathlib.Path(os.environ['RUN_DIR'], 'sums.csv').write_text(f'N,sum\\n{N},{s:.12f}\\n')\n"
    "print(f'S_{N} = {s:.12f}, 2 - S_N = {2 - s:.6f}')\n", encoding="utf-8")
sh(*KEEP, "run", "--name", "partial-sums", "--seed", "1000", "--", py, "code/partial_sums.py")
print("  run.json: " + ", ".join(f"{k}={v}" for k, v in json.loads(
    (dest / "runs/RUN001-partial-sums/run.json").read_text()).items() if k in ("command", "seed", "exit_code", "python")))
sh(*LOG, "step", "open", "S01", "--title", "Bound", "--goal", "S_N < 2 for all N", quiet=True)
sh(py, T / "survey.py", "step", "S01", "--not-needed", "a demo of the folder rules, not research", quiet=True)
sh(*LOG, "round", "open", "S01", "--goal", "bound the partial sums", quiet=True)
sh(*LOG, "attempt", "S01.R01", "--method", "telescoping: 1/n^2 < 1/(n-1) - 1/n", "--result", "worked",
   "--evidence", "S_N < 1 + (1 - 1/N) < 2", "--artifact", "runs/RUN001-partial-sums/run.json", quiet=True)
sh(*LOG, "method", "--from", "S01.R01.A1", "--name", "Telescoping comparison", "--when", "a sum of a positive "
   "decreasing term", "--steps", "1) find f with a_n < f(n-1) - f(n) 2) sum: the middle cancels", quiet=True)
sh(*LOG, "round", "close", "S01.R01", "--summary", "bound found", "--next", "write it up")
subprocess.run(["git", "init", "-q"], cwd=dest)
subprocess.run(["git", "add", "-A"], cwd=dest)
subprocess.run(["git", "-c", "user.name=demo", "-c", "user.email=demo@example.invalid", "commit", "-qm", "S01.R01: bound"],
               cwd=dest)
print("  KEEP.lock now records: " + ", ".join(sorted(f for f in json.loads((dest / "KEEP.lock").read_text())["files"]
                                                     if f.startswith(("formal/", "runs/", "scratch/figures/", "code/")))))

head("3. An agent \"cleans the cache\" and takes the Lean file with it")
env = {"CLAUDE_PROJECT_DIR": str(dest)}
for cmd in ("rm -rf formal/Basel.lean formal/.lake", "git clean -fdx", "find . -name '*.lean' -delete"):
    print(f"(agent tries: {cmd})")
    sh(py, T / "guard_writes.py", ok=(2,), stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}),
       env=env)
print("  (the hook refused all three; another agent without the hook deletes the file anyway)")
(dest / "formal/Basel.lean").unlink()
sh(*KEEP, "check", ok=(1,))
out = sh(py, T / "stop_gate.py", stdin=json.dumps({"cwd": str(dest)}), env=env, quiet=True)
print("  stop hook: " + json.loads(out)["decision"] + ": " + json.loads(out)["reason"][:110] + "...")
print("(agent tries: git checkout HEAD -- formal/Basel.lean)")
sh(py, T / "guard_writes.py", stdin=json.dumps({"tool_name": "Bash", "tool_input": {
    "command": "git checkout HEAD -- formal/Basel.lean"}}), env=env)
sh("git", "checkout", "HEAD", "--", "formal/Basel.lean")
print("  (the hook allows a checkout that only brings back missing files)")
sh(*KEEP, "check")
sh(*KEEP, "tidy")
sh(*KEEP, "archive", "scratch/figures/partial-sums.png", "--why", "replaced by the figure in the paper")

head("4. Prior work: look first, search once")
sh(*KB, "prior", "sum reciprocal squares bound")
sh(*KB, "add", "search", "--query", "sum of reciprocals of squares closed form", "--where", "zbMATH, MathSciNet",
   "--found", "Euler 1734: the sum is pi^2/6", "--read", "Euler1734", quiet=True)
(dest / "methodology/prior/notes/Euler1734.md").write_text(
    "# Euler 1734\n\nStatement (as cited in standard texts; original not read): the sum of 1/n^2 over n >= 1 "
    "equals pi^2/6.\n", encoding="utf-8")
sh(*KB, "add", "theorem", "--name", "Basel problem", "--statement", "sum 1/n^2 = pi^2/6", "--hyp", "none",
   "--conclusion", "the sum is pi^2/6", "--applies-when", "a sum of reciprocal squares", "--lit", "Euler 1734",
   "--read-source", "cited", quiet=True)
sh(*KB, "prior", "sum reciprocal squares bound")

head("5. Writing an own result: the review chain")
(dest / "evidence/C001").mkdir()
for f in ("proof.md", "check.py", "exact.txt", "bt.md"):
    (dest / f"evidence/C001/{f}").write_text(f)
sh(*LED, "add", "C001", "--type", "lemma", "--author", "agent-A", "--statement", "S_N < 2 for every N", quiet=True)
sh(*KB, "add", "theorem", "--name", "Partial sums below 2", "--statement", "S_N < 2 for every N", "--hyp", "none",
   "--conclusion", "S_N < 2", "--applies-when", "bounding the partial sums", "--claim", "C001", ok=(1,))
sh(*LED, "evidence", "C001", "--kind", "self-check", "--by", "agent-A", "--artifact", "evidence/C001/proof.md", quiet=True)
sh(*LED, "evidence", "C001", "--kind", "independent-review", "--by", "agent-B", "--artifact", "evidence/C001/check.py",
   quiet=True)
sh(*LED, "evidence", "C001", "--kind", "exact-check", "--by", "agent-A", "--artifact", "evidence/C001/exact.txt",
   quiet=True)
sh(*LED, "evidence", "C001", "--kind", "blue-team", "--by", "blue-team-1", "--artifact", "evidence/C001/bt.md",
   "--open-critical", "0", "--open-major", "0", quiet=True)
sh(*LED, "promote", "C001", quiet=True)
(dest / "redteam/RT001-C001.md").write_text(
    "about: C001\nkind: significance\nverdict: log-only\nnew: -\nunlocks: -\n"
    "not-routine: it is a weaker form of Euler's pi^2/6 (KT011), which is below 2\n", encoding="utf-8")
sh(*KB, "add", "theorem", "--name", "Partial sums below 2", "--statement", "S_N < 2 for every N", "--hyp", "none",
   "--conclusion", "S_N < 2", "--applies-when", "bounding the partial sums", "--claim", "C001", "--review", "RT001",
   ok=(1,))
(dest / "redteam/RT002-M001.md").write_text(
    "about: M001 (C001)\nkind: significance\nverdict: keep\n"
    "new: an elementary bound that needs no closed form (KT011 needs Euler's product)\n"
    "unlocks: bounds for sums of 1/n^p, p > 1, and for sums with no known closed form\n"
    "not-routine: choosing f(n) = 1/n turns a convergence question into a cancellation\n", encoding="utf-8")
sh(*KB, "add", "method", "--name", "Telescoping comparison", "--when", "a sum of a positive decreasing term",
   "--steps", "1) find f with a_n < f(n-1) - f(n) 2) sum: the middle cancels", "--source", "M001",
   "--claim", "C001", "--review", "RT002")

head("6. The map of the folder")
sh(*KB, "render", quiet=True)
print((dest / "METHODOLOGY.md").read_text(encoding="utf-8"))
