#!/usr/bin/env python3
"""Self-test for the language and design checkers: proselint.py, figstyle.critique and design_audit.py.

    python tests/paper/test_design_tools.py        (no pytest needed)

The design_audit PDF tests need PyMuPDF; they are skipped, with a message, when it is missing.
The before/after sample PDFs are checked when they exist (they are committed; python build.py rebuilds them).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "research-os"   # the one installable skill
MOD = PKG / "modules"
SKILL = MOD / "paper"
sys.path.insert(0, str(SKILL / "scripts"))
PROSELINT = MOD / "latex" / "scripts" / "proselint.py"
AUDIT = SKILL / "scripts" / "design_audit.py"
SAMPLE = REPO / "extras" / "paper" / "examples" / "before-after"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


DOC = r"""\documentclass{amsart}
\begin{document}
%s
\end{document}
"""

BAD = r"""
In this paper we delve into the realm of graphs. Clearly, the bound holds.
$G$ is a graph. For $x\in V$, $d(x)\le n$. $\forall$ edge $xy$ the sets are disjoint.
We have that the sum is even. This shows the claim. The result is very strong and novel.
It's well known that this holds. We will show the theorem in order to conclude.
Moreover the graph is finite. Moreover it is simple. Moreover it has no loops.
"""

GOOD = r"""
A graph $G$ on $n$ vertices with no triangle has at most $n^2/4$ edges. Every edge $xy$ has ends whose
neighbourhoods are disjoint, so the degrees of its two ends add up to at most $n$. Summing this over all
edges gives the sum of the squared degrees, and the Cauchy--Schwarz inequality finishes the proof.
"""

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)

    # ---------------------------------------------------------------- proselint
    bad, good = tmp / "bad.tex", tmp / "good.tex"
    bad.write_text(DOC % BAD)
    good.write_text(DOC % GOOD)
    rc, out = run(PROSELINT, bad)
    expect("proselint flags the bad text (exit 1)", rc == 1, out)
    for code in ("L1 ", "L2 ", "L3 ", "L4 ", "L5 ", "L6 ", "L7 ", "L9 ", "L10 ", "L11 ", "L12 ", "L13 ", "L14 ",
                 "L15 "):
        expect(f"proselint reports {code.strip()}", f"[{code}" in out, out)
    expect("proselint reports the connective rate", "OVER" in out, out)
    rc, out = run(PROSELINT, good)
    expect("proselint passes the good text", rc == 0 and "clean" in out, out)
    longs = tmp / "long.tex"
    longs.write_text(DOC % ("The proof " + "of the bound uses the degrees " * 9 + "here."))
    rc, out = run(PROSELINT, longs)
    expect("proselint flags a long sentence (L8)", "[L8 " in out, out)

    # ---------------------------------------------------------------- figstyle.critique
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import figstyle as fs

    plt.rcdefaults()
    fig, ax = plt.subplots()
    x = np.linspace(0, 1, 40)
    for k in range(5):
        ax.plot(x, x ** k, lw=0.5 + 0.4 * k, label=f"k={k}")
    ax.scatter(x, x, c=x, cmap="jet")
    ax.set_title("Results of the numerical experiment")
    ax.text(0.5, 0.5, "label one")
    ax.text(0.505, 0.5, "label two")
    found = " ".join(fs.critique(fig))
    for code in ("F1 ", "F3 ", "F5 ", "F6 ", "F7 ", "F9 ", "F10 "):
        expect(f"critique reports {code.strip()}", code in found, found)
    ax.legend()
    plt.close(fig)
    fig, ax = plt.subplots()
    for k in range(3):
        ax.plot(x, x ** k)
    ax.legend(["a", "b", "c"])
    expect("critique reports a small legend (F4)", any(w.startswith("F4") for w in fs.critique(fig)))
    plt.close(fig)

    fs.use_journal("math")
    matplotlib.rcParams.update({"xtick.top": False, "ytick.right": False})
    fig, ax = fs.new_figure("single", height_mm=55)
    ax.plot(x, x ** 2, color=fs.EDITORIAL[0])
    ax.set_xlabel("$n$")
    ax.set_ylabel("$e(G)$")
    fs.despine(ax)
    out = fs.critique(fig)
    expect("critique passes a clean figure", out == [], out)
    clean_pdf = tmp / "clean.pdf"
    fig.savefig(clean_pdf)
    plt.close(fig)

    plt.rcdefaults()
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    ax.plot(x, x, color="#00FF00")
    ax.set_title("A title in a large size", fontsize=14)
    dirty_pdf = tmp / "dirty.pdf"
    fig.savefig(dirty_pdf)
    plt.close(fig)

    # ---------------------------------------------------------------- design_audit
    brief = tmp / "design.toml"
    brief.write_text((SKILL / "templates" / "design.toml").read_text())
    try:
        import pymupdf  # noqa: F401
        have_pdf = True
    except ImportError:
        try:
            import fitz  # noqa: F401
            have_pdf = True
        except ImportError:
            have_pdf = False
            print("skip design_audit PDF tests: PyMuPDF is not installed (pip install pymupdf)")
    if have_pdf:
        rc, out = run(AUDIT, "--brief", brief, "--figures", clean_pdf)
        expect("design_audit passes a figure drawn to the brief", rc == 0 and "clean" in out, out)
        rc, out = run(AUDIT, "--brief", brief, "--figures", dirty_pdf)
        for code in ("D1 ", "D2 ", "D3 ", "D4 "):
            expect(f"design_audit reports {code.strip()} on a default figure", f"[{code}" in out, out)
        rc, out = run(AUDIT, "--brief", brief, "--figures", clean_pdf, dirty_pdf)
        expect("design_audit reports figures in different families", "figures use different families" in out, out)

    tex = tmp / "paper.tex"
    prose = " ".join(["The argument continues with another plain sentence about the graph."] * 90)
    tex.write_text(DOC % (r"\section{One}" "\n" r"\subsection{Only}" "\n" r"\subsubsection{Deep}" "\n" + prose +
                          "\n" r"\begin{figure}[tbp]\includegraphics[width=\linewidth]{f.pdf}\end{figure}" "\n"))
    rc, out = run(AUDIT, "--brief", brief, "--tex", tex)
    expect("design_audit reports a grey stretch (D7)", "[D7 " in out, out)
    expect("design_audit reports deep headings and a lone subsection (D9)",
           "deeper than the brief" in out and "exactly one subsection" in out, out)
    expect("design_audit reports a rescaled figure (D1b)", "[D1b " in out, out)

    # ---------------------------------------------------------------- the sample paper
    if have_pdf and (SAMPLE / "after" / "after.pdf").exists():
        sb = SAMPLE / "design.toml"
        rc, out = run(AUDIT, "--brief", sb, "--paper", SAMPLE / "after" / "after.pdf", "--tex",
                      SAMPLE / "after" / "after.tex", "--figures", *sorted((SAMPLE / "after").glob("fig-*.pdf")))
        expect("sample: after-version passes design_audit", rc == 0, out)
        rc, out = run(AUDIT, "--brief", sb, "--paper", SAMPLE / "before" / "before.pdf", "--tex",
                      SAMPLE / "before" / "before.tex", "--figures", *sorted((SAMPLE / "before").glob("fig-*.pdf")))
        expect("sample: before-version fails design_audit (D2, D6, D8, D9)",
               rc == 1 and all(f"[{c} " in out for c in ("D2", "D6", "D8", "D9")), out)
        rc, out = run(PROSELINT, SAMPLE / "after" / "after.tex")
        expect("sample: after-version passes proselint", rc == 0, out)
        rc, out = run(PROSELINT, SAMPLE / "before" / "before.tex")
        expect("sample: before-version fails proselint", rc == 1, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
