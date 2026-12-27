#!/usr/bin/env python3
"""Self-test for keep.py, the deletion guard and the methodology layout. Run: python tests/research-os/test_keep.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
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
        print("     " + out.strip().replace("\n", "\n     ")[:800])


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    rc, out = run(tmp, S / "rinit.py", "new", p, "--title", "t")
    expect("new project has methodology/prior, methodology/own, runs and archive",
           rc == 0 and all((p / d).is_dir() for d in ("methodology/prior/notes", "methodology/own", "runs", "archive"))
           and not (p / "knowledge").exists() and not (p / "literature").exists(), out)
    T = p / "tools/research-os"
    K, R, G, SG = T / "keep.py", T / "rlog.py", T / "guard_writes.py", T / "stop_gate.py"
    (p / "formal/Main.lean").write_text("theorem t : 1 = 1 := rfl\n")
    (p / "formal/.lake/build/lib").mkdir(parents=True)
    (p / "formal/.lake/build/lib/Main.olean").write_bytes(b"x" * 2048)
    (p / "scratch/figures/sweep.png").write_bytes(b"png")
    (p / "paper").mkdir(exist_ok=True)
    (p / "paper/main.tex").write_text("x"); (p / "paper/main.aux").write_text("x")
    (p / "code/__pycache__").mkdir(parents=True); (p / "code/__pycache__/a.pyc").write_bytes(b"x")
    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    run(p, R, "round", "open", "S01", "--goal", "g")
    run(p, R, "attempt", "S01.R01", "--method", "m", "--result", "failed", "--why", "w", "--lesson", "l")
    rc, out = run(p, R, "round", "close", "S01.R01", "--summary", "s", "--next", "n")
    lock = json.loads((p / "KEEP.lock").read_text())["files"]
    expect("round close records kept files (Lean source, figure, paper) and not caches",
           "formal/Main.lean" in lock and "scratch/figures/sweep.png" in lock and "paper/main.tex" in lock
           and not any(".lake" in f or f.endswith((".aux", ".pyc")) for f in lock), out)

    rc, out = run(p, K, "tidy", "--dry-run")
    expect("tidy --dry-run lists caches only", "formal/.lake/build/" in out and "paper/main.aux" in out
           and "__pycache__" in out and "Main.lean" not in out and (p / "paper/main.aux").exists(), out)
    rc, out = run(p, K, "tidy")
    expect("tidy deletes caches and nothing else", not (p / "formal/.lake/build").exists() and not (p / "paper/main.aux").exists()
           and (p / "formal/Main.lean").exists() and (p / "paper/main.tex").exists(), out)

    (p / "formal/Main.lean").unlink()               # what an agent "cleaning the cache" did
    rc, out = run(p, K, "check")
    expect("check flags a deleted Lean file", rc == 1 and "[K1]" in out and "formal/Main.lean" in out, out)
    rc, out = run(p, SG, stdin=json.dumps({"cwd": str(p)}), env={"CLAUDE_PROJECT_DIR": str(p)})
    expect("the stop hook will not let the session end while it is missing",
           '"block"' in out and "formal/Main.lean" in out, out)
    rc, out = run(p, K, "snapshot")
    expect("snapshot refuses to forget a missing kept file", rc == 1 and "Main.lean" in out, out)
    (p / "formal/Main.lean").write_text("theorem t : 1 = 1 := rfl\n")
    rc, out = run(p, K, "check"); expect("restored: check passes", rc == 0, out)

    rc, out = run(p, K, "archive", "scratch/figures/sweep.png", "--why", "superseded by sweep2")
    arch = list((p / "archive").rglob("sweep.png"))
    expect("archive moves the file and records why", rc == 0 and arch and not (p / "scratch/figures/sweep.png").exists()
           and "superseded" in (p / "archive/ARCHIVE.md").read_text(), out)
    rc, out = run(p, K, "check"); expect("an archived file is not missing", rc == 0, out)

    (p / "code/sim.py").write_text("import os, pathlib\nseed = int(os.environ['SEED'])\n"
                                   "pathlib.Path(os.environ['RUN_DIR'], 'out.csv').write_text(f'seed,{seed}\\n')\nprint('done')\n")
    rc, out = run(p, K, "run", "--name", "sweep", "--seed", "7", "--", sys.executable, "code/sim.py")
    rd = p / "runs/RUN001-sweep"
    meta = json.loads((rd / "run.json").read_text()) if (rd / "run.json").exists() else {}
    expect("run keeps command, seed, output and hashes", rc == 0 and meta.get("seed") == 7 and "out.csv" in meta.get("outputs", {})
           and (rd / "stdout.txt").read_text().strip() == "done", out)
    (rd / "out.csv").write_text("edited")
    rc, out = run(p, K, "check"); expect("a run is frozen: an edited output is flagged", rc == 1 and "[K2]" in out, out)
    (rd / "out.csv").write_text("seed,7\n")

    env = {"CLAUDE_PROJECT_DIR": str(p)}
    def hook(cmd):
        return run(p, G, stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}), env=env)[0]
    for cmd in ("rm formal/Main.lean", "rm -rf formal", "cd formal && rm Main.lean", "git clean -fdx", "git reset --hard",
                "git checkout -- .", "find . -name '*.lean' -delete", "rm -rf *", "mv formal/Main.lean /tmp/",
                "python3 -c \"import shutil; shutil.rmtree('runs/RUN001-sweep')\"",
                "python3 tools/research-os/keep.py snapshot --accept-missing"):
        expect(f"hook blocks: {cmd}", hook(cmd) == 2)
    for cmd in ("rm -rf formal/.lake/build", "find . -name '*.pyc' -delete", "git clean -n", "mv scratch/a.py code/a.py",
                "python3 tools/research-os/keep.py tidy", "ls formal"):
        expect(f"hook allows: {cmd}", hook(cmd) == 0)
    w = run(p, G, stdin=json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(rd / "out.csv"), "content": "x"}}),
            env=env)[0]
    expect("hook blocks writing into a kept run", w == 2)

    o = Path(tmp) / "old"
    run(tmp, S / "rinit.py", "new", o, "--title", "old")
    (o / "methodology").rename(o / "knowledge")      # an older project
    (o / "literature").mkdir(); (o / "knowledge/prior/known.md").rename(o / "literature/known.md")
    (o / "knowledge/prior/notes/README.md").unlink(); (o / "knowledge/prior/notes").rmdir(); (o / "knowledge/prior").rmdir()
    rc, out = run(o, o / "tools/research-os/kb.py", "check")
    expect("kb.py still reads an older project's knowledge/", rc == 0 and "29 entries" in out, out)
    rc, out = run(tmp, S / "rinit.py", "migrate", o)
    expect("migrate moves knowledge/ and literature/ into methodology/",
           rc == 0 and (o / "methodology/entries.jsonl").exists() and (o / "methodology/prior/known.md").exists()
           and not (o / "knowledge").exists(), out)
    rc, out = run(o, o / "tools/research-os/kb.py", "check"); expect("kb.py reads the migrated store", rc == 0 and "29 entries" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
