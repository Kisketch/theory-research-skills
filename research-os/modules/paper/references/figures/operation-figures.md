# Operation figures, explainers and how many figures a theory paper needs

A theory paper written by a model usually has two or three figures, and they are flow charts: boxes of
words joined by arrows. Every box is true, and the reader learns nothing the sentence next to it did not
already say. The steps that are hard to follow are different: they act on a concrete object (a graph, a
probability space, a matrix, a double sum, a map between two sets) but are written only as formulas. This
file says which figures a theory paper needs, how many, and how to draw an abstract step on a small
concrete object so the reader can see it and check it.

Tools: `scripts/concrete.py` (operation figures in matplotlib), `scripts/diagram.py` (boxes, curved
arrows, labels, mind maps), `templates/latex/soft-figures.tex` (the same style in TikZ, examples 5-8 in
`templates/latex/tikz-snippets.tex`), `scripts/figure_plan.py` (where a figure is missing). Gallery:
g17-g21 in `gallery.md`.

## 1. Kinds of figure in a theory paper

| Kind | What it shows | When | Tool |
|---|---|---|---|
| Roadmap (logic map) | the parts of the paper or the proof and what each hands to the next, symbols on the arrows | introduction, papers with three parts or more | `symbol_map.py roadmap`, `soft-figures.tex` example 5 |
| Mind map | the result in the middle, one branch per idea (first try, clue, proof, equality case, transfer), each leaf a concrete fact | the introduction or the method section, when the ideas are not a sequence | `diagram.mindmap` (g20) |
| Symbol map | each named quantity, what it is, where it comes from, what is built from it | about ten named quantities or more | `symbol_map.py draw` |
| Explainer | one idea on one example, before the general statement: the obvious attempt failing, the clue, the extremal object | before each main result | storyboard, `concrete.*` |
| Operation figure | one formal step drawn on a small concrete object, with the values the step reads off | every step that acts on a graph, a probability space, a matrix, a double sum, a map between sets or an induction | `concrete.*` (g17-g19) |
| Derivation storyboard | a whole argument as 3-6 panels on one instance | a proof or derivation with several steps | `storyboard.py` (g15) |
| Data figure | measurements or computations, to be judged | numerical evidence | `figstyle.py` |

A roadmap or a mind map shows how the ideas relate; it does not explain any of them. The figures that
explain are the explainers, operation figures and storyboards, and they are the ones a theory paper is
short of.

## 2. How many

- One overview figure (roadmap or mind map) when the paper has three parts or more.
- One explainer before each main result.
- One operation figure for each section whose statements or proofs act on one of the objects in section
  3, unless a figure already shows that operation.
- One storyboard for each proof longer than about a page of text or four displayed equations.

For a typical 15-25 page theory paper this comes to six to ten figures. `figure_plan.py paper.tex` lists
the sections and reports P1 (an operation with no picture, naming the picture that fits), P2 (a long
proof with no figure), P3 (fewer figures than main results plus one) and P4 (no figure next to any
statement or inside any proof). Where a figure would not help, say so in one sentence in the text and
keep the finding with that reason.

## 3. Which picture for which operation

Draw the smallest instance on which the step is not trivial (five vertices, a 2 x 2 matrix, two events),
write the actual values on the figure, and use the same colour for the same object in every panel and
in the text (red: the thing the step is about, blue: its partner, grey: context).

| Operation | Concrete picture | Helper |
|---|---|---|
| Double counting ("each edge is counted twice") | the incidence table of the two families, counted by rows and by columns, beside the object | `concrete.incidence` + `concrete.graph` (g17) |
| A local bound summed over the object | the object with one instance of the local bound highlighted and its value written beside it | `concrete.graph` |
| Extremal configuration, equality case | the optimizer drawn, with the value of the objective; a near-optimizer beside it | `concrete.graph` |
| Deletion, contraction, induction step | the object for n and for n + 1 (or before and after) side by side, the changed part highlighted | two panels, `concrete.graph` |
| Conditioning, Bayes, total probability | the unit square cut by the events, areas equal to probabilities; or a tree of the conditioning steps with the path products | `concrete.prob_area`, `concrete.prob_tree` (g18) |
| Union bound, inclusion-exclusion | overlapping events with the size of each region | `concrete.sets` |
| Linearity of expectation | a table of indicator variables (one row per outcome, one column per indicator), summed both ways | `concrete.sum_grid` |
| Coupling | the two processes side by side on the same randomness, the place where they differ marked | two panels |
| Concentration, tail bound | the distribution with the tail shaded and the bound drawn on the same axis | `figstyle` data figure |
| Matrix product, entry formula | the row and the column that make one entry, highlighted in both factors and the product | `concrete.matrix` (g19a) |
| Rank, decomposition into rank-one terms | the matrix (or tensor slice) as a sum of small grids, one per term | `concrete.matrix` (g19b) |
| Change of basis, linear map | a grid of points before and after the map, one basis vector highlighted | `figstyle` + `diagram.flow_arrow` |
| Exchanging the order of summation | the table of terms with row sums, column sums and the total | `concrete.sum_grid` |
| Bijection, injection | the two sets on a small instance and the map, one pair highlighted | `concrete.bijection` |
| Telescoping, comparison with an integral | bars against the curve, the slivers that telescope shaded | storyboard (g15) |

When none fits, ask what the step does to the object (splits it, counts it twice, moves part of it,
throws part away, pairs it with something) and draw that action on a small instance.

## 4. Before drawing: a figure plan in four lines

Write these four lines in a comment at the top of the figure script before drawing:

1. **Claim**: the one sentence the figure must make obvious (it becomes the first sentence of the caption).
2. **Instance**: the concrete object and its size (the graph on five vertices with six edges; the 2 x 2
   matrices A and B), with the values the caption will quote.
3. **Focus**: the one part that carries the claim (one vertex and its degree; one entry of the product)
   and the colour it gets; everything else in grey.
4. **Left out**: what the text has that the figure does not need (the general n, the notation for the
   whole family, implementation details).

Then two tests on the finished figure:

- **Shape test**: hide the labels. Does the arrangement still show the structure (a table counted two
  ways, an area cut in two, a sum of small grids)? If all that is left is a row of equal boxes, the
  figure displays words and does not explain anything: draw the object instead.
- **Check test**: can a reader verify one value on the figure by counting or adding? An operation figure
  that cannot be checked is a decoration.

## 5. Drawing it well

The shared rules are in `aesthetic-principles.md` sections 1-16. For operation figures in particular:

- Put the concrete object and the abstract statement side by side, and write the statement at the end of
  the reading path (bottom right), with its numbers: "both totals: sum of degrees = 12 = 2|E|".
- Label points and vertices on the outer side, away from the edges and curves that meet there; numbers
  that belong to a vertex sit just beyond it, on the line from the centre of the drawing.
- Text is free-floating, not boxed, unless the box is itself an object (a node of the roadmap, a cell of
  a matrix). A box around a label adds a frame and no information.
- Use one visual pattern per idea: a table for a double count, an area for a probability, a grid for a
  matrix, a tree for a sequence of choices, a fan for one thing producing several. Several ideas drawn
  as the same kind of box look alike and read as one.
- In TikZ, draw geometry inside a skewed or 3D `scope` but place labels outside it in plain 2D
  coordinates (labels inside a skewed scope drift); draw vectors without `shorten` so arrowheads meet
  their targets exactly.

## Sources

Ideas taken, rewritten in our own words: the shape and check tests and the pattern-per-idea table follow
the "isomorphism test", "education test" and concept-to-pattern table of coleam00/excalidraw-diagram-skill
(no licence file; ideas only); the four-line plan follows the figure contract of
0xe1337/thesis-figure-skill (MIT), whose TikZ notes also suggested the label and vector rules in section
5; "concrete before abstract" follows subinium/3b1b-style-animation-skill (MIT) and the teaching
practice of 3Blue1Brown it describes. Full list in `CREDITS.md`.
