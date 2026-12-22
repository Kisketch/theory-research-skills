# See first, derive second: observation figures, symbol maps and roadmaps

A person working on a problem rarely starts from the formula. They plot something, notice that it looks
like something or that some quantity stays put, and only then try to prove it. Machine-written papers skip
the looking: the result is announced and the derivation follows, so the reader can check it but cannot see
where it came from. When a paper has many symbols the problem doubles: the reader also has to hold in their
head what each symbol is, where its value comes from and what it is used for.

Three kinds of figure fix this, and each has a fixed place in the paper and a sentence pattern that goes
with it. A worked sample with all three, before and after:
`extras/paper/examples/symbol-map/` (`before.tex`, `after.tex`, `make_figures.py`).

| Figure | Where | What it answers | How to draw it |
|---|---|---|---|
| Roadmap | Introduction | How do the parts fit, and what does each hand to the next? | `symbol_map.py roadmap` |
| Observation figure | Just before the result it suggests | What did we see that made us expect the result? | plotting code + `figstyle` |
| Symbol map | Before the first derivation that uses the symbols | What is each symbol, where does it come from, what does it feed? | `symbol_map.py draw` |

## 1. Observation first

Before a main result, show what suggested it and say in words what the figure shows. The pattern is three
sentences, in this order:

1. **What to look at.** "Figure 2b plots the infected share against the susceptible share instead of time."
2. **What it shows.** "Each curve turns at a level that depends on $R_0$ alone: 0.67, 0.40 and 0.25."
3. **What it suggests.** "The picture suggests that the peak comes when a fraction $1/R_0$ is still
   susceptible." Then state the result, then prove it.

Rules:

- The figure must show the property, not just the data. If the property only appears after a change of
  axis, a rescaling or a subtraction, draw that version (here: $I/N$ against $S/N$, not against $t$), and
  say in the text that the change of axis is the clue.
- Check every fact the text reads off the figure in the script that draws it (`assert` the peak positions,
  the limits, the count), so the figure cannot drift away from the text.
- Label simulated or illustrative data as such in the panel title or caption ("(simulated)").
- Read the figure in the text before the statement. A figure the text never reads is decoration;
  `intro_audit.py` flags a figure that is never referred to (I21) and a paper whose results all arrive
  without anything seen first (I19).
- Only report a route of discovery that is true. If the result was known and you checked it by simulation,
  say "the simulation shows", not "we discovered".

## 2. The symbol map

When a paper has about ten or more named quantities, draw one figure that maps them: one box per symbol,
with what it means, what kind of thing it is, and where its value comes from; arrows from each quantity to
those built from it. The map goes before the derivation, and the derivation then builds the map from left
to right, one subsection per derived box, so the reader always knows which box they are in.

Kinds, each with its own colour (from the paper's palette, `figstyle.EDITORIAL`):

| Kind | Meaning | Box |
|---|---|---|
| data | measured or given (census, survey, dataset) | white, grey border |
| parameter | fitted or chosen | sky tint |
| assumption | a modelling choice (homogeneous mixing, independence) | amber tint |
| derived | built from others by an equation | navy tint |
| output | a result the paper is about | red tint, labelled "result" |

Write the spec once and generate both the figure and the notation table from it, so they cannot disagree:

```toml
[[symbol]]
id = "R0"
tex = 'R_0'
meaning = "cases from one case when all are susceptible"   # short: four lines at most in the box
kind = "derived"
eq = "eq:R0"                                                # the label of the equation that builds it
from = ["beta", "gamma"]                                    # what it is built from
```

```
python scripts/symbol_map.py draw spec.toml -o fig-symbols        # the figure
python scripts/symbol_map.py table spec.toml -o notation.tex      # the matching notation table
python scripts/symbol_map.py check spec.toml paper.tex            # M1-M4: map and paper agree
```

`check` flags a symbol that is in the map but never in the mathematics (M1), an equation label the map
names but the paper does not define (M2), and a map the text never points to, or points to only late (M3);
it notes symbols in displayed mathematics that the map does not have (M4).

Rules:

- Keep meanings short (the script warns above four lines) and in plain words; the table can say more.
- Inputs sit next to what they feed: the layout pulls each input one column left of its nearest child,
  so arrows do not skip columns.
- The caption says how to read the map ("arrows run from a quantity to those built from it") and which
  section builds which boxes. The text says the same once, and then refers to the map whenever a symbol is
  reused far from its definition.
- For a model with many indexed quantities ($h_1,\dots,h_6$), draw one box for the family, not six.

## 3. The roadmap

A paper with several parts (five or more sections, or a model with several sub-problems) gets an overview
figure in the introduction: one box per part, and on each arrow the symbol or object that one part hands to
the next ($S^*/N$, $R_0$, the zones, $u^*$). Then the text reads the arrows: "Section 2 reads the peak level
off the simulations; Section 4 turns it into the threshold $R_0$ ...". The arrow labels are what make the
roadmap more than a table of contents.

```toml
[[node]]
id = "r0"
title = "2. The threshold $R_0$"
items = ["$I$ grows iff $\\beta S/N > \\gamma$", "$R_0 = \\beta/\\gamma$"]
col = 1
row = 0

[[edge]]
from = "r0"
to = "peak"
label = "R_0"            # mathtext; what travels along the arrow
```

`python scripts/symbol_map.py roadmap roadmap.toml -o fig-roadmap`. Mark the box that holds the paper's
answer with `final = true`.

## 4. One style for every figure

The figures of one paper should look as if one person drew them on one day:

- one palette (`figstyle.EDITORIAL`), with the same colour meaning the same thing in every figure (in the
  sample: navy = derived, red = result, in the map, the roadmap and the plots);
- one font family and at most three sizes, none below the journal's smallest (`figstyle` journal `min_pt`;
  `fs.save` refuses text below it, F0, and overlapping text, F1);
- one line weight for data, a thinner one for guides; one marker shape for "the point the text talks about";
- panel labels in one format, inside the figure (`fs.label_panels`);
- a legend that carries values (the 0.67 / 0.40 / 0.25 at the dashed lines) rather than only names, and
  text right after the figure that interprets those values.

Write the choices once in `design.toml` and run `design_audit.py`: D2 flags figure fonts that differ from
the body, D4 colours outside the palette.

## 5. Checks

| Code | Tool | Flags |
|---|---|---|
| I18 | `intro_audit.py` | ten or more named quantities and no figure or table that maps them |
| I19 | `intro_audit.py` | no theorem or proposition preceded by a figure, table, computation or simulation |
| I20 | `intro_audit.py` | five or more sections and no overview or roadmap figure |
| I21 | `intro_audit.py` | a figure the text never refers to |
| M1-M4 | `symbol_map.py check` | the map and the paper disagree (see §2) |
| D2, D4 | `design_audit.py` | figures in another font or outside the palette |
