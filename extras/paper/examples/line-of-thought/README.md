# Line of thought: one result, two ways of writing it

The same mathematics (Mantel's theorem: a triangle-free graph on $n$ vertices has at most $n^2/4$ edges,
with the classical double-counting proof), written twice for a reader who knows graph theory.

- `jumpy.tex` is how an unguided model tends to write it. Every line is correct and the language rules pass,
  but the reasoning is missing: two lemmas and the theorem are stacked with no word on why they are wanted,
  the proof starts without saying what it does, an acronym is never explained, and nothing tells the reader
  what the method is or where else it works.
- `flowing.tex` follows `research-os/modules/paper/references/writing/line-of-thought.md`. The introduction asks the question, tries
  the obvious per-vertex bound and shows on the star why it fails (Figure 1a), reads the clue off the same
  star (large degree at one end of an edge forces small degree at the other), states the per-edge bound
  (Figure 1b) and the idea, and only then the theorem. The proof says why each step is taken. A last section
  hands the method over: the key move, why it works, when it applies, a transfer (Proposition 3.1: if every
  edge lies in at most $t$ triangles then $e(G)\le n(n+t)/4$), a use in practice (a triangle finder that
  reads only the degrees), and where it fails ($K_4$-free graphs, where adjacent vertices share $n/3$
  neighbours).

`make_figure.py` draws Figure 1 and checks every fact it shows. `python build.py` rebuilds both PDFs and
the page images, then runs the checks.

![jumpy](../../gallery/images/line-of-thought-jumpy.png)

![flowing](../../gallery/images/line-of-thought-flowing.png)

## What the checkers report

| Check (`intro_audit.py --practical`) | jumpy | flowing |
|---|---|---|
| all findings | 17 | 0 |
| statements with no lead-in (I13) | 3 | 0 |
| statements stacked with no prose between them (I14) | 1 run of 4 | 0 |
| theorem with no "why it holds" or strategy (I15) | 1 | 0 |
| sections that do not say how they follow from the last (I12) | 2 | 0 |
| failed attempt, idea, clue in the introduction (I4-I6) | none | all three |
| method handed over: when it applies, where it fails (I17) | no | Section 3 |
| figure in the introduction (I2) | no | Figure 1 |
| a result that starts from something seen (I19) | none | Theorem 1.1, after Figure 1 |
| `pdf_audit.py` A13-A16 on the PDFs | 4 | 0 |
| `figure_text_check.py`: a symbol on Figure 1 the text never uses (T1) | 1 ($K_{3,3}$) | 0 |

Both versions still list the two classical references as not verified (A1): they have no DOI to look up.
