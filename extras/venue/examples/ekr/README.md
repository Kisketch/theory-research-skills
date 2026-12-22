# One theorem, three layouts

The theorem of Erdős, Ko and Rado (1961) with Katona's proof (1972), written three ways. The mathematics is
classical and the same in all three; only the structure and the writing change. These are style
specimens, not research.

| File | House style | `style_match.py` |
|---|---|---|
| `before.tex` | none: the way a first draft often looks | 9 CHECK lines against `math-journal` |
| `journal.tex` | pure-mathematics journal, short paper | 0 against `math-journal` |
| `conference.tex` | STOC/FOCS skeleton (overview, organization, preliminaries) | 0 against `tcs-conference` |

What changes from `before.tex` to `journal.tex`:

1. The abstract states the theorem and the idea of the proof in two sentences, instead of eight sentences
   about the topic, with a citation and praise words.
2. The theorem is in paragraph 2 of the introduction, after one paragraph that defines the objects and the
   example that shows the bound is sharp. In `before.tex` it comes after six paragraphs of history.
3. History follows the theorem and names who did what (Erdős-Ko-Rado, Hilton-Milner, Katona).
4. Two sections titled by content replace "Main Results", "Lemmas", "Proofs", "Discussion" and "Further
   remarks".
5. Lemma and theorem share one counter, numbered by section.
6. The figure is cited at the two places in the proof where it helps, and its caption says what to see.

`python build.py` draws `fig-cycle.pdf`, compiles the three PDFs and runs the checker on each. Picture:
`extras/venue/gallery/specimen-first-pages.png`.

References (checked against Crossref): Erdős, Ko and Rado, Quart. J. Math. 12 (1961), doi
10.1093/qmath/12.1.313; Hilton and Milner, Quart. J. Math. 18 (1967), doi 10.1093/qmath/18.1.369; Katona,
J. Combin. Theory Ser. B 13 (1972), doi 10.1016/0095-8956(72)90054-8.
