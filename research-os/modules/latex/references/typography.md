# Typesetting rules (each with a Before → After example)

Before/After images: `extras/latex/gallery/ex01_typography.png`, `extras/latex/gallery/ex06_math_layout.png`, `extras/latex/gallery/ex02_table.png`.

## 1. Numbers and units

| Before | After | Explanation |
|---|---|---|
| `5 $\mu m$` | `\qty{5}{\micro\metre}` | µ MUST be upright; a thin space separates number and unit |
| `300K`, `10 \%` | `\qty{300}{\K}`, `\qty{10}{\percent}` | siunitx makes the spacing uniform |
| `1.2e-5`, `$1.2\times10^{-5}$` typed by hand | `\num{1.2e-5}` | Uniform format across the paper; can be switched globally to the `1.2 · 10⁻⁵` style |
| `2-5 K` | `\qtyrange{2}{5}{\K}` | With `\sisetup{range-phrase=--, range-units=single}` from `templates/preamble.tex` the output is "2–5 K"; the default setting gives "2 K to 5 K" |
| `1.53 $\pm$ 0.12 meV` | `\qty{1.53(12)}{\milli\electronvolt}` | Uniform uncertainty format |

## 2. Citations and cross-references

| Before | After |
|---|---|
| `see figure \ref{fig:a}` | `see \cref{fig:a}` (prints "Figure 1" automatically, or "Fig. 1" if the journal requires it) |
| `Smith et al. \cite{s}` | `Smith et~al.~\cite{s}` |
| `Eq. (3)` with a hand-typed number | `\eqref{eq:energy}` or `\cref{eq:energy}` |

PRL and most APS journals write "Fig. 1" mid-sentence and "Figure 1" at the start of a sentence; Nature
writes "Fig. 1"; mathematics journals write "Theorem 2.3". cleveref can set this once with
`\crefname{figure}{Fig.}{Figs.}`.

## 3. Punctuation

| Before | After | Explanation |
|---|---|---|
| `"large"` | ` ``large'' ` or `\enquote{large}` | Straight quotes are a typewriter symbol |
| `word --- word` | `word---word` | The English em-dash takes no spaces (or use a spaced en-dash `--`; be consistent across the paper) |
| `pages 3-7` | `pages 3--7` | Ranges use the en-dash |
| `a, ..., z` | `a, \dots, z` | Ellipsis |
| `i.e. the` | `i.e.,\ the` or `i.e.\ the` | The period after an abbreviation does not end a sentence; prevent the wider sentence space |

## 4. Mathematics

| Before | After |
|---|---|
| `$sin(x)$`, `$rank(T)$` | `$\sin x$`, `$\rank T$` (first `\DeclareMathOperator{\rank}{rank}`) |
| `$$ ... $$` | `\[ ... \]` |
| `eqnarray` | `align`, `aligned`, `split` |
| `\left( \sum ... \right)^2` stretched too large | `\Bigl( \sum ... \Bigr)^2` |
| `$f: A \to B$` | `$f\colon A \to B$` |
| italic `dx` | `\dd x` (preamble: `\newcommand{\dd}{\mathop{}\!\mathrm{d}}`). Physics and chemistry journals commonly use an upright d, mathematics journals an italic one; follow the journal |
| `$\mathbf{x}$` for vectors, but Greek letters do not become bold | `\bm{\alpha}` (`bm` package) or `\boldsymbol` |

For long derivations (breaking lines, justifying steps, named proof steps) see `math-and-theorems.md` §6.

## 5. Font pairings

| Look | Package | Suits |
|---|---|---|
| Times style | `newtxtext,newtxmath` | The published look of Nature, Science, APS, ACS |
| Libertinus | `libertinus` | Book-like and elegant; suits reviews and preprints |
| Latin Modern | `lmodern` | Classic mathematics-journal look |
| Sans-serif in figures | `helvet` (Helvetica) or matplotlib's Arial/Helvetica | Consistent with the Nature/Cell figure guidelines |

Use one body font family for the whole paper; fonts in figures match the body text or the journal's
figure guidelines. Keep `microtype` on at all times: it evens out paragraph colour and reduces hyphenation.

## 6. Page layout

- Place figures and tables with `[tbp]`; let LaTeX choose positions and adjust only at the very end.
- Do not add `\\` or `\vspace` by hand to "fix" the layout; find the cause first (an over-long word, a table that is too wide).
- Do not add space between paragraphs (the journal class already sets it); MUST NOT use `\setlength{\parskip}`.
- Tables have no vertical rules and at most three horizontal rules (`\toprule`, `\midrule`, `\bottomrule`);
  for grouping use `\cmidrule(lr){2-3}`.
- Paragraph length, runs of displayed equations and the order of a result block are governed by
  `../../paper/references/writing/layout.md`; check them with `python ../scripts/texlint.py --layout paper.tex`.
