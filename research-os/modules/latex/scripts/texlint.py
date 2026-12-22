#!/usr/bin/env python3
r"""texlint.py: flag common typographic slips in a LaTeX manuscript.

    python texlint.py paper.tex [more.tex ...]
    python texlint.py --layout paper.tex        # also check page layout (see below)
    python texlint.py --layout-only paper.tex   # layout checks only

Prints file:line: [rule] message. Exit code 1 if anything was found.

Layout checks (rules in <this skill>/modules/paper/references/writing/layout.md):
  long-paragraph     prose paragraph over --max-words words (default 150; inline maths counts as one word)
  display-run        more than 3 displayed equations in a row with fewer than 8 words of prose between them
  long-display       one display with more than 5 lines (split it and explain the steps in prose)
  no-lead-in         theorem-like statement with no prose sentence (>= 8 words) just before it
  proof-opening      proof whose first content is a display, not a sentence giving the strategy
  proof-steps        proof over 300 words with no named steps (Step 1 ..., \paragraph, enumerate)
  short-caption      figure caption under 25 words or under 2 sentences
  unreferenced-fig   figure without \label, or whose label is never referenced
It is a heuristic checker: read each hit, do not fix blindly.
Comments (% ...) are ignored; verbatim-like environments are not parsed.
"""
import re
import sys

RULES = [
    ("dollar-display", r"\$\$", "use \\[ ... \\] or equation, not $$ ... $$"),
    ("eqnarray", r"\\begin\{eqnarray\*?\}", "eqnarray has bad spacing: use align / aligned"),
    ("ref-space", r"(?<![~(\[{])\s\\(eq)?ref\{", "put a non-breaking space before \\ref: Fig.~\\ref{...}"),
    ("cite-space", r"\w\s\\cite[pt]?\{", "use a non-breaking space before \\cite: Smith~\\cite{...}"),
    ("straight-quotes", r'(?<![\\])"\w', 'use ``...\'\' (or \\enquote) instead of straight quotes'),
    ("percent-space", r"\d\s?\\%", "write numbers with units via siunitx: \\qty{10}{\\percent} or \\SI"),
    ("unit-space", r"\d(K|mK|nm|mm|cm|um|ms|ns|eV|meV|keV|GHz|MHz|kHz|Hz|mol|mM|nM|g|kg|mg|min|h|s)\b",
     "number and unit need a thin space: \\qty{5}{\\nano\\metre} or 5\\,nm"),
    ("italic-mu", r"\$\\mu\s?m\$|\$\\mu\$\s?m\b", "micro sign must be upright: \\unit{\\micro\\metre}"),
    ("italic-function", r"(?<![\\a-zA-Z])(sin|cos|tan|exp|log|ln|det|dim|rank|max|min|lim|sup|inf|tr)\s*\(",
     "inside maths, use \\sin, \\log, \\operatorname{rank} or \\DeclareMathOperator (check this is maths)"),
    ("old-font-cmd", r"\\(bf|it|rm|sf|tt|sc)\b(?!\w)", "\\bf, \\it ... are obsolete: use \\textbf{} / \\emph{} / \\mathbf{}"),
    ("here-float", r"\\begin\{(figure|table)\}\[h!?\]", "[h] forces bad float placement: use [tbp] or omit"),
    ("spaced-emdash", r"\s---\s", "English em-dash takes no spaces (or use spaced en-dash --)"),
    ("double-space-period", r"\.\s{2,}[A-Z]", "double space after full stop (harmless in TeX, but check source hygiene)"),
    ("etal", r"et al\.\s?(?!~)\\cite", "write et~al.~\\cite{...}"),
    ("left-right", r"\\left[\(\[]", "\\left...\\right is often too large: consider \\bigl/\\Bigl (check visually)"),
    ("ldots-comma", r",\s+\.\.\.\s*,", "use \\dots (or \\ldots) not three full stops"),
    ("e-notation", r"\d[eE][-+]?\d", "scientific notation: \\num{1e-5} -> 1 x 10^-5, not 1e-5 in text (ignore inside code)"),
]

COMPILED = [(n, re.compile(p), m) for n, p, m in RULES]
# Rules about prose only: skipped in the preamble, in drawing code and inside [options] / key=value.
PROSE_ONLY = {"unit-space", "e-notation", "straight-quotes", "percent-space", "italic-function"}
CODE_LINE = re.compile(r"^\s*\\(draw|node|path|fill|filldraw|tikzset|pgfplotsset|addplot|definecolor|"
                       r"usepackage|documentclass|setlength|sisetup|coordinate|clip|foreach|newcommand|renewcommand)\b")


def prose(line: str) -> str:
    line = re.sub(r"\[[^\]]*\]", " ", line)            # [options]
    line = re.sub(r"[\w.-]+\s*=\s*[^,\]}\s]*", " ", line)  # key=value
    line = re.sub(r"\{[0-9A-Fa-f]{6}\}", " ", line)     # hex colours
    line = re.sub(r"\{-?[\d.]+(pt|mm|cm|em|ex|in|bp)\}", " ", line)  # lengths: \hspace{4mm}, {8.6cm}
    return line
SKIP_ENVS = re.compile(r"\\begin\{(verbatim|lstlisting|minted|comment)\}")
END_SKIP = re.compile(r"\\end\{(verbatim|lstlisting|minted|comment)\}")


def strip_comment(line: str) -> str:
    out, i = [], 0
    while i < len(line):
        if line[i] == "\\" and i + 1 < len(line):
            out.append(line[i:i + 2]); i += 2; continue
        if line[i] == "%":
            break
        out.append(line[i]); i += 1
    return "".join(out)


def lint(path: str) -> int:
    hits = 0
    skipping = False
    in_body = False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for no, raw in enumerate(fh, 1):
            if skipping:
                if END_SKIP.search(raw):
                    skipping = False
                continue
            if SKIP_ENVS.search(raw):
                skipping = True
                continue
            line = strip_comment(raw.rstrip("\n"))
            if "\\begin{document}" in line:
                in_body = True
            text = prose(line)
            is_code = bool(CODE_LINE.match(line))
            for name, rx, msg in COMPILED:
                if name in PROSE_ONLY and (is_code or not in_body):
                    continue
                if rx.search(text if name in PROSE_ONLY else line):
                    print(f"{path}:{no}: [{name}] {msg}")
                    hits += 1
    return hits


DISPLAY_ENVS = r"(equation|align|gather|multline|flalign|alignat|eqnarray)\*?"
THM_ENVS = r"(theorem|lemma|proposition|corollary|claim|conjecture|thm|lem|prop|cor)\*?"
SECTION = re.compile(r"\\(part|chapter|section|subsection|subsubsection)\*?\s*[\[{]")
INLINE_MATH = re.compile(r"\$[^$]*\$|\\\(.*?\\\)")
STEP_MARK = re.compile(r"\b(Step|Case|Claim)\s*[0-9IVX]|\\paragraph|\\begin\{(enumerate|itemize)\}|\\textit\{Step|\\emph\{Step")


def words(text: str) -> int:
    text = INLINE_MATH.sub(" M ", text)
    text = re.sub(r"\\[a-zA-Z@]+\*?(\[[^\]]*\])?", " ", text)   # drop commands, keep their {arguments}
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*|M", text))


def body_lines(path: str):
    """(line number, comment-free text) for the document body, verbatim-like environments removed."""
    out, skipping, in_body = [], False, False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for no, raw in enumerate(fh, 1):
            if skipping:
                skipping = not END_SKIP.search(raw); continue
            if SKIP_ENVS.search(raw):
                skipping = True; continue
            line = strip_comment(raw.rstrip("\n"))
            if "\\begin{document}" in line:
                in_body = True; continue
            if "\\end{document}" in line:
                break
            if in_body:
                out.append((no, line))
    if not in_body:       # an \input-ed chapter file: treat everything as body
        out = []
        with open(path, encoding="utf-8", errors="replace") as fh:
            out = [(no, strip_comment(r.rstrip("\n"))) for no, r in enumerate(fh, 1)]
    return out


def blocks(lines):
    """Split the body into blocks: ('prose', line, text), ('display', line, text),
    ('thm', line, env), ('proof', line, text), ('figure', line, text), ('section', line, '')."""
    res, i, n = [], 0, len(lines)
    para, pstart = [], None

    def flush():
        nonlocal para, pstart
        if para and "".join(para).strip():
            res.append(("prose", pstart, " ".join(para)))
        para, pstart = [], None

    def grab(end_rx, i):
        start, buf = lines[i][0], []
        while i < n:
            buf.append(lines[i][1])
            if end_rx.search(lines[i][1]) and (len(buf) > 1 or end_rx.search(lines[i][1].split("}", 1)[-1])):
                return start, "\n".join(buf), i + 1
            i += 1
        return start, "\n".join(buf), i

    while i < n:
        no, line = lines[i]
        st = line.strip()
        m_disp = re.search(r"\\begin\{" + DISPLAY_ENVS + r"\}", st) or (st.startswith("\\[") and "kind_bracket")
        if not st:
            flush(); i += 1; continue
        if SECTION.search(st):
            flush(); res.append(("section", no, "")); i += 1; continue
        if m_disp:
            flush()
            if m_disp == "kind_bracket":
                start, text, i = grab(re.compile(r"\\\]"), i)
            else:
                env = m_disp.group(0)[len("\\begin{"):-1]
                start, text, i = grab(re.compile(r"\\end\{" + re.escape(env) + r"\}"), i)
            res.append(("display", start, text)); continue
        m_thm = re.match(r"\\begin\{" + THM_ENVS + r"\}", st)
        if m_thm:
            flush(); env = m_thm.group(1)
            start, text, i = grab(re.compile(r"\\end\{" + env + r"\*?\}"), i)
            res.append(("thm", start, text)); continue
        if re.match(r"\\begin\{proof\}", st):
            flush(); start, text, i = grab(re.compile(r"\\end\{proof\}"), i)
            res.append(("proof", start, text)); continue
        if re.match(r"\\begin\{figure\*?\}", st):
            flush(); start, text, i = grab(re.compile(r"\\end\{figure\*?\}"), i)
            res.append(("figure", start, text)); continue
        if pstart is None:
            pstart = no
        para.append(line); i += 1
    flush()
    return res


def caption_text(fig: str) -> str:
    m = re.search(r"\\caption(\[[^\]]*\])?\{", fig)
    if not m:
        return ""
    depth, j, out = 1, m.end(), []
    while j < len(fig) and depth:
        c = fig[j]
        depth += (c == "{") - (c == "}")
        if depth:
            out.append(c)
        j += 1
    return "".join(out)


def layout(path: str, max_words: int = 150) -> int:
    lines = body_lines(path)
    full = "\n".join(t for _, t in lines)
    refs = set(re.findall(r"\\(?:c|C|auto|eq|page)?ref\{([^}]*)\}", full))
    refs = {r.strip() for group in refs for r in group.split(",")}
    bl = blocks(lines)
    hits = 0

    def hit(no, rule, msg):
        nonlocal hits
        print(f"{path}:{no}: [{rule}] {msg}"); hits += 1

    run, run_start = 0, None
    for k, (kind, no, text) in enumerate(bl):
        if kind == "prose":
            w = words(text)
            if w > max_words:
                hit(no, "long-paragraph", f"{w} words: one claim per paragraph; split where a second claim, case or step begins")
            if w >= 8:
                run = 0
        elif kind == "display":
            run = run + 1 if run else 1
            run_start = no if run == 1 else run_start
            if run == 4:
                hit(run_start, "display-run", "more than 3 displays in a row: say in words what each step does and why it holds")
            if text.count("\\\\") + 1 > 5:
                hit(no, "long-display", f"{text.count(chr(92)*2) + 1} lines in one display: split at a natural step and explain it in prose")
        else:
            run = 0
        if kind == "thm":
            prev = bl[k - 1] if k else None
            if not prev or prev[0] != "prose" or words(prev[2]) < 8:
                hit(no, "no-lead-in", "no sentence before this statement: say why it is needed or where it came from (exposition.md)")
        if kind == "proof":
            inner = re.sub(r"\\begin\{proof\}(\[[^\]]*\])?", "", text, count=1).strip()
            if re.match(r"(\\\[|\\begin\{" + DISPLAY_ENVS + r"\})", inner):
                hit(no, "proof-opening", "proof opens with a display: start with one sentence giving the strategy")
            if words(inner) > 300 and not STEP_MARK.search(inner):
                hit(no, "proof-steps", f"{words(inner)}-word proof with no named steps: split into Step 1 (...), Step 2 (...)")
        if kind == "figure":
            cap = caption_text(text)
            sentences = len(re.findall(r"[.!?](\s|$)", INLINE_MATH.sub("M", cap)))
            if words(cap) < 25 or sentences < 2:
                hit(no, "short-caption", f"caption has {words(cap)} words / {sentences} sentence(s): "
                    "say what is shown, what to notice, and define every symbol (>= 2 sentences)")
            labels = re.findall(r"\\label\{([^}]*)\}", text)
            if not labels:
                hit(no, "unreferenced-fig", "figure has no \\label, so the text cannot point to it")
            elif not any(l in refs for l in labels):
                hit(no, "unreferenced-fig", f"figure {labels[0]} is never referenced in the text")
    return hits


if __name__ == "__main__":
    args = sys.argv[1:]
    do_layout = "--layout" in args or "--layout-only" in args
    only_layout = "--layout-only" in args
    max_words = 150
    if "--max-words" in args:
        k = args.index("--max-words"); max_words = int(args[k + 1]); del args[k:k + 2]
    files = [a for a in args if not a.startswith("--")]
    if not files or "-h" in args or "--help" in args:
        print(__doc__); sys.exit(2)
    total = 0
    for p in files:
        if not only_layout:
            total += lint(p)
        if do_layout:
            total += layout(p, max_words)
    print(f"{total} possible issue(s)." if total else "clean")
    sys.exit(1 if total else 0)
