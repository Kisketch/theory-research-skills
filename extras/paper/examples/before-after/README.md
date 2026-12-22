# Before and after: one short paper, two drafts

The same mathematics (Mantel's theorem: a triangle-free graph on $n$ vertices has at most $n^2/4$ edges)
written twice.

- `before/` is a first draft as an unguided language model tends to write it: padded prose, steps hidden
  behind "clearly", a wall of displayed formulas, deep headings, and a figure made with matplotlib's
  defaults and rescaled into the page.
- `after/` follows `research-os/modules/paper/references/writing/language.md`, `research-os/modules/paper/references/writing/layout.md` and
  `research-os/modules/paper/references/design/paper-design.md`, with the design brief `design.toml`.

The after-version fixes language, layout and design. Its reasoning is still compressed: it does not say why
the obvious per-vertex bound fails, what suggests the per-edge bound, or what the method is good for beyond
this theorem. `extras/paper/examples/line-of-thought/` shows the next step.

Rebuild everything and print the checker output with `python build.py` (needs TeX Live, poppler, Pillow
and PyMuPDF). The page images are `extras/paper/gallery/images/before-after-before.png` and `before-after-after.png`.

![before](../../gallery/images/before-after-before.png)

![after](../../gallery/images/before-after-after.png)

## What the checkers report

| Check | Before | After |
|---|---|---|
| `proselint.py` (language rules L1–L15) | 63 hits | 0 |
| stock phrases (L1) | 26 | 0 |
| sentences opening with a connective | 18.6 % (limit 15 %) | 2.4 % |
| mean sentence length | 10.6 words | 16.7 words |
| `texlint.py --layout` | 5 findings | 0 |
| `design_audit.py` (D1–D10) | 12 findings | 0 |
| `figstyle.critique` on the figures | 8 findings | 0 |

Proselint hits in the before-version, by rule: L1 stock phrase 26, L3 symbol start 5, L10 self-praise 5,
L9 intensifier 4, L7 bare "this" 4, L5 logic symbols in prose 3, L2 hidden step 3, L11 informal 3, L6 "we
have that" 2, L4 touching formulas 2, L14 future tense 2, L15 wordy 1, L13 "well known" without a citation 1,
L12 same opener 1.

Design findings in the before-version: figure width 162.6 mm instead of 100 or 125 mm (D1) and rescaled
by `\includegraphics[width=...]` (D1b); DejaVu Sans in the figure against Computer Modern in the text (D2);
a 12 pt title in the figure, larger than the 10 pt body text (D3); 133 colours outside the palette from the
rainbow colour map (D4); a colour bar embedded as a 100 dpi bitmap (D5); a Type 3 font (D6); the theorem
first appears on page 2 (D8); `\subsubsection` headings and two sections with a single subsection (D9).

## What changed, and why it matters

1. **The result comes first.** The after-version opens with a concrete construction (split the vertices
   into two halves), states the theorem on page 1, and says what the paper contains. The before-version
   spends a page on generic background before the theorem.
2. **Every sentence says something checkable.** "Graph theory plays a crucial role in modern mathematics"
   is gone; in its place are the construction, the numbers from the experiment and the citations.
3. **The proof has a strategy sentence and named steps.** The before-proof is five displays in a row and
   "Clearly, $e\le n^2/4$". The after-proof says in one sentence what is counted twice, then gives three
   named steps, each a short paragraph ending in one display.
4. **The figures carry the argument.** Figure 1 shows how far random triangle-free graphs stay below the
   bound (the reader sees that the extremal graph is special). Figure 2 follows the proof on one graph with
   eight vertices: the edge $xy$, the two disjoint neighbourhoods, and the equality case $K_{4,4}$. That
   graph is deliberately not bipartite, so the picture does not suggest a special case (the blue-team
   check "figures that misrepresent the general case").
5. **One design for the whole paper.** Computer Modern in text and figures, two figure widths, and three
   colours with one meaning each: blue for the graphs studied, red for the extremal case or the highlighted
   edge, amber for the bound. The two neighbourhoods in Figure 2 differ by marker (filled and open), not by
   a fourth colour.

The after-version is still short on purpose. A real paper would add a section on the history (Turán's
theorem, the Erdős–Stone theorem) with citations, which this sample does not attempt.
