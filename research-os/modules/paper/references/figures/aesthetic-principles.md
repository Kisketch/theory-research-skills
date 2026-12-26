# Figures with high aesthetic quality: 12 actionable rules

In a paper, "looking good" is not decoration: it means **the reader sees what you want them to see with the least effort**. Each rule below gives: what to do (with concrete values), an example figure, and a code snippet you can copy directly. The example figures are all produced by scripts in this repository; change the data and reuse them.

The code assumes it starts like this:

```python
import sys; sys.path.insert(0, "<skill_dir>/scripts")
import figstyle as fs
fs.use_journal("nature")          # font sizes, line widths, fonts and panel-label format all set for the journal
```

| # | Rule | In one sentence | Examples |
|---|---|---|---|
| 1 | One focus | Only one thing in each figure jumps out | g01, g02 |
| 2 | Grey + one accent color | Background data in grey, the main subject in the accent color | g01, g05, g14 |
| 3 | Three font sizes | Panel labels / labels / annotations; only three sizes | g02 |
| 4 | Three line widths | Axes / background / main subject | g01 |
| 5 | White space and alignment | Align to a grid; white space works better than frames | g02, g13 |
| 6 | Label directly + write the conclusion on the figure | Avoid legends whenever possible | g01, g07 |
| 7 | Clean and honest axes | Remove extra frame lines; few, accurate ticks; the range never hides data | g01, g03, g04 |
| 8 | Multiple panels tell one story | Reading order, same variable same color, shared axes | g02, g05 |
| 9 | Consistency across the paper | matplotlib, LaTeX and Blender use the same colors and fonts | g14, the latex module, the blender module |
| 10 | Restraint with 3D and schematics | 3D only for genuinely 3D data; one visual grammar for schematics | g10, g12, g13, the blender module |
| 11 | Text typesetting is part of the aesthetics | microtype, a single font family, consistent units and numbers | the latex module ex01, ex06 |
| 12 | Aesthetic check before submission | Shrink to final size, convert to grayscale, squint | end of this file |

Explanatory and derivation figures for mathematical arguments (step-by-step panel sequences, exploratory plots, rich captions) follow these 12 rules and the additional rules in `explanatory-figures.md`.

---

## 1. One focus

**What to do**
- First write down "the one sentence this figure must make the reader remember"; then decide which line or point is the main subject.
- Main subject: accent color, line width 1.2–1.5 pt, highest `zorder`, filled markers. Everything else: grey, line width 0.6–0.8 pt, open markers.
- Remove every element that does not serve that sentence: the title (it belongs in the caption), background grid, shadows, 3D effects, frames.

(picture in the repository, not installed: `extras/paper/gallery/images/g01_before_after_lines.png`)

*g01: the same data. Left: matplotlib defaults (jet colors, legend box, grid, title, linear axes). Right: redrawn by the rules on this page; the reader immediately sees "Model C grows the slowest". Script: `extras/paper/gallery/scripts/g01_before_after_lines.py`.*

```python
fig, ax = fs.new_figure("single", height_mm=62)
for name, y in data.items():
    ours = name == "Model C (ours)"
    ax.plot(L, y, "-o",
            color=fs.EDITORIAL[1] if ours else fs.GREY,   # main subject in accent color, the rest grey
            lw=1.2 if ours else 0.7, ms=2.6 if ours else 2.0,
            mfc=fs.EDITORIAL[1] if ours else "white",     # open markers for background data
            zorder=3 if ours else 2, label=name)
```

## 2. Color: grey + one accent color

**What to do**
- Default palette `fs.EDITORIAL`. Each color has a fixed role that does not change anywhere in the paper:

  | Color | hex | Role |
  |---|---|---|
  | Dark blue | `#2E5C8A` | Main condition / first group / "our method" in a cool-toned context |
  | Brick red | `#C8553D` | Emphasis: new result, main subject, key difference |
  | Ochre | `#E0A458` | Third group or secondary emphasis |
  | Sky blue | `#6BA8C8` | Fourth group, or the "treated" partner of dark blue |
  | Ink `fs.INK` | `#222222` | Text and axes (softer than pure black) |
  | Grey `fs.GREY` | `#9A9A9A` | Control group, background data |
  | Light grey `fs.GREY_LIGHT` | `#D9D9D9` | Confidence bands, reference intervals, guide lines |

- At most 4 categories of colored elements in one figure; beyond that, use small multiples (rule 8).
- **Same variable, same color**: if "drug B" is brick red in Fig. 1, it MUST be brick red in Fig. 4.
- Continuous data use perceptually uniform colormaps: sequential data `cividis` / `viridis`; data symmetric about zero `RdBu_r` with 0 at the center; phase `twilight`. Never use `jet` / `rainbow` (see g04).
- Before submission run `python scripts/cvd_check.py fig.png` and check that colors remain distinguishable under color-vision deficiency and in grayscale.

(picture in the repository, not installed: `extras/paper/gallery/images/g14_palette_sheet.png`)

*g14: the recommended palette and how it looks under three types of color-vision deficiency and in grayscale. Under all three simulations, the two closest EDITORIAL colors still differ by ≥ 20.*

(picture in the repository, not installed: `extras/paper/gallery/images/g04_colormaps.png`)

*g04: jet invents "stripe" structure that is not in the data; cividis does not. Use a diverging colormap for signed data and a cyclic colormap for phase.*

```python
# Symmetric diverging colormap: 0 always maps to white
from matplotlib.colors import TwoSlopeNorm
im = ax.imshow(Z, cmap="RdBu_r", norm=TwoSlopeNorm(vcenter=0, vmin=-m, vmax=m))
```

## 3. Fonts: one typeface, three sizes

**What to do**
- One typeface per figure: Nature/Cell/PNAS/ACS use sans serif (Helvetica/Arial); PRL and mathematics journals match the serif TeX font of the main text. `fs.use_journal()` already sets this.
- Three font sizes (Nature as the example, at final size):
  - Panel labels: 8 pt bold (**a**, **b**)
  - Axis labels and tick labels: 7 pt
  - Annotations inside the figure: 6–6.5 pt, never below the journal minimum (Nature 5 pt)
- Axis labels in sentence case: `Relaxation time τ (MC sweeps)`, with the unit in parentheses, not in square brackets or after a slash.
- Variables in italics, units upright: `r"$\tau$ (ms)"`, not `r"$\tau (ms)$"`.
- Do not use bold to emphasize data text; emphasize with color and position.

```python
ax.set_xlabel("System size $L$")                 # sentence case
ax.set_ylabel(r"Relaxation time $\tau$ (MC sweeps)")
ax.text(0.03, 0.97, "slowest growth", transform=ax.transAxes,
        fontsize=6, color=fs.INK, va="top")      # annotation size
fs.label_panels(fig, axes)                       # panel-label size, automatically a/A/(a)
print(fs.report(fig))                            # lists text smaller than the journal minimum
```

## 4. Line widths and markers: three levels

**What to do**
- Axes and ticks 0.5 pt; background data 0.6–0.8 pt; main subject 1.2–1.5 pt. Never thinner than the journal minimum (Nature 0.25 pt, APS/ACS 0.5 pt).
- Marker diameter 2–3 pt; background groups use open markers (`mfc="white"`), the main subject uses filled markers.
- Error bars and confidence bands are lighter than the data lines: error bars 0.5 pt with no caps or small caps; confidence bands as a fill in the same color with `alpha=0.2–0.3`.
- All figures in one paper use the same set of line widths.

## 5. White space and alignment

**What to do**
- Align all panels to one grid: adjust widths and heights with `gridspec`'s `width_ratios` / `height_ratios`, not by moving axes by hand.
- Prefer larger gaps between panels to smaller ones; do not frame panels; separate them with white space.
- Align the axis baselines of neighboring panels (the x axes in one row at the same height).
- Leave 2–3 pt between text and data inside the figure (`label_lines`'s `dx_pt` defaults to 3 pt).

(picture in the repository, not installed: `extras/paper/gallery/images/g02_hero_multipanel.png`)

*g02: a Nature double-column (183 mm) main figure. Schematic (a), main result (b), mechanism (c) and quantification (d) sit on one grid; their widths differ but their edges align, and the color semantics run through all four panels.*

```python
fig = fs.plt.figure(figsize=(fs.width_mm("double") * fs.MM, 95 * fs.MM))
gs = fig.add_gridspec(2, 3, width_ratios=[1.2, 1, 1], height_ratios=[1, 1],
                      wspace=0.45, hspace=0.55)
ax_a = fig.add_subplot(gs[:, 0])     # full-height left column for the schematic
ax_b = fig.add_subplot(gs[0, 1:])    # main result at the top right
ax_c = fig.add_subplot(gs[1, 1]); ax_d = fig.add_subplot(gs[1, 2])
```

## 6. Label directly and write the conclusion on the figure

**What to do**
- With fewer than 6 lines, use no legend box: write each name at the end of its line, in the line's color (`fs.label_lines`).
- Write key numbers directly on the figure: EC₅₀, slopes, p values, differences and confidence intervals.
- Mark an interval that needs explanation with light-grey shading and a short phrase (`fs.emphasise`), not with an arrow and a text box.
- Show a scaling law on a log plot with a slope triangle (`fs.slope_triangle`); this is clearer than "∝ L²" in a legend.
- Micrographs get a scale bar (`fs.scalebar`), not ticks.

(picture in the repository, not installed: `extras/paper/gallery/images/g07_dose_response.png`)

*g07: EC₅₀ is written on the curve; the second panel turns the three curves into the one number the reader actually wants.*

```python
fs.label_lines(ax, fontsize=6)                         # replaces legend()
fs.slope_triangle(ax, 14, 9, 2.0, width_decades=0.35, label="$z=2$")
fs.emphasise(ax, 1e-8, 1e-7, label="therapeutic window")
fs.scalebar(ax_img, 10, "10 µm")                       # scale bar in data units
```

## 7. Axes: clean and honest

**What to do**
- Keep only the left and bottom axes (`fs.despine(ax)`, which also removes ticks on the other two sides); ticks point outward.
- 3–5 ticks at round values; log axes label only decades (10, 100) or 1-2-5.
- **The range MUST NOT hide data**: after setting `ylim`, check whether any point falls outside. (the data module's ex02 ran into this: an upper limit of 1.0 hid a point at 1.05.)
- Bar charts MUST start at 0; dot and line plots may start elsewhere, but the caption must say so.
- For small samples (n < 15), plot every point, not only bars with error bars (g03).

(picture in the repository, not installed: `extras/paper/gallery/images/g03_show_the_data.png`)

*g03: four groups with identical means and SEM. The bar chart (A) shows no difference; the dot plot + median/quartiles (B) and the half violin + raw points (C) reveal the shape of each distribution.*

```python
fs.despine(ax)                                   # keep left and bottom, hide the rest
ax.set_yticks([0.4, 0.6, 0.8, 1.0])
y = np.concatenate([g for g in groups])
assert ax.get_ylim()[0] <= y.min() and y.max() <= ax.get_ylim()[1], "ylim hides data"
```

## 8. Multiple panels: tell one story

**What to do**
- Reading order is left to right, top to bottom, and matches the order in which the text refers to the panels.
- The same variable has the same color and marker in every panel; label shared axes only once (`sharex=True`, label only the bottom row).
- To compare many conditions, use small multiples and redraw the reference curve in grey in every panel, so the comparison happens inside each panel.
- Panel size reflects importance: the main result is the largest panel.

(picture in the repository, not installed: `extras/paper/gallery/images/g05_small_multiples.png`)

*g05 (Science style): each of eight temperatures gets its own panel; the 34 °C reference line is repeated in light grey in every panel, panels above 40 °C switch to the accent color, and axis labels are written only once. Much easier to read than one "spaghetti plot" with eight lines.*

```python
fig, axes = fs.new_figure("double", nrows=2, ncols=3, height_mm=80,
                          sharex=True, sharey=True)
for ax, (name, y) in zip(axes.flat, conditions.items()):
    ax.plot(t, ref, color=fs.GREY_LIGHT, lw=0.8)           # reference, drawn in every panel
    ax.plot(t, y, color=fs.EDITORIAL[0], lw=1.2)
    ax.text(0.04, 0.92, name, transform=ax.transAxes, fontsize=6.5)
for ax in axes[-1]: ax.set_xlabel("Time (h)")
for ax in axes[:, 0]: ax.set_ylabel("Signal (a.u.)")
```

## 9. Consistency across the paper: one set of colors and fonts in every tool

**What to do**
- matplotlib: `fs.EDITORIAL`, `fs.INK`, `fs.GREY*`.
- LaTeX / TikZ / pgfplots: the identically named colors `pcblue`, `pcred`, `pcochre`, `pcsky`, `pcink`, `pcgrey` in `<this skill>/modules/latex/examples/pc-style.tex`.
- Blender: the materials in `<this skill>/modules/blender/scripts/scistudio.py` default to the same hex values.
- Figure fonts belong to the same family as the text font (mathematics papers use TeX fonts throughout; biology and chemistry papers may use a Times-like text font with Helvetica-like figure text, but all figures in the paper MUST match each other).

| Tool | Example | File |
|---|---|---|
| pgfplots | (picture in the repository, not installed: `extras/latex/gallery/ex03_pgfplots.png`) | `<this skill>/modules/latex/examples/ex03_pgfplots.tex` |
| TikZ energy-level diagram | (picture in the repository, not installed: `extras/latex/gallery/ex07_energy_levels.png`) | `<this skill>/modules/latex/examples/ex07_energy_levels.tex` |
| Blender | (picture in the repository, not installed: `extras/blender/gallery/tensor_cube.png`) | `<this skill>/modules/blender/examples/tensor_cube.py` |

## 10. 3D and schematics: restraint

**What to do**
- Use 3D only when the data are themselves three-dimensional or a function of two variables (molecules, lattices, energy surfaces). Put a 2D contour plot next to a 3D surface so the reader can read off values (g10).
- Never add "3D bars" or perspective to 2D data.
- A schematic uses one visual grammar: one box style, one arrow style, one corner radius; new elements in the accent color; inputs and outputs in a different shape (g13).
- Graphical abstract: one left-to-right story in at most three steps, very little text, icons drawn as simple geometric shapes (g12).
- Rendered images: soft three-point lighting, white or plain background, orthographic or long-focal-length camera, little depth of field; add labels outside Blender (see `<this skill>/modules/blender/references/aesthetics-3d.md`).

(picture in the repository, not installed: `extras/paper/gallery/images/g13_method_schematic.png`)

*g13: a method flowchart. Uniform boxes, uniform arrows, numbered steps; only the "new step" is in the accent color.*

(picture in the repository, not installed: `extras/paper/gallery/images/g12_graphical_abstract.png`)

*g12: a Cell-style graphical abstract, 1200 × 1200 px.*

| Blender examples | |
|---|---|
| (picture in the repository, not installed: `extras/blender/gallery/molecule_ballstick.png`) | (picture in the repository, not installed: `extras/blender/gallery/crystal_lattice.png`) |
| Ball-and-stick model of benzene `molecule_ballstick.py` | Crystal lattice `crystal_lattice.py` |

## 11. Text typesetting is part of the aesthetics

**What to do**
- Load `microtype` (fine adjustment of spacing and line ends; paragraphs look noticeably more even).
- Mathematics papers use `newtx` or Latin Modern, with one font family throughout; figure text uses the same fonts.
- Numbers and units with `siunitx`: `\qty{1.53(12)}{\nano\meter}`, `\num{1.2e-5}`; never hand-write `1.2x10^-5`.
- Tables with `booktabs`: three horizontal rules, no vertical rules, numbers aligned on the decimal point.
- Refer to figures and tables with `cleveref`: `\cref{fig:a,fig:b}` produces "Figs. 1 and 2" automatically.
- Use one consistent layout for theorems, lemmas and proofs (before/after comparison in the latex module ex06).
- Run `python <this skill>/modules/latex/scripts/texlint.py main.tex` to catch common typesetting errors.

(picture in the repository, not installed: `extras/latex/gallery/ex01_typography.png`)

*the latex module ex01: the same paragraph; left with common errors (quotation marks, units, ellipses, italic function names), right corrected.*

(picture in the repository, not installed: `extras/latex/gallery/ex02_table.png`)

*the latex module ex02: a booktabs + siunitx table.*

## 12. Aesthetic check before submission

Tick each item:

- [ ] The focus of the figure can be stated in one sentence, and that focus is the most prominent element of the figure.
- [ ] At most 4 categories of colored elements; the same variable has the same color throughout the paper.
- [ ] Only three font sizes; the smallest is ≥ the journal minimum (`fs.report(fig)` gives no warnings).
- [ ] Three line widths; no line below the journal minimum.
- [ ] No title, no background grid, no extra frame lines, no 3D decoration.
- [ ] No legend box when there are fewer than 6 lines.
- [ ] Key numbers are written on the figure.
- [ ] No axis range hides a data point; bar charts start at 0.
- [ ] Panels are aligned to a grid; the reading order matches the text.
- [ ] Printed at final size, or shown on screen at 100%, every piece of text is readable.
- [ ] `cvd_check.py`: still distinguishable under color-vision deficiency and in grayscale.
- [ ] `check_figure.py`: size and font embedding pass.
- [ ] `figstyle.critique(fig)` (printed by `save`) reports nothing, or each finding is justified.
- [ ] The figure agrees with the paper's design brief: `design_audit.py --figures` is clean
  (`../design/paper-design.md`).
- [ ] Squint (or shrink to a thumbnail): the focus still jumps out first.

## 13. Automatic critique (`figstyle.critique`)

`figstyle.save(fig, ...)` calls `critique(fig)` before writing and prints one line per finding; call it
yourself with `print("\n".join(fs.critique(fig)))`. Pass `palette=[...]` to also check the colours
against the paper's palette. The rules, each tied to a section above:

| Id | Finding | Section |
|---|---|---|
| F0 | `report(fig)` findings: size or minimum font and line width of the journal | 3, 4 |
| F1 | two pieces of text overlap | 5, 6 |
| F2 | more than three font sizes | 3 |
| F3 | more than three line widths | 4 |
| F4 | a legend box with four entries or fewer on a line plot: label the lines directly | 6 |
| F5 | a rainbow colour map (jet, hsv, rainbow, nipy_spectral, turbo, ...) | 2 |
| F6 | more than four accent colours in a panel, or a colour outside the given palette | 2, 9 |
| F7 | a full box frame on a data panel (skipped when the maths/physics box-axes convention is on) | 7 |
| F8 | more than seven labelled ticks on an axis | 7 |
| F9 | an axis with a scale but no label | 7 |
| F10 | a panel title that is not a panel letter with a short step name | 6, 8 |
| F11 | two y-axes on one panel (`twinx`): draw two aligned panels that share the x-axis | 7, 8 |
| F12 | a callout drawn across a data line with no halo: move it, or `fs.halo(text)` | 5, 6 |

These are heuristics. A finding that is a deliberate choice (a legend because the lines cross ten times)
is kept, with the reason in a comment next to the plotting code.

## 14. Subtraction pass: remove until removing hurts

A figure is finished when nothing more can be taken out, not when nothing more can be added. After the
figure is drawn and `critique` is clean, go through its elements one at a time (gridlines, a frame, a box
around a label, a second tick label, an arrowhead, a legend entry, a panel, a colour, a word in a label)
and ask: if this were gone, would the reader misread the figure or need the text to understand it? If
not, delete it. Then use the space that frees up to make the subject bigger: larger markers on the points
the caption talks about, a taller panel, labels closer to what they name.

- Start from the subject alone, drawn large, and add framing only when the figure fails without it.
- Show each number once. A value written on the figure is not repeated in a legend or an inset table.
- A figure that shows the same numbers as a nearby table is cut, or the table is: never both.
- No figure number, source line or title inside the picture: the caption and the LaTeX
  `\caption` carry them.
- Keep the text that has to cross a line or a filled area readable with a thin outline in the background
  colour (`fs.halo`), not with a white box around it.
- A ratio or speed-up is written with the two values it compares: "3.2× (12 s → 3.8 s)", not "3.2×" alone.
- Two quantities with different units against the same x go in two aligned panels with a shared x-axis,
  not on one panel with two y-axes: with two axes the crossing point of the curves means nothing.

## 15. Look at the finished figure before it goes into the paper

The checkers read the plotting objects; they cannot see what the reader sees. Open the final PNG at the
size it will be printed (and the PDF page it sits on) and check, item by item, against the text, the
caption and the notation table:

1. **Words**: every label is spelled as in the text; no word is cut off at the edge of a panel.
2. **Symbols**: every symbol is the one the text uses, with the same subscripts and font
   (`scripts/figure_text_check.py` does the mechanical part).
3. **Values**: every number written on the figure is the number the text states and the script
   computed; units are given once and are the same as in the text.
4. **Arrows and leader lines**: each arrow points in the direction of the step the text describes; each
   leader line ends on the thing its label names, not next to it.
5. **Colours and legend**: each colour means what the caption and the palette say; legend swatches match
   the lines they name.
6. **Axes**: ticks evenly spaced unless the axis is labelled log or shown broken; the ranges of panels
   that are compared are the same.
7. **Clipping and crowding**: no marker, label or arrowhead is cut by the panel edge or hidden under
   another element.
8. **Panels**: the panel letters follow the reading order, and the caption describes the panels in that
   order.

Fix what you find **once**, redraw, and look again. If the same item is still wrong after that, do not
keep redrawing: use a simpler form (one panel instead of three, a table instead of a dense chart, TikZ
instead of a hand-tuned layout) or drop the figure and say in the text what it would have shown. Record
the decision in a comment next to the figure script.

## 16. Soft geometry: one family of shapes for every schematic

Schematics drawn with square boxes, heavy black outlines, straight arrows meeting boxes at their corners
and labels boxed onto the lines look stiff and cluttered, and two such figures rarely look alike. Draw
every schematic (roadmap, symbol map, logic map, mind map, explainer, operation figure) from the same few
shapes: `scripts/diagram.py` in matplotlib, `templates/latex/soft-figures.tex` in TikZ.

- **Corners**: every box rounded with the same radius, about 1.6 mm at print size, whatever the box size.
  Matrices get round parentheses, not square brackets with corners.
- **Edges**: thin (0.5 pt) and tinted with the box's colour; the fill a light tint (10-20 %). A heavier
  edge (about 1 pt) only on the result.
- **Arrows**: start and end on a box edge (not a corner), leave and enter at right angles to the edge,
  and curve smoothly between (`diagram.connect`, TikZ `out=0, in=180`). No zig-zag elbows, no long
  diagonals across other boxes. Arrowheads small and rounded (`Stealth[round]`), in proportion to the
  line.
- **Line ends**: round caps and round joins everywhere.
- **Labels on lines**: set beside the line on a thin halo (`diagram.beside`), never in a box on top of it.
- **Sizes**: boxes in one row have the same height; boxes that play the same role have the same width.
- **Mind maps**: branches as tapering curves in one colour each, leaves as free text; no boxes except the
  centre (`diagram.mindmap`).
- **Colour**: the kinds in `diagram.kinds()` (data, parameter, assumption, derived, result) mean the same
  thing in every figure and in TikZ.

`extras/paper/gallery/images/style-before-after.png` shows the symbol map of the sample paper in the old
and the new style; g21 shows a proof step as boxes of words and as an operation figure.

## Sources

- Rougier, Droettboom & Bourne (2014), *Ten Simple Rules for Better Figures*, PLoS Comput Biol 10(9): e1003833.
- Crameri, Shephard & Heron (2020), *The misuse of colour in science communication*, Nat Commun 11: 5444.
- Weissgerber et al. (2015), *Beyond bar and line graphs*, PLoS Biol 13(4): e1002128.
- Okabe & Ito, *Color Universal Design*; the color-vision-deficiency simulation of Machado, Oliveira & Fernandes (2009).
- Nature figure guidelines (font sizes, line widths, widths); journal-specific numbers are in `references/journals/`.
- Sections 14 and 15 (the subtraction pass, look at the rendered figure and fix once) take ideas from the research-visuals skill of Google's demolab (Apache-2.0), rewritten for papers.
- Section 16 (soft geometry) draws on the TikZ engineering notes of 0xe1337/thesis-figure-skill (MIT: rounded corners, arrowheads that scale with the line, `bending` for curved arrows), rewritten; the values are ours.
- The specific values on this page (three font sizes, three line widths, ≤ 4 colors) are the editors' recommendations, synthesized from the sources above and from figures published in top journals; they are not hard journal requirements.
