#!/usr/bin/env python3
r"""design_audit.py: check a paper and its figures against its design brief (design.toml).

    python design_audit.py --brief design.toml --paper paper.pdf --tex paper.tex --figures figs/*.pdf
    python design_audit.py --figures figs/*.pdf            # figure checks only, default brief values
    python design_audit.py ... --summary                   # one line per rule with its count (for before/after)

Any of --paper, --tex and --figures may be left out; the checks that need it are skipped.
Rules (reasons and fixes: <this skill>/modules/paper/references/design/paper-design.md):

  Figures (each figure PDF)
    D1  figure-width      width is not one of [figures].widths_mm
    D1b scaled-include    \includegraphics with width=/scale=/height= (fonts no longer at their design size)
    D2  figure-font       text font family differs from the body family, or figures use several families
    D3  font-sizes        more than max_font_sizes sizes, or a size outside [min_font_pt, max_font_pt]
    D4  off-palette       a non-grey colour that is not in [palette].colors
    D5  raster-dpi        an embedded bitmap below min_raster_dpi at its printed size
  Paper (the compiled PDF)
    D6  fonts             a font not embedded, or a Type 3 (bitmap) font
    D8  late-result       the first "Theorem" statement appears after page main_result_by_page
    D10 figure-far        a figure more than max_pages_figure_after_ref pages after its first mention,
                          before its first mention, or figures not numbered in order of first mention
    D11 emphasis          coloured or framed boxes around text, highlighted runs and coloured body text beyond
                          the brief's [emphasis] limits (default: at most 3 boxes in the paper, none longer than
                          80 words, no coloured body text): the body stays black on white
  Source (the .tex)
    D7  grey-stretch      more than max_words_between_anchors words of prose with no display, statement,
                          figure, table or heading
    D9  heading-depth     headings deeper than max_heading_depth, or a section with exactly one subsection
    D11 emphasis          the same limits on the source: tcolorbox / mdframed / framed / shaded environments
                          (also ones defined with \newtcolorbox), \colorbox, \fcolorbox, \hl, \pagecolor,
                          \textcolor and \color on running text (figures, tables and TikZ are left to D4)

Prints file[:page|:line]: [Dnn rule] message, then a summary. Exit code 1 if anything was found.
Needs PyMuPDF (pip install pymupdf) for the PDF checks. It is a heuristic auditor: read each finding.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
import tomllib
from pathlib import Path

DEFAULTS = {
    "paper": {"font_family": "", "body_size_pt": 10, "text_width_mm": 125, "max_heading_depth": 2,
              "main_result_by_page": 2, "max_words_between_anchors": 700, "max_pages_figure_after_ref": 1},
    "figures": {"widths_mm": [], "width_tolerance_mm": 1.5, "max_font_sizes": 3, "min_font_pt": 7,
                "max_font_pt": 10, "min_raster_dpi": 300, "included_at_natural_size": True},
    "palette": {"colors": [], "tolerance": 0.06},
    "emphasis": {"max_boxes": 3, "max_box_words": 80, "max_colored_words": 0},
}

PT_PER_MM = 72 / 25.4

# Font names in PDFs -> family. First match wins; the fallback is the name without subset prefix,
# style suffix and trailing size digits.
FAMILIES = [
    (r"^(cm|lm|latinmodern|cmu|sfrm|sfti|sfbx|sfit|sfsl|sfcc|msam|msbm|eu[frsx]m|rsfs|wasy)", "Computer Modern"),
    (r"^dejavu", "DejaVu"),
    (r"^(helvetica|arial|liberationsans|nimbussans|texgyreheros)", "Helvetica"),
    (r"^(times|liberationserif|nimbusrom|texgyretermes|stix|txr|txm)", "Times"),
    (r"^(palatino|tex ?gyre ?pagella|urwpalladio|pplr|pplb)", "Palatino"),
]


def font_family(name: str) -> str:
    base = name.split("+", 1)[-1]
    key = re.sub(r"[^a-z]", "", base.lower())
    for pat, fam in FAMILIES:
        if re.match(pat, key):
            return fam
    base = re.split(r"[-,]", base)[0]
    return re.sub(r"\d+$", "", base) or name


def load_brief(path: str | None) -> dict:
    brief = {k: dict(v) for k, v in DEFAULTS.items()}
    if path:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        for sec, vals in data.items():
            if isinstance(vals, dict):
                brief.setdefault(sec, {}).update(vals)
    return brief


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def is_grey(rgb, tol: float = 0.04) -> bool:
    return max(rgb) - min(rgb) <= tol


def int_to_rgb(c: int) -> tuple[float, float, float]:
    return ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255


class Report:
    def __init__(self):
        self.lines: list[str] = []
        self.counts: collections.Counter = collections.Counter()

    def add(self, where: str, rule: str, msg: str):
        self.lines.append(f"{where}: [{rule}] {msg}")
        self.counts[rule.split()[0]] += 1


def _pymupdf():
    try:
        import pymupdf  # type: ignore
        return pymupdf
    except ImportError:
        try:
            import fitz as pymupdf  # type: ignore  # older PyMuPDF
            return pymupdf
        except ImportError:
            sys.exit("design_audit: the PDF checks need PyMuPDF (pip install pymupdf)")


def text_spans(page, skip_scripts: bool = False):
    """Text spans of a page. With skip_scripts, leave out sub- and superscripts: spans at 45-75% of the
    largest size on the same line (TeX and matplotlib set scripts at 70% and 50% of the base size)."""
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            top = max((s["size"] for s in spans), default=0)
            for span in spans:
                if skip_scripts and 0.45 * top <= span["size"] <= 0.76 * top:
                    continue
                yield span


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def audit_figure(path: str, brief: dict, body_family: str, rep: Report, families_seen: dict):
    pm = _pymupdf()
    f, pal = brief["figures"], brief["palette"]
    doc = pm.open(path)
    page = doc[0]
    name = Path(path).name
    w_mm = page.rect.width / PT_PER_MM
    widths = f.get("widths_mm") or []
    if widths and min(abs(w_mm - w) for w in widths) > f["width_tolerance_mm"]:
        rep.add(name, "D1 figure-width", f"width {w_mm:.1f} mm is not one of the brief's widths {widths} mm")

    sizes, fams = set(), collections.Counter()
    for span in text_spans(page, skip_scripts=True):
        sizes.add(round(span["size"] * 2) / 2)
        fams[font_family(span["font"])] += len(span["text"])
    if not sizes:   # text converted to paths (or none): nothing more to check about text
        pass
    else:
        if len(sizes) > f["max_font_sizes"]:
            rep.add(name, "D3 font-sizes", f"{len(sizes)} text sizes {sorted(sizes)} pt; the brief allows "
                    f"{f['max_font_sizes']} (labels and ticks, annotations, panel letters)")
        small = [s for s in sizes if s < f["min_font_pt"] - 0.25]
        large = [s for s in sizes if s > f["max_font_pt"] + 0.25]
        if small:
            rep.add(name, "D3 font-sizes", f"text at {small} pt is below the minimum {f['min_font_pt']} pt")
        if large:
            rep.add(name, "D3 font-sizes", f"text at {large} pt is larger than the body text "
                    f"({f['max_font_pt']} pt): move the message to the caption")
        main = fams.most_common(1)[0][0]
        families_seen[name] = main
        target = body_family or brief["paper"].get("font_family", "")
        if target and main.lower() != target.lower():
            rep.add(name, "D2 figure-font", f"figure text is set in {main}, the paper in {target}: "
                    "use the paper's family (figstyle.use_journal('math') for Computer Modern)")
        others = [fam for fam in fams if fam != main]
        if others:
            rep.add(name, "D2 figure-font", f"several families in one figure: {main} and {', '.join(others)}")

    # D4 colours
    allowed = [hex_to_rgb(c) for c in pal.get("colors", [])]
    if allowed:
        found = collections.Counter()
        for d in page.get_drawings():
            for key in ("color", "fill"):
                c = d.get(key)
                if c is not None and len(c) >= 3:
                    found[tuple(round(x, 3) for x in c[:3])] += 1
        for span in text_spans(page):
            found[tuple(round(x, 3) for x in int_to_rgb(span["color"]))] += 1
        bad = []
        for c in found:
            if is_grey(c):
                continue
            if min(max(abs(a - b) for a, b in zip(c, ok)) for ok in allowed) > pal["tolerance"]:
                bad.append("#%02X%02X%02X" % tuple(int(round(x * 255)) for x in c))
        if bad:
            shown = ", ".join(sorted(bad)[:6]) + (" ..." if len(bad) > 6 else "")
            rep.add(name, "D4 off-palette", f"{len(bad)} colour(s) outside the paper's palette: {shown}")

    # D5 embedded bitmaps
    for img in page.get_images(full=True):
        xref, pw = img[0], img[2]
        for rect in page.get_image_rects(xref):
            if rect.width <= 0:
                continue
            dpi = pw / (rect.width / 72)
            if dpi < f["min_raster_dpi"]:
                rep.add(name, "D5 raster-dpi", f"bitmap printed at {dpi:.0f} dpi (< {f['min_raster_dpi']}): "
                        "save vector output, or rasterise only the dense layer at 600 dpi")
    doc.close()


# ---------------------------------------------------------------------------
# Paper PDF
# ---------------------------------------------------------------------------

def body_family_of(path: str) -> str:
    pm = _pymupdf()
    doc = pm.open(path)
    fams = collections.Counter()
    for page in doc:
        for span in text_spans(page):
            fams[font_family(span["font"])] += len(span["text"])
    doc.close()
    return fams.most_common(1)[0][0] if fams else ""


THEOREM_LINE = re.compile(r"^\s*(Main\s+)?(Theorem|THEOREM)\s+([0-9A-Z][0-9.]*)?")
FIG_REF = re.compile(r"\b(?:Figure|Fig\.|FIGURE)\s*(\d+)")
CAPTION = re.compile(r"^\s*(?:Figure|FIGURE|Fig\.)\s*(\d+)\s*[.:]")


def audit_paper(path: str, brief: dict, rep: Report):
    pm = _pymupdf()
    p = brief["paper"]
    doc = pm.open(path)
    name = Path(path).name
    for where, msg in emphasis_findings(emphasis_in_pdf(doc, float(p["body_size_pt"])), brief["emphasis"], "page"):
        rep.add(f"{name}:{where}", "D11 emphasis", msg)
    # D6 fonts
    seen = set()
    for pno, page in enumerate(doc, 1):
        for xref, ext, ftype, basefont, *_ in page.get_fonts(full=True):
            if basefont in seen:
                continue
            seen.add(basefont)
            if ftype == "Type3":
                rep.add(f"{name}:{pno}", "D6 fonts", f"Type 3 (bitmap) font {basefont}: use scalable fonts "
                        "(lmodern or cm-super; pdf.fonttype 42 in matplotlib)")
            elif ext == "n/a":
                rep.add(f"{name}:{pno}", "D6 fonts", f"font {basefont} is not embedded")
    # D8, D10 from the text, line by line
    first_theorem = None
    captions: dict[int, int] = {}
    first_mention: dict[int, int] = {}
    mention_order: list[int] = []
    for pno, page in enumerate(doc, 1):
        body = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(s["text"] for s in line["spans"])
                if first_theorem is None and THEOREM_LINE.match(text):
                    first_theorem = pno
                m = CAPTION.match(text)
                if m:
                    captions.setdefault(int(m.group(1)), pno)
                    body.append(text[m.end():])
                else:
                    body.append(text)
        joined = re.sub(r"-\n", "", "\n".join(body)).replace("\n", " ")   # undo hyphenation ("Fig-/ure 1")
        for r in FIG_REF.finditer(joined):
            k = int(r.group(1))
            if k not in first_mention:
                first_mention[k] = pno
                mention_order.append(k)
    if first_theorem is None:
        rep.add(name, "D8 late-result", "no line starting with 'Theorem' found: state the main result as a "
                "numbered theorem early in the paper")
    elif first_theorem > p["main_result_by_page"]:
        rep.add(f"{name}:{first_theorem}", "D8 late-result", f"first theorem on page {first_theorem}; the brief "
                f"asks for the main result by page {p['main_result_by_page']}")
    for k, cpage in sorted(captions.items()):
        if k not in first_mention:
            rep.add(f"{name}:{cpage}", "D10 figure-far", f"Figure {k} is never mentioned in the text")
            continue
        gap = cpage - first_mention[k]
        if gap > p["max_pages_figure_after_ref"]:
            rep.add(f"{name}:{cpage}", "D10 figure-far", f"Figure {k} is {gap} pages after its first mention "
                    f"(page {first_mention[k]})")
        elif gap < -1:
            rep.add(f"{name}:{cpage}", "D10 figure-far", f"Figure {k} appears {-gap} pages before it is mentioned")
    if mention_order != sorted(mention_order):
        rep.add(name, "D10 figure-far", f"figures are first mentioned in the order {mention_order}: number "
                "them in order of first mention")
    pages = len(doc)
    doc.close()
    return pages


# ---------------------------------------------------------------------------
# TeX source
# ---------------------------------------------------------------------------

ANCHOR_ENVS = ("equation", "align", "gather", "multline", "figure", "table", "theorem", "lemma", "proposition",
               "corollary", "definition", "example", "remark", "conjecture", "claim", "tikzpicture",
               "displaymath", "flalign", "maintheorem", "algorithm")
HEADING = re.compile(r"\\(section|subsection|subsubsection)\*?\s*[\[{]")


# ---------------------------------------------------------------------------
# Emphasis (D11): the body is black on white; boxes and colour are for a very few key statements
# ---------------------------------------------------------------------------

BOX_ENVS = {"tcolorbox", "mdframed", "framed", "shaded", "snugshade", "leftbar", "oframed", "tcbraster",
            "keybox", "highlightbox", "takeaway", "insight", "summarybox", "callout"}


def emphasis_in_tex(text: str) -> list[tuple[int, str, int]]:
    """(line, kind, words) for each box, highlight or coloured run in the body of a LaTeX source."""
    text = strip_comments(text)
    envs = set(BOX_ENVS)
    envs |= set(re.findall(r"\\(?:new|renew)tcolorbox\*?\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", text))
    envs |= set(re.findall(r"\\newmdenv\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", text))
    for name, body in re.findall(r"\\(?:re)?newenvironment\{([^}]+)\}(?:\[[^\]]*\])*\{([^}]*)\}", text):
        if re.search(r"tcolorbox|mdframed|framed|shaded|colorbox|fcolorbox", body):
            envs.add(name)
    start = text.find("\\begin{document}")
    body = text[start:] if start >= 0 else text
    offset = text[:max(start, 0)].count("\n")
    # drop figures, tables and TikZ pictures: colour there is the figure's business (D4)
    for env in ("figure", "figure*", "table", "table*", "tikzpicture", "algorithm"):
        body = re.sub(r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}",
                      lambda m: "\n" * m.group(0).count("\n"), body, flags=re.S)
    out = []

    def words(t):
        t = re.sub(r"\$[^$]*\$", " M ", t)
        t = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?", " ", t)
        return len(re.findall(r"[A-Za-z]{2,}|M", t))

    for env in envs:
        for m in re.finditer(r"\\begin\{" + re.escape(env) + r"\}(.*?)\\end\{" + re.escape(env) + r"\}", body, re.S):
            out.append((offset + body[:m.start()].count("\n") + 1, f"box ({env})", words(m.group(1))))
    for m in re.finditer(r"\\(f?colorbox|hl|highLight|boxed|fbox|ovalbox|shadowbox)\s*(\{[^}]*\}\s*){0,2}\{([^{}]*)\}", body):
        out.append((offset + body[:m.start()].count("\n") + 1, f"box (\\{m.group(1)})", words(m.group(3))))
    for m in re.finditer(r"\\pagecolor\b", body):
        out.append((offset + body[:m.start()].count("\n") + 1, "page colour (\\pagecolor)", 0))
    for m in re.finditer(r"\\textcolor\s*\{([^}]*)\}\s*\{([^{}]*)\}", body):
        if m.group(1).strip().lower() not in ("black", "pcink", "softink"):
            out.append((offset + body[:m.start()].count("\n") + 1, "coloured text", words(m.group(2))))
    for m in re.finditer(r"\{\s*\\color\s*\{([^}]*)\}([^{}]*)\}", body):
        if m.group(1).strip().lower() not in ("black", "pcink", "softink"):
            out.append((offset + body[:m.start()].count("\n") + 1, "coloured text", words(m.group(2))))
    return sorted(out)


def emphasis_in_pdf(doc, body_pt: float) -> list[tuple[int, str, int]]:
    """(page, kind, words): tinted fills >= 40 % text width holding >= 15 body words (overlaps count
    once), and coloured runs of >= 4 words on lines >= 45 % text width (skips links and figure labels)."""
    pm = _pymupdf()
    out = []
    for pno, page in enumerate(doc, 1):
        spans = [s for s in text_spans(page, skip_scripts=True) if s["size"] >= body_pt - 1.2]
        if not spans:
            continue
        xs = [s["bbox"][0] for s in spans] + [s["bbox"][2] for s in spans]
        text_w = (max(xs) - min(xs)) or 1.0
        counted = []
        for d in page.get_drawings():
            fill = d.get("fill")
            if not fill or d.get("fill_opacity", 1) == 0 or min(fill) > 0.97:   # no fill, or white
                continue
            r = d["rect"]
            if r.width < 0.4 * text_w or r.height < 2.2 * body_pt:
                continue
            if any((r & c).get_area() > 0.8 * min(r.get_area(), c.get_area()) for c in counted):
                continue
            n = sum(len(s["text"].split()) for s in spans if r.contains(pm.Rect(*s["bbox"])))
            if n >= 15:
                counted.append(r)
                out.append((pno, "tinted box", n))
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                lx0, _, lx1, _ = line["bbox"]
                if lx1 - lx0 < 0.45 * text_w:          # short lines: figure labels, captions' ends, headings
                    continue
                run = 0
                for sp in line["spans"] + [None]:
                    coloured = (sp is not None and sp["size"] >= body_pt - 1.2
                                and not is_grey(int_to_rgb(sp.get("color", 0)), 0.08))
                    if coloured:
                        run += len(sp["text"].split())
                    elif sp is None or sp["text"].strip():
                        if run >= 4:
                            out.append((pno, "coloured text", run))
                        run = 0
    return out


def emphasis_findings(items, limits, unit: str = "line") -> list[tuple[str, str]]:
    """Turn emphasis items into (where, message) findings against the limits."""
    boxes = [i for i in items if i[1] != "coloured text"]
    colored = sum(i[2] for i in items if i[1] == "coloured text")
    out = []
    if len(boxes) > limits["max_boxes"]:
        where = ", ".join(dict.fromkeys(str(i[0]) for i in boxes[:12]))
        out.append((where, f"{len(boxes)} boxed or shaded passages ({unit} {where}); the brief allows "
                           f"{limits['max_boxes']}: keep the body black on white and box only the one or two "
                           "statements a reader must not miss"))
    for i in boxes:
        if i[2] > limits["max_box_words"]:
            out.append((str(i[0]), f"{i[1]} holds {i[2]} words (> {limits['max_box_words']}): a box is for one "
                                   "statement, not a passage; take the paragraphs out of it"))
    if colored > limits["max_colored_words"]:
        cap = limits["max_colored_words"]
        out.append(("body", f"{colored} words of coloured body text{f' (> {cap})' if cap else ''}: set the "
                            "text in black; use italics or the sentence's position for emphasis"))
    return out


def strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def audit_tex(path: str, brief: dict, rep: Report):
    p, f = brief["paper"], brief["figures"]
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = strip_comments(raw).split("\n")
    name = Path(path).name
    for where, msg in emphasis_findings(emphasis_in_tex(raw), brief["emphasis"]):
        rep.add(f"{name}:{where}", "D11 emphasis", msg)
    start = next((i for i, l in enumerate(lines) if "\\begin{document}" in l), 0)
    end = next((i for i, l in enumerate(lines) if "\\end{document}" in l), len(lines))

    # D1b scaled includes
    if f.get("included_at_natural_size", True):
        for i, l in enumerate(lines, 1):
            m = re.search(r"\\includegraphics\s*\[([^\]]*)\]", l)
            if m and re.search(r"\b(width|height|scale)\s*=", m.group(1)):
                rep.add(f"{name}:{i}", "D1b scaled-include", "figure is rescaled by LaTeX, so its fonts and line "
                        "widths no longer match the design; draw it at its printed width and include it as is")

    # D9 heading depth and lone subsections
    depth_of = {"section": 1, "subsection": 2, "subsubsection": 3}
    subs_in_section: list[list] = []
    for i, l in enumerate(lines[start:end], start + 1):
        for m in HEADING.finditer(l):
            kind = m.group(1)
            if depth_of[kind] > p["max_heading_depth"]:
                rep.add(f"{name}:{i}", "D9 heading-depth", f"\\{kind} is deeper than the brief allows "
                        f"({p['max_heading_depth']}); use a run-in \\paragraph or named proof steps")
            if kind == "section":
                subs_in_section.append([i, 0])
            elif kind == "subsection" and subs_in_section:
                subs_in_section[-1][1] += 1
    for ln, n in subs_in_section:
        if n == 1:
            rep.add(f"{name}:{ln}", "D9 heading-depth", "section with exactly one subsection: drop the subsection "
                    "heading or split the section into two subsections")

    # D7 grey stretches
    in_anchor, words, run_start = 0, 0, None
    in_display_bracket = False
    for i, l in enumerate(lines[start + 1:end], start + 2):
        s = l.strip()
        opens = re.findall(r"\\begin\{(\w+)\*?\}", s)
        closes = re.findall(r"\\end\{(\w+)\*?\}", s)
        is_anchor_line = bool(HEADING.search(s)) or any(e.rstrip("*") in ANCHOR_ENVS for e in opens) \
            or "\\[" in s or "$$" in s or "\\includegraphics" in s
        for e in opens:
            if e in ANCHOR_ENVS:
                in_anchor += 1
        if "\\[" in s and "\\]" not in s:
            in_display_bracket = True
        if is_anchor_line or in_anchor or in_display_bracket:
            if words > p["max_words_between_anchors"]:
                rep.add(f"{name}:{run_start}", "D7 grey-stretch", f"{words} words of prose (lines {run_start}-{i - 1}) "
                        f"with no display, statement or figure; the brief allows {p['max_words_between_anchors']}")
            words, run_start = 0, None
        else:
            txt = re.sub(r"\$[^$]*\$", " X ", s)
            txt = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", txt)
            n = len(re.findall(r"[A-Za-z][A-Za-z'-]*", txt))
            if n:
                if run_start is None:
                    run_start = i
                words += n
        for e in closes:
            if e in ANCHOR_ENVS and in_anchor:
                in_anchor -= 1
        if "\\]" in s:
            in_display_bracket = False
    if words > p["max_words_between_anchors"]:
        rep.add(f"{name}:{run_start}", "D7 grey-stretch", f"{words} words of prose at the end with no anchor")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brief", help="design.toml (defaults are used for anything it leaves out)")
    ap.add_argument("--paper", help="compiled paper PDF")
    ap.add_argument("--tex", help="main .tex file")
    ap.add_argument("--figures", nargs="*", default=[], help="figure PDFs")
    ap.add_argument("--summary", action="store_true", help="print only the per-rule counts")
    a = ap.parse_args(argv)
    if not (a.paper or a.tex or a.figures):
        ap.error("give at least one of --paper, --tex, --figures")
    brief = load_brief(a.brief)
    rep = Report()
    body_family = body_family_of(a.paper) if a.paper else brief["paper"].get("font_family", "")
    families_seen: dict = {}
    for fig in a.figures:
        audit_figure(fig, brief, body_family, rep, families_seen)
    if len(set(families_seen.values())) > 1:
        rep.add("figures", "D2 figure-font", "figures use different families: " +
                ", ".join(f"{k}={v}" for k, v in sorted(families_seen.items())))
    if a.paper:
        audit_paper(a.paper, brief, rep)
    if a.tex:
        audit_tex(a.tex, brief, rep)
    if not a.summary:
        for line in rep.lines:
            print(line)
    total = sum(rep.counts.values())
    order = ["D1", "D1b", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11"]
    print("design_audit: " + (", ".join(f"{k} {rep.counts[k]}" for k in order if rep.counts[k]) or "clean")
          + f" (total {total})")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
