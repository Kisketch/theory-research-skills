#!/usr/bin/env python3
r"""Check that a paper reads as a line of thought: every result motivated before it is stated, every step
explained, sections that follow from each other, and a method the reader can take to the next problem.

Language models write results first and reasons never: definition, lemma, lemma, theorem, each correct,
none explained. An expert can verify such a paper and still not see why it goes the way it does, or reuse
its method. This checker reads the LaTeX source. The rules and how to fix each finding:
<this skill>/modules/paper/references/writing/line-of-thought.md.

    intro_audit.py paper.tex [--min-intro-words 350] [--newcomers] [--practical] [--json report.json]

--newcomers  the paper is also meant for readers new to the area (a thesis, a survey, a contest paper):
             I8 and I11 become flags instead of notes
--practical  the paper offers a method someone should apply: I7 becomes a flag instead of a note

The introduction is the first \section (whatever its title) with its subsections, plus up to two sections
right after it whose titles mark them as a guided tour ("Overview", "A first example", "The idea", "Warm-up");
if the first section is a background or notation section, it is the text before it.

Introduction
  I1  intro-length     fewer than --min-intro-words words of prose (formulas excluded): too thin to carry
                       the question, the failed attempt, the clue and the idea
  I2  intro-figure     no figure in the introduction (a figure environment inside it, or the paper's first
                       figure, referred to from the introduction and placed before the third section)
  I3  first-example    no concrete small case in the introduction (an example environment, or "for
                       example / for instance / consider / take ..." with a number or formula)
  I4  idea             the key idea is never said in words ("the key idea", "intuitively", ...)
  I5  obstacle         nothing says why the obvious approach fails or what makes the problem hard
  I6  provenance       nothing says where the idea came from, or what clue suggests it ("led us",
                       "suggests", "the clue", ...); write history only if it is recorded (exposition.md)
Whole paper
  I7  practical        no passage on how to use the result (note; flag with --practical)
  I8  background       no Background / Preliminaries / Notation section (note; flag with --newcomers)
  I9  acronym          an acronym used before it is spelled out
  I10 proof-jump       a proof longer than --long-proof words (default 80) whose first sentence and the
                       paragraph before it give no strategy ("the idea", "we argue by", "we first", ...)
  I11 bare-definition  a definition with no example or picture within the next 300 words
                                                                        (note; flag with --newcomers)
  I12 section-bridge   a section whose first paragraph does not say what it is for or how it follows from
                       what came before
  I13 no-lead-in       a theorem, proposition, lemma or corollary whose preceding prose gives no reason
                       for it (why it is wanted, what it is for, what suggested it)
  I14 stacked          three or more statements in a row with fewer than 40 words of prose between them:
                       results piled up with the reasoning between them left out
  I15 no-why           a theorem or proposition followed neither by a sentence on why it holds nor by a
                       proof that starts with its strategy
  I16 dead-end         the paper never mentions an approach that does not work (note): when a failed
                       route explains why the chosen one is natural, say it
  I17 method           the method is never handed over: no passage says when the argument applies or how
                       it carries to another problem ("more generally", "the same argument", "applies
                       whenever"), or none says where it stops working ("fails", "breaks down", "does not
                       extend")
Figures and symbols (<this skill>/modules/paper/references/figures/symbol-maps.md)
  I18 symbol-map       --max-symbols (default 10) or more named quantities in the mathematics (indices and
                       variables i..n, s..z, d..g left out; R_e and R_0 count apart, h_1..h_6 count once)
                       and no figure or table that maps them (caption or label with "symbol", "notation", "nomenclature"):
                       draw one with symbol_map.py (what each symbol is, where it comes from, what it feeds)
  I19 observe-first    no theorem or proposition is preceded by something the reader can see (a figure, a
                       table, a computation, a simulation, "we observe"): every result is announced, none is
                       found
  I20 roadmap          --roadmap-sections (default 5) or more sections and no overview figure (caption or
                       label with "roadmap", "overview", "structure", "outline", "flow"): draw the parts and
                       the symbol each hands to the next (symbol_map.py roadmap)
  I21 unread-figure    a figure with a label that the text never refers to: a figure nobody is told to look
                       at is not read

Prints file:line: [Inn] message, then a summary. Exit code 1 if anything was flagged. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

IDEA = r"(key idea|main idea|central idea|basic idea|the idea (is|of|behind)|our idea|intuitively|intuition|" \
       r"roughly speaking|in a nutshell|in plain words|heuristically|the point is|核心思想|基本思路|思路|直观)"
OBST = r"(difficult|difficulty|hard (to|because|part|step)|obstacle|obstruction|fails?\b|failure|naive|" \
       r"the problem is|challenge|bottleneck|does not work|breaks down|难点|困难|失效|行不通)"
PROV = r"(led us|suggests?|the clue|points to|we noticed|we observed|we found that|came from|starting point|was inspired|" \
       r"inspired by|motivated by|first tried|first attempt|computations? (showed|suggested)|启发|我们注意到|来源于)"
PRACT = r"(in practice|practical|to use (the|this|our)|how to (use|apply|check|compute|choose)|step by step|" \
        r"procedure|algorithm|recipe|practitioner|checklist|实践|应用|使用方法|步骤)"
EXAMPLE = r"(for example|for instance|e\.g\.|consider|take|look at|in figure|special case|smallest|" \
          r"small case|the case|instance|例如|比如|举例)"
STRAT = r"(the idea|the same argument|the same proof|we argue|we proceed|we first|the plan|strategy|outline|roughly|in two steps|in three steps|" \
        r"the proof (counts|compares|uses|goes|has|is by)|we bound|we reduce|we show first|by induction|" \
        r"by contradiction|思路|先证明|分两步)"
MOTIV = r"(we want|we need|to (bound|show|prove|handle|control|turn|get|make|reduce|compare|avoid)|in order to|" \
        r"so that|this is why|therefore|thus|hence|so we|suggest|motivat|natural|question|why|because|since|" \
        r"fails|instead|the point|for this|for the|this (lemma|bound|result|step|estimate)|next|now|" \
        r"the key|is what|reduces|turns|首先|为了|因此|所以|于是|自然)"
APPLIES = r"(more generally|the same (argument|method|trick|idea|proof)|applies (to|whenever|when)|" \
          r"works (whenever|for any|when)|carries over|transfers?|extends? to|other problems?|in general|" \
          r"any (graph|setting|problem) (in which|where)|whenever|该方法|同样的方法|推广|适用于)"
LIMITS = r"(fails?\b|breaks down|does not (extend|work|apply|carry)|cannot be|stops working|limitation|" \
         r"limit of|is not enough|no longer|失效|不适用|无法推广)"
DEADEND = r"(fails?\b|does not work|first (attempt|try|idea)|one (might|could) (try|hope)|naive|the obvious|" \
          r"too weak|we tried|breaks down|行不通|失败|尝试)"
STATEMENT_ENVS = r"(theorem|thm|proposition|prop|lemma|lem|corollary|cor|claim|conjecture|definition|defn|dfn)"
BRIDGE = r"(section|we now|so far|above|previous|next|in this section|here we|we have (seen|shown)|recall|" \
         r"this section|the rest|turn to|本节|上一节|前面)"
GUIDE = r"(overview|first example|a first look|guided|tour|warm-?up|toy|the idea|why it (works|holds)|" \
        r"intuition|how (it|we) (works|found)|example|概览|初步|示例|思路)"
OBSERVE = r"(\\(c|C|auto)?ref\{(fig|tab)|figure|table|we (observe|see|notice|computed|simulated)|shows?\b|" \
          r"suggests?|simulat|numerical|computed|computation|plot|experiment|data|in the example|" \
          r"观察|可见|图|表|模拟|计算)"
BOUND = set("ijklmnstuvxyzdefg")
MAPCAP = r"(symbol|notation|nomenclature|glossary|记号|符号)"
ROADCAP = r"(roadmap|road map|overview|structure|outline|flow|organi[sz]ation|plan of|路线|结构|框架|总览)"
BACKGROUND = r"(background|preliminar|notation|setup|set-up|basic|definitions|terminology|primer|基础|预备|记号)"


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def read(path: Path, depth=0):
    t = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    if depth < 3:
        def inc(m):
            q = path.parent / m.group(2)
            q = q if q.suffix else q.with_suffix(".tex")
            return read(q, depth + 1) if q.exists() else ""
        t = re.sub(r"\\(input|include)\{([^}]+)\}", inc, t)
    return t


def prose(t):
    """Text with formulas, environments of code and most commands removed."""
    t = re.sub(r"\\begin\{(equation|align|gather|multline|eqnarray|displaymath|lstlisting|verbatim|tikzpicture)"
               r"\*?\}.*?\\end\{\1\*?\}", " ", t, flags=re.S)
    t = re.sub(r"\\\[.*?\\\]|\$\$.*?\$\$", " ", t, flags=re.S)
    t = re.sub(r"\$[^$]*\$", " X ", t)
    t = re.sub(r"\\(cite|ref|eqref|label|cref|Cref|autoref)\*?(\[[^\]]*\])?\{[^}]*\}", " ", t)
    t = re.sub(r"\\(begin|end)\{[^}]*\}(\[[^\]]*\])?", " ", t)
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    t = re.sub(r"[{}~]", " ", t)
    return t


def nwords(t):
    p = prose(t)
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*", p)) + len(re.findall(r"[\u4e00-\u9fff]", p)) / 1.6


def lineno(src, pos):
    return src.count("\n", 0, pos) + 1


def sections(src):
    return [(m.start(), m.group(2), m.group(1)) for m in
            re.finditer(r"\\(section|chapter)\*?\s*(?:\[[^\]]*\])?\{([^}]*)\}", src)]


def audit(path, a):
    src = read(Path(path))
    body_start = src.find("\\begin{document}")
    body_start = 0 if body_start < 0 else body_start
    end_doc = src.find("\\end{document}")
    end_doc = len(src) if end_doc < 0 else end_doc
    bib = re.search(r"\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography", src)
    end_main = bib.start() if bib else end_doc
    secs = [s for s in sections(src) if s[0] > body_start]
    out = []

    def add(pos, code, msg, flag=True):
        out.append({"line": lineno(src, pos), "code": code, "message": msg, "flag": flag})

    abs_m = re.search(r"\\end\{abstract\}|\\maketitle", src)
    start0 = max(abs_m.end() if abs_m else body_start, body_start)
    if secs and re.search(BACKGROUND, secs[0][1], re.I):
        i0, i1 = start0, secs[0][0]
        rest = secs
    elif secs:
        i0 = secs[0][0]
        k = 1
        # a guided-tour section right after the introduction counts as part of it
        while k < len(secs) and k <= 2 and re.search(GUIDE, secs[k][1], re.I):
            k += 1
        i1 = secs[k][0] if len(secs) > k else end_main
        rest = secs[k:]
    else:
        i0, i1, rest = start0, end_main, []
    intro = src[i0:i1]
    ip = prose(intro)
    n = nwords(intro)

    # I1
    if n < a.min_intro_words:
        add(i0, "I1", f"the introduction has {n:.0f} words of prose (minimum {a.min_intro_words}): too thin to carry "
            "the question, the attempt that fails, the clue and the idea before the result")
    # I2
    figs = list(re.finditer(r"\\begin\{(figure|figure\*|wrapfigure)\}(.*?)\\end\{\1\}", src, re.S))
    in_intro = [f for f in figs if i0 <= f.start() < i1] or \
        ([1] if re.search(r"\\includegraphics|\\begin\{tikzpicture\}", intro) else [])
    ok2 = bool(in_intro)
    if not ok2 and figs:
        first = figs[0]
        lab = re.search(r"\\label\{([^}]+)\}", first.group(2))
        third = rest[1][0] if len(rest) > 1 else end_main
        if lab and re.search(r"\\(c?ref|autoref|Cref)\{[^}]*%s" % re.escape(lab.group(1)), intro) \
                and first.start() < third:
            ok2 = True
    if not ok2:
        add(i0, "I2", "no figure in the introduction: give the reader one picture of the problem, a small "
            "instance or the idea (line-of-thought.md §4)")
    # I3
    has_ex = re.search(r"\\begin\{example\}", intro) or any(
        re.search(EXAMPLE, s, re.I) and re.search(r"\d|\bX\b", s)
        for s in re.split(r"(?<=[.!?。])\s+", ip))
    if not has_ex:
        add(i0, "I3", "no concrete small case in the introduction: show the failure and the clue on one small instance")
    # I4-I7
    for code, rx, msg, flag in (
            ("I4", IDEA, "the key idea is never said in words in the introduction", True),
            ("I5", OBST, "the introduction never says what makes the problem hard or why the obvious approach "
                         "fails", True),
            ("I6", PROV, "the introduction never says where the idea came from (only if it is recorded; "
                         "exposition.md §1)", True)):
        if not re.search(rx, ip, re.I):
            add(i0, code, msg, flag)
    if not re.search(PRACT, prose(src[body_start:end_main]), re.I):
        add(i0, "I7", "no passage says how to use the result in practice (a procedure, a check, an algorithm, "
            "a worked use)", a.practical)
    # I8
    all_heads = [m.group(1) for m in re.finditer(r"\\(?:sub)*section\*?\s*(?:\[[^\]]*\])?\{([^}]*)\}", src)]
    if not any(re.search(BACKGROUND, h, re.I) for h in all_heads):
        add(i1, "I8", "no Background / Preliminaries / Notation section: define the basic objects, with an "
            "example each, before they are used", a.newcomers)
    # I9 acronyms
    main = src[body_start:end_main]
    defined = set()
    for m in re.finditer(r"\(([A-Z][A-Za-z0-9]*[A-Z][A-Za-z0-9-]*)\)", main):
        defined.add(m.group(1))
    reported = set()
    pm = prose(main)
    for m in re.finditer(r"(?<![\\\w-])([A-Z][A-Z0-9]{1,}(?:-[A-Z0-9]{2,})*)(?![\w-])", pm):
        ac = m.group(1)
        if ac in reported or len(ac) < 3 or re.fullmatch(r"[IVXLC]+|X|[A-Z]\d+", ac):
            continue
        first_def = re.search(r"\(%s\)" % re.escape(ac), pm)
        if first_def is None or first_def.start() > m.start():
            reported.add(ac)
            pos = main.find(ac)
            add(body_start + max(pos, 0), "I9", f"acronym {ac} is used before it is spelled out"
                + ("" if first_def else " (never spelled out)"))
    # I10 proofs
    for m in re.finditer(r"\\begin\{proof\}(\[[^\]]*\])?(.*?)\\end\{proof\}", src, re.S):
        body = m.group(2)
        if nwords(body) < a.long_proof:
            continue
        first_sent = re.split(r"(?<=[.!?])\s+", prose(body).strip(), maxsplit=1)[0]
        before = prose(src[max(0, m.start() - 900):m.start()])
        if not (re.search(STRAT, first_sent, re.I) or re.search(STRAT, before[-600:], re.I)):
            add(m.start(), "I10", f"a proof of {nwords(body):.0f} words starts without saying what it will do "
                "(add a strategy sentence: 'The idea is ...', 'We argue in two steps ...')")
    # I11 definitions
    for m in re.finditer(r"\\begin\{(definition|defn|dfn)\*?\}.*?\\end\{\1\*?\}", src, re.S):
        after = src[m.end():m.end() + 2500]
        w = prose(after).split()[:300]
        tail = " ".join(w)
        if not (re.search(EXAMPLE, tail, re.I) or re.search(r"\\begin\{example\}|\\begin\{figure|\\ref\{fig",
                                                                 after[:2000])):
            add(m.start(), "I11", "a definition with no example or picture after it: show the smallest object "
                "that satisfies it, and one that does not", a.newcomers)
    # I12 bridges
    for k, (pos, title, _) in enumerate(rest):
        if re.search(r"bibliograph|reference|acknowledg|appendix", title, re.I):
            continue
        nxt = rest[k + 1][0] if k + 1 < len(rest) else end_main
        seg = src[pos:nxt]
        seg = re.sub(r"^\\(section|chapter)\*?\s*(\[[^\]]*\])?\{[^}]*\}\s*(\\label\{[^}]*\})?", "", seg)
        para = re.split(r"\n\s*\n", seg.strip(), maxsplit=1)[0]
        if not re.search(BRIDGE, prose(para), re.I) or nwords(para) < 6:
            add(pos, "I12", f"section '{title}' opens without saying what it is for or how it follows from "
                "what came before")
    # I13-I15 statements
    stm = list(re.finditer(r"\\begin\{%s\*?\}(\[[^\]]*\])?(.*?)\\end\{\1\*?\}" % STATEMENT_ENVS, src, re.S))
    prev_end = body_start
    run = []
    for k, m in enumerate(stm):
        env = m.group(1)
        gap = src[prev_end:m.start()]
        gap_words = nwords(gap)
        if gap_words < 40 and k > 0:
            run.append(m)
        else:
            if len(run) >= 3:
                add(run[0].start(), "I14", f"{len(run)} statements in a row with almost no prose between them: say "
                    "what each is for and what it gives before the next")
            run = [m]
        prev_end = m.end()
        if env.startswith(("def", "conj", "claim")):
            continue
        w0 = src.rfind("\n\n", body_start, max(body_start, m.start() - 2500))   # start at a paragraph break,
        window = src[max(body_start, w0):m.start()]                              # never inside a formula
        window = re.sub(r"\\begin\{(figure|table)\*?\}.*?\\end\{\1\*?\}", " ", window, flags=re.S)  # floats
        lead = prose(window)
        lead = " ".join(lead.split()[-60:])
        if not re.search(MOTIV, lead, re.I) and not re.search(IDEA + "|" + STRAT, lead, re.I):
            add(m.start(), "I13", f"a {env} is stated with no lead-in that says why it is wanted or what it is for")
        if env.startswith(("thm", "theorem", "prop")):
            after = src[m.end():m.end() + 1500]
            pm2 = re.match(r"\s*\\begin\{proof\}(\[[^\]]*\])?(.*?)(\\end\{proof\}|$)", after, re.S)
            text = prose(pm2.group(2))[:400] if pm2 else " ".join(prose(after).split()[:120])
            if not re.search(STRAT + "|" + IDEA + r"|because|the reason|holds since|why", text, re.I):
                add(m.start(), "I15", f"a {env} with no sentence on why it holds right after it (and no strategy "
                    "sentence opening its proof)")
    if len(run) >= 3:
        add(run[0].start(), "I14", f"{len(run)} statements in a row with almost no prose between them: say what "
            "each is for and what it gives before the next")
    # I16, I17 whole paper
    whole = prose(src[body_start:end_main])
    if not re.search(DEADEND, whole, re.I):
        add(i0, "I16", "no approach that fails is mentioned anywhere: if a failed route explains why the chosen "
            "one is natural, say it (only if it is true)", False)
    miss = [w for w, rx in (("when the method applies or how it carries to another problem", APPLIES),
                            ("where it stops working", LIMITS)) if not re.search(rx, whole, re.I)]
    if miss:
        add(i1, "I17", "the method is not handed over: nothing says " + " or ".join(miss)
            + " (line-of-thought.md §3: key move, why it works, when it applies, a transfer, where it fails)")
    # I18-I21 figures and symbols
    figenv = list(re.finditer(r"\\begin\{(figure|figure\*|table|table\*)\}(.*?)\\end\{\1\}", src, re.S))

    def fig_matches(rx):
        for f in figenv:
            cap = re.search(r"\\caption(?:\[[^\]]*\])?\{(.*)", f.group(2), re.S)
            lab = " ".join(re.findall(r"\\label\{([^}]+)\}", f.group(2)))
            if re.search(rx, (cap.group(1)[:400] if cap else "") + " " + lab, re.I):
                return True
        return False

    maths = " ".join(re.findall(r"\$\$(.+?)\$\$|\$([^$]+)\$|\\\[(.+?)\\\]", main, re.S) and
                     ["".join(g) for g in re.findall(r"\$\$(.+?)\$\$|\$([^$]+)\$|\\\[(.+?)\\\]", main, re.S)])
    maths += " " + " ".join(re.findall(r"\\begin\{(?:equation|align|gather|multline)\*?\}(.*?)\\end\{", main, re.S))
    greek = r"alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|kappa|lambda|mu|nu|xi|pi|rho|" \
            r"sigma|tau|phi|varphi|chi|psi|omega|Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Phi|Psi|Omega"
    syms = set()
    for m in re.finditer(r"\\(%s)(?![A-Za-z])(_\{?[A-Za-z0-9]+\}?)?|(?<![\\A-Za-z])([A-Za-z])(_\{?[A-Za-z0-9,]+\}?)?(?![A-Za-z])"
                         % greek, maths):
        base = m.group(1) or m.group(3)
        sub = re.sub(r"[_{}]", "", m.group(2) or m.group(4) or "")
        if base in BOUND and not sub:
            continue                        # indices, variables and d, e, f, g as function names
        # a word subscript names a new quantity (R_e, V_H); a numeric one is an instance (h_1..h_6 -> h)
        syms.add(base + ("_" + sub if sub.isalpha() and base not in BOUND else ""))
    if len(syms) >= a.max_symbols and not fig_matches(MAPCAP):
        add(i1, "I18", f"{len(syms)} distinct symbols and no figure or table that maps them: draw a symbol map "
            "(what each one is, where it comes from, what it feeds) with symbol_map.py")
    mains = list(re.finditer(r"\\begin\{(theorem|thm|proposition|prop)\}", src))
    if mains:
        def seen_first(m):
            back = src[max(i0, m.start() - 2500):m.start()]
            return bool(re.search(OBSERVE, back, re.I))
        if not any(seen_first(m) for m in mains):
            add(mains[0].start(), "I19", "no theorem or proposition starts from something the reader can see: "
                "show the figure, table or computation that suggests it, say what it shows, then state it")
    body_secs = [x for x in rest if not re.search(r"references|bibliograph|appendix|参考文献|附录", x[1], re.I)]
    if len(body_secs) + 1 >= a.roadmap_sections and not fig_matches(ROADCAP):
        add(i0, "I20", f"{len(body_secs) + 1} sections and no overview figure: draw the parts and the symbol "
            "each hands to the next (symbol_map.py roadmap), and read the arrows in the text")
    for f in figenv:
        if not f.group(1).startswith("figure"):
            continue
        for lab in re.findall(r"\\label\{([^}]+)\}", f.group(2)):
            if not re.search(r"\\(?:c|C|auto|page|name)?ref\{[^}]*\b%s\b" % re.escape(lab), src):
                add(f.start(), "I21", f"figure {lab} is never referred to: tell the reader when to look at it "
                    "and what it shows")
    return out, n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tex")
    p.add_argument("--min-intro-words", type=int, default=350)
    p.add_argument("--long-proof", type=int, default=80)
    p.add_argument("--newcomers", action="store_true")
    p.add_argument("--practical", action="store_true")
    p.add_argument("--max-symbols", type=int, default=10)
    p.add_argument("--roadmap-sections", type=int, default=5)
    p.add_argument("--json", default="")
    a = p.parse_args(argv)
    out, n = audit(a.tex, a)
    for f in out:
        print(f"{a.tex}:{f['line']}: [{f['code']}] {'' if f['flag'] else '(note) '}{f['message']}")
    flags = [f for f in out if f["flag"]]
    by = {}
    for f in flags:
        by[f["code"]] = by.get(f["code"], 0) + 1
    print(f"introduction: {n:.0f} words; {len(flags)} finding(s)"
          + (": " + ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda x: int(x[0][1:]))) if by else "")
          + f", {len(out) - len(flags)} note(s)")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
