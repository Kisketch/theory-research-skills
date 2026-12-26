# Explanatory figures: drawing to find results and to explain them

Researchers draw all the time. They plot a quantity to see how it behaves, drag a point in a
dynamic-geometry program to see what stays fixed, sketch the three smallest cases, and only then write a
proof. Their first drafts are full of pictures, each with a long explanation, because the pictures are how
they understood the result. A machine-written paper usually has none of this: the result appears, then
the formulas.

The first explanatory figure belongs in the introduction: Figure 1 shows the argument on a small case (the
obvious attempt failing, the clue, the key step, the extremal object), so that the text of the introduction
and the picture explain each other. Which kind to draw: `../writing/line-of-thought.md` §4;
a worked sample: `extras/paper/examples/line-of-thought/make_figure.py`.

When a paper has many symbols, or a main result was suggested by something seen, also read
`symbol-maps.md`: the observation figure before the result, the symbol map before the derivation, the
roadmap in the introduction, and one style for all of them.

This file covers two uses of figures that data-figure guides (`figure-design.md`) do not:

1. **Exploratory figures**, drawn during research to get ideas (research-os phase P3).
2. **Explanatory figures**, drawn for the paper to show how a result is derived or why it holds, usually as
   a sequence of panels.

All the general rules (final size, one accent color, direct labels, fonts) in `aesthetic-principles.md`
still apply. Working examples: `extras/paper/gallery/images/g15_derivation_storyboard.png` (explanatory) and
`extras/paper/gallery/images/g16_exploration_sweep.png` (exploratory), with scripts in `extras/paper/gallery/scripts/`.

## 1. Kinds of explanatory figure

| Kind | What it shows | Typical use |
|---|---|---|
| Derivation storyboard | One argument as 3–6 panels, one step per panel, on one concrete instance | How a formula, bound or limit is obtained (g15) |
| Exploratory sweep | A quantity over a parameter range, then rescaled to reveal the next pattern | How a conjecture or asymptotic term was found (g16) |
| Proof picture | A single configuration with the objects of the proof labelled | Area/length comparisons, constructions, bijections |
| Extremal configuration | The optimizer (and near-optimizers) drawn, with the objective value | Why the bound is sharp; what equality looks like |
| Counterexample | The configuration that breaks a weaker or more general statement, with the violated quantity marked | Why a hypothesis is needed |
| Case diagram | The parameter space divided into the cases of the proof, each region labelled with its lemma | Proofs by cases; regime diagrams in physics |
| Before / after | The object before and after a transformation (a change of variables, a reduction, a degeneration) | Steps that change the shape of the problem |
| Small multiples | The same object for 4–12 parameter values, shared axes | What changes and what stays fixed as a parameter moves |
| Operation figure | One formal step (a double count, a conditioning, a matrix product, a swap of sums, a bijection) drawn on a small concrete object, values written on it | Every step that acts on a graph, a probability space, a matrix, a double sum or a map; catalogue in `operation-figures.md` (g17-g19) |

## 2. Exploratory figures during research (P3)

### 2.1 The loop

Exploration is a loop, not a single plot. g16 shows three turns of it:

1. **Plot the quantity** on axes chosen to expose structure: log-log for power laws, semilog for
   exponential behaviour, the difference `f − g` or the ratio `f/g` for an inequality.
2. **Read off a pattern** and write it as a sentence: "straight line of slope −1, so e_n ≈ c/n".
3. **Rescale to test it**: multiply by the conjectured rate, subtract the conjectured term, divide by the
   conjectured shape. If the pattern is right, the rescaled quantity tends to a constant.
4. **Plot the residual** and repeat from step 2. Stop when the residual is noise, or when the next term is
   not needed for the result.

Each turn is one attempt in the research log, with the figure as `--artifact` and the previous figure as
`--origin` (`../../../../references/exploration.md` §2 and §4).

### 2.2 What to draw first

| Problem | First figure |
|---|---|
| Inequality `f ≤ g` | `f` and `g`, or `g − f`, or `f/g`, over the parameter range; mark near-equality |
| Sequence or sum | Terms and partial sums, linear and log-log; error against the conjectured asymptotic |
| Geometry | The configuration for 3–4 parameter values side by side |
| Combinatorics | All objects for `n = 1, 2, 3, 4`, drawn; counts tabulated next to them |
| Extremal problem | Best configurations from a numerical search, drawn; the objective against a parameter |
| Dynamics / iteration | Orbits from several starting points; a phase portrait or cobweb plot |
| Algebraic structure | Matrices or tensors drawn as colored grids (g08), before and after the operation |

### 2.3 Rules for exploratory figures

1. **Compute accurately enough to trust the picture.** A rescaled error multiplies rounding noise; use
   exact or high-precision arithmetic (g16 uses 40 digits with `mpmath`) whenever you rescale by a growing
   factor. State the precision in the script.
2. **Sweep instead of dragging.** You cannot drag a slider. Draw 6–12 parameter values as small multiples
   with shared axes, or save an animation. Choose values that include the extremes and the place where
   something seems to happen.
3. **Name files by content**: `scratch/figures/error-rescaled-n1-4000.png`, not `fig3.png`. Keep the script
   next to it.
4. **Write the observation down** in the attempt's `--lesson` or the round summary, as a sentence that
   could be false: "n·e_n → 1/2 from below; no oscillation".
5. **Exploratory figures are never evidence.** A figure suggests; a proof or a certified computation
   establishes.

## 3. Dynamic tools: GeoGebra, Desmos and others

Dynamic geometry and graphing tools are how many researchers explore: drag a point, watch what is
invariant. An AI cannot operate their graphical interface, but it can write the input that builds the
construction, so the human can open it and drag. Do this when the configuration has a continuous
parameter the human would want to move, or when the user asks for it.

1. Write the construction as a list of commands, one per line, in the tool's input syntax.
2. Save it as `scratch/figures/<name>.ggb.txt` (GeoGebra) or `<name>.desmos.txt` (Desmos), with a comment
   block at the top saying what to drag and what to watch.
3. In the log, record the attempt with the command file as `--artifact`. If the human reports what they
   saw, record that as a separate attempt whose `--origin` is "human exploration of <file>".
4. Never claim to have run or looked at the construction yourself. Reproduce what you need in Python
   (a sweep, §2.3) and say that you did.
5. The command names below follow the GeoGebra and Desmos documentation; if the user reports an error,
   check the tool's manual rather than guessing.

GeoGebra (paste line by line into the Input bar), for the picture behind g15:

```
n = Slider(2, 30, 1)
f(x) = 1 / x
bars = Sequence(Polygon((k, 0), (k + 1, 0), (k + 1, 1 / k), (k, 1 / k)), k, 1, n - 1)
D = Sum(Sequence(1 / k, k, 1, n - 1)) - ln(n)
Text("D_n = " + D, (n / 2, 1.2))
```

Drag `n`; watch the red gaps between the bars and the curve shrink and `D` increase towards 0.5772….

Desmos (paste each line as an expression; a bare `n=6` becomes a slider):

```
n=6
f(x)=\frac{1}{x}
y=\frac{1}{\operatorname{floor}(x)}\left\{1\le x<n\right\}
D=\sum_{k=1}^{n-1}\frac{1}{k}-\ln n
```

Other routes, when the user works in them:

| Tool | Use | Output |
|---|---|---|
| matplotlib `widgets.Slider` / ipywidgets `interact` | A Python figure the human can drag in a notebook | Script in `scratch/figures/`; for the log, also save a small-multiples PNG of the same sweep |
| SageMath `@interact` | Algebraic and number-theoretic explorations | Sage notebook cell |
| manim | An animation of a derivation for a talk or supplementary video | `.py` scene + rendered `.mp4` |
| TikZ / pgfplots | Final, static version of a construction for the paper | `../../templates/latex/tikz-snippets.tex` |

## 4. Derivation storyboards

A derivation storyboard is the figure that a careful lecturer draws on the board while proving a result:
the same picture, changed one step at a time. It is the most valuable figure in a theoretical paper and
the one AI drafts most often omit.

### 4.1 Plan it in the outline

In `outline.md` (figure storyboard), list for each key step of the proof one row: the step, what the
panel draws, what changes from the previous panel, and the operation that the arrow will name. Three to six
panels. If a step cannot be drawn, it stays in the text; do not draw an abstract blob for it.

### 4.2 Rules

1. **One concrete instance throughout.** Pick specific parameter values (N = 6 in g15) and draw actual
   objects at actual coordinates. A symbolic sketch with unlabeled curves explains nothing.
2. **Choose a generic instance, not a degenerate one.** Avoid values where coincidences happen (a
   symmetric triangle, n = 1, collinear points) unless the degenerate case is the point. Small enough to
   see every piece, large enough to show the pattern: usually 4–8 pieces.
3. **One step per panel.** Each panel differs from the previous one by exactly the operation named on the
   arrow. Keep coordinates, axis ranges, colors and line styles the same across panels so the eye sees only
   the change.
4. **Arrows name operations.** The text on an arrow is a verb phrase from the proof: "subtract the area",
   "slide into [0, 1]", "multiply by n". Not "then", not "→" alone. Use `None` (no arrow) where the
   reading order is obvious, for example at the end of a row.
5. **Callouts give numbers.** Mark the quantities of the proof with their actual values on this instance:
   `a₁ = 1 − ln 2 = 0.307`. A reader can check a number; they cannot check "small".
6. **Use the paper's notation.** Every symbol on the figure is the symbol used in the text, defined in the
   caption if not in the panel.
7. **Color has one meaning per figure.** In g15, gray = the sum, red = the error pieces, blue hatching =
   the triangles that give the lower bound. Say so in the caption.
8. **The last panel connects to the statement.** It shows the result (the limit, the bound, the
   inequality) and, if possible, its general-n behaviour, so the reader sees that the instance was typical.
9. **Panel titles are short step names** ("the gaps are slivers"), lower case, at most about 5 words.

### 4.3 Drawing it with `storyboard.py`

```python
import sys; sys.path.insert(0, "<skill_dir>/scripts")
import figstyle as fs, storyboard as sb
fs.use_journal("math")
fig, axes = sb.new_storyboard(["bars above the curve", "the gaps are slivers",
                               "slide slivers onto [0, 1]", "the sums converge"],
                              column="wide", nrows=2, height_mm=118)
# ... draw each step in axes[0], axes[1], ... with the same coordinates and colors
sb.connect(fig, axes, ["subtract\narea", None, None])     # arrows between panels in the same row
sb.callout(axes[1], (1.25, 0.93), r"$a_1 = 1-\ln 2 = 0.307$", (2.1, 0.85))
sb.mark(axes[3], 6, 0.49, r"$n=6$")
print(sb.caption_skeleton(["...", "...", "...", "..."], takeaway="..."))
fs.save(fig, "fig_derivation")
```

`connect` draws arrows only between panels in the same row and leaves the gap needed for the label;
`caption_skeleton` prints a caption with one sentence per panel to fill in. Copy
`extras/paper/gallery/scripts/g15_derivation_storyboard.py` for a complete example.

In TikZ, draw the panels as a `\matrix` or a row of `scope`s with the same coordinate system, and put the
operation on the connecting arrow with `node[above]` (`../../../latex/references/tikz-pgfplots.md`).

## 5. Captions and annotations

An explanatory figure needs a long caption. One line under a four-panel derivation figure is a defect.

Order of the caption:

1. **Takeaway** (one sentence): what the figure shows and why it matters. "Why H_n − ln n converges to
   Euler's constant."
2. **Panel by panel**, in reading order, one or two sentences each: what is drawn, what changed from the
   previous panel, what to notice. "(b) Subtracting the area under y = 1/x leaves one sliver a_k per bar;
   their total is D_6 = 0.492."
3. **Key**: every symbol, color, line style and hatching not defined in the panels.
4. **Special versus general**: which features are particular to the instance drawn (N = 6) and which hold
   in general. "The picture is drawn for N = 6; panels (c) and (d) hold for every N."

Length: a derivation storyboard caption is typically 60–150 words; an exploratory figure 40–100 words; a
single proof picture at least 25 words and two sentences (`texlint.py --layout` checks the minimum).

Annotations on the figure itself:

- Label objects directly with their symbols; do not use a legend for fewer than five items.
- Put numbers next to what they measure, with a thin leader line when needed (`sb.callout`).
- Mark the instance used in the earlier panels on the general plot (the boxed n = 6 point in g15(d)).
- Text inside panels is the figure's font size or larger (`fs.report(fig)` lists anything too small).

## 6. From exploratory figure to paper figure

1. Find the exploratory figures that led to results: `log/provenance.md`, Figures column.
2. For each, decide: main text (it shows why the result is plausible or how it was found), supplementary
   material, or omitted (write the reason in `outline.md`).
3. Redraw it at the journal size into `paper/figures/` with the journal style. Keep the original in
   `scratch/figures/` unchanged.
4. Recompute with the final code and precision; do not reuse an exploratory PNG.
5. Reference it from the provenance sentence or "how we found this" remark (`../writing/exposition.md`).

## 7. Checklist

- [ ] Every key step that has a geometric, combinatorial or analytic picture has a figure, or
      `outline.md` says why a figure would not help.
- [ ] Each derivation storyboard uses one concrete, generic instance with actual coordinates and values.
- [ ] Consecutive panels differ by one named operation; coordinates and colors stay fixed.
- [ ] Every arrow names an operation; every callout gives a number.
- [ ] Every symbol on the figure matches the text and is defined.
- [ ] The caption has the four parts of §5 and the length given there.
- [ ] Exploratory figures used in the paper are recomputed and redrawn, and are referenced from the text.
- [ ] Any GeoGebra/Desmos construction is described as something the human ran, never as something the AI
      saw.
