#!/usr/bin/env python3
"""Compare a LaTeX paper with the house style of a family of top venues.

The house styles come from data/corpus.json: thirteen widely cited papers from the Annals of Mathematics,
JAMS, STOC/FOCS and NeurIPS, whose structure was recorded paper by paper (see references/corpus.md).
Each check says what the draft does, what the corpus papers do, and which papers show it.

    style_match.py paper/main.tex --family math-journal|tcs-conference|ml-conference \
                   [--pdf paper/main.pdf | --pages N] [--json]
    style_match.py profile math-journal        # the family's numbers and patterns, with examples
    style_match.py families

Exit code: 0 when every check is OK, 1 when any check says CHECK (a CHECK is a question to answer, not
always an error: the message says when a deviation is fine), 2 on usage errors.

Checks:
  V1  abstract length (words, sentences) within the family's range
  V2  abstract opens with the result or one sentence of context, not with "we study / consider ..."
  V3  abstract is self-contained: no citations, no undefined macros
  V4  the main result is a displayed theorem within the first three paragraphs of the introduction
      (ML: a contributions list in the introduction)
  V5  the introduction places the result in its history (citations in the introduction)
  V6  a paper longer than about 12 pages explains the proof idea before the technical sections
      (TCS: a technical overview before the preliminaries, inside the first 12 pages)
  V7  a long paper says how it is organized; a short paper does not need to
  V8  section titles say what the section does ("Density-boost steps", not "Main results" or "Lemmas")
  V9  a short paper has few sections
  V10 theorem-like statements share one counter (Lemma 2.3 after Theorem 2.2), numbered by section or
      through the paper; separate counters per type are not used in the math and TCS corpus
  V11 every figure and table is referred to in the text, before or near where it appears
  V12 the contribution is stated by comparison, not by praise (no "groundbreaking", "novel paradigm", ...)
  V13 (ML) a figure or table appears in the first three pages; main text within the page limit
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "data" / "corpus.json"
FAMILIES = ("math-journal", "tcs-conference", "ml-conference")
GENERIC_TITLES = re.compile(r"^(main results?|results|some lemmas|lemmas|auxiliary (results|lemmas)|"
                            r"technical lemmas|proofs?|miscellaneous|other results|more results|appendix)$", re.I)
WEAK_OPENING = re.compile(r"^\s*(in this (paper|note|article|work),?\s*)?(we\s+)?(study|consider|investigate|"
                          r"explore|discuss|deal with|are concerned with|look at|examine)\b", re.I)
HYPE = re.compile(r"\b(groundbreaking|revolutionary|unprecedented|novel paradigm|paradigm shift|remarkabl[ey]|"
                  r"powerful (new )?framework|game[- ]changing|cutting[- ]edge|state-of-the-art theory|"
                  r"for the first time ever|completely new|truly|elegant(ly)? (and|yet) powerful)\b", re.I)
SHORT_PAGES = 12
WORDS_PER_PAGE = 480     # amsart / 11pt article, mixed text and displays; an estimate when no PDF is given


def load_corpus():
    return json.loads(CORPUS.read_text(encoding="utf-8"))


def fam_papers(corpus, fam):
    return [p for p in corpus["papers"] if p["family"] == fam]


def names(ps, n=3):
    out = []
    for p in ps[:n]:
        au = [x.strip().split()[-1] for x in p["authors"].replace(" et al.", "").split(",")]
        who = "-".join(au) if len(au) <= 2 and "et al" not in p["authors"] else f"{au[0]} et al."
        out.append(f"{who} {p['year']}")
    return ", ".join(out)


# ---------------------------------------------------------------- LaTeX reading

def read_tex(path: Path, depth=0) -> str:
    txt = path.read_text(encoding="utf-8", errors="replace")
    txt = re.sub(r"(?<!\\)%.*", "", txt)
    if depth < 3:
        def inc(m):
            name = m.group(2)
            p = (path.parent / name)
            if not p.suffix:
                p = p.with_suffix(".tex")
            return read_tex(p, depth + 1) if p.exists() else ""
        txt = re.sub(r"\\(input|include)\{([^}]+)\}", inc, txt)
    return txt


def braced(s: str, i: int):
    """s[i] == '{': return (content, index after the closing brace)."""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def theorem_envs(tex):
    """name -> {'title', 'counter', 'within'} from \\newtheorem declarations."""
    envs = {}
    for m in re.finditer(r"\\newtheorem(\*?)\{([^}]+)\}(\[([^\]]+)\])?\{([^}]+)\}(\[([^\]]+)\])?", tex):
        star, name, counter, title, within = m.group(1), m.group(2), m.group(4), m.group(5), m.group(7)
        envs[name] = {"title": title, "counter": None if star else (counter or name), "within": within,
                      "star": bool(star)}
    for m in re.finditer(r"\\numberwithin\{([^}]+)\}\{([^}]+)\}", tex):
        if m.group(1) in envs:
            envs[m.group(1)]["within"] = m.group(2)
    return envs


def sections(body):
    out = []
    for m in re.finditer(r"\\section\*?\s*(\[[^\]]*\])?\s*\{", body):
        title, end = braced(body, m.end() - 1)
        out.append({"title": " ".join(title.split()), "start": m.start(), "head_end": end})
    for i, s in enumerate(out):
        s["end"] = out[i + 1]["start"] if i + 1 < len(out) else len(body)
        s["text"] = body[s["head_end"]:s["end"]]
    return out


def plain_words(s):
    s = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]", " X ", s, flags=re.S)
    s = re.sub(r"\$[^$]*\$", " X ", s)
    s = re.sub(r"\\begin\{(equation|align|gather|multline)\*?\}.*?\\end\{\1\*?\}", " X ", s, flags=re.S)
    s = re.sub(r"\\(cite|ref|eqref|label|cref|Cref)\{[^}]*\}", " X ", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", " ", s)
    s = re.sub(r"[{}~]", " ", s)
    return re.findall(r"[A-Za-z][A-Za-z'\-]*|X", s)


def sentences(s):
    s = re.sub(r"\$[^$]*\$", "X", s)
    s = re.sub(r"\b(e\.g|i\.e|cf|resp|Thm|Lem|Sec|Fig|Eq|et al|vs)\.", r"\1", s)
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z\\$(])", " ".join(s.split())) if len(x.split()) >= 3]


def paragraphs(text):
    parts = re.split(r"\n\s*\n", text)
    return [p for p in parts if p.strip()]


def analyse(tex_path: Path, pdf: Path | None, pages: float | None):
    tex = read_tex(tex_path)
    m = re.search(r"\\begin\{document\}(.*?)(\\end\{document\}|$)", tex, re.S)
    body = m.group(1) if m else tex
    preamble = tex[:m.start()] if m else ""
    envs = theorem_envs(preamble + body)
    thm_names = [n for n, e in envs.items() if re.search(r"theorem", e["title"], re.I)] or ["theorem", "thm"]
    abs_m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", body, re.S)
    abstract = abs_m.group(1).strip() if abs_m else ""
    secs = sections(body)
    intro = next((s for s in secs if re.match(r"(introduction|overview and results|the result|"
                                               r"introduction and (main )?results?)", s["title"], re.I)), None)
    if intro is None and secs:
        intro = secs[0]
    if intro is None:
        intro = {"title": "(no sections)", "text": body}
    # text before the first \section (some short papers state the theorem there)
    lead = body[abs_m.end() if abs_m else 0: secs[0]["start"] if secs else len(body)]
    lead = re.sub(r"\\maketitle", "", lead)
    intro_text = (lead if len(plain_words(lead)) > 25 else "") + "\n\n" + intro["text"]
    # cut the intro at its first \subsection that is a technical/organization part only for paragraph counting
    paras = paragraphs(intro_text)
    thm_re = re.compile(r"\\begin\{(" + "|".join(map(re.escape, thm_names)) + r")\*?\}")
    pos, prose = None, 0
    for p in paras:
        if thm_re.search(p):
            before = p[:thm_re.search(p).start()]
            if len(plain_words(before)) >= 8:
                prose += 1
            pos = prose + 1
            break
        if len(plain_words(p)) >= 8 and not re.match(r"\s*\\(sub)*section", p.strip()) :
            prose += 1
    contributions = bool(re.search(r"\\begin\{(itemize|enumerate)\}", intro_text)) and bool(
        re.search(r"contribution", intro_text, re.I))
    cites_intro = len(re.findall(r"\\cite[pt]?\*?(\[[^\]]*\])?\{", intro_text))
    sub_titles = [" ".join(braced(intro_text, mm.end() - 1)[0].split())
                  for mm in re.finditer(r"\\subsection\*?\s*\{", intro_text)]
    overview_re = re.compile(r"(overview|outline|strategy|idea|sketch|roadmap|technical introduction|"
                             r"our (approach|techniques)|proof strategy|techniques)", re.I)
    overview_in_intro = any(overview_re.search(t) for t in sub_titles) or bool(
        re.search(r"(idea of the proof|proof idea|the main idea|our approach|the proof (proceeds|goes)|"
                  r"overview of the proof|we now sketch|key idea)", intro_text, re.I))
    overview_sec = next((i for i, s in enumerate(secs) if overview_re.search(s["title"])), None)
    prelim_sec = next((i for i, s in enumerate(secs) if re.search(r"prelim|notation|background|definitions",
                                                                     s["title"], re.I)), None)
    organization = bool(re.search(r"(is organi[sz]ed|organi[sz]ation of (the|this) paper|structure of the "
                                  r"paper|rest of (the|this) paper|paper is structured|roadmap)", body, re.I)) or any(
        re.search(r"organi[sz]ation|roadmap", t, re.I) for t in sub_titles)
    figs = [mm for mm in re.finditer(r"\\begin\{(figure|table)\*?\}(.*?)\\end\{\1\*?\}", body, re.S)]
    float_info = []
    for f in figs:
        lab = re.search(r"\\label\{([^}]+)\}", f.group(2))
        label = lab.group(1) if lab else None
        refs = [r.start() for r in re.finditer(r"\\(c|C)?ref\{" + re.escape(label) + r"\}", body)] if label else []
        refs = [r for r in refs if not (f.start() <= r < f.end())]
        float_info.append({"kind": f.group(1), "label": label, "pos": f.start(), "refs": refs})
    words = len(plain_words(body))
    main_end = min([m.start() for m in re.finditer(r"\\appendix|\\begin\{thebibliography\}|\\bibliography\{|"
                                                   r"\\printbibliography", body)] + [len(body)])
    main_pages_est = round(len(plain_words(body[:main_end])) / WORDS_PER_PAGE, 1)
    npages, how = pages, "given"
    if npages is None and pdf is not None and pdf.exists():
        try:
            try:
                import pymupdf as fitz
            except ImportError:
                import fitz
            npages, how = fitz.open(pdf).page_count, "from the PDF"
        except Exception:
            npages = None
    if npages is None:
        npages, how = round(words / WORDS_PER_PAGE, 1), f"estimated from {words} words"
    first_fig_page = None
    if figs:
        first_fig_page = round(len(plain_words(body[:figs[0].start()])) / WORDS_PER_PAGE + 1, 1)
    counters = {}
    for n, e in envs.items():
        if e["star"]:
            continue
        counters.setdefault(e["counter"], []).append(n)
    result_like = [n for n, e in envs.items() if not e["star"] and re.search(
        r"theorem|lemma|proposition|corollary|claim", e["title"], re.I)]
    shared = len({envs[n]["counter"] for n in result_like}) <= 1 if result_like else True
    base = envs[result_like[0]]["counter"] if result_like else None
    within = envs.get(base, {}).get("within") if base else None
    return {"abstract": abstract, "abstract_words": len(plain_words(abstract)),
            "abstract_sentences": len(sentences(abstract)), "abstract_first": (sentences(abstract) or [""])[0],
            "abstract_cites": bool(re.search(r"\\cite", abstract)),
            "intro_title": intro["title"], "main_result_para": pos, "contributions_list": contributions,
            "cites_in_intro": cites_intro, "intro_subsections": sub_titles,
            "overview_in_intro": overview_in_intro, "overview_section": overview_sec, "prelim_section": prelim_sec,
            "organization": organization, "sections": [s["title"] for s in secs], "floats": float_info,
            "figures": sum(1 for f in float_info if f["kind"] == "figure"),
            "tables": sum(1 for f in float_info if f["kind"] == "table"), "first_float_page": first_fig_page,
            "pages": npages, "pages_how": how,
            "main_pages": pages if pages is not None else main_pages_est,
            "main_pages_how": "given" if pages is not None else "estimated from the words before the references or appendix", "shared_counter": shared, "numbered_within": within,
            "hype": sorted({h.group(0).lower() for h in HYPE.finditer(body)}), "words": words}


# ---------------------------------------------------------------- the family profile

def profile(corpus, fam):
    ps = fam_papers(corpus, fam)
    aw = [p["abstract_words"] for p in ps]
    asn = [p["abstract_sentences"] for p in ps]
    pos = [p["main_result_para"] for p in ps if p["main_result_para"]]
    long_ = [p for p in ps if (p["pages"] or 99) > SHORT_PAGES]
    short = [p for p in ps if p["pages"] and p["pages"] <= SHORT_PAGES]
    return {"papers": ps, "abstract_words": (min(aw), statistics.median(aw), max(aw)),
            "abstract_sentences": (min(asn), statistics.median(asn), max(asn)),
            "main_result_para": pos, "long": long_, "short": short,
            "overview_long": [p for p in long_ if p["intro"]["overview"] or p["technical_overview_section"]],
            "org_long": [p for p in long_ if p["intro"]["organization"]],
            "history": [p for p in ps if p["intro"]["history"]],
            "shared": [p for p in ps if p["numbering"] in ("shared-by-section", "global")],
            "figs": [p for p in ps if p["figures"]]}


def check(a, corpus, fam):
    P = profile(corpus, fam)
    n = len(P["papers"])
    res = []

    def add(cid, ok, msg):
        res.append({"id": cid, "ok": bool(ok), "msg": msg})

    lo, med, hi = P["abstract_words"]
    slo, smed, shi = P["abstract_sentences"]
    cap = 200 if fam == "math-journal" else None
    w, s = a["abstract_words"], a["abstract_sentences"]
    if not a["abstract"]:
        add("V1", False, "no abstract found (\\begin{abstract}...\\end{abstract})")
    else:
        upper = min(hi * 1.25, cap) if cap else hi * 1.25
        too_long, too_short = w > upper or s > shi + 1, w < lo * 0.6
        ok = not (too_long or too_short)
        add("V1", ok, f"abstract: {w} words, {s} sentences. Corpus ({fam}, {n} papers): {lo}-{hi} words "
                      f"(median {med:g}), {slo}-{shi} sentences."
                      + ("" if ok else " Cut background and method detail; keep the result and why it matters."
                         if too_long else " Say what is proved and why it matters, in a sentence or two more."))
        first = a["abstract_first"]
        weak = bool(WEAK_OPENING.match(re.sub(r"\\[a-z]+\{|\}", "", first)))
        add("V2", not weak, "abstract opens with the result or its context" if not weak else
            f"abstract opens with what the paper studies ({first[:60]!r}...). Open with the result, or one "
            f"sentence of context and then the result (as in {names(P['papers'])}).")
        bad = a["abstract_cites"]
        add("V3", not bad, "abstract is self-contained" if not bad else
            "the abstract cites the bibliography. Name the result in words instead"
            + (" (Annals guidelines: the abstract must not refer to the bibliography)." if fam == "math-journal" else "."))
    if fam == "ml-conference":
        ok = a["contributions_list"] or a["main_result_para"] is not None
        add("V4", ok, "the introduction lists the contributions" if ok else
            "no contributions list in the introduction: the NeurIPS papers in the corpus state their contributions "
            "in the introduction (as a list or in its last paragraph) before the method.")
    else:
        pos = a["main_result_para"]
        corpus_pos = P["main_result_para"]
        within3 = sum(1 for x in corpus_pos if x <= 3)
        ok = pos is not None and pos <= 3
        add("V4", ok, (f"the main theorem is displayed in paragraph {pos} of the introduction" if pos else
                       "no theorem environment found in the introduction")
            + f". Corpus: {within3} of {len(corpus_pos)} papers that display it do so within paragraph 3"
            + (f" ({names([p for p in P['papers'] if p['main_result_para'] and p['main_result_para'] <= 3])})." if within3 else ".")
            + ("" if ok else " Move the statement up: one paragraph of question and history, then the theorem; "
                             "the full history can follow it (Maynard 2015 is the exception, after six paragraphs "
                             "of sieve history)."))
    h = a["cites_in_intro"]
    add("V5", h >= 2, f"{h} citations in the introduction. {len(P['history'])} of {n} corpus papers place the result "
                      "in its history (who asked, what was known, by how much this improves it)"
        + ("." if h >= 2 else "; add that paragraph, with the previous best result and its authors named in the text."
           " A very short paper may put it at the end instead (Greene-Lobb 2021)."))
    long_ = a["pages"] > SHORT_PAGES
    if fam == "ml-conference":
        pass
    elif long_ or fam == "tcs-conference":
        has = a["overview_in_intro"] or a["overview_section"] is not None
        if fam == "tcs-conference":
            before = a["overview_section"] is not None and (a["prelim_section"] is None or
                                                            a["overview_section"] < a["prelim_section"])
            ok = (a["overview_in_intro"] or before)
            add("V6", ok, ("the proof idea is explained before the preliminaries" if ok else
                           "no technical overview before the preliminaries. Every STOC/FOCS paper in the corpus has "
                           f"one ({names(P['overview_long'])}), and STOC guarantees only that the first 12 pages are "
                           "read: put the key ideas there."))
        else:
            add("V6", has, ("the proof idea is explained before the technical sections" if has else
                            f"a {a['pages']:g}-page paper with no proof overview. {len(P['overview_long'])} of "
                            f"{len(P['long'])} long corpus papers in this family explain the idea first "
                            f"({names(P['overview_long'])}): add a subsection 'Overview of the proof' or a short section."))
        ok = a["organization"]
        add("V7", ok, "the paper says how it is organized" if ok else
            f"no organization paragraph in a {a['pages']:g}-page paper; {len(P['org_long'])} of {len(P['long'])} long "
            f"corpus papers in this family have one ({names(P['org_long'])}).")
        if fam == "tcs-conference" and not long_:
            res[-1]["msg"] += " (STOC/FOCS papers keep this skeleton at any length.)"
    else:
        add("V6", True, f"short paper ({a['pages']:g} pages, {a['pages_how']}): a separate proof overview is optional "
                        "(Huang 2019 and Greene-Lobb 2021 go straight to the proof)")
        add("V7", True, "short paper: an organization paragraph is optional")
    generic = [t for t in a["sections"] if GENERIC_TITLES.match(t.strip().rstrip("."))]
    add("V8", not generic, "section titles describe their content" if not generic else
        f"generic section titles {generic}: say what the section does, as the corpus papers do "
        "('Density-boost steps boost the density', 'Linear programming bounds', 'Proof of Theorem 1.4').")
    if not long_ and fam == "math-journal":
        k = len([t for t in a["sections"] if not re.match(r"(acknowledg|references|bibliography)", t, re.I)])
        add("V9", k <= 4, f"{k} sections in a short paper" + ("" if k <= 4 else
            ". The short papers in the corpus use two or three sections (Huang 2019: introduction, proof, "
            "concluding remarks). Merge sections that are shorter than a page."))
    if fam != "ml-conference":
        ok = a["shared_counter"]
        add("V10", ok, ("theorem-like statements share one counter"
                        + (f", numbered within {a['numbered_within']}" if a["numbered_within"] else ", numbered through the paper"))
            if ok else "theorems, lemmas and propositions have separate counters, so 'Lemma 2' may follow "
            f"'Theorem 5'. {len(P['shared'])} of {n} corpus papers use one shared counter; declare "
            "\\newtheorem{lemma}[theorem]{Lemma} and so on.")
    unref = [f["label"] or f"unlabelled {f['kind']}" for f in a["floats"] if not f["refs"]]
    add("V11", not unref, f"{a['figures']} figures, {a['tables']} tables, each referred to in the text" if not unref else
        f"floats never referred to in the text: {unref}. Every corpus figure is cited where it carries the argument.")
    add("V12", not a["hype"], "the contribution is stated without praise words" if not a["hype"] else
        f"praise words {a['hype']}: the corpus papers state the contribution by comparison ('the first exponential "
        "improvement over...', 'improves the bound from ... to ...').")
    if fam == "ml-conference":
        fp = a["first_float_page"]
        ok = fp is not None and fp <= 3
        mp = a["main_pages"]
        add("V13", ok and mp <= 9.5, (f"first figure or table on about page {fp:g}" if fp else "no figure or table")
            + "; 2 of the 3 NeurIPS papers in the corpus show the method or the results in a figure by page 3 "
              "(Ho et al. 2020 on page 1, Vaswani et al. 2017 on page 3); the theory paper (Jacot et al. 2018) keeps "
              "its figures for the experiments section, which is fine for a theory paper"
            + (f". Main text is about {mp:g} pages ({a['main_pages_how']}); the limit is 9 content pages "
               "(NeurIPS 2025), references and appendices excluded." if mp > 9.5 else "."))
    return res


def report(a, res, fam):
    print(f"style_match: {fam}  ({a['pages']:g} pages, {a['pages_how']})")
    for r in res:
        print(f"{'OK   ' if r['ok'] else 'CHECK'} {r['id']:<4} {r['msg']}")
    bad = sum(1 for r in res if not r["ok"])
    print(f"\n{bad} check(s) to look at. Profiles and examples: references/house-styles.md")


def cmd_profile(corpus, fam):
    P = profile(corpus, fam)
    print(f"{fam}: {corpus['families'][fam]}  ({len(P['papers'])} papers)")
    lo, med, hi = P["abstract_words"]
    print(f"  abstract words      {lo}-{hi} (median {med:g})")
    lo, med, hi = P["abstract_sentences"]
    print(f"  abstract sentences  {lo}-{hi} (median {med:g})")
    print(f"  main theorem at intro paragraph: {sorted(P['main_result_para']) or 'not displayed in the introduction'}")
    for p in P["papers"]:
        print(f"  - {p['authors']} ({p['year']}), {p['title']} [{p['venue']}, arXiv:{p['arxiv']}]: {p['note']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", help="main .tex file, or 'profile' / 'families'")
    ap.add_argument("name", nargs="?", help="family, after 'profile'")
    ap.add_argument("--family", choices=FAMILIES)
    ap.add_argument("--pdf", type=Path)
    ap.add_argument("--pages", type=float)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    corpus = load_corpus()
    if a.tex == "families":
        for k, v in corpus["families"].items():
            print(f"{k:16} {v}")
        return 0
    if a.tex == "profile":
        if a.name not in FAMILIES:
            ap.error(f"profile needs one of {FAMILIES}")
        cmd_profile(corpus, a.name)
        return 0
    if not a.family:
        ap.error("--family is required")
    path = Path(a.tex)
    if not path.exists():
        ap.error(f"{path} not found")
    an = analyse(path, a.pdf, a.pages)
    res = check(an, corpus, a.family)
    if a.json:
        print(json.dumps({"analysis": {k: v for k, v in an.items() if k != "abstract"}, "checks": res}, indent=1,
                         default=str))
    else:
        report(an, res, a.family)
    return 1 if any(not r["ok"] for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
