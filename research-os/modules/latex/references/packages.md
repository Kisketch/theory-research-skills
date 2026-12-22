# Common packages: how to configure them and why

Before adding a package, check whether the journal class already loads it or forbids it (the author
guidelines say so). A package loaded twice with different options causes an option clash (see `errors.md`).

| Package | Purpose | Recommended setting / example | Caution |
|---|---|---|---|
| `microtype` | Character protrusion and font expansion; more even paragraphs | `\usepackage[final]{microtype}` | Needs scalable fonts (install `cm-super` or use newtx/lmodern), otherwise "auto expansion is only possible with scalable fonts" |
| `siunitx` | Numbers, units, table alignment | `\sisetup{separate-uncertainty}`; `\qty{5}{\nano\metre}`; table column `S[table-format=2.3(3)]` | v3 uses `\qty`/`\unit`; the old `\SI`/`\si` in existing code still work |
| `booktabs` | Three-rule tables | `\toprule \midrule \bottomrule \cmidrule(lr){2-3}` | MUST NOT be combined with vertical rules |
| `cleveref` | Adds "Fig."/"Eq." automatically | `\usepackage[capitalize,nameinlink]{cleveref}`; `\cref{fig:a,fig:b}` → "Figs. 1 and 2" | MUST be loaded **after** hyperref |
| `hyperref` | Links, PDF bookmarks | `\usepackage[colorlinks,allcolors=pcblue]{hyperref}` | Some journal classes provide or forbid it; follow the author guidelines |
| `amsmath`/`mathtools` | Equation environments, `\coloneqq`, `\DeclarePairedDelimiter` | `\DeclarePairedDelimiter\abs{\lvert}{\rvert}` | mathtools already loads amsmath |
| `amsthm` | Theorem environments | See `templates/preamble.tex` | MUST be loaded **before** `newtxmath`, otherwise `\openbox already defined` |
| `newtxtext,newtxmath` | Times-style fonts | One-line load | Depends on `binhex.tex` (TeX Live plain-generic); without it: "File binhex.tex not found" |
| `graphicx` | Images | `\includegraphics{fig1.pdf}` | Produce the figure at its final size; do not rescale here |
| `caption`/`subcaption` | Caption format, subfigures | `\usepackage[font=small,labelfont=bf]{caption}` | Journal classes often provide it; check first |
| `xcolor` | Colours | `\definecolor{pcblue}{HTML}{2E5C8A}` | Use the same HEX values as the Python figures |
| `tikz`, `pgfplots`, `tikz-cd` | Schematics, data plots, commutative diagrams | See `tikz-pgfplots.md` | Set `\pgfplotsset{compat=1.18}` for pgfplots |
| `chemfig`, `mhchem` | Structural formulas, chemical equations | `\chemfig{*6(=-=-=-)}`; `\ce{2 H2 + O2 -> 2 H2O}` | Load mhchem with `version=4` |
| `biblatex` + `biber` | Bibliography | `\usepackage[style=nature]{biblatex}` (requires biblatex-nature) | Many journals require BibTeX + their own .bst; check the author guidelines first |
| `natbib` | BibTeX author–year citations | `\citet{key}`, `\citep{key}` | Built into revtex and achemso |
| `algorithm2e` / `algpseudocode` | Algorithm pseudocode | `\begin{algorithm}` | Choose one; MUST NOT load both |
| `physics` | Shorthands such as `\dv`, `\ket` | Physics papers | Some macros clash with other packages and journal production may not support it; `braket` is lighter |
