#!/usr/bin/env python3
"""Self-test for the emphasis rule (body black on white): design_audit.py D11 on the source and the PDF,
pdf_audit.py A18, and the committed sample extras/paper/examples/emphasis.

    python tests/paper/test_emphasis.py        (no pytest needed)

The PDF checks need PyMuPDF; compiling the small fixtures needs pdflatex. Either is skipped with a message
when missing; the committed sample PDFs are checked whenever PyMuPDF is there.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "research-os" / "modules" / "paper" / "scripts"
sys.path.insert(0, str(SCRIPTS))
AUDIT, PDF = SCRIPTS / "design_audit.py", SCRIPTS / "pdf_audit.py"
SAMPLE = REPO / "extras" / "paper" / "examples" / "emphasis"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


import design_audit as da  # noqa: E402

P = "A graph is triangle-free when no three of its vertices are pairwise adjacent, and we count its edges here."
LOUD = r"""\documentclass{amsart}
\usepackage{xcolor,tcolorbox,framed}
\newtcolorbox{keyidea}{colback=blue!8,colframe=blue}
\newenvironment{takeaway}{\begin{tcolorbox}[colback=green!8]}{\end{tcolorbox}}
\begin{document}
%(p)s
\begin{keyidea} %(p)s \end{keyidea}
\begin{takeaway} %(p)s \end{takeaway}
\begin{shaded} %(p)s \end{shaded}
\colorbox{yellow}{%(p)s}
\textcolor{red}{%(p)s}
{\color{blue} %(p)s}
\textcolor{black}{%(p)s}
\begin{figure}\colorbox{red}{a figure label}\textcolor{red}{in a figure}\end{figure}
%% \colorbox{red}{a comment}
\end{document}""" % {"p": P}
items = da.emphasis_in_tex(LOUD)
kinds = [k for _, k, _ in items]
expect("source: boxes from \\newtcolorbox, a \\newenvironment around tcolorbox, shaded and \\colorbox",
       {"box (keyidea)", "box (takeaway)", "box (shaded)", "box (\\colorbox)"} <= set(kinds), items)
expect("source: \\textcolor and {\\color ...} on running text count, black does not",
       kinds.count("coloured text") == 2, items)
expect("source: colour inside figures and comments is not counted (left to D4)",
       len([k for k in kinds if k.startswith("box")]) == 4, items)
f = da.emphasis_findings(items, da.DEFAULTS["emphasis"])
expect("findings: more than 3 boxes and coloured text are reported",
       any("4 boxed" in m for _, m in f) and any("coloured body text" in m for _, m in f), f)
long_box = da.emphasis_in_tex(r"\begin{document}\begin{tcolorbox}" + (P + " ") * 6 + r"\end{tcolorbox}\end{document}")
expect("findings: a box over 80 words is a passage, not a statement",
       any("holds" in m for _, m in da.emphasis_findings(long_box, da.DEFAULTS["emphasis"])), long_box)
one = da.emphasis_in_tex(r"\begin{document}\begin{tcolorbox}\begin{theorem}Short.\end{theorem}\end{tcolorbox}\end{document}")
expect("findings: one boxed theorem is allowed", not da.emphasis_findings(one, da.DEFAULTS["emphasis"]), one)

try:
    import pymupdf  # noqa: F401
    have_pdf = True
except ImportError:
    try:
        import fitz  # noqa: F401
        have_pdf = True
    except ImportError:
        have_pdf = False
        print("skip PDF checks: PyMuPDF is not installed")

if have_pdf and (SAMPLE / "loud.pdf").exists():
    rc, out = run(AUDIT, "--tex", SAMPLE / "loud.tex", "--paper", SAMPLE / "loud.pdf")
    expect("sample: loud page fails D11 on source and PDF (boxes and coloured text)",
           rc == 1 and out.count("[D11 emphasis]") == 4, out)
    rc, out = run(AUDIT, "--tex", SAMPLE / "quiet.tex", "--paper", SAMPLE / "quiet.pdf")
    expect("sample: quiet page (one grey-framed theorem) passes", rc == 0 and "clean" in out, out)
    rc, out = run(PDF, "check", SAMPLE / "loud.pdf", "--no-intro", "--no-ai-statement", "sample page")
    expect("pdf_audit A18 reports the loud page", "[A18]" in out, out)
    rc, out = run(PDF, "check", SAMPLE / "quiet.pdf", "--no-intro", "--no-ai-statement", "sample page")
    expect("pdf_audit A18 is quiet on the quiet page", "[A18]" not in out, out)
    for f in ("before-after/after/after.pdf", "line-of-thought/flowing.pdf", "symbol-map/after.pdf"):
        p = REPO / "extras" / "paper" / "examples" / f
        if p.exists():
            rc, out = run(AUDIT, "--paper", p)
            expect(f"sample {f}: coloured figure labels are not body text (no D11)", "[D11" not in out, out)

if have_pdf and shutil.which("pdflatex"):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "t.tex").write_text(r"""\documentclass{amsart}\usepackage{xcolor}\usepackage[colorlinks]{hyperref}
\begin{document}\section{One}\label{s}
See Section~\ref{s} and \url{https://example.org}. """ + P * 3 + r"""
\end{document}""")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "t.tex"], cwd=d, capture_output=True, text=True)
        if (Path(d) / "t.pdf").exists():
            rc, out = run(AUDIT, "--paper", Path(d) / "t.pdf")
            expect("coloured hyperlinks (short runs) are not counted as coloured text", "[D11" not in out, out)
else:
    print("skip compile check: pdflatex or PyMuPDF missing")

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
