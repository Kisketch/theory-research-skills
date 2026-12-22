#!/usr/bin/env python3
"""Self-test for symbol_map.py. Run: python tests/paper/test_symbol_map.py"""
import subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "research-os"   # the one installable skill
MOD = PKG / "modules"
SM = MOD / "paper" / "scripts" / "symbol_map.py"
EX = REPO / "extras" / "paper" / "examples" / "symbol-map"
fails = 0


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:1200])


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    rc, out = run(SM, "draw", EX / "spec.toml", "-o", t / "map")
    expect("draw writes the symbol map", rc == 0 and (t / "map.pdf").exists(), out)
    expect("draw: no text below the journal minimum (F0) and no overlapping text (F1)",
           "F0" not in out and "F1" not in out, out)
    rc, out = run(SM, "roadmap", EX / "roadmap.toml", "-o", t / "road")
    expect("roadmap writes the overview figure, text at or above the minimum, nothing overlapping",
           rc == 0 and (t / "road.pdf").exists() and "F0" not in out and "F1" not in out, out)
    rc, out = run(SM, "table", EX / "spec.toml", "-o", t / "notation.tex")
    tab = (t / "notation.tex").read_text() if rc == 0 else ""
    expect("table: one row per symbol, with the equation that builds it",
           tab.count(r"\\") >= 12 and r"Eq.~\eqref{eq:R0}" in tab and "contact survey" in tab, out + tab)

    rc, out = run(SM, "check", EX / "spec.toml", EX / "after.tex")
    expect("check: the after version agrees with its map (M4 note only: S, I, R are the model's state)",
           rc == 0 and "0 flag(s)" in out and "M4" in out, out)
    rc, out = run(SM, "check", EX / "spec.toml", EX / "before.tex")
    expect("check: the before version has no equation labels (M2) and no map (M3)",
           rc == 1 and out.count("[M2]") == 6 and "[M3]" in out, out)

    paper = t / "p.tex"
    paper.write_text(r"""\documentclass{article}\begin{document}
\section{Intro} See Figure~\ref{fig:symbols}. \section{Model} The rate is $\beta$ and
\begin{equation}\label{eq:R0} R_0=\frac{\beta}{\gamma}\end{equation} \section{Results}
\[ x = \kappa \beta \] \end{document}""")
    spec = t / "s.toml"
    spec.write_text("""[[symbol]]
id = "beta"
tex = '\\beta'
meaning = "rate"
kind = "parameter"
[[symbol]]
id = "gamma"
tex = '\\gamma'
meaning = "recovery"
kind = "parameter"
[[symbol]]
id = "R0"
tex = 'R_0'
meaning = "threshold"
kind = "derived"
eq = "eq:R0"
from = ["beta", "gamma"]
[[symbol]]
id = "omega"
tex = '\\omega'
meaning = "never used"
kind = "parameter"
""")
    rc, out = run(SM, "check", spec, paper)
    expect("check: M1 for a map symbol the paper never uses; \\frac{beta}{gamma} still counts as using both",
           rc == 1 and "omega" in out and "[M1]" in out and out.count("[M1]") == 1, out)
    expect("check: M4 notes a displayed symbol the map lacks (kappa)", "[M4]" in out and "kappa" in out, out)

    for name, body, msg in (
            ("bad kind", 'id = "a"\ntex = "a"\nmeaning = "m"\nkind = "constant"\n', "kind must be one of"),
            ("derived without from", 'id = "a"\ntex = "a"\nmeaning = "m"\nkind = "derived"\n', "needs 'from'"),
            ("unknown parent", 'id = "a"\ntex = "a"\nmeaning = "m"\nkind = "derived"\nfrom = ["zz"]\n',
             "unknown symbol"),
            ("missing meaning", 'id = "a"\ntex = "a"\nkind = "data"\n', "missing 'meaning'")):
        bad = t / "bad.toml"
        bad.write_text("[[symbol]]\n" + body)
        rc, out = run(SM, "draw", bad, "-o", t / "x")
        expect(f"spec validation: {name}", rc != 0 and msg in out, out)
    cyc = t / "cyc.toml"
    cyc.write_text("""[[symbol]]
id = "a"
tex = "a"
meaning = "m"
kind = "derived"
from = ["b"]
[[symbol]]
id = "b"
tex = "b"
meaning = "m"
kind = "derived"
from = ["a"]
""")
    rc, out = run(SM, "draw", cyc, "-o", t / "x")
    expect("spec validation: a cycle in 'from' is refused", rc != 0 and "cycle" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
