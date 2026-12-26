<!-- research-os module `latex` (was the separate skill `paper-latex`). Paths below are relative to this module's folder. -->
# Paper LaTeX: typesetting and drawing

Every section below has an example that has been **compiled and checked** (`examples/*.tex` →
`gallery/*.png`). Start from the closest example and modify it; do not invent a layout from scratch.

## 1. Getting started

1. Use the journal's own document class (see `references/journal-classes.md`). If the journal has none,
   use `../paper/templates/latex/generic-article.tex`.
2. Put `\input{templates/preamble.tex}` in the preamble, then delete every package the journal class
   already provides. Load packages in this order:
   amsmath/amsthm → fonts → microtype → siunitx → graphicx → hyperref → cleveref (always last).
3. Compile with `latexmk -pdf paper.tex` (when the bibliography uses biblatex, latexmk runs biber automatically).
4. Before submission, run `python scripts/texlint.py paper.tex`. Read every warning, confirm it is a real
   problem, then fix it. Do not apply fixes blindly.
5. Also run `python scripts/texlint.py --layout paper.tex`. `--layout` adds page-layout checks:
   paragraph length, runs of displayed equations, a theorem without a lead-in sentence, a proof that does
   not open with its strategy, short or symbol-free captions, and figures never referenced in the text.
   The rules behind these checks live in `../paper/references/writing/layout.md`.
6. Run `python scripts/proselint.py paper.tex` for the language rules (stock phrases, hidden steps,
   sentences that start with a symbol, logic symbols in prose, sentence length, connective rate, ...).
   The rules and their reasons are in `../paper/references/writing/language.md`; the design checks
   for figures and pages are `../paper/scripts/design_audit.py`
   (`../paper/references/design/paper-design.md`).

## 2. Example gallery (look at the image first, then copy the code)

| Example | Source | Output | What it teaches |
|---|---|---|---|
| Body text, Before → After | `examples/ex01_typography.tex` | `extras/latex/gallery/ex01_typography.png` | Units, upright function names, spacing before citations, quotation marks, dashes, summation limits |
| Results table, Before → After | `examples/ex02_table.tex` | `extras/latex/gallery/ex02_table.png` | booktabs three-rule table, siunitx decimal alignment, uncertainties, highlighting one row |
| pgfplots line plot | `examples/ex03_pgfplots.tex` | `extras/latex/gallery/ex03_pgfplots.png` | Matches the matplotlib style: grey context curves + one highlighted curve, direct labels |
| Proof-structure diagram + commutative diagram | `examples/ex04_proof_structure.tex` | `extras/latex/gallery/ex04_proof_structure.png` | The claim tree of a mathematics paper; tikz-cd |
| Chemical reaction scheme | `examples/ex05_chemistry.tex` | `extras/latex/gallery/ex05_chemistry.png` | chemfig structures, mhchem equations, reaction conditions above and below the arrow |
| Theorems and equations, Before → After | `examples/ex06_math_layout.tex` | `extras/latex/gallery/ex06_math_layout.png` | `\DeclareMathOperator`, no eqnarray, the proof environment |
| Energy-level diagram | `examples/ex07_energy_levels.tex` | `extras/latex/gallery/ex07_energy_levels.png` | Physics schematic: thick level lines, coloured laser arrows, grey wavy decay arrows |

The coloured `panel` boxes in `ex01` and `ex06` only frame the Before and After versions side by side
for this guide. Do not copy them into a paper: the body of a paper is black on white, with at most a light
box around the main theorem (`../paper/references/design/paper-design.md` section 7b).

All examples share the colours in `examples/pc-style.tex`. They are identical to the `EDITORIAL` palette in
`<this skill>/modules/paper/scripts/figstyle.py`, so a figure drawn in LaTeX and a figure drawn in Python read as one
style in the same paper.

To compile a single example: `cd examples && pdflatex ex02_table.tex && pdftoppm -r 220 -png -singlefile ex02_table.pdf out`.

## 3. Reference files

| File | Contents |
|---|---|
| `references/typography.md` | Typesetting rules, each with a Before → After example |
| `references/packages.md` | How to configure common packages, why to use them, when not to |
| `references/math-and-theorems.md` | Equations, alignment, long derivations, theorem environments, notation conventions |
| `references/tikz-pgfplots.md` | Style templates and techniques for TikZ / pgfplots / tikz-cd / chemfig |
| `references/journal-classes.md` | Document classes and submission requirements by journal |
| `references/errors.md` | Common errors and their fixes (including ones actually hit while building this skill) |

This skill covers how to typeset a page. What a page should contain and in what order (result blocks,
paragraph and display limits, annotated derivations) is in `../paper/references/writing/layout.md`.

## 4. Rule summary

- Write every number with a unit through `siunitx`: `\qty{5}{\micro\metre}`, `\num{1.2e-5}`, `\qtyrange{2}{5}{\K}`.
- Cross-reference with `\cref{...}`. Put a non-breaking space before a citation: `Smith et~al.~\cite{...}`.
- Set functions and operators upright: `\sin`, `\log`, `\DeclareMathOperator{\rank}{rank}`.
- For displayed equations use `\[ \]` / `equation` / `align`. MUST NOT use `$$` or `eqnarray`.
- Tables use three horizontal rules only; numeric columns use the `S` column type to align decimal points;
  units go in the column header, not in the cells.
- Place floats with `[tbp]`, not `[h!]`. Produce each figure at its final column width when drawing it;
  `\includegraphics` MUST NOT rescale it.
- Schematic diagrams use the same colours, fonts and line widths as the data figures
  (see `../paper/references/figures/aesthetic-principles.md`).
- Reference every figure in the text with `\cref`. Number an equation only if the text cites it.
