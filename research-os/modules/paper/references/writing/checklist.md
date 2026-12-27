# Pre-submission checklist

First run `python scripts/paper_check.py paper.tex` (in this module): it runs every script named below at once, and an item that names a script is ticked from its output. The other items need a reader. Tick an item only after checking it in the current manuscript file. In the lists, `scripts/…` and `templates/…` are relative to the `<this skill>/modules/paper/` skill folder, `<this skill>/modules/latex/scripts/texlint.py` is relative to the repository root, and bare reference names such as `layout.md` are files next to this one.

## Structure
- [ ] The one-sentence core claim appears in the title, the abstract, the final paragraph of the introduction and the first sentence of the conclusion, worded consistently.
- [ ] The abstract fits the journal's word limit, is self-contained and has no citations (explicitly required in mathematics and by Science).
- [ ] The final paragraph of the introduction states this paper's results; in a mathematics paper the main theorem is stated within the first two pages.
- [ ] Every results subsection heading is a declarative sentence (experimental papers).
- [ ] The discussion states the limitations.
- [ ] The paper reads as a line of thought (`line-of-thought.md`): every result has a lead-in saying why it is wanted, no results are stacked without prose, every section says how it follows from the last, the introduction shows the failed attempt and the clue on a small case in Figure 1, and the method is handed over (key move, why it works, when it applies, one checked transfer, where it fails). `python scripts/intro_audit.py paper.tex` reports nothing, and a read-through by someone who did not write it (`templates/read-through.md`) left no unfixed break.
- [ ] Every reference was looked up and recorded, and `python scripts/ref_audit.py check paper.tex` (with `--project` in a research-os project) reports nothing: each entry exists, matches its authors, title and year, is cited, and is cited as proved only if it was proved (peer-reviewed or formalized).
- [ ] Every contribution is described by comparison with prior work at the size the red team rated; in a research-os project `paper_claims.py paper.tex` reports nothing, and every count in the text comes from a command.
- [ ] The archive to be submitted or posted passes `python scripts/package_check.py <archive> --build`: it builds in a clean folder, has no sorry, no internal code names, no private links, no broken characters, one version per document and chapters in order.
- [ ] The final PDF passes `python scripts/pdf_audit.py check paper.pdf --records refs-verified.json`: references match their lookups, no build paths or tool names, no overclaims or false precision, percentage points written as points, no dashboard of numbers on page 1, every statistic in the text computed by the printed code, no overlapping labels, no Type 3 fonts.
- [ ] A modelling or evaluation paper (`../../../model-paper/GUIDE.md`): the data sheet passes `datasheet.py check`, rubric and estimated values are marked in every table, and the `decision_audit.py` findings (dominance, baselines, weight-space share, flip distance, redundant criteria, rubric weight) are stated in the results; each recommendation is the computed top pick of its scenario.
- [ ] For a top mathematics journal, STOC/FOCS or NeurIPS: `python <this skill>/modules/venue/scripts/style_match.py paper.tex --family <family> --pdf paper.pdf` reports no CHECK, or each remaining one is a deliberate choice (`../../../venue/references/house-styles.md`).

## Exposition and layout (mathematical and theoretical sections)
- [ ] Every main theorem and key lemma has a motivation sentence before its statement that says where it came from (analogy, special case, computation, figure, failed approach or a cited paper), consistent with the research log (`exposition.md`).
- [ ] The introduction says where the main idea came from in at least one sentence.
- [ ] No paragraph in a mathematical section exceeds about 150 words.
- [ ] No run of more than 3 displayed equations appears without connecting prose between them.
- [ ] Every theorem, proposition and key lemma is laid out as a result block: context sentence → displayed statement → why it holds → derivation in named steps → remarks (`layout.md`).
- [ ] Every proof longer than about half a page is split into named steps ("Step 1 (…)"), and its first sentence states the strategy.
- [ ] Every hard step has a figure (often a derivation sequence, `../figures/explanatory-figures.md`) or one explicit sentence saying why a figure would not help.
- [ ] `python <this skill>/modules/latex/scripts/texlint.py --layout paper.tex` passes; each remaining warning has been checked and is intentional.

## Language (`language.md`)
- [ ] `python <this skill>/modules/latex/scripts/proselint.py paper.tex` reports no hits and every rate under its limit; each remaining hit has a `% proselint:` comment with its reason.
- [ ] No stock phrase (*crucial, pivotal, delve, it is worth noting, plays a crucial role*), no "clearly" in place of a step, no self-praise (*novel, elegant*).
- [ ] Mean sentence length is 14–24 words and no sentence exceeds 40 words.

## Design (`../design/paper-design.md`)
- [ ] A design brief (`templates/design.toml`) exists next to the manuscript and was filled in before the figures were drawn.
- [ ] `python scripts/design_audit.py --brief design.toml --paper paper.pdf --tex paper.tex --figures figures/*.pdf` reports `clean`, or each finding is justified in the brief.
- [ ] Every colour means the same thing in every figure and TikZ picture, as the brief's `[palette.roles]` says.
- [ ] The body is black on white: no coloured backgrounds, no coloured text, no boxed paragraphs; at most three boxed statements in the whole paper (main theorem, the one key claim), each a single statement, in grey or the paper's one accent colour (`../design/paper-design.md` section 7b; `design_audit.py` D11, `pdf_audit.py` A18).
- [ ] Every symbol in a figure or caption is the symbol used in the text (brief's `[notation]`).

## Figures
- [ ] Drawn once at the journal's column width; font sizes and line widths meet the limits at final size (`scripts/check_figure.py`).
- [ ] `figstyle.critique(fig)` (printed by `save`) reports nothing for every matplotlib figure, or each finding is justified next to the plotting code.
- [ ] `python scripts/figure_text_check.py paper.tex --labels figures/*.labels.json` reports nothing: every symbol, word and value on a figure is the one the text uses.
- [ ] Every figure went through the subtraction pass and was looked at as a PNG at print size against the text (`../figures/aesthetic-principles.md` sections 14 and 15); no figure repeats a table.
- [ ] Every step that acts on a graph, a probability space, a matrix, a double sum, a map between sets or an induction has an operation figure on a small concrete instance, or one sentence saying why a figure would not help; `python scripts/figure_plan.py paper.tex` reports nothing else (`../figures/operation-figures.md`).
- [ ] Every schematic uses the shared soft style (rounded boxes, curved arrows into box edges, labels beside lines; `../figures/aesthetic-principles.md` section 16).
- [ ] Panel labels follow the journal (Nature lowercase bold a; Science/Cell/PNAS uppercase A; APS (a)).
- [ ] The same variable has the same color throughout the paper; colors remain distinguishable under color-vision-deficiency simulation and in grayscale (`scripts/cvd_check.py`).
- [ ] No rainbow/jet; continuous data use a perceptually uniform colormap with a color bar.
- [ ] Error-bar type, N and the statistical method are stated in the caption.
- [ ] Micrographs have scale bars; spliced gels are marked and explained in the caption.
- [ ] Every caption has at least 2 sentences and defines every symbol, color and line style shown in the figure.
- [ ] Every figure is referenced in the text, and the text says what it shows before using it (I21).
- [ ] Each main result is preceded by the figure, table or computation that suggests it, read in words: what to look at, what it shows, what it suggests (I19; `../figures/symbol-maps.md` §1). Simulated or illustrative data are labelled so, and the plotting script asserts every fact the text reads off the figure.
- [ ] With about ten or more named quantities, a symbol map (what each is, its kind, where it comes from, what it feeds) comes before the first derivation, the derivation builds it box by box, and `python scripts/symbol_map.py check symbols.toml paper.tex` reports no flag (I18, M1-M3). A paper with five or more sections has a roadmap whose arrows carry the symbols handed on (I20).
- [ ] All figures share one palette with one meaning per colour, one font family and the journal's minimum size; legends carry values and the text interprets them right after the figure.
- [ ] Vector export with embedded fonts; no rasterized text.

## Text
- [ ] Terms, notation and abbreviations are consistent; each abbreviation is defined at its first use.
- [ ] Numbers carry units and uncertainties.
- [ ] Every conclusion points to a figure or a theorem.
- [ ] The strength of each claim matches its evidence (hedging table in `style.md`).

## References
- [ ] Every entry can be found (DOI / arXiv); authors, year, title and pages are correct.
- [ ] Every entry is cited in the text (explicitly required by Annals).
- [ ] The format follows the journal (APS: bold volume number; Science: italic numbers in parentheses; Nature: superscripts).

## Statements and materials
- [ ] Data and code availability statement (repository + DOI).
- [ ] Author contributions, competing interests, funding.
- [ ] Statement on the use of generative AI (per the journal's policy).
- [ ] Ethics approval numbers and reporting checklists (biology / medicine).
- [ ] Cover letter (`templates/cover-letter.md`); PRL additionally requires a 100-word justification.
- [ ] Cross-references between the supplementary material and the main text are consistent (Fig. S1 etc.).

## Example: a completed checklist (fictional paper)

| Item | Status | Note |
|---|---|---|
| Core claim consistent in title, abstract, last paragraph of introduction, first sentence of conclusion | ✓ | "single-atom Cu … room temperature" identical in all four places |
| Each main figure says one thing; the first sentence of each caption is a conclusion | ✓ | Fig. 4 originally covered both mechanism and stability; stability moved to Extended Data |
| Figures drawn at journal width, font size ≥ 5–7 pt (per journal) | ✓ | `python ../../scripts/check_figure.py fig*.pdf` gives no warnings |
| Readable with color-vision deficiency | ✓ | `python ../../scripts/cvd_check.py`: minimum color difference ΔE > 20 |
| Axes do not cut off data | ✓ | See `../../../data/references/analysis-recipes.md` §5 |
| Every number has a unit and an uncertainty; the meaning of n is stated | ✓ | |
| LaTeX typesetting check | ✓ | `python ../../../latex/scripts/texlint.py main.tex` leaves 2 warnings, each confirmed as intentional |
| Data and code availability statement | ✓ | Zenodo DOI reserved |
| Journal numbers (word count, figure count) checked on the official website | ✗ | Unverified: Science reference limit |

(Paths in this example table are relative to this file, `<this skill>/modules/paper/references/writing/`.)
