#!/usr/bin/env python3
"""Self-test for the soft diagram style and operation figures: diagram.py, concrete.py, figure_plan.py
and the TikZ house style (templates/latex/soft-figures.tex).

    python tests/paper/test_operation_figures.py        (no pytest needed)

The TikZ check compiles tikz-snippets.tex when pdflatex is installed and is skipped otherwise.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAPER = REPO / "research-os" / "modules" / "paper"
SCRIPTS = PAPER / "scripts"
sys.path.insert(0, str(SCRIPTS))
PLAN = SCRIPTS / "figure_plan.py"
EX = REPO / "extras" / "paper" / "examples"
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


try:
    import matplotlib
    matplotlib.use("Agg")
    import figstyle as fs
    import diagram as dg
    import concrete as cc
    have_mpl = True
except ImportError:
    have_mpl = False
    print("skip drawing tests: matplotlib is not installed")

if have_mpl:
    fs.use_journal("nature")
    fig, ax = dg.canvas("single", height_mm=40)
    box = dg.soft_box(ax, 2, 2, 20, 10, kind="derived")
    expect("soft_box: rounded with the shared radius", f"rounding_size={dg.RADIUS_MM:.3f}" in str(box.get_boxstyle())
           or abs(box.get_boxstyle().rounding_size - dg.RADIUS_MM) < 1e-9, box.get_boxstyle())
    expect("soft_box: round joins", box.get_joinstyle() == "round", box.get_joinstyle())
    a = dg.connect(ax, (2, 2, 20, 10), (50, 20, 20, 10), label="$R_0$")
    verts = a.get_path().vertices
    expect("connect: a smooth cubic curve from one box edge to the other (tip at the edge)",
           abs(verts[0][0] - 22) < 1e-6 and abs(verts[0][1] - 7) < 1e-6 and abs(verts[3][0] - 50) < 0.5 and abs(verts[3][1] - 25) < 1e-6, verts)
    expect("connect: leaves and enters horizontally", abs(verts[1][1] - 7) < 1e-6 and abs(verts[2][1] - 25) < 1e-6, verts)
    expect("flow_arrow label sits beside the line, with a halo",
           any(t.get_text() == "$R_0$" and t.get_path_effects() for t in ax.texts), [t.get_text() for t in ax.texts])
    # a long sideways jump must not loop out: control points stay between the end points horizontally
    lng = dg.flow_arrow(ax, (0, 0), (10, 30), out=(1, 0), into=(1, 0)).get_path().vertices
    expect("flow_arrow: a long vertical offset bends gently (controls inside the span)",
           0 <= lng[1][0] <= 10 and 0 <= lng[2][0] <= 10, lng)

    fig, ax = dg.canvas("double", height_mm=50)
    V = ["a", "b", "c"]
    E = [("a", "b"), ("b", "c")]
    cc.graph(ax, {"a": (5, 20), "b": (20, 30), "c": (35, 20)}, E, highlight_vertices=["b"],
             vertex_text={"a": "1", "b": "2", "c": "1"})
    cells = cc.incidence(ax, 60, 40, V, ["e1", "e2"], {("a", "e1"), ("b", "e1"), ("b", "e2"), ("c", "e2")})
    texts = [t.get_text() for t in ax.texts]
    expect("incidence: row sums are the degrees, column sums are 2",
           texts.count("2") >= 3 and len(cells) == 6, texts)
    cen = cc.prob_area(ax, 100, 5, 30, 30, 0.1, 0.9, 0.2)
    expect("prob_area: the A-and-B region is inside the A strip, below P(B|A)",
           100 < cen["AB"][0] < 103 and cen["AB"][1] < 5 + 0.9 * 30, cen)
    pos = cc.prob_tree(ax, 140, 45, [("x", 0.5, []), ("y", 0.5, [])])
    expect("prob_tree: products written at the leaves", "0.5" in [t.get_text() for t in ax.texts], pos)
    m = cc.matrix(ax, 5, 10, [[1, 2], [3, 4]], rows=[1])
    expect("matrix: one centre per entry", len(m) == 4)
    f = [x for x in fs.critique(fig) if x.startswith("F1 ")]
    expect("operation helpers draw no overlapping text (F1)", not f, f)

    fig, ax = dg.canvas("double", height_mm=50)
    dg.mindmap(ax, (90, 25), "result", [("a", ["x", "y"]), ("b", ["z"]), ("c", ["w"]), ("d", ["v", "u"]),
                                         ("e", ["t"])])
    f = [x for x in fs.critique(fig) if x.startswith(("F1 ", "F6 "))]
    expect("mindmap: five branches, no overlapping text, at most four accent colours", not f, f)

# ------------------------------------------------------------ figure_plan
with tempfile.TemporaryDirectory() as d:
    t = Path(d)
    (t / "p.tex").write_text(r"""\documentclass{amsart}\begin{document}
\section{Counting}
\begin{theorem}\label{thm:a} Every graph has an even number of vertices of odd degree.\end{theorem}
\begin{proof} Sum the degree of each vertex; every edge has two ends, so the sum of degrees over all
vertices is twice the number of edges.\end{proof}
\section{Chance}
\begin{proposition} If $A$ and $B$ are independent then $\Pr(A\cap B)=\Pr(A)\Pr(B)$.\end{proposition}
\begin{proof} By the definition of conditional probability, $\Pr(A\cap B)=\Pr(A\mid B)\Pr(B)$.\end{proof}
\end{document}""")
    rc, out = run(PLAN, t / "p.tex", "--plan")
    expect("figure_plan P1: graph section with no figure, names the incidence picture",
           "[P1" in out and "Counting" in out and "incidence" in out, out)
    expect("figure_plan P1: probability section names the area picture", "Chance" in out and "prob_area" in out, out)
    expect("figure_plan P3: no figures for two main results", "[P3" in out and rc == 1, out)
    (t / "q.tex").write_text(r"""\documentclass{amsart}\begin{document}
\section{Counting}
\begin{figure}\caption{The incidence table.}\label{fig:inc}\end{figure}
\begin{theorem} Every graph has an even number of vertices of odd degree.\end{theorem}
\begin{proof} Figure~\ref{fig:inc} counts the ends of the edges at each vertex: the degree sum over all
vertices is twice the number of edges.\end{proof}
\begin{figure}\caption{Overview.}\label{fig:map}\end{figure}
\end{document}""")
    rc, out = run(PLAN, t / "q.tex")
    expect("figure_plan: a section with its operation figure passes", rc == 0 and "no findings" in out, out)

rc, out = run(PLAN, EX / "line-of-thought" / "jumpy.tex")
expect("example: jumpy has a graph proof with no figure (P1)", "[P1" in out, out)
rc, out = run(PLAN, EX / "before-after" / "after" / "after.tex")
expect("example: before-after/after passes figure_plan", rc == 0, out)

# ------------------------------------------------------------ TikZ house style
if shutil.which("pdflatex"):
    with tempfile.TemporaryDirectory() as d:
        for f in ("tikz-snippets.tex", "soft-figures.tex"):
            shutil.copy(PAPER / "templates" / "latex" / f, d)
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "tikz-snippets.tex"], cwd=d,
                           capture_output=True, text=True)
        expect("tikz-snippets.tex with soft-figures.tex compiles (8 pictures)",
               r.returncode == 0 and (Path(d) / "tikz-snippets.pdf").exists(), r.stdout[-800:])
else:
    print("skip TikZ compile: pdflatex is not installed")

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
