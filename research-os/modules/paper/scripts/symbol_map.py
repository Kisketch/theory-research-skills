#!/usr/bin/env python3
r"""Draw the figures that tell a reader what every symbol is, where it comes from and where it goes.

A paper with many symbols is hard to read when the symbols arrive one formula at a time. Two figures fix
this. A *symbol map* draws every quantity of the model as a labelled box (what it means, whether it is data,
a parameter, an assumption, a derived quantity or an output, and the equation that defines it), with arrows
from the quantities it is computed from; the derivation sections then build the map box by box. A
*roadmap* draws the parts of the paper (problems, sections, steps) as boxes and writes on each arrow the
object that passes from one part to the next, so the reader sees which result feeds which.

    symbol_map.py draw   spec.toml -o fig-symbols      [--column single|text|wide] [--journal math]
    symbol_map.py roadmap spec.toml -o fig-roadmap      [--column ...] [--journal ...]
    symbol_map.py table  spec.toml -o tab-notation.tex  # the notation table, consistent with the map
    symbol_map.py check  spec.toml paper.tex [--figure fig:symbols]

spec.toml (one file can hold both figures):

    [[symbol]]
    id = "beta"                 # identifier used in `from`
    tex = '\beta'               # how it is typeset (mathtext in the figure, LaTeX in the table)
    meaning = "transmission rate"
    kind = "parameter"          # data | parameter | assumption | derived | output
    source = "fitted to case counts"   # where it comes from (data set, assumption number, reference)
    eq = "eq:R0"                # optional: \label of the equation that defines it (derived, output)
    from = ["beta", "gamma"]    # optional: what it is computed from

    [[node]]                    # roadmap: one box per part
    id = "q1"
    title = "Q1  Fit"
    items = ["least squares on daily cases"]   # $...$ allowed
    col = 0
    row = 0
    final = false               # true marks the box that holds the paper's answer

    [[edge]]
    from = "q1"
    to = "q2"
    label = '\beta,\gamma'      # what passes along the arrow (mathtext)

check reports (exit 1 on any FLAG):
  M1  a symbol of the map never appears in the paper's mathematics
  M2  a symbol's `eq` label is not defined in the paper
  M3  the symbol-map figure (--figure, its \label) is never referred to, or first referred to after the
      second section (it should come before the derivation that builds it)
  M4  (note) symbols used in the paper's displayed mathematics that the map does not have
How to design these figures and write around them: <this skill>/modules/paper/references/figures/symbol-maps.md.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import textwrap
import tomllib
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KINDS = ("data", "parameter", "assumption", "derived", "output")
KIND_LABEL = {"data": "data", "parameter": "parameter", "assumption": "assumption", "derived": "derived",
              "output": "result"}


def load(path):
    spec = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    syms = spec.get("symbol", [])
    ids = [s["id"] for s in syms]
    for s in syms:
        for k in ("id", "tex", "meaning", "kind"):
            if k not in s:
                sys.exit(f"symbol {s.get('id', '?')}: missing '{k}'")
        if s["kind"] not in KINDS:
            sys.exit(f"symbol {s['id']}: kind must be one of {', '.join(KINDS)}")
        for p in s.get("from", []):
            if p not in ids:
                sys.exit(f"symbol {s['id']}: 'from' names unknown symbol {p!r}")
        if s["kind"] in ("derived", "output") and not s.get("from"):
            sys.exit(f"symbol {s['id']}: a {s['kind']} quantity needs 'from'")
    return spec


def depths(syms):
    by = {s["id"]: s for s in syms}
    memo = {}

    def d(i, stack=()):
        if i in memo:
            return memo[i]
        if i in stack:
            sys.exit(f"cycle through {i!r} in 'from'")
        ps = by[i].get("from", [])
        memo[i] = 0 if not ps else 1 + max(d(p, stack + (i,)) for p in ps)
        return memo[i]

    for s in syms:
        d(s["id"])
    # pull each input (no parents) to just left of its nearest child, so arrows don't skip columns
    kids = {i: [s["id"] for s in syms if i in s.get("from", [])] for i in by}
    for i in by:
        if not by[i].get("from") and kids[i]:
            memo[i] = max(0, min(memo[k] for k in kids[i]) - 1)
    return memo


def _tint(hexcol, a):
    """Opaque tint: blend a colour with white, so arrows behind a box stay hidden."""
    h = hexcol.lstrip("#")
    r, g, b = (int(h[k:k + 2], 16) for k in (0, 2, 4))
    return "#%02X%02X%02X" % tuple(round(255 - a * (255 - c)) for c in (r, g, b))


def _colors():
    import figstyle as fs
    navy, red, amber, sky = fs.EDITORIAL
    return {
        "data": ("#FFFFFF", fs.GREY_DARK),
        "parameter": (_tint(sky, 0.20), sky),
        "assumption": (_tint(amber, 0.25), amber),
        "derived": (_tint(navy, 0.15), navy),
        "output": (_tint(red, 0.18), red),
    }, fs


def _wrap(text, width):
    """Wrap text without breaking inside $...$ (mathtext spans stay whole)."""
    parts = text.split("$")
    for k in range(1, len(parts), 2):
        parts[k] = parts[k].replace(" ", "\x00")
    return [ln.replace("\x00", " ") for ln in textwrap.wrap("$".join(parts), width, break_long_words=False, break_on_hyphens=False)]


def _mt(tex):
    t = tex.strip()
    return t if t.startswith("$") else f"${t}$"


def draw(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Patch
    spec = load(a.spec)
    syms = spec.get("symbol", [])
    if not syms:
        sys.exit("no [[symbol]] entries")
    colors, fs = _colors()
    j = fs.use_journal(a.journal)
    small, big = j.min_pt, j.base_pt + 1           # never below the journal's smallest text size
    D = depths(syms)
    ncol = max(D.values()) + 1
    cols = [[s for s in syms if D[s["id"]] == c] for c in range(ncol)]
    rowpos = {s["id"]: i for i, s in enumerate(syms)}

    def place(col):
        for r, s in enumerate(col):
            rowpos[s["id"]] = r - (len(col) - 1) / 2

    for col in cols:
        place(col)
    kids = {s["id"]: [t["id"] for t in syms if s["id"] in t.get("from", [])] for s in syms}
    for _ in range(3):                             # barycentre sweeps: fewer crossing arrows
        for col in cols[1:]:
            col.sort(key=lambda s: sum(rowpos[p] for p in s["from"]) / len(s["from"]) if s.get("from") else rowpos[s["id"]])
            place(col)
        for col in reversed(cols[:-1]):
            col.sort(key=lambda s: sum(rowpos[k] for k in kids[s["id"]]) / len(kids[s["id"]]) if kids[s["id"]] else rowpos[s["id"]])
            place(col)
    nrow = max(len(c) for c in cols)
    width_mm = fs.width_mm(a.column)
    box_w, gap_x = 1.0, 0.38
    W = ncol * box_w + (ncol - 1) * gap_x
    mm = W / width_mm                              # data units per millimetre
    pt = 0.3528 * mm                               # data units per point
    chars = max(10, int(box_w / mm / (0.44 * small * 0.3528)) - 2)
    wrapped = {s["id"]: _wrap(s["meaning"], chars) for s in syms}
    long = [s["id"] for s in syms if len(wrapped[s["id"]]) > 4]
    if long:
        print("note: meanings over four lines make tall boxes; shorten:", ", ".join(long), file=sys.stderr)
    srcw = {s["id"]: _wrap(s.get("source", ""), chars) for s in syms}
    pad = 2.2 * pt
    def height(i):                                 # each box only as tall as its own text
        src_h = len(srcw[i]) * small * 1.2 * pt + small * 0.4 * pt if srcw[i] else 0
        return pad * 2 + big * 1.25 * pt + len(wrapped[i]) * small * 1.2 * pt + src_h

    hgt = {s["id"]: height(s["id"]) for s in syms}
    box_h = max(hgt.values())                      # row pitch
    gap_y = 0.35 * box_h
    H = nrow * box_h + (nrow - 1) * gap_y
    legend_h = small * 3.0 * pt
    height_mm = (H + legend_h + 0.1) / mm
    fig, ax = fs.new_figure(a.column, height_mm=min(height_mm, 220.0))
    ax.set_position([0, 0, 1, 1])
    ax.set_xlim(-0.02, W + 0.02)
    ax.set_ylim(-H / 2 - legend_h, H / 2 + 0.05)
    ax.axis("off")
    pos = {}
    for c, col in enumerate(cols):
        for s in col:
            pos[s["id"]] = (c * (box_w + gap_x), -rowpos[s["id"]] * (box_h + gap_y))
    for s in syms:
        x0, yc = pos[s["id"]]
        fc, ec = colors[s["kind"]]
        h = hgt[s["id"]]
        top = yc + h / 2
        ax.add_patch(FancyBboxPatch((x0, yc - h / 2), box_w, h,
                                    boxstyle="round,pad=0.0,rounding_size=%.3f" % (0.06 * box_w),
                                    fc=fc, ec=ec, lw=1.0 if s["kind"] == "output" else 0.6, zorder=2))
        ax.text(x0 + pad, top - pad, _mt(s["tex"]), ha="left", va="top", fontsize=big, color=fs.INK, zorder=3)
        y = top - pad - big * 1.3 * pt
        for line in wrapped[s["id"]]:
            ax.text(x0 + pad, y, line, ha="left", va="top", fontsize=small, color=fs.INK, zorder=3)
            y -= small * 1.2 * pt
        y = yc - h / 2 + pad * 0.7
        for line in reversed(srcw[s["id"]]):
            ax.text(x0 + pad, y, line, ha="left", va="bottom", fontsize=small, color=fs.GREY_DARK,
                    style="italic", zorder=3)
            y += small * 1.2 * pt
    def ports(n, h):                               # spread several arrows along one edge of height h
        return [0.0] if n == 1 else [0.3 * h * (1 - 2 * k / (n - 1)) for k in range(n)]

    inport, outport = {}, {}
    for s in syms:
        ps = sorted(s.get("from", []), key=lambda p: -pos[p][1])
        for p, off in zip(ps, ports(len(ps), hgt[s["id"]]) if ps else []):
            inport[(p, s["id"])] = off
    for i in pos:
        ks = sorted(kids[i], key=lambda k: -pos[k][1])
        for k, off in zip(ks, ports(len(ks), hgt[i]) if ks else []):
            outport[(i, k)] = off
    for s in syms:
        for p in s.get("from", []):
            xa, ya = pos[p]
            xb, yb = pos[s["id"]]
            ya += outport[(p, s["id"])]
            yb += inport[(p, s["id"])]
            ax.annotate("", xy=(xb, yb), xytext=(xa + box_w, ya),
                        arrowprops=dict(arrowstyle="-|>", lw=0.6, color=fs.GREY_DARK, shrinkA=0, shrinkB=0,
                                        mutation_scale=7), zorder=1)
    used = [k for k in KINDS if any(s["kind"] == k for s in syms)]
    handles = [Patch(fc=colors[k][0], ec=colors[k][1], lw=0.6, label=KIND_LABEL[k]) for k in used]
    ax.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=small,
              bbox_to_anchor=(0.5, 0.0), handlelength=1.4, columnspacing=1.2, borderaxespad=0.1)
    fig.set_layout_engine(None) if hasattr(fig, "set_layout_engine") else None
    out = fs.save(fig, Path(a.output).name, formats=("pdf",), outdir=str(Path(a.output).parent or "."))
    plt.close(fig)
    print("wrote", out[0])
    return 0


def roadmap(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    spec = tomllib.loads(Path(a.spec).read_text(encoding="utf-8"))
    nodes, edges = spec.get("node", []), spec.get("edge", [])
    if not nodes:
        sys.exit("no [[node]] entries")
    ids = {n["id"] for n in nodes}
    for e in edges:
        if e["from"] not in ids or e["to"] not in ids:
            sys.exit(f"edge {e['from']}->{e['to']}: unknown node")
    colors, fs = _colors()
    j = fs.use_journal(a.journal)
    small, big = j.min_pt, j.base_pt
    navy, red, amber, sky = fs.EDITORIAL
    ncol = max(n.get("col", 0) for n in nodes) + 1
    nrow = max(n.get("row", 0) for n in nodes) + 1
    box_w, gap_x = 1.0, 0.55
    W = ncol * box_w + (ncol - 1) * gap_x
    mm = W / fs.width_mm(a.column)
    pt = 0.3528 * mm
    chars = max(10, int(box_w / mm / (0.44 * small * 0.3528)) - 2)
    wrapped = {n["id"]: [w for it in n.get("items", []) for w in _wrap(it, chars)] for n in nodes}
    titles = {n["id"]: _wrap(n["title"], chars - 2) for n in nodes}
    pad = 2.2 * pt
    box_h = (2 * pad + max(len(t) for t in titles.values()) * big * 1.25 * pt + small * 0.4 * pt
             + max(len(v) for v in wrapped.values()) * small * 1.2 * pt)
    gap_y = max(0.45 * box_h, small * 2.4 * pt)    # room for an arrow label between rows
    H = nrow * box_h + (nrow - 1) * gap_y
    fig, ax = fs.new_figure(a.column, height_mm=min((H + 0.08) / mm, 220.0))
    ax.set_position([0, 0, 1, 1])
    ax.set_xlim(-0.02, W + 0.02)
    ax.set_ylim(-H - 0.04, 0.04)
    ax.axis("off")
    pos = {}
    for n in nodes:
        x0 = n.get("col", 0) * (box_w + gap_x)
        y1 = -n.get("row", 0) * (box_h + gap_y)
        pos[n["id"]] = (x0, y1)
        final = n.get("final", False)
        ax.add_patch(FancyBboxPatch((x0, y1 - box_h), box_w, box_h,
                                    boxstyle="round,pad=0.0,rounding_size=%.3f" % (0.06 * box_w),
                                    fc=_tint(red, 0.12) if final else "#FFFFFF", ec=red if final else navy,
                                    lw=0.9, zorder=2))
        y = y1 - pad
        for line in titles[n["id"]]:
            ax.text(x0 + pad, y, line, ha="left", va="top", fontsize=big, color=red if final else navy, zorder=3)
            y -= big * 1.25 * pt
        y -= small * 0.4 * pt
        for line in wrapped[n["id"]]:
            ax.text(x0 + pad, y, line, ha="left", va="top", fontsize=small, color=fs.GREY_DARK, zorder=3)
            y -= small * 1.2 * pt
    for e in edges:
        (xa, ya), (xb, yb) = pos[e["from"]], pos[e["to"]]
        if abs(xa - xb) < 1e-9:                               # same column: bottom -> top
            p, q = (xa + box_w / 2, ya - box_h), (xb + box_w / 2, yb)
        elif xa < xb:                                         # left to right
            p, q = (xa + box_w, ya - box_h / 2), (xb, yb - box_h / 2)
        else:                                                 # right to left
            p, q = (xa, ya - box_h / 2), (xb + box_w, yb - box_h / 2)
        ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", lw=0.8, color=fs.GREY_DARK, shrinkA=1,
                                                        shrinkB=1, mutation_scale=8), zorder=1)
        if e.get("label"):                                    # the symbol that travels along this arrow
            ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, _mt(e["label"]) if "$" not in e["label"] else e["label"],
                    ha="center", va="center", fontsize=small + 0.5, color=navy, zorder=3,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=_tint(navy, 0.3), lw=0.4))
    out = fs.save(fig, Path(a.output).name, formats=("pdf",), outdir=str(Path(a.output).parent or "."))
    plt.close(fig)
    print("wrote", out[0])
    return 0


def table(a):
    spec = load(a.spec)
    L = [r"\begin{table}[tbp]", r"\centering", r"\small",
         r"\caption{Notation. Each quantity is drawn as a box in the symbol map (Figure~\ref{fig:symbols}).}",
         r"\label{tab:notation}", r"\begin{tabular}{@{}l p{0.34\textwidth} l p{0.27\textwidth}@{}}", r"\toprule",
         r"Symbol & Meaning & Kind & Where it comes from \\", r"\midrule"]
    for s in spec.get("symbol", []):
        where = s.get("source", "")
        if s.get("eq"):
            where = (where + ", " if where else "") + r"Eq.~\eqref{" + s["eq"] + "}"
        L.append(f"${s['tex'].strip('$')}$ & {s['meaning']} & {KIND_LABEL[s['kind']]} & {where} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    Path(a.output).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", a.output)
    return 0


def _norm(t):
    """Compare symbols as written: no spaces or braces, font commands dropped, \\frac{a}{b} read as a/b."""
    t = t.strip("$")
    t = re.sub(r"\\(mathrm|mathit|mathbf|operatorname|text)\{([^}]*)\}", r"\2", t)
    t = re.sub(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", t)
    t = re.sub(r"\\[,;:! ]|\\q?quad", "", t)
    return re.sub(r"[\s{}]", "", t)


def check(a):
    spec = load(a.spec)
    src = re.sub(r"(?<!\\)%.*", "", Path(a.tex).read_text(encoding="utf-8", errors="replace"))
    maths = re.findall(r"\$\$(.+?)\$\$|\$([^$]+)\$|\\\[(.+?)\\\]|\\begin\{(?:equation|align|gather|multline)\*?\}"
                       r"(.+?)\\end\{(?:equation|align|gather|multline)\*?\}", src, re.S)
    mnorm = "|".join(_norm("".join(g)) for g in maths)           # "|" keeps formulas apart
    out = []
    for s in spec.get("symbol", []):
        t = _norm(s["tex"])
        rx = (r"(?<![A-Za-z\\])" if re.match(r"[A-Za-z]", t) else "") + re.escape(t) + \
            (r"(?![A-Za-z])" if re.search(r"[A-Za-z]$", t) else "")
        if not re.search(rx, mnorm):
            out.append(("FLAG", "M1", f"{s['id']} ({s['tex']}) is in the map but never appears in the paper's mathematics"))
        if s.get("eq") and not re.search(r"\\label\{%s\}" % re.escape(s["eq"]), src):
            out.append(("FLAG", "M2", f"{s['id']}: label {s['eq']} is not defined in the paper"))
    ref = re.search(r"\\(?:c|C|auto)?ref\{%s\}" % re.escape(a.figure), src)
    secs = [m.start() for m in re.finditer(r"\\section\*?\{", src)]
    if not ref:
        out.append(("FLAG", "M3", f"the symbol map ({a.figure}) is never referred to in the text"))
    elif len(secs) >= 3 and ref.start() > secs[2]:
        out.append(("FLAG", "M3", f"the symbol map ({a.figure}) is first referred to after the second section: "
                    "show it before the derivation that builds it"))
    known = {re.sub(r"\(t\)$", "", _norm(s["tex"])) for s in spec.get("symbol", [])}
    disp = " ".join("".join(g[2:]) for g in maths)
    cands = set(re.findall(r"\\(?:alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|kappa|lambda|mu|nu|xi|"
                           r"rho|sigma|tau|phi|varphi|chi|psi|omega|Gamma|Delta|Theta|Lambda|Sigma|Phi|Psi|Omega)"
                           r"(?:_\{?[A-Za-z0-9]+\}?)?|\b[A-Z](?:_\{?[A-Za-z0-9]+\}?)?", disp))
    extra = sorted(c for c in {_norm(c) for c in cands} if c not in known and c not in
                   {"d", "e", "i", "j", "k", "n", "m", "t", "x", "y", "O", "E", "P"})
    if extra:
        out.append(("NOTE", "M4", "displayed mathematics uses symbols the map does not have: " + ", ".join(extra[:12])))
    for lvl, code, msg in out:
        print(f"{lvl} [{code}] {msg}")
    nflag = sum(1 for o in out if o[0] == "FLAG")
    print(f"{nflag} flag(s), {len(out) - nflag} note(s); {len(spec.get('symbol', []))} symbols in the map")
    return 1 if nflag else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "roadmap"):
        q = sub.add_parser(name)
        q.add_argument("spec")
        q.add_argument("-o", "--output", required=True)
        q.add_argument("--column", default="text")
        q.add_argument("--journal", default="math")
    t = sub.add_parser("table")
    t.add_argument("spec")
    t.add_argument("-o", "--output", required=True)
    c = sub.add_parser("check")
    c.add_argument("spec")
    c.add_argument("tex")
    c.add_argument("--figure", default="fig:symbols")
    a = p.parse_args(argv)
    return {"draw": draw, "roadmap": roadmap, "table": table, "check": check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
