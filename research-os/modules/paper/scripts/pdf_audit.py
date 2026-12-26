#!/usr/bin/env python3
r"""Audit the finished PDF, the file a reader actually opens, for the faults a reader notices first.

The other checkers read the LaTeX source. This one reads the compiled PDF, so it also works on a paper whose
source is lost, and it sees what the reader sees: a dashboard of big numbers on page one, every second phrase
in bold, ten pages of code with a build path in it, "+7.0%" where the change is 7 percentage points, two
labels printed on top of each other in a figure, a bibliography with invented authors.

    pdf_audit.py check paper.pdf [--records refs-verified.json] [--json report.json]
    pdf_audit.py refs paper.pdf                    # list the bibliography entries and what was found in each
    pdf_audit.py record N --first-author Surname --title "..." --year 2024 --id doi:10.xxxx/... \
                 --by crossref|arxiv|openalex|publisher|semantic-scholar --records refs-verified.json

`record` stores what a lookup tool returned for bibliography entry [N]; `check` then compares the entry's
first author, title and year with it. Checks:

  A1  reference: entry not verified (no record), or the record disagrees with the entry (first author, title,
      year). Invented co-authors on a real DOI are the commonest fault in AI-written bibliographies.
  A2  reference: entry is a blog, aggregator or news page cited for a measured number or a published result
      (look for the primary source), or a URL with no title of its own
  A3  build leakage: local paths (/home, /tmp, /mnt, artifacts/, ttl=), tool or skill names, "generated
      successfully", "top-venue", "publication-grade" anywhere in the PDF
  A4  self-praise and overclaim: "proving that", "complete stability", "100% robust", "publication-grade",
      "verified" on a table that also holds rubric or estimated scores
  A5  false precision: more than --max-precise numbers with four or more decimals in the body, or "100.00%",
      "= 1.0000"
  A6  code share: pages that are mostly a code listing make up more than --max-code-share of the PDF (put
      the code in a repository or a supplement and cite it)
  A7  percent and percentage points: "rises by +7.0% (31.16% -> 38.14%)" is a change of 7 points, not 7%
  A8  bold density: more than --max-bold of the body words are bold (bold run-ins in every paragraph read as
      slides)
  A9  dashboard: two or more large stand-alone numbers on page 1 above the abstract or summary
  A10 code claims: the listing imports a name it never uses while the text reports a number named after it
      (e.g. Kendall's tau imported, never computed, "mean tau = 1.0000" in the text); a listing called
      "self-contained" that edits sys.path or imports a local helper
  A11 overlapping text: two text spans on a page overlap (labels printed over each other in a figure)
  A12 fonts: a Type 3 (bitmap) font, or more than four font families
  A13 introduction too short for a newcomer (fewer than --min-intro-words words; intro_audit.py I1)
  A14 no figure in the introduction (no "Figure 1" caption inside it, and Figure 1 is neither referred to
      in it nor printed by the page after it ends; intro_audit.py I2)
  A15 the introduction has no small worked example, no key idea in words, or no word on what makes the
      problem hard (intro_audit.py I3-I5); how to write them: references/writing/line-of-thought.md

  A18 colour and boxes in the body: more than --max-boxes tinted boxes behind text, a box with more than 80
      words, or a run of coloured body text (design_audit.py D11, the same test); the body
      stays black on white, and a box or colour marks only the one or two statements a reader must not miss
  A17 no statement on the use of AI tools, or the template's placeholder is still there (package_check.py
      K9 checks the source). Tool names inside that statement are not counted as A3 leakage.

Prints page: [Ann] message, then a summary. Exit code 1 if anything is flagged. Needs PyMuPDF.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # intro_audit.py, for A13-A15

try:
    import pymupdf as fitz
except ImportError:                                   # older PyMuPDF
    try:
        import fitz  # type: ignore
    except ImportError:
        sys.exit("pdf_audit.py needs PyMuPDF: pip install pymupdf")

LEAK = re.compile(r"(/home/\w|/tmp/|/mnt/|/Users/\w|[A-Z]:\\\\Users|artifacts/|ttl=\d|file_generation|"
                  r"intermediate/|theory-research-skills|paper-craft|research-os|modules/paper|figstyle|"
                  r"generated successfully|top[- ]venue|publication[- ]grade|as an ai language model)", re.I)
AI_HEAD = re.compile(r"(use of (generative )?(AI|artificial intelligence|language models?)|AI[- ](use|statement|"
                     r"disclosure|tools?)|generative AI)", re.I)
AI_STATEMENT = re.compile(r"(use of (generative |AI )?(AI|artificial intelligence|language models?)|AI[- ](tools?|"
                          r"assistance|use|statement|disclosure)|generative AI|large language model|language models?|"
                          r"\bLLMs?\b|no AI tools)", re.I)
AI_PLACEHOLDER = re.compile(r"Describe which AI tools were used")
PRAISE = re.compile(r"\b(publication[- ]grade|top[- ]venue|groundbreaking|unprecedented|revolutionary|seamless(ly)?|"
                    r"proving that|proves that the (model|framework|method)|complete (decision )?stability|"
                    r"fully robust|perfectly robust|100(\.0+)?\s?% (robust|invariant|stable|stability|invariance|"
                    r"preservation|rank preservation)|guarantees? (optimal|robust))\b", re.I)
SECONDARY = re.compile(r"(blog|medium\.com|substack|sohu\.com|sina\.com|163\.com|zhihu|csdn|news|helicone|"
                       r"computeprices|aiiq|genmagic|recodechinaai|towardsdatascience|analyticsvidhya|"
                       r"/author/|wikipedia\.org)", re.I)
PCT_ARROW = re.compile(r"([+\-\u2212]?\d+(?:\.\d+)?)\s?%\s*\(\s*(\d+(?:\.\d+)?)\s?%\s*(?:\u2192|->|to)\s*"
                       r"(\d+(?:\.\d+)?)\s?%\s*\)")
PRECISE = re.compile(r"(?<![\w.])\d+\.\d{4,}(?![\w.])")
CODE_LINE = re.compile(r"^\s*\d{1,4}\s{1,6}(import |from |def |class |return |for |if |else|elif |print\(|#|"
                       r"\w+\s*=|\w+\(|\}|\)|\]|try:|except)")


def norm(s):
    s = re.sub(r"[\u02b0-\u02ff\u00a8\u00b4\u0060\u00b8]", "", s)   # spacing accents from PDF text (Erd\u02ddos)
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()


# Sites that publish their own results or prices (the benchmark's or supplier's own pages).
PRIMARY_HOSTS = ("qwenlm.github.io", "openai.com", "ai.google.dev", "blog.google", "deepmind.google", "anthropic.com",
                 "alibabacloud.com", "huggingface.co", "github.com", "livebench.ai", "livecodebench.github.io",
                 "arxiv.org", "doi.org", "openreview.net", "europa.eu")


def primary_host(url):
    m = re.match(r"https?://([^/]+)", url)
    h = m.group(1).lower() if m else ""
    return any(h == d or h.endswith("." + d) for d in PRIMARY_HOSTS)


def page_texts(doc):
    return [p.get_text("text") for p in doc]


# ---------------------------------------------------------------- bibliography
def find_refs(texts):
    full = "\n".join(texts)
    m = None
    for m in re.finditer(r"\n\s*(References|Bibliography|REFERENCES)\s*\n", full):
        pass
    if not m:
        return []
    tail = full[m.end():]
    stop = re.search(r"\n\s*(Appendix|APPENDIX|Supplementary)\b", tail)
    if stop:
        tail = tail[:stop.start()]
    parts = re.split(r"\n\s*\[(\d{1,3})\]\s*", "\n" + tail)
    refs = []
    for i in range(1, len(parts) - 1, 2):
        body = re.sub(r"\s*\n\s*", " ", parts[i + 1]).strip()
        body = re.sub(r"(https?:)\s*//", r"\1//", body)
        body = re.sub(r"(https?://\S+?)\s+(\S*[/._-]\S*)(?=\s|$)", r"\1\2", body)
        refs.append({"n": int(parts[i]), "text": body})
    return refs


def ref_fields(text):
    doi = re.search(r"(10\.\d{4,9}/[^\s,;]+[^\s,;.])", text)
    arx = re.search(r"arXiv[:\s]*(\d{4}\.\d{4,5})", text, re.I)
    url = re.search(r"https?://\S+", text)
    init = re.match(r"\s*((?:[A-Z]\.\s?(?:-?[A-Z]\.\s?)*)+)\s*([^\s,]+)", text)    # "P. Erdos, ..." style
    first = re.match(r"\s*([^,.]+?)\s+([A-Z](?:[ .][A-Z])*\.?)\s*,", text)        # "Chen Q, ..." style
    first2 = re.match(r"\s*([A-Z][^,]+?),\s", text)                                 # "Chen, Q., ..." style
    surname = init.group(2) if init else first.group(1) if first else (first2.group(1).split()[-1] if first2 else "")
    year = re.search(r"\b(19|20)\d{2}\b", text)
    return {"doi": doi.group(1) if doi else "", "arxiv": arx.group(1) if arx else "",
            "url": url.group(0) if url else "", "first_author": surname.strip(),
            "year": year.group(0) if year else ""}


def check_refs(texts, records, out):
    refs = find_refs(texts)
    for r in refs:
        f = ref_fields(r["text"])
        rec = records.get(str(r["n"])) or (records.get(f["doi"].lower()) if f["doi"] else None) \
            or (records.get(f["arxiv"]) if f["arxiv"] else None)
        tag = f"[{r['n']}]"
        if not rec:
            out.append(("refs", "A1", f"{tag} not verified: look it up ({f['doi'] or f['arxiv'] or f['url'] or 'no id'}) "
                        "and store the result with `pdf_audit.py record`"))
        else:
            probs = []
            fa = norm(rec.get("first_author", ""))
            if fa and fa not in norm(r["text"][:160]):
                probs.append(f"first author is {rec['first_author']}, the entry starts {r['text'][:40]!r}")
            t = norm(rec.get("title", ""))
            if t and t[:50] not in norm(r["text"]):
                probs.append(f"title differs from the record ({rec['title'][:70]!r})")
            if rec.get("year") and str(rec["year"]) not in r["text"]:
                probs.append(f"year is {rec['year']}")
            if probs:
                out.append(("refs", "A1", f"{tag} does not match what {rec.get('by', 'the lookup')} returned: "
                            + "; ".join(probs)))
        if not f["doi"] and not f["arxiv"] and f["url"] and SECONDARY.search(f["url"]) and not primary_host(f["url"]):
            out.append(("refs", "A2", f"{tag} is a blog, aggregator or news page ({f['url'][:60]}): fine as a lead, "
                        "not as the source of a measured number or a result. Cite the primary source"))
    return refs


# ---------------------------------------------------------------- body checks
def code_pages(texts):
    """Pages that are mostly a numbered listing (line numbers inline or on lines of their own)."""
    res = []
    for i, t in enumerate(texts):
        lines = [x for x in t.splitlines() if x.strip()]
        if len(lines) < 10:
            continue
        inline = sum(1 for x in lines if CODE_LINE.match(x))
        nums = [int(x) for x in lines if re.fullmatch(r"\s*\d{1,4}\s*", x)]
        seq = sum(1 for a, b in zip(nums, nums[1:]) if b == a + 1)
        if inline / len(lines) > 0.5 or (len(nums) >= 10 and seq >= 0.8 * (len(nums) - 1)
                                           and len(nums) / len(lines) > 0.3):
            res.append(i)
    return res


def listing_text(texts, pages):
    return "\n".join(re.sub(r"^\s*\d{1,4}\s{1,6}", "", x) for i in pages for x in texts[i].splitlines()
                     if not re.fullmatch(r"\s*\d{1,4}\s*", x))


def check_code_claims(texts, pages, out):
    if not pages:
        return
    code = listing_text(texts, pages)
    body = "\n".join(t for i, t in enumerate(texts) if i not in pages)
    for m in re.finditer(r"^\s*from\s+[\w.]+\s+import\s+([\w ,]+)$|^\s*import\s+([\w.]+)(?:\s+as\s+(\w+))?\s*$",
                         code, re.M):
        names = [n.strip() for n in (m.group(1) or "").split(",") if n.strip()] or [m.group(3) or
                                                                                     m.group(2).split(".")[-1]]
        for nm in names:
            if len(re.findall(r"\b%s\b" % re.escape(nm), code)) <= 1:
                stem = re.sub(r"(tau|test|_?score|s)$", "", nm.lower())
                if len(stem) >= 4 and re.search(stem, body, re.I):
                    out.append(("code", "A10", f"the listing imports {nm} but never calls it, while the text reports "
                                f"a result named after it ('{stem}'): that number was not produced by this code"))
                else:
                    out.append(("code", "A10", f"the listing imports {nm} and never uses it (dead code in print)"))
    if re.search(r"self-contained|standalone|stand-alone", body, re.I) and \
            re.search(r"sys\.path\.(insert|append)|import\s+figstyle", code):
        out.append(("code", "A10", "the text calls the code self-contained, but it edits sys.path or imports a local "
                    "helper that is not printed: it will not run on a reader's machine"))


def spans(page):
    res = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for s in ln["spans"]:
                if s["text"].strip():
                    res.append(s)
    return res


def body_size(doc, skip=()):
    from collections import Counter
    c = Counter()
    for i, p in enumerate(doc):
        if i in skip:
            continue
        for s in spans(p):
            c[round(s["size"], 1)] += len(s["text"])
    return c.most_common(1)[0][0] if c else 10.0


def overlaps(page, out, pno):
    S = [s for s in spans(page) if len(s["text"].strip()) >= 2]
    found = 0
    for i in range(len(S)):
        a = fitz.Rect(S[i]["bbox"])
        for j in range(i + 1, len(S)):
            b = fitz.Rect(S[j]["bbox"])
            inter = a & b
            if inter.is_empty:
                continue
            small = min(a.get_area(), b.get_area()) or 1
            same_place = abs(a.x0 - b.x0) < 0.5 and abs(a.y0 - b.y0) < 0.5      # fake bold, shadow text
            if max(S[i]["size"], S[j]["size"]) > 1.15 * min(S[i]["size"], S[j]["size"]) or abs(a.x0 - b.x0) < 1.0:
                continue                                                     # sub- and superscripts, stacked indices
            if inter.get_area() / small > 0.15 and not same_place:
                found += 1
                if found <= 3:
                    out.append((pno, "A11", f"text {S[i]['text'].strip()[:20]!r} overlaps {S[j]['text'].strip()[:20]!r}"))
    return found


def audit(pdf, a):
    doc = fitz.open(pdf)
    texts = page_texts(doc)
    out = []
    records = {}
    if a.records and Path(a.records).exists():
        for k, v in json.loads(Path(a.records).read_text(encoding="utf-8")).items():
            records[str(k).lower()] = v
            rid = str(v.get("id", "")).lower()
            if rid.startswith("doi:"):
                records[rid[4:]] = v                  # ref_audit.py records, keyed by bibliography key
    refs = check_refs(texts, records, out)
    cpages = code_pages(texts)
    body_pages = [i for i in range(len(texts)) if i not in cpages]
    full = "\n".join(texts)
    # A17 statement on AI use; its own text may name the tools, so A3 skips it
    ai_spans = {}
    for i, t in enumerate(texts):
        flat = t.replace("\n", " ")
        for m in AI_HEAD.finditer(flat):
            ai_spans.setdefault(i, []).append((m.start(), m.start() + 900))
    if not a.no_ai_statement:
        body = re.sub(r"\s+", " ", full)
        last = list(re.finditer(r"\b(References|Bibliography)\b", body))
        body = body[:last[-1].start()] if last else body      # a reference title is not a statement
        if AI_PLACEHOLDER.search(body):
            out.append(("doc", "A17", "the statement on AI use still holds the template text: write what was used, "
                                      "for what, and how it was checked"))
        elif not AI_STATEMENT.search(body):
            out.append(("doc", "A17", "no statement on the use of AI tools; add one that follows the venue's rules"))
    # A3 leakage (everywhere, code included)
    for i, t in enumerate(texts):
        seen = {}
        flat = t.replace("\n", " ")
        for m in LEAK.finditer(flat):
            if any(s0 <= m.start() <= s1 for s0, s1 in ai_spans.get(i, [])):
                continue
            k = m.group(0).lower()
            if k not in seen:
                seen[k] = flat[max(0, m.start() - 25):m.end() + 25]
        for k, ctx in seen.items():
            out.append((i + 1, "A3", f"build or tool trace {k!r} in the PDF: ...{ctx}..."))
    # A4 praise
    for i in body_pages:
        for m in PRAISE.finditer(texts[i].replace("\n", " ")):
            out.append((i + 1, "A4", f"overclaim or self-praise: {m.group(0)!r}"))
        t1 = texts[i]
        if re.search(r"\bverified\b", t1, re.I) and re.search(r"rubric|estimated|0\s*[–-]\s*100", t1, re.I):
            out.append((i + 1, "A4", "the page calls its data 'verified' while it also holds rubric or estimated "
                        "scores: say which values are measured and which are yours"))
    # A5 precision
    body = "\n".join(texts[i] for i in body_pages)
    prec = PRECISE.findall(body)
    if len(prec) > a.max_precise:
        out.append(("body", "A5", f"{len(prec)} numbers with four or more decimals (e.g. {', '.join(prec[:4])}): "
                    "give the precision the data supports, usually two or three significant digits"))
    triv = re.findall(r"100\.0{2,}\s?%|=\s?1\.0{3,}\b|=\s?0\.0{3,}\b", body)
    if triv:
        out.append(("body", "A5", f"{len(triv)} trivial value(s) printed with false precision "
                    f"({', '.join(sorted(set(triv)))}): write 100%, 1, 0"))
    # A6 code share
    if texts and len(cpages) / len(texts) > a.max_code_share:
        out.append(("doc", "A6", f"{len(cpages)} of {len(texts)} pages are a code listing "
                    f"({len(cpages) / len(texts):.0%}): move it to a repository or supplement and cite it"))
    # A7 percent vs points
    for i in body_pages:
        for m in PCT_ARROW.finditer(texts[i].replace("\n", " ")):
            d, x, y = (float(m.group(k).replace("\u2212", "-")) for k in (1, 2, 3))
            if abs(abs(d) - abs(y - x)) < 0.15 and abs(y - x) > 0.05 and abs(abs(d) - abs(y - x) / max(x, 1e-9) * 100) > 0.5:
                out.append((i + 1, "A7", f"{m.group(0)!r}: the change is {y - x:+.1f} percentage points "
                            f"({(y - x) / x * 100:+.0f}% relative); write 'points'"))
    # A8 bold density, A9 dashboard, A11 overlaps, A12 fonts
    bsize = body_size(doc, set(cpages))
    bold = total = 0
    for i in body_pages:
        for s in spans(doc[i]):
            if abs(s["size"] - bsize) < 0.6:
                n = len(s["text"].split())
                total += n
                if (s["flags"] & 16 or re.search(r"bold|black|heavy", s["font"], re.I)) and not re.match(
                        r"\s*(Theorem|Lemma|Proposition|Corollary|Definition|Example|Remark|Claim|Conjecture|"
                        r"Proof|Step)\b|\s*[\d.]+\s*$", s["text"]):
                    bold += n
    if total and bold / total > a.max_bold:
        out.append(("body", "A8", f"{bold / total:.1%} of the body words are bold: keep bold for headings and "
                    "defined terms, not for run-in labels in every paragraph"))
    # A18 colour and boxes in the body (the test of design_audit D11, with its default limits)
    import design_audit as da
    limits = dict(da.DEFAULTS["emphasis"], max_boxes=a.max_boxes)
    for where, msg in da.emphasis_findings(da.emphasis_in_pdf(doc, bsize), limits, "page"):
        out.append(("body" if where == "body" else where.split(",")[0], "A18", msg))
    if len(doc):
        p0 = doc[0]
        txt0 = p0.get_text("text")
        cut = re.search(r"\n\s*(Abstract|Summary|Executive Summary|摘要)\s*\n", txt0)
        ylim = None
        if cut:
            hits = p0.search_for(cut.group(1))
            ylim = hits[0].y0 if hits else None
        big = [s for s in spans(p0) if s["size"] > bsize * 1.1 and re.fullmatch(r"[\s$\d.,%=<>+\-\u2212A-Za-z_]{1,16}", s["text"])
               and re.search(r"\d", s["text"]) and (ylim is None or s["bbox"][1] < ylim)]
        if len(big) >= 2:
            out.append((1, "A9", f"{len(big)} large stand-alone numbers on page 1 ({', '.join(s['text'].strip() for s in big[:3])}): "
                        "a dashboard of headline figures reads as a slide; state the result in the abstract"))
    nov = 0
    for i, p in enumerate(doc):
        if i in cpages:
            continue
        nov += overlaps(p, out, i + 1)
    fams, t3 = set(), set()
    for p in doc:
        for f in p.get_fonts(full=True):
            ftype, name = f[2], f[3]
            base = re.sub(r"^[A-Z]{6}\+", "", name)
            if ftype == "Type3":
                t3.add(base or "unnamed")
            fam = re.split(r"[-,]", base)[0]
            fam = re.sub(r"(Bold|Italic|Oblique|Regular|Regu|Ital|Roma|Medi|Semibold|Light)$", "", fam)
            if fam and not re.match(r"(CM|MS|Pazo|STIX|LM|rsfs|eufm|esint|wasy|Symbol)", fam):
                fams.add(fam)
    if t3:
        out.append(("doc", "A12", f"Type 3 (bitmap) font(s) {', '.join(sorted(t3))}: most venues reject them; "
                    "in figures set pdf.fonttype 42 (figstyle does) and re-export; on text pages it usually means a "
                    "T1 font with no outline version: add \\usepackage{lmodern} or install cm-super"))
    if len(fams) > 4:
        out.append(("doc", "A12", f"{len(fams)} text font families ({', '.join(sorted(fams))}): use the body "
                    "family in the figures too"))
    check_code_claims(texts, cpages, out)
    if not a.no_intro:
        check_intro(doc, texts, out, a)
    return out, refs, cpages


def intro_span(doc, texts):
    """(text, first page, last page) of the introduction, from the PDF outline or the numbered headings."""
    full, starts = "", []
    for t in texts:
        starts.append(len(full))
        full += t + "\n"

    def page_of(pos):
        return max(i for i, s0 in enumerate(starts) if s0 <= pos)

    heads = [t for lvl, t, _ in doc.get_toc() if lvl == 1]
    found = []
    if heads:
        pos = 0
        for h in heads:
            k = full.find(h[:40], pos)
            if k >= 0:
                found.append((k, h))
                pos = k + 1
    if not found:
        for m in re.finditer(r"(?m)^\s*(\d{1,2})\.?[ \t]+([A-Z][^\n]{2,80})$", full):
            if not found or int(m.group(1)) == int(found[-1][2]) + 1:
                if int(m.group(1)) == (1 if not found else int(found[-1][2]) + 1):
                    found.append((m.start(), m.group(2), m.group(1)))
        found = [(k, h) for k, h, _ in found]
    if not found:
        return None
    k = 0
    for i, (pos, h) in enumerate(found):
        if re.search(r"introduction|引言|绪论", h, re.I):
            k = i
            break
    start = found[k][0]
    end = found[k + 1][0] if k + 1 < len(found) else len(full)
    nxt = found[k + 2][0] if k + 2 < len(found) else len(full)
    # a guided-tour section right after the introduction counts as part of it
    import intro_audit as ia
    if k + 1 < len(found) and re.search(ia.GUIDE, found[k + 1][1], re.I):
        end = nxt
    return full[start:end], page_of(start), page_of(max(start, end - 1)), full


def check_intro(doc, texts, out, a):
    import intro_audit as ia
    span = intro_span(doc, texts)
    if span is None:          # no outline and no numbered sections: a figure, a letter, a one-section note
        return
    text, p0, p1, full = span
    flat = re.sub(r"\s+", " ", text)
    nw = len(re.findall(r"[A-Za-z][A-Za-z'-]*", flat)) + len(re.findall(r"[\u4e00-\u9fff]", flat)) / 1.6
    if nw < a.min_intro_words:
        out.append((p0 + 1, "A13", f"the introduction has about {nw:.0f} words (minimum {a.min_intro_words}): too thin to "
                    "carry the question, the attempt that fails, the clue and the idea before the result"))
    cap = re.compile(r"(Figure|Fig\.)\s*1\s*[:.]")
    ok = bool(cap.search(text))
    if not ok and re.search(r"(Figure|Fig\.)\s*1\b", text):
        for i in range(p0, min(p1 + 2, len(texts))):
            if cap.search(texts[i]):
                ok = True
    if not ok:
        out.append((p0 + 1, "A14", "no figure in the introduction: give the reader one picture of the problem, a "
                    "small instance or the idea"))
    missing = []
    if not (re.search(ia.EXAMPLE, flat, re.I) and re.search(r"\d", flat)):
        missing.append("a small concrete case")
    if not re.search(ia.IDEA, flat, re.I):
        missing.append("the key idea in words")
    if not re.search(ia.OBST, flat, re.I):
        missing.append("why the obvious approach fails")
    if missing:
        out.append((p0 + 1, "A15", "the introduction lacks " + "; ".join(missing)))
    body = re.sub(r"\s+", " ", full)
    refs = re.search(r"\b(References|Bibliography)\b(?!.*\b(References|Bibliography)\b)", body)
    body = body[:refs.start()] if refs else body
    miss = [w for w, rx in (("when the method applies or how it carries to another problem", ia.APPLIES),
                            ("where it stops working", ia.LIMITS)) if not re.search(rx, body, re.I)]
    if miss:
        out.append(("doc", "A16", "the method is not handed over: nothing says " + " or ".join(miss)))


def cmd_check(a):
    out, refs, cpages = audit(a.pdf, a)
    for where, code, msg in out:
        print(f"{where}: [{code}] {msg}")
    by = {}
    for _, code, _ in out:
        by[code] = by.get(code, 0) + 1
    if a.no_ai_statement:
        print(f"A17 skipped: {a.no_ai_statement}")
    print(f"{len(out)} finding(s)" + (": " + ", ".join(f"{k} {v}" for k, v in sorted(by.items())) if by else "")
          + f"; {len(refs)} bibliography entries, {len(cpages)} code page(s)")
    if a.json:
        Path(a.json).write_text(json.dumps([{"where": w, "code": c, "message": m} for w, c, m in out],
                                           indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if out else 0


def cmd_refs(a):
    doc = fitz.open(a.pdf)
    for r in find_refs(page_texts(doc)):
        f = ref_fields(r["text"])
        print(f"[{r['n']}] first author: {f['first_author'] or '?'}; year {f['year'] or '?'}; "
              f"{('doi:' + f['doi']) if f['doi'] else ('arXiv:' + f['arxiv']) if f['arxiv'] else f['url'] or 'no id'}")
        print("     " + r["text"][:160])
    return 0


def cmd_record(a):
    p = Path(a.records)
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    data[str(a.n)] = {"first_author": a.first_author, "title": a.title, "year": a.year, "id": a.id, "by": a.by}
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"recorded [{a.n}] in {p}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("pdf")
    c.add_argument("--records", default="")
    c.add_argument("--json", default="")
    c.add_argument("--max-precise", type=int, default=12)
    c.add_argument("--max-code-share", type=float, default=0.25)
    c.add_argument("--max-bold", type=float, default=0.04)
    c.add_argument("--max-boxes", type=int, default=3, help="A18: boxed or tinted passages allowed in the paper")
    c.add_argument("--min-intro-words", type=int, default=350)
    c.add_argument("--no-intro", action="store_true", help="skip A13-A16 (a figure file, a letter)")
    c.add_argument("--no-ai-statement", metavar="REASON", default="",
                   help="skip A17 for a file that is not a paper or a submission (the reason is printed)")
    r = sub.add_parser("refs")
    r.add_argument("pdf")
    d = sub.add_parser("record")
    d.add_argument("n", type=int)
    d.add_argument("--first-author", required=True)
    d.add_argument("--title", required=True)
    d.add_argument("--year", required=True)
    d.add_argument("--id", required=True)
    d.add_argument("--by", required=True, choices=["crossref", "arxiv", "openalex", "publisher", "semantic-scholar"])
    d.add_argument("--records", required=True)
    a = p.parse_args(argv)
    return {"check": cmd_check, "refs": cmd_refs, "record": cmd_record}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
