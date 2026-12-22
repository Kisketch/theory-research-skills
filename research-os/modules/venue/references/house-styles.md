# House styles of top venues, learned from 13 papers

This file turns the corpus (`corpus.md`, `../data/corpus.json`) into rules you can apply. Each rule says
how many corpus papers follow it and names some of them, so you can see how firm it is. Thirteen papers is
a small sample: treat a pattern followed by 12 of 13 papers as a convention, and one followed by 4 of 6 as a
common choice.

(picture in the repository, not installed: `extras/venue/gallery/page-one-blueprints.png`)

## 1. What every family shares

(picture in the repository, not installed: `extras/venue/gallery/corpus-anatomy.png`)

1. **The result comes early.** 8 of the 9 math and TCS papers that display their main theorem do so by the
   third paragraph of the introduction. The exception, Maynard 2015, needs six paragraphs of sieve history
   to make the statement meaningful. The ML papers put their claims in the abstract and in the last
   paragraph or bulleted list of the introduction.

   (picture in the repository, not installed: `extras/venue/gallery/theorem-position.png`)

2. **The result sits in its history.** 12 of 13 introductions say who asked the question, what was known and
   how the new result compares, naming the earlier authors in the sentence (Viazovska 2017 writes about
   Cohn and Elkies by name), not only in a bracketed citation. The one exception (Greene-Lobb 2021) moves the history to a closing Discussion
   section because the theorem needs no motivation.
3. **The contribution is stated by comparison, not by praise.** Campos et al. 2026 call their bound the
   first exponential improvement over Erdős and Szekeres; Duan et al. 2023 give the old and the new value of
   the exponent; Maynard 2015 says his constant is not optimal; Kelley-Meka 2023 say where their results are
   weaker than known ones. Warm adjectives, where they appear, describe other people's work.
4. **Section titles say what the section does.** "Linear programming bounds", "Modular forms", "Big blue
   steps", "Density-boost steps boost the density", "Proof of Theorem 1.4". No section title we saw in the
   corpus is a bare "Main results", "Lemmas" or "Proofs".
5. **Length follows the content.** Huang 2019 settles the Sensitivity Conjecture in 6 pages and 3 sections;
   Greene-Lobb 2021 uses 2 sections; Babai 2016 needs 85 pages and 13 sections. Short papers do not pad;
   long papers add an overview and a roadmap.
6. **Figures carry arguments.** Where math and TCS papers have figures, each one does work: plots that
   support a sign inequality inside the proof (Viazovska 2017), the sets an algorithm maintains and the
   regions of a parameter plane where an argument fails (Campos et al. 2026), the objects of a data
   structure (Chen et al. 2022). No figure is decoration.

## 2. Pure-mathematics journals (Annals of Mathematics, JAMS)

Papers: Huang 2019, Maynard 2015, Viazovska 2017, Greene-Lobb 2021, Park-Pham 2024, Campos et al. 2026.

| Part | House style | Evidence |
|---|---|---|
| Abstract | 24-80 words, 1-4 sentences. The result first, or one sentence of context then the result; a sentence on the method only if it is the news | 6 of 6; Viazovska's is one sentence |
| Abstract rules | Self-contained, no citations; about 200 words or less | Annals guidelines |
| First page | One paragraph of question and history, then the theorem, displayed and numbered | 5 of 6 by paragraph 3 |
| After the theorem | Sharpness or examples, credit by name; in longer papers the idea of the proof in a few sentences | Viazovska, Park-Pham, Campos et al. |
| Long papers (over ~12 pages) | An overview: a section ("An outline of the algorithm", "Outline of the proof") or an introduction subsection, then a roadmap | Maynard, Viazovska, Campos et al. |
| Short papers | Straight to the proof; no roadmap; 2-3 sections; open problems in a short closing section | Huang, Greene-Lobb, Park-Pham |
| Reformulation | When the theorem proved is a stronger or cleaner form, state it as its own theorem and derive the headline result from it in a few lines | Park-Pham 2024 |
| Numbering | One counter shared by theorems, lemmas and propositions, by section (Lemma 2.3 follows Theorem 2.2) or through the paper | 6 of 6 |
| Figures | Usually none; when present, inside the proof that needs them, captioned and numbered so they can float, vector files | 2 of 5 with known figures; Annals guidelines |
| Voice | "We" throughout (also by single authors), plain and precise; weak points admitted | 6 of 6 use "we"; Maynard admits a non-optimal constant |

## 3. TCS conferences (STOC, FOCS)

Papers: Kelley-Meka 2023, Babai 2016, Chen et al. 2022, Duan et al. 2023. All four are long full versions.

| Part | House style | Evidence |
|---|---|---|
| Abstract | 84-220 words, 3-8 sentences: the result with its bound, the previous bound, the key technique, sometimes applications | 4 of 4 |
| Introduction | The problem, the theorem by paragraph 2-3, then a history of bounds with their numbers and authors | 3 of 4 display it by paragraph 3 |
| Technical overview | A subsection or a whole Section 2 that explains the key idea in prose before any preliminaries | 4 of 4 |
| Organization | A roadmap paragraph or subsection, sometimes as a bulleted list | 3 of 4 |
| Informal theorems | Long papers state key components as "informal theorems" in the overview, then make them precise later | Chen et al. 2022 |
| Notation | A table of notation for heavy technical sections | Chen et al., Duan et al. |
| Where the reader stops | STOC guarantees only the abstract, table of contents and first 12 pages are read: the merit, the comparison with prior work and the key ideas must all be there | STOC 2026 call for papers |
| Format | 11-point or larger, single column, 1-inch margins, letter paper; double-blind | STOC 2026 call for papers |

## 4. ML conferences (NeurIPS)

Papers: Jacot et al. 2018, Ho et al. 2020, Vaswani et al. 2017. Included for comparison; a theory paper
sent to NeurIPS follows the math or TCS pattern inside this frame.

| Part | House style | Evidence |
|---|---|---|
| Abstract | 115-250 words, 5-10 sentences, with benchmark numbers for empirical papers | 3 of 3 |
| Page 1-3 | A figure of the method or the results (2 of 3); the theory paper keeps its figures with its experiments | Ho et al. (page 1), Vaswani et al. (page 3) |
| Introduction | Short (3-4 paragraphs), ends with the contributions, as a list or in prose | 3 of 3 |
| Evidence | Tables for comparisons and ablations; algorithms as numbered boxes | Vaswani et al. (4 tables), Ho et al. |
| Format | 9 content pages including figures and tables; references, checklist and appendices excluded; mandatory style file and checklist | NeurIPS 2025 call for papers |

## 5. How to use this when writing

1. Pick the family of the target venue. A combinatorics or number-theory paper for a journal is
   `math-journal`; an algorithms or complexity paper is `tcs-conference`.
2. Draft the first page against the blueprint at the top of this file before writing the rest.
3. Run the checks:
   ```bash
   python <this skill>/modules/venue/scripts/style_match.py paper/main.tex --family math-journal --pdf paper/main.pdf
   ```
   Each CHECK line names the corpus papers that do it differently. Some deviations are fine (the message
   says when), but decide each one on purpose.
4. Compare with the specimens. `extras/venue/examples/ekr/` holds one theorem written three ways: a weak draft, the
   journal house style and the conference house style.

   (picture in the repository, not installed: `extras/venue/gallery/specimen-first-pages.png`)

5. Run the paper module checks as usual (`proselint.py`, `texlint.py --layout`, `design_audit.py`): this skill
   checks structure against the venue, they check sentences, layout and figures.

## 6. Abstracts at a glance

(picture in the repository, not installed: `extras/venue/gallery/abstract-length.png`)

A pattern that works for a math abstract, in two or three sentences:
1. what is proved, in words a mathematician outside the subfield can follow;
2. why it matters, by comparison (the previous bound, the conjecture it settles);
3. only if the method is itself news, one sentence naming it.

A TCS abstract adds the previous bound with its authors, and one or two sentences on the key technique.
