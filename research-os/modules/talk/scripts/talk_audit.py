#!/usr/bin/env python3
"""Check a Beamer talk against the rules of the talk module (GUIDE.md §5): T1-T8.

    talk_audit.py talk.tex --minutes 25 [--paper paper/main.tex] [--bib refs.bib]

Prints one line per finding and a count; exit 1 when there is any finding. Checks only the source: compile the
talk and look at every frame as well.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WPM = 130
THEOREMS = ("theorem", "lemma", "proposition", "corollary", "definition", "conjecture")
# Commands Beamer, LaTeX and the usual maths packages provide; anything else used on a slide must be defined.
KNOWN = set("""documentclass usepackage usetheme usecolortheme usefonttheme setbeamertemplate setbeameroption
setbeamercolor setbeamerfont title subtitle author institute date begin end titlepage frametitle framesubtitle note
item section subsection tableofcontents pause only uncover visible alert textbf textit emph texttt textrm textsf
mathbb mathcal mathfrak mathrm mathbf mathit mathsf operatorname frac dfrac tfrac sqrt sum prod int oint lim sup inf
max min log ln exp sin cos tan det dim ker deg gcd left right big Big bigg Bigg cdot cdots ldots dots vdots ddots
times otimes oplus le leq ge geq ne neq approx sim simeq cong equiv to mapsto rightarrow leftarrow Rightarrow
Leftarrow iff implies in notin subset subseteq supset cup cap setminus emptyset varnothing infty partial nabla
forall exists neg land lor alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu
xi pi rho sigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega hat bar tilde
vec dot ddot overline underline widehat widetilde binom choose pmod bmod mod label ref eqref cite includegraphics
caption centering hspace vspace quad qquad hfill vfill newline linebreak footnote url href text mid nmid langle rangle
lfloor rfloor lceil rceil vert Vert ast star circ bullet prime pm mp div colon newcommand renewcommand DeclareMathOperator
newtheorem appendix maketitle tiny scriptsize footnotesize small normalsize large Large LARGE huge Huge color
textcolor definecolor draw node fill path coordinate foreach tikz usetikzlibrary column columns block exampleblock
alertblock tikzpicture proof qedhere ell imath jmath displaystyle textstyle mathop limits nolimits underbrace overbrace
stackrel overset underset not perp parallel angle triangle square checkmark smallskip medskip bigskip par noindent
item enumerate itemize description frame onslide only temporal setlength hline toprule midrule bottomrule multicolumn
tabular array matrix pmatrix bmatrix vmatrix cases aligned align gathered split equation insertframenumber
inserttotalframenumber leq geq ll gg propto ni bigcup bigcap bigoplus bigotimes coprod wedge vee bigwedge bigvee
lnot top bot vdash models emph textsc textnormal mathscr""".split())


def frames(tex: str):
    """(title, body, in_appendix) for every frame."""
    app = tex.find("\\appendix")
    out = []
    for m in re.finditer(r"\\begin\{frame\}(?:<[^>]*>)?(?:\[[^\]]*\])?(?:\{([^}]*)\})?(.*?)\\end\{frame\}", tex, re.S):
        out.append(((m.group(1) or "").strip(), m.group(2), app != -1 and m.start() > app))
    return out


def notes(body: str) -> str:
    txt = []
    for m in re.finditer(r"\\note(?:<[^>]*>)?(?:\[[^\]]*\])?\{", body):
        i, depth = m.end(), 1
        j = i
        while j < len(body) and depth:
            depth += {"{": 1, "}": -1}.get(body[j], 0)
            j += 1
        txt.append(body[i:j - 1])
    return " ".join(txt)


def strip_notes(body: str) -> str:
    n = notes(body)
    return body.replace(n, "") if n else body


def words(tex: str) -> int:
    t = re.sub(r"%.*", "", tex)
    t = re.sub(r"\$[^$]*\$|\\\[.*?\\\]|\\begin\{(equation|align|gather)\*?\}.*?\\end\{\1\*?\}", " ", t, flags=re.S)
    t = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?", " ", t)
    return len(re.findall(r"[A-Za-z\u00C0-\u024F]{2,}|[\u3400-\u9fff]", t))


def defined(tex: str) -> set[str]:
    return set(re.findall(r"\\(?:re)?newcommand\*?\{?\\([A-Za-z]+)", tex)) | \
        set(re.findall(r"\\DeclareMathOperator\*?\{\\([A-Za-z]+)\}", tex)) | \
        set(re.findall(r"\\def\\([A-Za-z]+)", tex))


def audit(talk: Path, minutes: float, paper: Path | None, bib: Path | None) -> list[str]:
    tex = talk.read_text(encoding="utf-8")
    F = frames(tex)
    main = [f for f in F if not f[2]]
    out = []
    if not main:
        return ["T1 no frames found"]
    n = len(main)
    if minutes:
        if n > minutes * 1.2:
            out.append(f"T1 {n} frames for {minutes:g} minutes: more than about one a minute; cut or move to backup")
        elif n < minutes / 2.5:
            out.append(f"T1 {n} frames for {minutes:g} minutes: fewer than one per two and a half minutes")
    spoken = 0
    first_thm = None
    for k, (title, body, _) in enumerate(main, 1):
        name = f"frame {k}" + (f" \"{title}\"" if title else "")
        visible = strip_notes(body)
        w = words(visible)
        items = len(re.findall(r"\\item\b", visible))
        if w > 60 or items > 6:
            out.append(f"T2 {name}: {w} words, {items} items (at most about 60 and 6)")
        nt = notes(body)
        if not nt.strip():
            out.append(f"T3 {name}: no \\note with the spoken script")
        spoken += words(nt)
        if first_thm is None and re.search(r"\\begin\{(theorem|proposition|corollary)\}", visible):
            first_thm = k
        for pm in re.finditer(r"\\begin\{proof\}(.*?)\\end\{proof\}", visible, re.S):
            lines = [x for x in pm.group(1).splitlines() if x.strip() and not x.strip().startswith("%")]
            if len(lines) > 8:
                out.append(f"T6 {name}: a proof of {len(lines)} lines; show the key move, keep the proof in the paper")
    if minutes and spoken:
        need = minutes * WPM
        if not 0.7 * need <= spoken <= 1.3 * need:
            out.append(f"T3 the notes hold {spoken} words: about {spoken / WPM:.0f} minutes at {WPM} words a minute, "
                       f"for a {minutes:g}-minute talk")
    if first_thm is None:
        out.append("T5 no theorem, proposition or corollary before the backup frames: state the main result")
    elif first_thm > max(4, -(-n // 4) + 1):          # title, question, what was known, then the theorem
        out.append(f"T5 the first theorem is on frame {first_thm} of {n}: state the main result within the first quarter (or by frame 4)")
    labels = set()
    if paper and paper.exists():
        ptex = paper.read_text(encoding="utf-8", errors="replace")
        for inc in re.findall(r"\\(?:input|include)\{([^}]+)\}", ptex):
            f = (paper.parent / inc).with_suffix(".tex") if not inc.endswith(".tex") else paper.parent / inc
            if f.exists():
                ptex += f.read_text(encoding="utf-8", errors="replace")
        labels = set(re.findall(r"\\label\{([^}]+)\}", ptex))
        used = set(re.findall(r"\\([A-Za-z]+)", re.sub(r"%.*", "", tex)))
        have = defined(tex)
        for c in sorted((defined(ptex) & used) - have - KNOWN):
            out.append(f"T7 \\{c} is defined in the paper but not in the talk: copy its \\newcommand")
    for env in re.finditer(r"\\begin\{(" + "|".join(THEOREMS) + r")\}(?:\[[^\]]*\])?\s*(?:%\s*paper:\s*(\S+))?", tex):
        ref = env.group(2)
        if not ref:
            out.append(f"T4 a {env.group(1)} on the slides without `% paper: <label>`")
        elif paper and ref not in labels:
            out.append(f"T4 % paper: {ref} is not a \\label in the paper")
    if bib and bib.exists():
        keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bib.read_text(encoding="utf-8", errors="replace")))
        for c in sorted({k.strip() for g in re.findall(r"\\cite[a-z]*(?:\[[^\]]*\])?\{([^}]+)\}", tex)
                         for k in g.split(",")} - keys):
            out.append(f"T8 \\cite{{{c}}} is not in {bib.name}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("talk")
    ap.add_argument("--minutes", type=float, default=0)
    ap.add_argument("--paper")
    ap.add_argument("--bib")
    a = ap.parse_args(argv)
    out = audit(Path(a.talk), a.minutes, Path(a.paper) if a.paper else None, Path(a.bib) if a.bib else None)
    for line in out:
        print(line)
    n = len([f for f in frames(Path(a.talk).read_text(encoding="utf-8")) if not f[2]])
    print(f"talk_audit: {n} frame(s), {len(out)} finding(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
