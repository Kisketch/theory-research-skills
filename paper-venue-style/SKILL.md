---
name: paper-venue-style
description: >-
  House styles of top venues for theoretical papers (Annals of Mathematics and JAMS, STOC and FOCS,
  NeurIPS), learned from 13 widely cited papers whose structure was recorded paper by paper: how long the
  abstract is and what each sentence does, where the main theorem appears, what the introduction contains,
  when an overview and a roadmap are expected, how sections are titled and numbered, where figures go.
  Includes a checker (style_match.py) that compares a LaTeX draft with a family and names the corpus papers
  that do it differently, wireframes of the first page per family, and one theorem written three ways
  (weak draft, journal style, conference style). Use when choosing the structure of a paper for a top
  journal or conference, when a draft "does not look like a real paper", before submission, or with
  paper-craft at its steps 1 and 2.
license: Apache-2.0 (see LICENSE)
---

# Paper venue style

Look at the pictures first: they show the patterns faster than the text.

| Picture | What it shows |
|---|---|
| `gallery/page-one-blueprints.png` | The first page in each family, as a wireframe |
| `gallery/corpus-anatomy.png` | Which parts each corpus paper's introduction has |
| `gallery/theorem-position.png` | The paragraph where the main theorem is first displayed |
| `gallery/abstract-length.png` | Abstract words and sentences, by family |
| `gallery/specimen-first-pages.png` | One theorem, three layouts, with what the checker says about each |

## Finish the job

When the user asks you to bring a paper into a venue's style, done means `style_match.py` has no CHECK
line you have not either fixed or justified in writing to the user, and the paper still compiles. A report
of what is wrong is not the result; the fixed paper is. In a research-os project the goal contract applies
(`../research-os/references/persistence.md`).

## Procedure

1. **Choose the family** of the target venue: `math-journal` (Annals, JAMS, Inventiones, Acta and journals
   that follow them), `tcs-conference` (STOC, FOCS, SODA and their full versions), `ml-conference`
   (NeurIPS, ICML, ICLR). If the user has not named a venue, ask, with your recommendation.
2. **Read** `references/house-styles.md` (10 minutes). It gives the rules, how many corpus papers follow
   each, and the venue rules (page limits, abstract rules) that were read from the venues' own pages.
3. **Draft the first page** against the blueprint before the rest: abstract, the question, the theorem,
   its history, and for long papers the overview and the roadmap.
4. **Check** the draft:
   ```bash
   python <this skill>/scripts/style_match.py paper/main.tex --family math-journal --pdf paper/main.pdf
   python <this skill>/scripts/style_match.py profile math-journal     # the family's numbers and papers
   ```
   Fix each CHECK, or tell the user why this paper should differ (the message says when a deviation is
   normal, for example a very short paper without a roadmap).
5. **Compare** with `examples/ekr/`: the same theorem as a weak draft (`before.tex`), in journal style
   (`journal.tex`) and in conference style (`conference.tex`). `python examples/ekr/build.py` rebuilds them
   and runs the checker on each.
6. Then run the paper-craft checks for sentences, layout and figures (`proselint.py`, `texlint.py --layout`,
   `design_audit.py`). This skill checks structure against the venue; those check everything else.
7. **Make the reasoning visible.** The specimens in `examples/ekr/` show the venue's structure at its most
   compact; they are not the target for how much reasoning a paper shows. Keep the venue's order (the result
   early), then let the following paragraphs give the failed attempt, the clue and the idea, introduce every
   lemma by what it is for, and hand the method over at the end of the main proof, as
   `../paper-craft/references/writing/line-of-thought.md` says, and show the figure or computation that
   suggests a result before stating it (`../paper-craft/references/figures/symbol-maps.md`). Run
   `../paper-craft/scripts/intro_audit.py`.

## The rules in one screen

1. State the main result as a displayed, numbered theorem by the third paragraph of the introduction
   (8 of the 9 math and TCS papers that display it).
2. Put it in its history: who asked, what was known, by how much this improves it, with earlier authors
   named in the sentence (12 of 13).
3. Say what is new by comparison, never by praise; admit what is not optimal.
4. Title sections by what they do ("Linear programming bounds", "Proof of Theorem 1.4"), never "Main
   results" or "Lemmas".
5. Short paper: straight to the proof, 2-3 sections. Long paper (over about 12 pages): an overview of the
   idea before the technical sections, and a roadmap. TCS: always a technical overview before the
   preliminaries, inside the first 12 pages.
6. One counter for theorems, lemmas and propositions (6 of 6 math papers, 4 of 4 TCS papers).
7. A figure only where it carries part of the argument, captioned and referred to in the text.
8. Abstract: math 1-4 sentences with the result first; TCS adds the previous bound and the key technique;
   ML adds benchmark numbers. Self-contained, no citations.

## Files

| File | Contents |
|---|---|
| `references/house-styles.md` | The rules per family, with the evidence for each and the pictures |
| `references/corpus.md` | The 13 papers one by one: structure and what to learn from each, with arXiv links; the venue rules read |
| `data/corpus.json` | The same data, used by the scripts |
| `scripts/style_match.py` | The checker (checks V1-V13, listed in its `--help`) |
| `scripts/make_gallery.py` | Redraws every picture in `gallery/` from the data and the specimens |
| `examples/ekr/` | One theorem, three layouts; `build.py` compiles them and runs the checker |
| `tests/test_style_match.py` | Self-test |

## Limits

- Thirteen papers is a small sample, chosen for being widely cited and having arXiv versions. The rules
  are conventions of these venues, not laws; the counts say how firm each one is.
- The papers were read through a text extraction, so counts are approximate and some fields (a figure count,
  a page count) are unknown and marked so.
- The checker reads LaTeX source with patterns. It finds the introduction by its title, theorems by the
  environments declared with `\newtheorem`, and the page count from the PDF if given (otherwise it estimates
  from the word count). Unusual macros can fool it; read each CHECK before acting on it.
- No text or figure of any corpus paper is reproduced here. The descriptions are ours; the pictures are
  drawn from the recorded data.
