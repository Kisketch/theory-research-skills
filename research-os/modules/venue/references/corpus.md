# The corpus: 13 papers and 3 sets of venue rules

Each entry was read from the paper's arXiv version (through a text extraction, December 2026) and
described in our own words. Nothing here copies the papers' text or figures. Counts are approximate:
abstract word counts to within about 10 percent, page counts from the arXiv PDF (`?` where the
extraction did not show the whole paper). The structured data is in `../data/corpus.json`; the
patterns drawn from it are in `house-styles.md`.

To add a paper, read it in full, add an entry to `corpus.json` with every field, and rerun
`extras/venue/make_gallery.py` and `tests/venue/test_style_match.py`.

## Pure mathematics journals: Annals of Mathematics, Journal of the AMS

### H. Huang, *Induced subgraphs of hypercubes and a proof of the Sensitivity Conjecture* (Annals of Mathematics, 2019)

- arXiv: [1907.00847](https://arxiv.org/abs/1907.00847); doi: 10.4007/annals.2019.190.3.6
- Pages: 6; sections: 3; figures: 0; tables: 0
- Abstract: about 75 words in 3 sentences (result, context, consequence)
- Main theorem: displayed in paragraph 2 of the introduction
- Introduction contains: history, results, prior comparison
- Numbering: shared-by-section
- What to learn from it: Six pages, three sections. The result comes in the second paragraph, the proof is a short spectral argument in one section, and open questions are kept for a closing section. Length follows content.

### J. Maynard, *Small gaps between primes* (Annals of Mathematics, 2015)

- arXiv: [1311.4600](https://arxiv.org/abs/1311.4600); doi: 10.4007/annals.2015.181.1.7
- Pages: 25; sections: 8; figures: 0; tables: 0
- Abstract: about 80 words in 4 sentences (method, result, consequence, numbers)
- Main theorem: displayed in paragraph 6 of the introduction
- Introduction contains: history, results, overview, prior comparison; separate overview section
- Numbering: shared-by-section
- What to learn from it: History of the sieve method first (several paragraphs), then the result. A dedicated section on the improved method and a separate 'outline of the proof' section come before the technical estimates. The new ingredient is named in one sentence and non-optimal constants are admitted.

### M. S. Viazovska, *The sphere packing problem in dimension 8* (Annals of Mathematics, 2017)

- arXiv: [1603.04246](https://arxiv.org/abs/1603.04246); doi: 10.4007/annals.2017.185.3.7
- Pages: 24; sections: 5; figures: 2; tables: 0
- Abstract: about 24 words in 1 sentences (result)
- Main theorem: displayed in paragraph 3 of the introduction
- Introduction contains: history, results, overview, prior comparison, organization; separate overview section
- Numbering: global
- What to learn from it: One-sentence abstract. Section titles name the tools in order (linear programming bounds, modular forms, the eigenfunction construction, the proof). Two plots appear only where they support a sign inequality in the final proof.

### J. E. Greene, A. Lobb, *The rectangular peg problem* (Annals of Mathematics, 2021)

- arXiv: [2005.09193](https://arxiv.org/abs/2005.09193); doi: 10.4007/annals.2021.194.2.4
- Pages: ?; sections: 2; figures: ?; tables: 0
- Abstract: about 47 words in 2 sentences (result, method)
- Main theorem: displayed in paragraph 2 of the introduction
- Introduction contains: results
- Numbering: shared-by-section
- What to learn from it: No introduction section: the theorem follows the abstract almost at once and the proof follows the theorem. History, credit and the authors' route to the idea come at the end, in a Discussion section. A pattern for a short paper whose result needs no motivation.

### J. Park, H. T. Pham, *A proof of the Kahn-Kalai conjecture* (Journal of the AMS, 2024)

- arXiv: [2203.17207](https://arxiv.org/abs/2203.17207); doi: 10.1090/jams/1028
- Pages: 11; sections: 2; figures: 0; tables: 0
- Abstract: about 50 words in 2 sentences (result, definitions)
- Main theorem: displayed in paragraph 3 of the introduction
- Introduction contains: history, results, overview, prior comparison, organization, open problems
- Numbering: shared-by-section
- What to learn from it: The conjecture is stated in full, then resolved. A reformulation is stated as the theorem actually proved, with a short derivation of the original from it. Run-in bold headings (for example for notation) structure a short introduction without subsections.

### M. Campos, S. Griffiths, R. Morris, J. Sahasrabudhe, *An exponential improvement for diagonal Ramsey* (Annals of Mathematics, 2026)

- arXiv: [2303.09521](https://arxiv.org/abs/2303.09521)
- Pages: 50; sections: 14; figures: 5; tables: 0
- Abstract: about 63 words in 3 sentences (context, result, consequence)
- Main theorem: displayed in paragraph 3 of the introduction
- Introduction contains: history, results, overview, prior comparison, organization; separate overview section
- Numbering: shared-by-section
- What to learn from it: A whole section outlines the algorithm before any proof, ending with the organisation of the paper. Section titles state what the section shows (one title is itself a claim). Five schematic figures: the sets the algorithm maintains, and regions of a parameter plane where an argument works or fails.

## Theoretical computer science conferences: STOC, FOCS (full arXiv versions)

### Z. Kelley, R. Meka, *Strong bounds for 3-progressions* (FOCS 2023, 2023)

- arXiv: [2302.05537](https://arxiv.org/abs/2302.05537)
- Pages: ?; sections: 8; figures: 0; tables: 0
- Abstract: about 84 words in 3 sentences (result, context, method)
- Main theorem: displayed in paragraph 2 of the introduction
- Introduction contains: history, results, overview, prior comparison, organization; separate overview section
- Numbering: shared-by-section
- What to learn from it: Result in the second paragraph, then a history of bounds since Roth. A separate 'technical introduction' section explains the method in three steps before the preliminaries, and a later section gives an overview for the integer case. Says plainly where its results are weaker than known ones.

### L. Babai, *Graph isomorphism in quasipolynomial time* (STOC 2016, 2016)

- arXiv: [1512.03547](https://arxiv.org/abs/1512.03547)
- Pages: 85; sections: 13; figures: 0; tables: 0
- Abstract: about 220 words in 8 sentences (result, context, method, method, method, definitions, method, note)
- Main theorem: displayed in paragraph 3 of the introduction
- Introduction contains: history, results, overview, prior comparison; separate overview section
- Numbering: shared-by-section
- What to learn from it: The introduction itself has subsections for results, philosophy, strategy and ingredients, so the reader gets the whole plan before any preliminaries. Open problems are kept for a final outlook section.

### L. Chen, R. Kyng, Y. P. Liu, R. Peng, M. Probst Gutenberg, S. Sachdeva, *Maximum flow and minimum-cost flow in almost-linear time* (FOCS 2022, 2022)

- arXiv: [2203.00671](https://arxiv.org/abs/2203.00671)
- Pages: 110; sections: 12; figures: 4; tables: 1
- Abstract: about 115 words in 4 sentences (result, method, generalization, applications)
- Main theorem: displayed in paragraph 3 of the introduction
- Introduction contains: history, results, overview, prior comparison, organization; separate overview section
- Numbering: shared-by-section
- What to learn from it: Introduction subsections: applications, key technical contributions (as informal theorems), organization. A long overview section with four explanatory figures precedes the preliminaries, and a table collects the notation of the data structure.

### R. Duan, H. Wu, R. Zhou, *Faster matrix multiplication via asymmetric hashing* (FOCS 2023, 2023)

- arXiv: [2210.10173](https://arxiv.org/abs/2210.10173)
- Pages: ?; sections: 7; figures: 1; tables: 1
- Abstract: about 135 words in 6 sentences (context, definitions, topic, method, result, consequence)
- Main theorem: not displayed as a theorem in the introduction
- Introduction contains: history, results, overview, prior comparison, organization; separate overview section
- Numbering: shared-by-section
- What to learn from it: The new bound is given inline in the seventh paragraph, after a history of bounds since Strassen, not as a displayed theorem. The technical overview names the loss that earlier analyses suffered and how it is compensated. One coloured figure and a notation table.

## Machine learning conferences: NeurIPS

### A. Jacot, F. Gabriel, C. Hongler, *Neural tangent kernel: convergence and generalization in neural networks* (NeurIPS 2018, 2018)

- arXiv: [1806.07572](https://arxiv.org/abs/1806.07572)
- Pages: 9; sections: 7; figures: 3; tables: 0
- Abstract: about 250 words in 10 sentences (context, result, result, result, result, consequence, experiments)
- Main theorem: not displayed as a theorem in the introduction
- Introduction contains: history, results, prior comparison
- Numbering: per-type
- What to learn from it: A bulleted contributions list closes the introduction; formal theorems come later. Experiments in their own section check the theory with three figures.

### J. Ho, A. Jain, P. Abbeel, *Denoising diffusion probabilistic models* (NeurIPS 2020, 2020)

- arXiv: [2006.11239](https://arxiv.org/abs/2006.11239)
- Pages: 9; sections: 6; figures: 8; tables: 2
- Abstract: about 115 words in 5 sentences (context, method, numbers, numbers, code)
- Main theorem: not displayed as a theorem in the introduction
- Introduction contains: history, results, overview, prior comparison
- Numbering: per-type
- What to learn from it: Page 1 carries a figure of results. A graphical model on page 2, algorithms as numbered boxes, a comparison table and an ablation table. Related work comes after the experiments.

### A. Vaswani et al., *Attention is all you need* (NeurIPS 2017, 2017)

- arXiv: [1706.03762](https://arxiv.org/abs/1706.03762)
- Pages: 10; sections: 7; figures: 2; tables: 4
- Abstract: about 169 words in 7 sentences (context, context, method, result, numbers, numbers, generalization)
- Main theorem: not displayed as a theorem in the introduction
- Introduction contains: history, results, overview, prior comparison
- Numbering: per-type
- What to learn from it: A three-paragraph introduction. One architecture figure carries the method; tables carry every comparison (complexity, quality and cost, ablations). Only three displayed equations are numbered.

## Venue rules read

### STOC 2026 ([source](https://acm-stoc.org/stoc2026/stoc2026-cfp.html), read 2026-12-19)

- No page limit; the full version may be submitted, but only the abstract, table of contents and the first 12 pages after the title page are sure to be read.
- Those first 12 pages must explain the merit and importance relative to prior work and the key technical ideas, for a broad theory audience.
- 11-point or larger font, single column, 1-inch margins, letter paper; double-blind; generative-AI content must be disclosed.

### NeurIPS 2025 ([source](https://neurips.cc/Conferences/2025/CallForPapers), read 2026-12-19)

- Nine content pages including figures and tables; references, checklist and appendices do not count.
- The NeurIPS style file is mandatory; changing margins or font sizes may lead to rejection without review.
- A paper checklist (reproducibility, ethics, impact) is mandatory; double-blind.

### Annals of Mathematics ([source](https://annals.math.princeton.edu/submission-guidelines), read 2026-12-19)

- A self-contained abstract of about 200 words or less that does not cite the bibliography.
- Figures and tables captioned and numbered so that they can float; vector files for accepted papers.
- The aomart LaTeX class is encouraged; an AI-use declaration is required; no page limit is stated.
