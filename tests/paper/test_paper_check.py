#!/usr/bin/env python3
"""Self-test for paper_check.py: every check on a paper with one command. It must find what the separate scripts find,
never count a check that could not run as a pass, and pick up the files around the paper by itself.
Run: python tests/paper/test_paper_check.py (no pytest needed)."""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
S = REPO / "research-os/modules/paper/scripts"
fails = 0


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:1200])


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    shutil.copytree(REPO / "extras/paper/examples/before-after", tmp / "ba")
    shutil.copytree(REPO / "extras/paper/examples/symbol-map", tmp / "sm")
    before, after = tmp / "ba/before/before.tex", tmp / "ba/after/after.tex"
    rc, out = run(S / "paper_check.py", before)
    n = lambda name: int((re.search(rf"^{name}\s+(\d+) finding", out, re.M) or [0, 0])[1])
    expect("the unguided draft has findings in layout, language, reasoning and figures", rc == 1 and
           all(n(x) > 0 for x in ("layout", "language", "reasoning", "figures")), out)
    alone = run(REPO / "research-os/modules/latex/scripts/texlint.py", "--layout", before)[1]
    expect("the layout count is the one texlint gives alone", f"{n('layout')} possible issue" in alone, alone)
    expect("full output of each check is kept next to the paper", (tmp / "ba/before/checks/language.txt").exists()
           and "L1 stock-phrase" in (tmp / "ba/before/checks/language.txt").read_text())
    expect("the printout stays short", len(out.splitlines()) < 60, len(out.splitlines()))
    rc, out = run(S / "paper_check.py", after, "--only", "layout,language")
    expect("the guided version is clean on layout and language, and --only runs just those",
           rc == 0 and len(re.findall(r"^\w+\s+ok", out, re.M)) == 2, out)
    rc, out = run(S / "paper_check.py", after, "--only", "references")
    expect("references without an identifier or a lookup are findings", rc == 1 and "R1" in out and "R2" in out, out)
    (tmp / "ba/after/after.pdf").unlink()
    rc, out = run(S / "paper_check.py", after, "--only", "pdf")
    expect("a check that could not run is not a pass", rc == 2 and "could not run: pdf" in out and "compile" in out, out)
    shutil.copy(tmp / "sm/spec.toml", tmp / "sm/symbols.toml")
    rc, out = run(S / "paper_check.py", tmp / "sm/after.tex", "--draft", "--only", "symbols,labels")
    expect("symbols.toml and the figures' label files are found by themselves", rc == 0 and
           len(re.findall(r"^\w+\s+ok", out, re.M)) == 2, out)
    rc, out = run(S / "paper_check.py", after, "--only", "nonsense")
    expect("an unknown check name is refused", rc not in (0, 1, 2) or "no check named" in out, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
