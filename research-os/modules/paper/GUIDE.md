<!-- research-os module `paper` (was the separate skill `paper-craft`). Paths below are relative to this module's folder. -->
# Paper Craft: modelling and writing a paper

This skill treats a paper as an object to be **modelled**: first fix **one core claim**, then attach the
evidence, figures, text and formatting to it. The order is always
**model → figures → text → layout → checks**. Never reverse it.

A paper written by an AI typically fails in four ways that human readers notice at once: no figures
that explain anything, no sign of how the ideas were found, long unbroken runs of formulas, and
paragraphs that never end. Steps 1b, 3b, 4b and 4c below exist to prevent exactly these.

## Finish the whole paper, not a stage of it

When the user asks for a paper, done means a compiled PDF that passed the checks in section 5, not an
outline, a plan or one section. Do the stages one after another in the same turn and report at the end.
Stop early only for a decision only the user can make (section 0 lists them), asked with your recommended
answer. In a research-os project the goal contract applies (`../../references/persistence.md`).

## 0. Settle three things first (ask the user about any that is missing)

1. **Target journal** (or field and tier). Journals differ in length, structure, figure width, fonts and
   panel labels.
2. **Core result**: can the user say in one sentence "we proved / found that …"? If not, do step 1 first.
3. **Existing material**: data, drafts, proof notes, figures, bibliography (.bib), and, in a research-os
   project, `log/provenance.md` and `scratch/figures/`.

## 1. Model the paper (the most important step)

Read `references/writing/paper-modelling.md` and produce `outline.md` (template: `templates/outline.md`)
containing:

- **Claim tree**: 1 core claim → 2–4 supporting claims → the evidence for each (experiment, computation,
  theorem).
- **Figure storyboard**: one main figure per supporting claim, each with the one sentence the reader must
  remember from it, its type (data, explanatory, derivation sequence, exploratory) and, for derivation
  figures, the steps it shows.
- **Reader path**: title → abstract → last paragraph of the introduction → Figure 1 → conclusion. Each of
  these five MUST tell the whole story on its own.

For a mathematics paper, replace the claim tree by a **proof-structure diagram** (main theorem ←
propositions ← lemmas, as a dependency graph); see the mathematics part of the same file and
`references/writing/math-writing.md`.

### 1b. Idea provenance

For every definition, key lemma, theorem and key proof step in the outline, write one line: why it was
considered and where it came from (analogy, special case, generalization, a computation or figure, the
failure of another method, the literature). Take these from `log/provenance.md` in a research-os project,
or ask the user. Never invent an origin: if none was recorded, write "(not recorded)" and either ask the
user or present the step without a history. How to turn these lines into prose is in
`references/writing/exposition.md`.

## 2. Choose the journal conventions

Open `references/journals/quick-specs.md` for the summary table (word counts, abstract, figure widths,
fonts, panel labels), then read the detailed file:

| Field | File |
|---|---|
| General | `journals/nature.md`, `journals/science.md`, `journals/pnas.md` |
| Biology | `journals/cell.md` (also nature / science) |
| Physics | `journals/aps-prl.md` |
| Chemistry | `journals/acs-jacs.md`, `journals/angewandte.md` |
| Mathematics | `journals/math-journals.md` (Annals, Inventiones, JAMS/AMS, Acta style) |
| Top math journals, STOC/FOCS, NeurIPS: structure | `../venue/GUIDE.md`: house styles learned from 13 top-venue papers (abstract, where the theorem goes, overview, roadmap, section titles); run `style_match.py` on the draft |

Each journal file has an "Aesthetics and highlights" section describing what papers in that journal
**look like**; `references/aesthetics.md` compares them side by side.

**Rule:** journal numbers are taken from the journal's current author guidelines. Numbers marked
"(unverified)" come from secondary sources and MUST be checked on the journal's website before submission.

## 3. Figures

**Look at the examples first.** `references/figures/gallery.md` indexes every example figure (matplotlib,
LaTeX/TikZ, Python data, Blender), each with the script that made it. For a new figure, pick the closest
example, copy its script, swap in your data and keep its layout, colors and font sizes. The concrete
aesthetic rules (one focal point, gray plus one accent color, three font sizes, three line widths,
alignment and white space, direct labels, honest axes, consistency across the paper) are in
`references/figures/aesthetic-principles.md`, each with numbers, an example figure and code.

1. Read `references/figures/figure-design.md` (principles and choosing a chart by data type) and
   `references/figures/color.md` (color).
2. Set the journal style and size with `scripts/figstyle.py` and draw at the final size; never rescale
   afterwards:

   ```python
   import sys; sys.path.insert(0, "<skill_dir>/scripts")
   from figstyle import use_journal, new_figure, label_panels, save
   use_journal("nature")                 # nature | science | cell | aps | acs | pnas | springer | math
   fig, axes = new_figure("double", nrows=1, ncols=3, height_mm=60)
   ...                                   # draw
   label_panels(fig, axes)               # the journal's panel-label format (a / A / (a))
   save(fig, "fig1")                     # writes PDF (vector) + PNG (600 dpi)
   ```

   Frequently used helpers (all in `figstyle.py`):

   ```python
   fs.EDITORIAL, fs.INK, fs.GREY, fs.GREY_LIGHT   # default palette: #2E5C8A #C8553D #E0A458 #6BA8C8 + ink and grays
   fs.despine(ax)                                 # keep only the left and bottom axes, and remove the other ticks
   fs.label_lines(ax, fontsize=6)                 # write line names at their ends instead of a legend box
   fs.slope_triangle(ax, x0, y0, 2.0, label="$z=2$")   # slope triangle on a log plot
   fs.scalebar(ax, 10, "10 µm")                   # scale bar for micrographs
   fs.emphasise(ax, x0, x1, label="regime II")    # light gray band to emphasise an interval
   fs.report(fig)                                 # list text smaller than the journal minimum
   ```

3. `save()` prints the findings of `figstyle.critique(fig)` (rules F1–F10: overlapping text, too many font
   sizes or line widths, a small legend instead of direct labels, rainbow colour maps, too many colours, box
   frames, crowded ticks, unlabelled axes, titles inside panels). Fix each finding or justify it in a
   comment. Then run `python scripts/check_figure.py fig1.pdf --journal nature` (size, font sizes, font
   embedding) and `python scripts/cvd_check.py fig1.png` (color-blindness simulation and grayscale preview).
4. Schematics, mechanisms and mathematical diagrams: read `references/figures/schematics-and-tools.md`
   (when to use TikZ / tikz-cd / Inkscape / BioRender / ChemDraw). Mathematical diagrams default to TikZ;
   templates are in `templates/latex/tikz-snippets.tex`.
5. Data integrity and statistics: `references/figures/integrity-and-statistics.md`. Required reading for
   biological images (western blots, micrographs).
6. Graphical abstract / TOC figure: `references/figures/graphical-abstract.md`.
7. **Subtract, then look** (`references/figures/aesthetic-principles.md` sections 14 and 15). Remove every
   element whose removal does not hurt, and enlarge the subject. Then open the final PNG at print size and
   check words, symbols, values, arrows, leader lines, colours, axes and clipping against the text.
   `critique` also reports F11 (two y-axes: use aligned panels) and F12 (text across a data line:
   `fs.halo`). `save()` writes `<stem>.labels.json`; `python scripts/figure_text_check.py paper.tex
   --labels figures/*.labels.json` flags symbols, spellings and values on a figure that the paper does
   not use (T1-T3). Fix once; if an item is still wrong, simplify the figure or drop it, do not keep
   redrawing. No figure for numbers a table already shows, and no picture of a table or an equation.
8. **Enough figures, drawn on concrete objects** (`references/figures/operation-figures.md`). Besides the
   roadmap or mind map, draw an explainer before each main result, an operation figure for every step
   that acts on a graph, a probability space, a matrix, a double sum, a map between sets or an induction
   (the smallest non-trivial instance, values written on it: `scripts/concrete.py`), and a storyboard for
   every long proof. Write the four-line plan (claim, instance, focus, left out) in the script first.
   Draw every schematic from `scripts/diagram.py` or `templates/latex/soft-figures.tex` (rounded boxes,
   curved arrows into box edges, labels beside lines; `aesthetic-principles.md` section 16).
   `python scripts/figure_plan.py paper.tex --plan` shows which sections still lack a figure (P1-P4).

### 3b. Explanatory figures: show how the result is derived

Every paper whose main result has a derivation or a proof MUST have at least one figure that explains it,
not only figures that display data. Read `references/figures/explanatory-figures.md` before drawing it.
The minimum requirements:

1. **Derivation storyboard**: a sequence of 3–6 panels, one step of the argument per panel, on one
   concrete, generic instance (actual numbers, not a symbolic sketch). Arrows between panels name the
   operation ("subtract the area", "rescale by n"). Callouts give actual values. Use
   `scripts/storyboard.py` (`new_storyboard`, `connect`, `callout`, `mark`, `caption_skeleton`);
   `extras/paper/gallery/scripts/g15_derivation_storyboard.py` is the model.
2. **Exploratory figure**, if the result was found by looking at data: the figure that revealed the
   pattern, redrawn cleanly, with the steps that turned the observation into a conjecture
   (`extras/paper/gallery/scripts/g16_exploration_sweep.py`).
3. **Rich caption**: takeaway sentence first, then what each panel shows and how it follows from the
   previous one, then the symbol and color key, then which features are special to the instance and which
   are general. A derivation caption is usually 60–150 words; a one-line caption on a multi-panel figure
   is a defect.

### 3c. See first, derive second: observation figures, symbol maps, roadmaps

People find results by looking: they plot something, notice what it looks like or what stays fixed, and
then prove it. Write the paper the same way, and when the symbols pile up, draw them. Read
`references/figures/symbol-maps.md`. In short:

1. **Observation before the result.** Before each main result, the figure, table or computation that
   suggests it, read in three sentences: what to look at, what it shows, what it suggests. Then the
   statement. The script that draws the figure asserts every fact the text reads off it; simulated data
   say "(simulated)".
2. **Symbol map** when there are about ten or more named quantities: one box per symbol (what it is; data,
   parameter, assumption, derived or result; where its value comes from), arrows from each quantity to
   those built from it, placed before the first derivation, which then builds the map box by box. One
   spec gives the figure and the notation table: `scripts/symbol_map.py draw | table | check`.
3. **Roadmap** in the introduction for a paper with several parts: one box per part, and on each arrow
   the symbol one part hands to the next (`symbol_map.py roadmap`); the text reads the arrows.
4. **One style**: one palette with one meaning per colour across all figures, one font, at least the
   journal's minimum size, values in the legends and text right after each figure that interprets them.

`extras/paper/examples/symbol-map/` shows one model written both ways (23 findings before, 0 after).

## 4. Writing

Write in this order, not in the order of the paper:

1. **Figures and captions** (a caption must be readable without the text).
2. **Results / main body of the proof** (the first sentence of each paragraph is its conclusion).
3. **Methods** (enough to reproduce).
4. **Introduction**, as a line of thought (`references/writing/line-of-thought.md`): the question, the
   obvious attempt and why it fails, the clue, the idea, the result, with Figure 1 showing the failure and
   the clue on a small case. A mathematics paper still states the main theorem on the first page; the
   paragraphs after it supply where it came from.
5. **Discussion / conclusion** (do not repeat results; give meaning, limits, next steps).
6. **Abstract and title** last.

Each step has Before → After examples in `references/writing/examples.md` (core claim, claim tree, title,
abstract, results paragraph, caption, hedging, limitations, response to reviewers, cover letter, a
wall-of-formulas proof rewritten, an idea-provenance passage). Section-by-section advice:
`references/writing/section-by-section.md`. Sentence and paragraph rules (old information before new,
subject close to verb, …): `references/writing/style.md`, which also covers common problems of non-native
writers (articles, tense, hedging, long chained sentences). Field conventions for physics, chemistry and
biology: `references/writing/discipline-conventions.md`.

### 4b. Exposition: show how each result was found

Read `references/writing/exposition.md`. For each main result the text MUST contain:

- before the statement, one or two sentences on why one would expect or want it;
- after the statement, a short "why it holds" paragraph giving the idea of the proof in words;
- where the origin was recorded, a sentence or a "How we found this" remark saying where the key idea
  came from (only from `log/provenance.md` or the user, never invented);
- for a long proof, a proof overview or a toy case first.

### 4b'. The line of thought, and the method handed over

A paper shares a way of solving a problem, not only its answer; readers reuse the argument and the method.
Model-written papers hide both: results first, reasons never, lemmas stacked with no prose between them,
proofs that do not say where they go, and nothing a reader could take to the next problem. Read
`references/writing/line-of-thought.md` and write in its order: question, failed attempt, clue, idea, result,
execution with a reason for each step, then the method stated apart from the problem (key move, why it
works, when it applies, one transfer, where it fails). Then:

```bash
python scripts/intro_audit.py paper.tex [--newcomers] [--practical]   # I1-I21: lead-ins, stacked results, bridges, method, figures, ...
```

and give the PDF to a reader who did not write it (a fresh subagent with `templates/read-through.md`, or a
colleague). Fix every break they marked in the text. `extras/paper/examples/line-of-thought/` shows one result written
both ways, with the checker counts.

### 4c. Layout: no walls of formulas, no giant paragraphs

Read `references/writing/layout.md`. Each main result is written as a **result block**:
context → displayed statement → why it holds → derivation in named steps → remarks. Hard limits, which
`<this skill>/modules/latex/scripts/texlint.py --layout` checks:

| Rule | Limit |
|---|---|
| Paragraph length | ≤ 150 words (prefer 3–7 sentences) |
| Displayed equations in a row | ≤ 3 without at least one sentence of prose between them |
| Lines in one display | ≤ 5; longer computations are split into named steps or moved to an appendix |
| Theorem-like environment | preceded by at least one sentence of prose |
| Proof over ~300 words | divided into named steps or cases |
| Figure | referenced in the text; caption of at least 2 sentences |

### 4d. Language: rules a checker enforces

Read `references/writing/language.md`. It turns the faults of mathematical prose and of machine-made
prose into fifteen rules (L1–L15) and four rates, each with its reason and a Before → After:

| Rule | In short |
|---|---|
| L1 | no stock phrases (*delve, pivotal, crucial, plays a crucial role, it is worth noting, sheds light on*): limit 0 |
| L2 | no "clearly", "obviously", "it is easy to see": write the step or name it |
| L3–L5 | no sentence starts with a symbol; formulas are separated by words; no $\forall$, $\exists$, $\Rightarrow$ in prose |
| L6, L7, L15 | no "we have that"; "This" takes a noun; the short form ("to", not "in order to") |
| L8 | at most 40 words a sentence; mean 14–24 words |
| L9–L11 | no intensifiers, no self-praise (*novel, elegant, powerful*), no informal words |
| L12–L14 | no three sentences with the same opener; "well known" needs a citation; present tense for the paper |
| Rates | connective openers ≤ 15 % of sentences; em-dashes ≤ 3 and "Note that" ≤ 2 per 1000 words |

Run `python ../latex/scripts/proselint.py paper.tex` after each section is drafted, not only at the
end; rewrite the sentence instead of swapping in a synonym of a flagged word.

### 4e. Design brief: one design for the whole paper

Before drawing the first figure, copy `templates/design.toml` next to the manuscript and fill it in
(`references/design/paper-design.md` explains each entry): the body typeface (figures use the same one),
two or three figure widths, at most four colours each with one written meaning, the notation table, the
heading depth, the page by which the main theorem is stated, and the longest stretch of prose without a
display, statement or figure. `scripts/design_audit.py` checks the figures, the source and the compiled
PDF against it (rules D1–D10).

The body is black on white. No coloured backgrounds, coloured text or boxed paragraphs; a light grey box
(or one in the paper's single accent colour) is kept for at most three statements in the whole paper,
such as the main theorem, each a single statement (`references/design/paper-design.md` section 7b). D11
in `design_audit.py` and A18 in `pdf_audit.py` count boxes and coloured text.

`extras/paper/examples/before-after/` shows the difference on a two-page paper about Mantel's theorem: the same
mathematics as an unguided first draft (63 language hits, 12 design findings) and after these rules
(none). Look at its pages before writing a first draft.

## 5. Pre-submission checks and submission material

- Go through `references/writing/checklist.md` item by item (structure, exposition and layout, figures,
  references, data availability, AI-use statement, ethics).
- Run the three checkers and fix every finding or justify it in a comment:

  ```bash
  python ../latex/scripts/texlint.py --layout paper.tex        # typography and page layout
  python ../latex/scripts/proselint.py paper.tex               # language rules L1-L15 and rates
  python scripts/design_audit.py --brief design.toml --paper paper.pdf --tex paper.tex \
         --figures figures/*.pdf                                     # design rules D1-D11
  python scripts/intro_audit.py paper.tex                            # line of thought and figures I1-I21
  python scripts/symbol_map.py check symbols.toml paper.tex          # symbol map agrees with the paper (M1-M4)
  python scripts/figure_text_check.py paper.tex --labels figures/*.labels.json   # figure words match (T1-T3)
  python scripts/figure_plan.py paper.tex                                        # enough figures, where (P1-P4)
  ```
- References: every reference must exist and be cited for what it proves. Look each one up (Crossref,
  arXiv, OpenAlex, the publisher, a reference-lookup tool) and record what you found, then check:

  ```bash
  python scripts/ref_audit.py record KEY --title "..." --first-author Surname --year 2003 --id doi:... --by crossref --tex paper.tex
  python scripts/ref_audit.py check paper.tex [--project ..]   # R1-R5: identifier, verified, not invented, cited, cited as proved only if proved
  ```
  Never invent a citation. A result that was announced but not refereed is cited as announced ("X has
  announced a proof of ..."), and anything built on it is stated as conditional.
- Claims: state each contribution by comparison with what was known, at the size the red team gave it. In a
  research-os project, mark claim sentences `% claim: C###` and counts `% count: <command>` and run
  `python ../tools/research-os/paper_claims.py paper.tex` (`../../references/integrity.md`).
- Materials (code, data, Lean): lay them out as in `references/artifacts.md` (a claims table from each paper
  result to its Lean declaration or script and file, one `reproduce.sh`, pinned versions, an archived DOI).
- The package: build the archive you will submit or post, then check it unpacked in a clean folder:
  `python scripts/package_check.py paper-package.tar.gz --build` (missing imports, sorry, internal code
  names, private links, broken characters, two version numbers in one file, chapters out of order,
  checksums).
- The PDF itself, last, on the exact file you will submit or share (it also works when the source is lost):

  ```bash
  python scripts/pdf_audit.py record N --first-author Surname --title "..." --year 2024 --id doi:... --by crossref --records refs-verified.json
  python scripts/pdf_audit.py check paper.pdf --records refs-verified.json
  ```
  A1-A16: references that disagree with their lookup (invented co-authors on a real DOI), blogs cited as
  sources, build paths and tool names, overclaims, false precision, code pages, "%" for percentage points,
  bold everywhere, a dashboard of numbers on page 1, statistics the printed code never computes,
  overlapping labels, Type 3 fonts, an introduction with no figure, small case or idea, a method never
  handed over. The paper is not finished while this prints a finding you have not
  fixed or justified to the user.
- Cover letter: `templates/cover-letter.md`. Response to reviewers: `templates/response-to-reviewers.md`.
- LaTeX skeletons: `templates/latex/` (`amsart-paper.tex` for mathematics, `revtex-prl.tex` for physics,
  `generic-article.tex` for everything else). They already follow the layout rules.

## 6. Companion skills (same repository)

| Skill | Use | Entry |
|---|---|---|
| the `latex` module | LaTeX typesetting: preamble templates, siunitx / booktabs / cleveref, theorem styles, TikZ / pgfplots / tikz-cd, chemfig / mhchem, journal document classes, common errors; `texlint.py` checks typesetting and layout | `../latex/GUIDE.md` |
| the `data` module | Fetching data from public databases in Python (arXiv, Crossref, OpenAlex, PubChem, UniProt, RCSB PDB, NCBI, OEIS) with caching, retries and provenance; bootstrap confidence intervals, fits and confidence bands, tidy data storage | `../data/GUIDE.md` |
| the `model-paper` module | Papers whose result is a model's output on data (modelling contests, multi-criteria evaluations, forecasts): data sheet with the standing of every number, decision audit (does the method change the answer, how robust is it really), referee pitfalls, writing rules | `../model-paper/GUIDE.md` |
| the `blender` module | Rendering 3D scientific illustrations with Blender (bpy): molecules, lattices, knots, tensors, with consistent lights, cameras, materials and colors | `../blender/GUIDE.md` |

The latex, data and blender modules share this module's colors (`EDITORIAL`) and aesthetic rules, so figures from
all of them look consistent in one paper.

**Writing a paper inside a research-os project** (phase P8 of `../../SKILL.md`):

- Anything written as a theorem, proposition or "we prove" MUST be a verified claim in `results/`, cited
  by its id. A `numerical` claim is written as "numerical evidence indicates". A claim marked NOT
  FORMALISED MUST NOT be described as formally verified.
- Motivation and "how we found this" remarks come from `log/provenance.md`; failed routes worth telling
  come from `log/dead-ends.md` and belong in the discussion or a remark.
- Exploratory figures in `scratch/figures/` are redrawn for the paper into `paper/figures/`; the original
  stays where it is.

## Working rules

- Do not invent data, results, citations, journal requirements or idea origins. If something cannot be
  found, say so.
- Do not overstate the user's results. The strength of a claim equals the strength of its evidence (see
  the hedging section of `style.md`).
- AI-assisted writing must be declared according to the journal's policy (Nature, Science, APS, ACS,
  Annals and Springer all require a statement, and an AI cannot be an author). Every paper template has a
  "Use of AI tools" section, and `package_check.py` (K9) fails until it is written. If the venue, course or
  contest does not allow the help this skill gives, tell the user before writing, not after.
- Do not copy journal guidelines or other papers wholesale; summarize in your own words and give the
  source link.
- Talk to the user in the user's language; write the paper in the target journal's language (usually
  English).
