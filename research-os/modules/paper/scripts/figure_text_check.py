#!/usr/bin/env python3
"""Does every word, symbol and value on a figure match the paper?

    python figure_text_check.py paper.tex --labels figures/*.labels.json

figstyle.save() writes <stem>.labels.json next to each figure: the text a reader sees on it, tick labels
left out. This script compares that text with the LaTeX source (files pulled in by \\input and \\include
are read too) and reports:

    T1 symbol    a symbol on the figure that the paper's mathematics never uses
                 ($\\epsilon$ on the figure, $\\varepsilon$ in the text; $k$ on the figure, $n$ in the text)
    T2 spelling  a word on the figure that the paper never uses but is one letter away from a word it
                 does use ("Kernal" / "kernel", "teh" / "the"); plurals and -ed/-ing forms are not reported
    T3 value     a number written on the figure (a callout, not a tick) that the text and the captions
                 never state, even rounded

A reader who sees one name on the figure and another in the text has to guess that they are the same
thing; a value that only the figure shows cannot be checked or quoted. Fix each finding in the figure
script, or in the text, and redraw.

Prints <figure>: [Tn rule] message, then a summary. Exit code 1 if anything was found. Heuristic: read
each finding; a deliberate choice is kept with its reason in a comment next to the plotting code.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Commands that are operators or formatting, not names of quantities.
NOT_SYMBOLS = set("""
ln log exp sin cos tan sinh cosh tanh arcsin arccos arctan sum prod int iint oint frac dfrac tfrac sqrt
left right big Big bigg Bigg mathrm text textrm textit textbf operatorname cdot cdots ldots dots vdots ddots
times div le leq ge geq ne neq to mapsto infty approx sim simeq equiv propto lim limsup liminf max min sup
inf arg argmax argmin det deg dim ker gcd pm mp in notin subset subseteq supset supseteq cup cap setminus
quad qquad mid vert Vert lvert rvert langle rangle lceil rceil lfloor rfloor hat bar tilde vec dot ddot
overline underline widehat widetilde displaystyle textstyle scriptstyle partial nabla forall exists
neg land lor wedge vee circ star ast prime emptyset varnothing colon ll gg ldotp displaylimits limits
binom choose mod bmod pmod Pr
""".split())
FONT_CMDS = r"mathcal|mathbb|mathbf|mathfrak|mathscr|mathsf|bm|boldsymbol"
SUB = r"(?:_(?:\{[^{}]*\}|\\[A-Za-z]+|[A-Za-z0-9]))?"
TOKEN = re.compile(rf"\\(?:{FONT_CMDS})\s*\{{[^{{}}]*\}}{SUB}|\\[A-Za-z]+{SUB}|(?<![A-Za-z\\])[A-Za-z]{SUB}(?![A-Za-z])")
MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$|\\\((.+?)\\\)|\\\[(.+?)\\\]|"
                  r"\\begin\{(equation|align|gather|multline|eqnarray|displaymath)\*?\}(.+?)\\end\{\5\*?\}", re.S)
NUM = re.compile(r"(?<![A-Za-z_^\\\d.])[-−]?\d+(?:\.\d+)?")


def read_tex(paths: list[Path]) -> str:
    out, seen = [], set()

    def visit(p: Path):
        p = p if p.suffix else p.with_suffix(".tex")
        if p in seen or not p.exists():
            return
        seen.add(p)
        text = re.sub(r"(?<!\\)%.*", "", p.read_text(encoding="utf-8", errors="replace"))
        out.append(text)
        for name in re.findall(r"\\(?:input|include|subfile)\{([^}]+)\}", text):
            visit((p.parent / name.strip()))

    for p in paths:
        visit(Path(p))
    return "\n".join(out)


def norm_math(s: str) -> str:
    s = re.sub(r"\\[,;:!> ]|~", " ", s)
    s = re.sub(r"_\{\s*([A-Za-z0-9])\s*\}", r"_\1", s)
    return s


def symbols(math: str) -> set[str]:
    out = set()
    for tok in TOKEN.findall(norm_math(math)):
        tok = re.sub(r"\s+", "", tok)
        name = re.match(r"\\([A-Za-z]+)", tok)
        if name and name.group(1) in NOT_SYMBOLS:
            continue
        out.add(tok)
    return out


def math_segments(s: str) -> list[str]:
    return ["".join(g for g in m.groups() if g and not re.fullmatch(r"equation|align|gather|multline|eqnarray|displaymath", g))
            for m in MATH.finditer(s)]


def prose_words(s: str) -> set[str]:
    s = MATH.sub(" ", s)
    s = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?", " ", s)
    return {w.lower() for w in re.findall(r"[A-Za-z]{3,}", s)}


def numbers(s: str) -> list[str]:
    s = s.replace("{,}", ".").replace("{.}", ".")
    s = re.sub(r"(\d)\\[,;!]\s*(\d)", r"\1\2", s)          # 10\,000
    return [n.replace("−", "-") for n in NUM.findall(s)]


def edit_distance(a: str, b: str, cap: int = 3) -> int:
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def typo_distance(a: str, b: str) -> int:
    """Edits between a and b, a swap of two neighbouring letters counting as one (Damerau)."""
    if abs(len(a) - len(b)) > 1:
        return 2
    d = edit_distance(a, b, 1)
    if d == 2 and len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]:
            return 1
    return d


INFLECTIONS = ("s", "es", "ed", "d", "ing", "ly", "er", "al")


def inflected(a: str, b: str) -> bool:
    """'result' / 'results', 'bound' / 'bounded': the same word, not a misspelling."""
    short, long_ = sorted((a, b), key=len)
    return long_.startswith(short) and long_[len(short):] in INFLECTIONS


def stated(value: str, paper_numbers: list[str]) -> bool:
    d = len(value.split(".")[1]) if "." in value else 0
    v = float(value)
    for p in paper_numbers:
        pd = len(p.split(".")[1]) if "." in p else 0
        if pd >= d and abs(round(float(p), d) - v) < 0.5 * 10 ** (-d) * 1e-6 + 1e-12:
            return True
    return False


def check(tex: str, labels: dict, name: str) -> list[str]:
    out = []
    paper_math = " ".join(math_segments(tex))
    paper_syms = symbols(paper_math)
    paper_syms |= {m.strip("{}") for sym in paper_syms for m in re.findall(r"_(\{[^{}]*\}|\\[A-Za-z]+|\S)", sym)}
    vocab = prose_words(tex)
    paper_nums = numbers(MATH.sub(lambda m: " " + m.group(0) + " ", tex))
    texts = [t for part in ("callouts", "axis_labels", "legend", "titles") for t in labels.get(part, [])]

    for t in texts:
        for seg in math_segments(t):
            for sym in sorted(symbols(seg)):
                if sym not in paper_syms:
                    out.append(f"{name}: [T1 symbol] {sym} on the figure (in {t[:30]!r}) never appears in the "
                               "paper's mathematics: use the paper's name for it, or define it in the caption")
    seen = set()
    for t in texts:
        for w in re.findall(r"[A-Za-z]{4,}", MATH.sub(" ", t)):
            lw = w.lower()
            if lw in vocab or lw in seen:
                continue
            near = sorted(v for v in vocab if v[0] == lw[0] and len(v) >= 4 and not inflected(lw, v)
                          and typo_distance(lw, v) == 1)
            if near:
                seen.add(lw)
                out.append(f"{name}: [T2 spelling] {w!r} on the figure; the paper writes {near[0]!r}")
    for t in labels.get("callouts", []):
        for v in numbers(t):
            if ("." in v or len(v.lstrip("-")) >= 3) and not stated(v, paper_nums):
                out.append(f"{name}: [T3 value] {v} is written on the figure (in {t[:30]!r}) but the text and "
                           "captions never state it: say it in words too, with where it comes from")
    return list(dict.fromkeys(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", nargs="+", type=Path, help="the paper's main .tex file (and any others)")
    ap.add_argument("--labels", nargs="+", type=Path, required=True, help="<stem>.labels.json files from figstyle.save")
    a = ap.parse_args(argv)
    tex = read_tex(a.tex)
    if not tex.strip():
        print("no LaTeX source read", file=sys.stderr)
        return 2
    found = []
    for p in a.labels:
        name = p.name.removesuffix(".labels.json")
        found += check(tex, json.loads(p.read_text(encoding="utf-8")), name)
    print("\n".join(found) if found else "no findings")
    print(f"{len(a.labels)} figure(s) checked, {len(found)} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
