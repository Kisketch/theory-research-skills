# Journal document classes and templates

Class names and options are set by each journal's current author guidelines. The table lists common
practice; entries marked **(unverified)** MUST be checked on the journal's official website before submission.

| Journal | Document class / template | Key options and notes |
|---|---|---|
| PRL, PRB, PRX and other APS journals | `revtex4-2` | `\documentclass[aps,prl,twocolumn,superscriptaddress]{revtex4-2}`; use `reprint` to preview the final layout; references in natbib-style BibTeX |
| AIP journals | `revtex4-2` | `[aip,jcp]` and similar |
| ACS journals (JACS and others) | `achemso` | `\documentclass[journal=jacsat,manuscript=article]{achemso}`; the TOC graphic is supplied separately |
| Angewandte, Wiley chemistry journals | Word/LaTeX templates supplied by Wiley | Many accept a PDF for first submission and require the template only after acceptance **(unverified)** |
| Nature journals | Any clear format for first submission; Springer Nature provides the LaTeX template `sn-jnl` | Nature requires references numbered in order of appearance and figure legends at the end of the text **(unverified)** |
| Science | LaTeX template supplied by Science (`scifile` style) | First submission often as PDF; after acceptance Word or the template is required **(unverified)** |
| Cell Press | PDF accepted for first submission; Cell requires the STAR Methods structure | No mandatory LaTeX class |
| PNAS | `pnas-new` template (official template on Overleaf) | Two columns; the Significance Statement is written separately |
| AMS journals (JAMS and others), general mathematics journals | `amsart` | `\subjclass[2020]{...}`, `\keywords{...}`; the abstract goes **after** `\begin{document}` and before `\maketitle` |
| Annals of Mathematics | `aomart` | Apply its style after acceptance |
| Springer mathematics journals (Inventiones and others) | `sn-jnl` or `svjour3` | Download from the journal's page |
| arXiv | Any | Upload the source, not a PDF; remove `\usepackage{...}` lines for packages arXiv does not have; figures as PDF/PNG |

## Before submission

1. Compile once from scratch with the journal class. Do not typeset in `article` and switch the class at the end.
2. Check that the `latexmk` log contains no undefined reference, no undefined citation, and no overfull hbox > 1 pt.
3. Run `python ../scripts/texlint.py paper.tex` and `python ../scripts/texlint.py --layout paper.tex`.
4. Put all custom macros in the preamble. Deliver one main .tex file + a figure directory + the .bib/.bbl,
   so that the journal's editors can process it.
5. For layout conventions, read three recent papers in the target journal and compare against
   `../../paper-craft/references/writing/layout.md` (how display density, theorem numbering and proof
   headers look there).
