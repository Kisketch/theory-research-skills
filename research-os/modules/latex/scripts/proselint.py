#!/usr/bin/env python3
r"""proselint.py: check the language of a LaTeX manuscript against <this skill>/modules/paper/references/writing/language.md.

    python proselint.py paper.tex [more.tex ...]
    python proselint.py --stats paper.tex          # only the summary numbers
    python proselint.py --max-sentence 40 paper.tex

Prints file:line: [Lnn rule] message, then a summary (words, sentences, mean and longest sentence, the rates
that language.md limits) and exits 1 if any rule was hit or any rate is over its limit.

Rules (each is explained, with Before -> After, in language.md):
  L1  stock-phrase      padding words and phrases ("delve", "pivotal", "it is worth noting", "plays a crucial
                        role", ...). A writing-quality check, not a way to hide AI use: declare AI help
                        as the venue requires (package_check.py K9)
  L2  hidden-gap        "clearly", "obviously", "trivially", "it is easy to see": say why instead
  L3  symbol-start      a sentence that starts with a formula or a symbol
  L4  touching-formulas two formulas separated only by a comma or space ("for $x>0$, $f(x)>0$")
  L5  logic-in-prose    \forall, \exists, \implies, \iff, \Rightarrow, \therefore inside running text
  L6  that-filler       "we have that", "we get that", "we obtain that", "it holds that"
  L7  bare-this         a sentence that starts with "This is / This shows / This implies ..." with no noun
  L8  long-sentence     more than --max-sentence words (default 40; a formula counts as one word)
  L9  intensifier       very, extremely, highly, significantly, dramatically, substantially, quite, rather
  L10 self-praise       novel, groundbreaking, remarkable, elegant, powerful, unprecedented, first-ever
  L11 informal          contractions (don't, it's), "a lot of", "huge", "iff"
  L12 same-opener       three or more sentences in a row that start with the same word
  L13 uncited-known     "it is well known that" / "it has been shown that" with no \cite in the sentence
  L14 future-self       "we will show", "will be proved": say "we show", "is proved in Section 3"
  L15 wordy             "in order to", "due to the fact that", "a number of", "is able to", ...
Rates (summary; over the limit counts as a hit):
  connective openers    Moreover / Furthermore / Additionally / Thus / Hence ... at most 15% of sentences
  em-dashes             at most 3 per 1000 words
  "Note that"           at most 2 per 1000 words
  stock phrases (L1)    0 allowed
It is a heuristic checker: read each hit; a few are false alarms (say so in a % comment and move on).
"""
from __future__ import annotations

import re
import sys

STOCK = [
    r"delve[sd]?", r"delving", r"showcas(e|es|ed|ing)", r"underscor(e|es|ed|ing)", r"pivotal", r"intricate",
    r"intricacies", r"meticulous(ly)?", r"seamless(ly)?", r"leverag(e|es|ed|ing)", r"harness(es|ed|ing)?",
    r"tapestry", r"realm", r"multifaceted", r"noteworthy", r"commendable", r"paramount", r"holistic",
    r"synerg(y|ies|istic)", r"a testament to", r"shed(s)? (new )?light on", r"pave(s|d)? the way",
    r"plays? an? (crucial|pivotal|key|vital|important) role", r"it is (important|worth|crucial) (to note|noting)",
    r"it should be noted that", r"in the (realm|landscape|context) of", r"the landscape of",
    r"in conclusion", r"to summari[sz]e", r"in summary", r"navigat(e|es|ing) the", r"embark(s|ed|ing)? on",
    r"unlock(s|ed|ing)? the", r"stands? as", r"serves? as a (cornerstone|foundation)", r"crucial(ly)?",
    r"vital", r"comprehensive", r"robust(ly)? (framework|understanding|foundation)", r"deep(er)? understanding",
    r"a wide (range|array|variety) of", r"in today's", r"ever-(growing|increasing|evolving)",
]
HIDDEN_GAP = [r"clearly", r"obviously", r"trivially", r"evidently", r"it is (easy|straightforward|routine|"
              r"elementary|not hard|not difficult) to (see|check|verify|show)", r"one (easily|readily) (sees|checks)",
              r"of course", r"needless to say"]
INTENSIFIER = [r"very", r"extremely", r"highly", r"significantly", r"dramatically", r"substantially", r"quite",
               r"rather", r"remarkably", r"incredibly", r"truly", r"indeed"]
SELF_PRAISE = [r"novel", r"groundbreaking", r"ground-breaking", r"remarkable", r"elegant(ly)?", r"powerful",
               r"unprecedented", r"first[- ]ever", r"state-of-the-art", r"cutting-edge", r"revolutionary"]
INFORMAL = [r"\w+n't", r"it's", r"that's", r"let's", r"we're", r"a lot of", r"lots of", r"huge", r"iff",
            r"basically", r"actually", r"kind of", r"sort of"]
WORDY = {
    r"in order to": "to", r"due to the fact that": "because", r"a number of": "several (or the number)",
    r"is able to": "can", r"are able to": "can", r"in the case (that|where)": "if / when",
    r"with respect to the fact that": "because", r"at this point in time": "now",
    r"has the ability to": "can", r"for the purpose of": "to / for", r"in spite of the fact that": "although",
    r"it is possible that": "may", r"the fact that": "that (or rewrite)", r"on the other hand": "(often deletable)",
}
CONNECTIVES = {"moreover", "furthermore", "additionally", "thus", "hence", "therefore", "consequently",
               "however", "also", "besides", "indeed", "notably", "importantly", "subsequently", "overall"}
THEOREM_ENVS = r"theorem|lemma|proposition|corollary|definition|remark|example|conjecture|claim|proof|" \
               r"thm|lem|prop|cor|defn|rem|abstract"
DISPLAY_ENVS = r"equation|align|gather|multline|flalign|alignat|eqnarray|displaymath|math"
SKIP_ENVS = r"verbatim|lstlisting|minted|comment|tikzpicture|tikzcd|tabular|tabularx|tabu|pgfpicture|algorithmic|" \
            r"thebibliography"
ABBREV = re.compile(r"\b(e\.g|i\.e|et al|cf|resp|vs|Fig|Figs|Eq|Eqs|Thm|Lem|Prop|Cor|Sec|Secs|Ref|Refs|Ch|"
                    r"No|Def|Rem|approx|ca|etc|resp|viz|Dr|Prof|St|Jr|Sr|Mr|Ms|Mrs|[A-Z])\.")

def words_re(items):
    return re.compile(r"(?<![\w-])(" + "|".join(items) + r")(?![\w-])", re.I)

STOCK_RX, GAP_RX, INT_RX, PRAISE_RX, INFORMAL_RX = map(words_re, (STOCK, HIDDEN_GAP, INTENSIFIER, SELF_PRAISE,
                                                                   INFORMAL))
WORDY_RX = words_re(list(WORDY))


# ------------------------------------------------------------------ masking

def keep_lines(span: str, fill: str = " ") -> str:
    """Replacement for SPAN that keeps its line breaks, so line numbers stay right."""
    return fill + "\n" * span.count("\n") if fill else "\n" * span.count("\n")


def strip_comments(src: str) -> str:
    out = []
    for line in src.split("\n"):
        i, cut = 0, len(line)
        while i < len(line):
            if line[i] == "\\":
                i += 2; continue
            if line[i] == "%":
                cut = i; break
            i += 1
        out.append(line[:cut])
    return "\n".join(out)


def body_of(src: str) -> tuple[str, int]:
    """The document body with comments removed, and the number of lines before it."""
    src = strip_comments(src)
    m = re.search(r"\\begin\{document\}", src)
    if not m:
        return src, 0
    start = m.end()
    end = src.find("\\end{document}")
    return src[start:end if end > 0 else len(src)], src[:start].count("\n")


def mask(text: str) -> str:
    """Prose with displays replaced by ' MATH ', inline maths kept as $...$, commands simplified."""
    text = re.sub(rf"\\begin\{{({SKIP_ENVS})\*?\}}.*?\\end\{{\1\*?\}}", lambda m: keep_lines(m.group(0)), text,
                  flags=re.S)
    text = re.sub(rf"\\begin\{{({DISPLAY_ENVS})\*?\}}.*?\\end\{{\1\*?\}}", lambda m: keep_lines(m.group(0), " MATH "),
                  text, flags=re.S)
    text = re.sub(r"\\\[.*?\\\]", lambda m: keep_lines(m.group(0), " MATH "), text, flags=re.S)
    text = re.sub(r"\$\$.*?\$\$", lambda m: keep_lines(m.group(0), " MATH "), text, flags=re.S)
    text = re.sub(r"\\\((.*?)\\\)", lambda m: "$" + m.group(1) + "$", text, flags=re.S)
    # headings and captions end a sentence of their own
    text = re.sub(r"\\(part|chapter|section|subsection|subsubsection|paragraph)\*?\s*(\[[^\]]*\])?\{([^{}]*)\}",
                  lambda m: " " + m.group(3) + ". ", text)
    text = re.sub(r"\\(begin|end)\{[^}]*\}(\[[^\]]*\])?", ". ", text)
    text = re.sub(r"\\(label|includegraphics|bibliography|bibliographystyle|usepackage|input|include|hspace|"
                  r"vspace|centering|item)\*?(\[[^\]]*\])?(\{[^{}]*\})?", " ", text)
    text = re.sub(r"\\(cite[pt]?|citet|citep|autocite|parencite|textcite)\*?(\[[^\]]*\])*\{[^{}]*\}", " CITE ", text)
    text = re.sub(r"\\(c|C|auto|eq|page|name)?ref\*?\{[^{}]*\}", "1", text)
    text = re.sub(r"\\(emph|textbf|textit|textsc|textrm|textsf|texttt|mbox|text|caption|footnote|thanks|title|"
                  r"enquote|underline)\*?(\[[^\]]*\])?\{", " ", text)
    text = re.sub(r"\\(maketitle|noindent|medskip|bigskip|smallskip|newpage|clearpage|par|qed|qedhere)\b", " ", text)
    text = text.replace("~", " ").replace("\\,", " ").replace("\\ ", " ")
    text = re.sub(r"(?<!\\)[{}]", "", text)
    text = text.replace("``", '"').replace("''", '"')
    return text


def sentences(text: str):
    """(start offset, sentence) pairs. Inline maths and abbreviations do not end a sentence."""
    protected = INLINE.sub(lambda m: m.group(0).replace(".", "\x00"), text)
    protected = ABBREV.sub(lambda m: m.group(0)[:-1] + "\x00", protected)
    out, start = [], 0
    for m in re.finditer(r"[.!?](?=\s|$)|\n\s*\n", protected):
        s = protected[start:m.end()]
        if s.strip(" .\n\t"):
            lead = len(s) - len(s.lstrip())
            out.append((start + lead, s.strip().replace("\x00", ".")))
        start = m.end()
    tail = protected[start:]
    if tail.strip(" .\n\t"):
        out.append((start + len(tail) - len(tail.lstrip()), tail.strip().replace("\x00", ".")))
    return out


INLINE = re.compile(r"\$[^$]+\$")


def count_words(s: str) -> int:
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*|MATH|\$[^$]+\$|\d+", s))


# ------------------------------------------------------------------ checks

def check(path: str, max_sentence: int = 40, quiet: bool = False):
    raw = open(path, encoding="utf-8", errors="replace").read()
    body, offset_lines = body_of(raw)
    text = mask(body)
    hits = []

    def line_of(pos):
        return offset_lines + text.count("\n", 0, pos) + 1

    def hit(pos, code, msg):
        hits.append((line_of(pos), code, msg))

    sents = sentences(text)
    total_words, lengths, openers, connective = 0, [], [], 0
    for pos, s in sents:
        flat = " ".join(s.split())
        prose_only = INLINE.sub(" M ", flat)
        n = count_words(flat)
        if n < 2 or flat in ("MATH.", "MATH"):
            continue
        total_words += n
        lengths.append(n)
        first = re.match(r"[\"(]*([A-Za-z]+)", prose_only)
        opener = first.group(1).lower() if first else ""
        openers.append((pos, opener))
        if opener in CONNECTIVES:
            connective += 1
        for rx, code, label in ((STOCK_RX, "L1 stock-phrase", "stock phrase"),
                                (GAP_RX, "L2 hidden-gap", "hides a step"),
                                (INT_RX, "L9 intensifier", "empty intensifier"),
                                (PRAISE_RX, "L10 self-praise", "self-praise"),
                                (INFORMAL_RX, "L11 informal", "informal")):
            for m in rx.finditer(prose_only):
                word = m.group(0)
                if code.startswith("L9") and word.lower() == "significantly" and re.search(r"\bp\s*[<=]", flat):
                    continue
                if code.startswith("L11") and word.lower() == "iff":
                    hit(pos, code, "write 'if and only if' in prose")
                    continue
                advice = {"L1": "say the specific thing, or delete", "L2": "give the reason in a clause, or cite",
                          "L9": "give the number or delete", "L10": "let the reader judge; state the result",
                          "L11": "use the formal form"}[code[:3].strip()]
                hit(pos, code, f"{label} '{word}': {advice}")
        if re.match(r"\$|MATH", flat):
            hit(pos, "L3 symbol-start", "sentence starts with a formula: start with a word ('The map $f$ ...')")
        for m in re.finditer(r"\$[^$]+\$\s*,?\s*\$[^$]*(=|<|>|\\in|\\le|\\ge|\\subset|\\to|\\ne)[^$]*\$", flat):
            hit(pos, "L4 touching-formulas",
                f"formulas separated only by punctuation ({m.group(0)[:40]}): put a word between them")
        for m in INLINE.finditer(flat):
            sym = re.search(r"\\(forall|exists|nexists|implies|iff|Rightarrow|Longrightarrow|therefore|because|"
                            r"Leftrightarrow)\b", m.group(0))
            if sym:
                hit(pos, "L5 logic-in-prose", f"\\{sym.group(1)} in running text: write it in words "
                    "('for every', 'there is', 'implies')")
        if re.search(r"\b(we|one) (have|has|get|gets|obtain|obtains|see|sees|find|finds) that\b|\bit holds that\b",
                     prose_only, re.I):
            hit(pos, "L6 that-filler", "drop the filler: 'we have that $x>0$' -> 'then $x>0$' / 'so $x>0$'")
        if re.match(r"(This|These|That|It)\s+(is|are|was|shows?|implies|implied|means|gives|yields|follows|"
                    r"proves?|completes|concludes|establishes)\b", prose_only):
            hit(pos, "L7 bare-this", "name what 'this' refers to: 'This bound shows ...'")
        if n > max_sentence:
            hit(pos, "L8 long-sentence", f"{n} words (limit {max_sentence}): split it")
        if re.search(r"\b(it(?: i|')s (well[- ])?known|it has been (shown|proved|proven|established)|"
                     r"(as is|is) well[- ]known|a (well[- ]known|classical) (result|fact|theorem))\b", prose_only, re.I) \
                and "CITE" not in flat:
            hit(pos, "L13 uncited-known", "'well known' with no citation: cite a source or prove it")
        if re.search(r"\b(we|I) will (show|prove|see|discuss|present|use|study|give)\b|\bwill be (shown|proved|proven|"
                     r"discussed|given|presented)\b", prose_only, re.I):
            hit(pos, "L14 future-self", "describe the paper in the present tense: 'we show', 'is proved in Section 3'")
        for m in WORDY_RX.finditer(prose_only):
            key = next(k for k in WORDY if re.fullmatch(k, m.group(0), re.I))
            hit(pos, "L15 wordy", f"'{m.group(0)}' -> {WORDY[key]}")

    run = 1
    for i in range(1, len(openers)):
        run = run + 1 if openers[i][1] and openers[i][1] == openers[i - 1][1] else 1
        if run == 3:
            hit(openers[i][0], "L12 same-opener", f"three sentences in a row start with '{openers[i][1]}': vary them")

    prose_text = INLINE.sub(" ", text)
    emdash = len(re.findall(r"---|—", prose_text))
    note_that = len(re.findall(r"\b(Note|Notice|Observe|Recall) that\b", prose_text))
    k = max(total_words, 1) / 1000
    stock = sum(1 for _, c, _ in hits if c.startswith("L1 "))
    rates = [
        ("connective openers", connective / max(len(lengths), 1) * 100, 15, "%"),
        ("em-dashes per 1000 words", emdash / k, 3, ""),
        ("'Note that' per 1000 words", note_that / k, 2, ""),
    ]
    over = [(name, v, lim, unit) for name, v, lim, unit in rates if v > lim]
    hits.sort()
    if not quiet:
        for ln, code, msg in hits:
            print(f"{path}:{ln}: [{code}] {msg}")
    mean = sum(lengths) / len(lengths) if lengths else 0
    print(f"{path}: {total_words} words, {len(lengths)} sentences, mean sentence {mean:.1f} words, "
          f"longest {max(lengths) if lengths else 0}")
    for name, v, lim, unit in rates:
        flag = "  OVER" if v > lim else ""
        print(f"  {name}: {v:.1f}{unit} (limit {lim}{unit}){flag}")
    print(f"  stock phrases (L1): {stock} (limit 0)")
    return len(hits) + len(over), {"words": total_words, "sentences": len(lengths), "mean": mean,
                                   "hits": len(hits), "over": [o[0] for o in over]}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or "-h" in args or "--help" in args:
        print(__doc__); return 2
    max_sentence = 40
    if "--max-sentence" in args:
        k = args.index("--max-sentence"); max_sentence = int(args[k + 1]); del args[k:k + 2]
    quiet = "--stats" in args
    files = [a for a in args if not a.startswith("--")]
    total = 0
    for f in files:
        n, _ = check(f, max_sentence, quiet)
        total += n
    print(f"{total} possible issue(s)." if total else "clean")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
