# Figure design principles and choosing a figure type

A paper has two kinds of figures, and this file covers the first:

| Kind | Purpose | Where the rules are |
|---|---|---|
| **Data figures** | Show measurements or computed results so the reader can judge them | This file, `color.md`, `aesthetic-principles.md` |
| **Explanatory figures** | Show *why* a result holds or *how* it was found: derivation storyboards, proof pictures, exploratory sweeps | `explanatory-figures.md` |

A theoretical paper needs both. If every figure in a draft is a data figure, add an explanatory figure
before polishing anything else.

## Ten principles (after Rougier et al. 2014, "Ten Simple Rules for Better Figures", rephrased and extended)

1. **Decide the one sentence the reader should take away.** Each figure serves only that sentence. Write
   it down before drawing; it becomes the first sentence of the caption.
2. **Draw at the final size.** Fix the journal column width first (`scripts/figstyle.py` has presets for
   each journal) and set font sizes and line widths at that size. Never draw large and shrink.
3. **Data ink first.** Remove elements that carry no information: top and right spines, background grids,
   3D effects, shadows, unnecessary legend boxes.
4. **One set of font sizes.** Every figure in the paper uses the same font and the same sizes (for example
   Nature: 6–7 pt text, 8 pt bold panel labels).
5. **Color has meaning.** The same variable has the same color in every figure; color only encodes
   information (see `color.md`).
6. **Label directly instead of using a legend.** Write the label next to the curve so the reader does not
   have to look back and forth.
7. **Honest axes.** Linear bar charts start at 0; a broken axis is marked explicitly; log axes are labelled
   as such.
8. **Show distributions, not only means.** For small samples plot every point (dot plot, box plot with
   points, violin plot) rather than bars alone (Weissgerber et al. 2015).
9. **Align.** In multi-panel figures, axes, labels and panel letters are aligned exactly; a shared axis is
   labelled once.
10. **Export vectors.** PDF/EPS/SVG with embedded fonts (matplotlib: `pdf.fonttype=42`); raster images
    (micrographs) at their original resolution.

## Choosing a chart by data

| You want to show | First choice | Avoid |
|---|---|---|
| Comparison of two or more groups (small N) | Dot plot / box plot with points / mean ± CI | Plain bar chart (hides the distribution) |
| A distribution | Histogram, kernel density, ECDF, violin plot | Pie chart |
| Relation between two continuous variables | Scatter plot (+ fit and confidence band) | Joining unordered points with lines |
| Change over time or a parameter | Line plot (points + line), error band | Too many overlapping curves (more than 5: use small multiples) |
| Values over orders of magnitude / power laws | Log-log plot with the slope marked | Linear axes that squash the data |
| A 2D scalar field | Heat map / contours + perceptually uniform colormap + colorbar | jet / rainbow |
| Signed values centred on 0 | Diverging colormap centred on 0 | Sequential colormap |
| Phase / angle | Cyclic colormap | Non-cyclic colormap |
| Composition / proportions | Stacked bar chart, dot plot | 3D pie chart |
| Many variables | Small multiples, pair plot | One figure holding every variable |
| Network / combinatorial structure | Node-link diagram (TikZ / networkx) | Layouts whose positions look meaningful but are not |
| Process / mechanism | Schematic (left → right or top → bottom) | Arrows with inconsistent meanings |
| How a formula or limit is derived | Derivation storyboard (`explanatory-figures.md` §4) | A single panel with the final formula pasted on |
| How a pattern was discovered | Exploratory sweep, redrawn (`explanatory-figures.md` §2) | Omitting it and stating the pattern as if it were obvious |
| Two quantities in different units against the same x | Two aligned panels sharing the x-axis | Two y-axes on one panel (critique F11) |
| A ratio, speed-up or relative error | The two raw values, with the ratio written next to them | The ratio alone |
| Exact values for a few items | A table in LaTeX | A bar chart of the same numbers, or an image of a table |

## When not to draw a figure

A figure costs the reader a look away from the text; it has to give something the text and the tables
do not. Do not draw one when:

- the same numbers are already in a nearby table (keep the form that serves the claim, never both);
- it would only restate a sentence ("the error decreases") that the text says completely;
- it would be a picture of a table or of an equation: tables stay LaTeX tables, equations stay LaTeX.

This does not relax the explanatory-figure rule: every derivation or proof with a hard step still gets
its figure (`explanatory-figures.md`); what it rules out is a second figure for the same message.

## Common figure types by field (frequent in each journal)

- **Physics**: dispersion / band diagrams; phase diagrams; scaling collapse; theory curve plus data
  points; insets; apparatus schematic.
- **Chemistry**: reaction scheme and substrate scope table; energy profile; catalytic cycle; stacked
  spectra; crystal structure; TOC graphic.
- **Biology**: micrographs (scale bar, separate channels); western blot (molecular-weight markers);
  dot plot with statistical annotations; clustered heat map; volcano plot; UMAP/t-SNE; pathway or
  working-model schematic.
- **Mathematics**: commutative diagrams; constructions (surfaces, knots, polytopes); combinatorial objects
  (Young diagrams, graphs, tilings); numerical experiments (log axes, error decay); algorithm flowcharts;
  **proof pictures and derivation storyboards** (area arguments, extremal configurations, case diagrams).

## Multi-panel layout

- Grid: sketch the panel grid first, on a 2–3 column layout; panel widths are integer fractions of the
  column width.
- Reading order: left to right, top to bottom, the same as the panel letters. In a derivation storyboard
  this order is the order of the argument.
- Panel letters: top left, aligned with the panel frame or the y-axis label (`figstyle.label_panels` does
  this).
- Shared colorbars and legends appear once; panels with the same meaning use the same axis ranges.

## Statistical figures in biology

- Error bars: state whether they are SD, SEM or 95% CI; for inference, CIs are easier to read
  (Krzywinski & Altman 2013).
- Define significance stars in the caption and give exact P values or CIs.
- State what N counts (animals, cells, independent experiments).

## Sources

- Rougier NP, Droettboom M, Bourne PE. Ten Simple Rules for Better Figures. *PLoS Comput Biol* 10(9): e1003833 (2014). doi:10.1371/journal.pcbi.1003833
- Weissgerber TL et al. Beyond Bar and Line Graphs: Time for a New Data Presentation Paradigm. *PLoS Biol* 13(4): e1002128 (2015). doi:10.1371/journal.pbio.1002128
- Krzywinski M, Altman N. Error bars. *Nat Methods* 10: 921–922 (2013). doi:10.1038/nmeth.2659

## Examples

Each principle has concrete numbers and code in `aesthetic-principles.md`; every example figure is
indexed in `gallery.md`. The most used ones:

(picture in the repository, not installed: `extras/paper/gallery/images/g01_before_after_lines.png`)

*Principles 2, 3, 5, 6: default style → final size, gray context plus one accent color, direct labels, log
axes. Script `extras/paper/gallery/scripts/g01_before_after_lines.py`.*

(picture in the repository, not installed: `extras/paper/gallery/images/g02_hero_multipanel.png`)

*Multi-panel layout: schematic → main result → mechanism → quantification, on a 183 mm double-column grid.
Script `g02_hero_multipanel.py`.*

(picture in the repository, not installed: `extras/paper/gallery/images/g03_show_the_data.png`)

*Statistical figures in biology: with the same means and SEMs, the bar chart hides the difference that the
dot plot and half violin show. Script `g03_show_the_data.py`.*

(picture in the repository, not installed: `extras/paper/gallery/images/g15_derivation_storyboard.png`)

*Explanatory figure: why H_n − ln n converges, one step per panel on the concrete case N = 6, with arrows
naming each operation. Script `g15_derivation_storyboard.py`; rules in `explanatory-figures.md`.*

Templates by data type: comparing curves g01; small multiples g05; spectra g06; dose–response g07;
tensors / combinatorial structure g08, g09; 2D functions g10; micrographs g11; derivations g15;
exploration of a numerical pattern g16.
