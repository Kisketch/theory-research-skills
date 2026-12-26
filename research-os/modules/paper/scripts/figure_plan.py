#!/usr/bin/env python3
"""Where does the paper need a figure it does not have?

    python figure_plan.py paper.tex              # findings
    python figure_plan.py paper.tex --plan       # one line per section: statements, operations, figures

Theory papers usually have too few figures, and the ones they have are flow charts of words. This audit
reads the LaTeX source section by section (files pulled in by \\input and \\include too), finds the steps
that act on a concrete kind of object (a graph, a probability space, a matrix, a double sum, a map between
sets, an induction), and checks that the section shows at least one figure, and that long proofs point to
one. It reports:

    P1 operation without a picture  a section whose statements or proofs work on graphs, probabilities,
                                    matrices, double sums, bijections or an induction, with no figure
                                    shown or referenced in it; the finding names the operation figure
                                    that usually fits (references/figures/operation-figures.md)
    P2 long proof, no figure        a proof of more than --proof-lines lines or --proof-displays displayed
                                    equations that refers to no figure: draw a derivation storyboard
    P3 too few figures              fewer figures than main results (theorems and propositions) plus one
    P4 no explanatory figure        every figure is a plot of data or a flow chart (no storyboard,
                                    operation figure or proof picture is referenced near a statement)

Prints file: [Pn rule] message, then a summary. Exit code 1 if anything was found. Heuristic: read each
finding; when a figure would not help, say so in one sentence in the text (checklist) and move on.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# operation vocabulary -> (name, the figure that usually fits)
OPERATIONS = [
    ("graph", r"\b(vertex|vertices|edges?|degree|subgraph|neighbou?r|clique|matching|bipartite|"
              r"path|cycle|tree|colou?ring|triangle-free)\b",
     "the graph itself on a small instance, the edges or vertices the step uses highlighted, the counted "
     "quantity written beside them (concrete.graph; for a double count also concrete.incidence)"),
    ("probability", r"(\\Pr\b|\\mathbb\{P\}|\\mathbb\{E\}|\bprobabilit|\bexpectation|\bconditional|"
                    r"\brandom (variable|graph|walk)|\bindependent|\bunion bound|\bmartingale|\bcoupling)",
     "the probability space as areas (concrete.prob_area), a tree of the conditioning steps "
     "(concrete.prob_tree) or overlapping events with their sizes (concrete.sets)"),
    ("matrix", r"(\bmatri(x|ces)\b|\brank\b|\btensor|\beigen|\bdeterminant|\bbasis\b|\blinear map)",
     "the matrices as grids with the rows, columns or entries the step uses highlighted (concrete.matrix); "
     "a decomposition as a sum of small grids"),
    ("double sum", r"\\sum_\{?[^}]*\}?\s*\\sum|\bdouble count|\binterchang\w* the (order|sum)|\bswap\w* the sum",
     "the table of terms with row sums, column sums and the total (concrete.sum_grid)"),
    ("bijection", r"\b(bijection|bijective|injective|surjective|one-to-one correspondence)\b",
     "the two sets on a small instance and the map between them (concrete.bijection)"),
    ("induction", r"\b(by induction|induction on|inductive step|base case)\b",
     "the object for n and for n+1 side by side, the added part highlighted (before/after panels)"),
]
STATEMENT = re.compile(r"\\begin\{(theorem|proposition|lemma|corollary|definition|claim)\*?\}")
MAIN = re.compile(r"\\begin\{(theorem|proposition)\*?\}")
FIG_ENV = re.compile(r"\\begin\{figure\*?\}")
FIG_REF = re.compile(r"\\(?:c|C|auto|)ref\{(fig[^}]*)\}|Figure~?\\ref\{([^}]*)\}")
EXPLAIN_HINT = re.compile(r"storyboard|operation|proof picture|step|panel|small (case|instance)|example", re.I)


def read_tex(paths: list[Path]) -> str:
    """The source with comments removed and every \\input / \\include replaced by the file it names."""
    seen = set()

    def expand(p: Path) -> str:
        p = p if p.suffix else p.with_suffix(".tex")
        if p in seen or not p.exists():
            return ""
        seen.add(p)
        text = re.sub(r"(?<!\\)%.*", "", p.read_text(encoding="utf-8", errors="replace"))
        return re.sub(r"\\(?:input|include|subfile)\{([^}]+)\}", lambda m: expand(p.parent / m.group(1).strip()), text)

    return "\n".join(expand(Path(p)) for p in paths)


def sections(tex: str) -> list[tuple[str, str]]:
    body = tex.split("\\begin{document}", 1)[-1].split("\\end{document}", 1)[0]
    body = re.split(r"\\(?:bibliography|begin\{thebibliography\})", body)[0]
    pieces = re.split(r"(\\section\*?\{[^}]*\})", body)
    out = [("(before the first section)", pieces[0])]
    for k in range(1, len(pieces), 2):
        out.append((re.sub(r"\\section\*?\{([^}]*)\}", r"\1", pieces[k]), pieces[k + 1] if k + 1 < len(pieces) else ""))
    return [(n, b) for n, b in out if b.strip()]


def proofs(text: str):
    return re.findall(r"\\begin\{proof\}(.*?)\\end\{proof\}", text, re.S)


def audit(tex: str, proof_lines: int = 25, proof_displays: int = 4):
    found, plan = [], []
    secs = sections(tex)
    n_fig = len(FIG_ENV.findall(tex))
    n_main = len(MAIN.findall(tex))
    labels_near_statements = 0
    for name, body in secs:
        stmts = len(STATEMENT.findall(body))
        has_fig = bool(FIG_ENV.search(body) or FIG_REF.search(body))
        ops = []
        work = " ".join(re.findall(r"\\begin\{(?:theorem|proposition|lemma|corollary|definition|claim|proof)\*?\}"
                                   r"(.*?)\\end\{(?:theorem|proposition|lemma|corollary|definition|claim|proof)\*?\}",
                                   body, re.S))
        for op, pat, fig in OPERATIONS:
            hits = len(re.findall(pat, work, re.I))
            if hits >= 2:
                ops.append((op, hits, fig))
        if stmts and ops and not has_fig:
            op, hits, fig = max(ops, key=lambda o: o[1])
            others = ", ".join(o[0] for o in ops if o[0] != op)
            found.append(f"section '{name[:40]}': [P1 operation without a picture] its statements and proofs work "
                         f"on {op} ({hits} mentions{'; also ' + others if others else ''}) and it shows no figure: "
                         f"draw {fig}")
        for k, pr in enumerate(proofs(body), 1):
            lines = len([ln for ln in pr.splitlines() if ln.strip()])
            displays = len(re.findall(r"\\\[|\\begin\{(?:equation|align|gather|multline)\*?\}", pr))
            if (lines > proof_lines or displays > proof_displays) and not FIG_REF.search(pr):
                found.append(f"section '{name[:40]}': [P2 long proof, no figure] proof {k} has {lines} lines and "
                             f"{displays} displays and refers to no figure: draw its steps on one concrete "
                             "instance (derivation storyboard, explanatory-figures.md section 4)")
        for m in FIG_REF.finditer(body):
            window = body[max(0, m.start() - 1500): m.end() + 1500]
            if STATEMENT.search(window) or "\\begin{proof}" in window:
                labels_near_statements += 1
        plan.append(f"{name[:40]:40s}  statements {stmts:2d}  operations {', '.join(o[0] for o in ops) or '-':30s}"
                    f"  figure {'yes' if has_fig else 'no'}")
    if n_main and n_fig < n_main + 1:
        found.append(f"paper: [P3 too few figures] {n_fig} figure(s) for {n_main} main result(s): a theory paper "
                     "usually needs one per main result plus the overview (operation-figures.md section 2)")
    if n_main and n_fig and not labels_near_statements:
        found.append("paper: [P4 no explanatory figure] no figure is referenced next to a statement or inside a "
                     "proof: add the figure that shows why the main result holds")
    return found, plan, n_fig, n_main


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", nargs="+", type=Path)
    ap.add_argument("--plan", action="store_true", help="print one line per section")
    ap.add_argument("--proof-lines", type=int, default=25)
    ap.add_argument("--proof-displays", type=int, default=4)
    a = ap.parse_args(argv)
    tex = read_tex(a.tex)
    if not tex.strip():
        print("no LaTeX source read", file=sys.stderr)
        return 2
    found, plan, n_fig, n_main = audit(tex, a.proof_lines, a.proof_displays)
    if a.plan:
        print("\n".join(plan))
    print("\n".join(found) if found else "no findings")
    print(f"{n_fig} figure(s), {n_main} main result(s), {len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
