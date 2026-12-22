# Top mathematics journals: Annals of Mathematics, Inventiones, JAMS, Acta Mathematica and others

Mathematics journals set almost no rules on length or layout. Papers are judged only on **the importance of the result, the correctness of the proof and its readability**. Writing conventions come mainly from the mathematical community's tradition (Halmos, Knuth, Tao and others); see `../writing/math-writing.md`.

## Annals of Mathematics (official, Submission Guidelines)
- Submit a PDF; English, French or German; no page charges; previously published material and theses are not accepted.
- **AI statement required**: if AI tools contributed ideas or proofs, say so and state where in the paper. AI cannot be an author; the authors bear full responsibility for correctness and for the accuracy of citations.
- Abstract about ≤200 words, **self-contained**, no citations.
- References: complete (including titles and page ranges); **every entry MUST be cited in the text**; BibTeX preferred; add DOI / MathSciNet / zbMATH numbers for published items and arXiv numbers for unpublished ones.
- LaTeX: the journal class `aomart` (CTAN) is recommended but not required; avoid forced line and page breaks.
- Figures: publication quality; after acceptance supply vector source files (EPS or PDF); figures carry numbers and captions so they can float; small figures up to about three lines high may be inline.

## Inventiones Mathematicae (official, Springer submission guidelines)
- Send the PDF to the editor closest to the topic (there are separate managing editors for algebra and analysis).
- The Springer Nature LaTeX template is recommended; supply all source files.
- Decimal section numbering, at most three levels.
- Abstract **150–250 words**, with no undefined abbreviations and no unspecified citations; supply **MSC classification codes**.
- Notation: single-letter variables in italic; operators and standard functions upright; vectors, tensors and matrices bold.
- A footnote MUST NOT consist of a citation only.
- A Statements and Declarations section is required; LLM use is stated in the methods section or its equivalent (pure language polishing need not be declared).
- Figures: EPS (vector, fonts embedded) / TIFF; line width ≥0.1 mm (0.3 pt); Helvetica / Arial; no title inside the figure; the caption starts with bold "Fig. 1" and has no final punctuation; width 84 mm or 174 mm, height ≤234 mm; color online is free; support color with patterns; text contrast ≥4.5:1.
- References are numbered in square brackets [3], [1–3, 7]; list only published or accepted works.

## AMS journals (JAMS, Transactions, etc.; official, AMS Graphics Guidelines)
- Use the `amsart` document class; see the AMS Author Handbook.
- Figures: EPS preferred; embed complete fonts (not subsets) or convert text to outlines; line width ≥0.5 pt, gray or colored lines ≥1 pt; produce at 100% size with text ≥10 pt (AMS graphics guidelines).
- **Use color only when it is mathematically necessary.** Check a grayscale conversion for black-and-white print (yellow disappears; red and blue may become indistinguishable).
- Typeset captions in TeX below the figure, not in the drawing software.

## The "aesthetics" of a mathematics paper
- **State the main theorem on the first page.** A good introduction tells the reader within 2–3 pages: the result, why it is hard, what the new idea is, and which section contains the proof.
- Economical, consistent notation: define every symbol at its first appearance; long papers include a table of notation.
- Proofs go from strategy to details: first a proof sketch / outline of proof, then the lemmas.
- Few but precise figures: commutative diagrams (tikz-cd), sketches of constructions, combinatorial structures (Young diagrams, graphs), plots of numerical experiments. Figure fonts match the text (TeX fonts).
- Uniform theorem environments: Theorem / Proposition / Lemma / Corollary share one counter or are numbered by section; Definition / Remark / Example are set upright (`\theoremstyle{definition}`).

## What strong papers in these journals look like on the page

The page-level rules (the result block, paragraph and display limits, how to split long derivations) are in `../writing/layout.md`. How to show where each definition, lemma and proof step came from is in `../writing/exposition.md`. Do not rely on general impressions of a journal's style: model the paper on 2–3 recent papers (last 1–2 years) of the target journal in the closest subfield, and extract the following from each one.

| Item to extract | What to record (one line per paper) |
|---|---|
| Section skeleton | The list of section titles in order, with the page count of each section. |
| Where the main theorem is stated | Page number and section of the first full statement; whether it is restated later; whether an informal version precedes the formal one. |
| Proof overview / strategy section | Present or absent; its title; its length in pages; whether it names the key new idea in one sentence. |
| How long proofs are split | For the longest proof: its length in pages; whether it is divided into named steps, claims or subsections; how many; whether each step opens with a sentence saying what it proves. |
| Figures | Number of figures; type of each (commutative diagram, construction sketch, combinatorial picture, numerical plot, other); whether any figure explains a proof step. |

Rules for using the extraction:
1. Record only what you observed on the pages of those papers. MUST NOT state facts about a specific paper (its structure, figure count, page numbers) that you did not read; if a paper could not be opened, write "not read" in its row.
2. Where the 2–3 papers agree, follow them. Where they disagree, follow `../writing/layout.md`.
3. Copy the extracted rows into the "Model papers" field of `../../templates/outline.md`.

## Computer-assisted and formal proofs
- State which proposition the computation verifies, the argument for the algorithm's correctness, the scale and running time, and how to reproduce it (code repository, version, data, DOI archive).
- Formal proofs (Lean / Coq / Isabelle): give the libraries and versions used, state which statements were formalized (ideally matched one-to-one to the theorem numbers in the paper), and which parts were not formalized.

## Sources
- Annals: https://annals.math.princeton.edu/submission-guidelines
- Inventiones: https://www.springer.com/222/submission-guidelines
- AMS Graphics Guidelines: https://community.ams.org/arc/graphics/graphics-guidelines.pdf
- AMS Author Handbook: https://www.ams.org/tex/author-handbook
- aomart document class: CTAN `macros/latex/contrib/aomart`

## Example

| Tensors and bounds | Graph theory | Proof structure | Theorem layout |
|---|---|---|---|
| (picture in the repository, not installed: `extras/paper/gallery/images/g08_math_tensor.png`) | (picture in the repository, not installed: `extras/paper/gallery/images/g09_graph_theory.png`) | (picture in the repository, not installed: `extras/latex/gallery/ex04_proof_structure.png`) | (picture in the repository, not installed: `extras/latex/gallery/ex06_math_layout.png`) |
| `g08_math_tensor.py` | `g09_graph_theory.py` | `<this skill>/modules/latex/examples/ex04_proof_structure.tex` | `ex06_math_layout.tex` |

*Top mathematics journal style: TeX fonts, black and white plus at most one accent color, (a) labels, figure size set by the text-block width. For 3D objects (knots, tensor cubes) see `extras/blender/gallery/`. For multi-step derivation figures and exploratory plots see `../figures/explanatory-figures.md` and gallery images g15–g16 in `../figures/gallery.md`.*
