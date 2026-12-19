# TikZ / pgfplots / tikz-cd / chemfig: style templates

All examples share the colours in `../examples/pc-style.tex`. Common rules:

- **Three line weights**: main objects 1.0–1.4 pt, secondary 0.6 pt, auxiliary lines 0.4 pt dashed.
- **Colour**: one accent colour (`pcred` or `pcblue`) + greys; objects of the same kind share a colour.
- **Font size**: the same as the caption or one size smaller (`\small` / `\footnotesize`); a figure MUST NOT use a third font size.
- **Arrows**: always `-{Stealth[length=2.2mm]}`.
- **Alignment**: use the `positioning` library (`below=of a`) and `node distance`; do not place nodes by hand-typed coordinates.

For figures whose job is to explain a construction or a derivation step by step (sequences of panels,
annotations, concreteness rules), read `../../paper-craft/references/figures/explanatory-figures.md`
first; the TikZ styles below are how to draw them.

## 1. Schematics (flows, structures, energy levels)

- Energy-level diagram: `../examples/ex07_energy_levels.tex`. Levels are thick black lines, lasers are
  coloured solid arrows, spontaneous decay is a grey wavy arrow, detuning is a thin double-headed arrow;
  labels go above or below a level, never on top of the line.
- Flow chart: `../../paper-craft/templates/latex/tikz-snippets.tex`, part 4; new steps in the accent colour, the rest grey.
- Define styles instead of setting options on each node:

```latex
\tikzset{
  box/.style={draw=pcgrey, line width=0.6pt, rounded corners=2pt, minimum height=7mm, inner xsep=6pt},
  main/.style={box, draw=pcred, fill=pcred!7, line width=1pt},
  dep/.style={-{Stealth[length=2.2mm]}, line width=0.6pt, pcgreydark},
}
```

## 2. pgfplots data plots

Template: `../examples/ex03_pgfplots.tex` (89 mm wide, 7 pt sans-serif, left and bottom axes only, ticks pointing outward).

```latex
\pgfplotsset{compat=1.18,
  pc/.style={width=89mm, height=58mm, font=\fontsize{7}{8}\selectfont,
    axis lines*=left, tick align=outside, major tick length=2.5pt, clip=false},
  ctx/.style={pcgrey, line width=0.8pt, smooth, no markers},
  hero/.style={pcred, line width=1.4pt, smooth, no markers}}
```

- When there is a lot of data, or statistics or fitting are needed, produce the PDF in Python
  (`paper-craft/scripts/figstyle.py`) and `\includegraphics` it. pgfplots suits plots with few curves
  that must match the body font exactly.
- Read large datasets from a file with `\addplot table {data.dat};`; do not write thousands of points into the .tex.
- Label curves directly at their ends (`\node[anchor=west] at (axis cs:10.1, y) {...}`); avoid legends where possible.

## 3. tikz-cd commutative diagrams

```latex
\begin{tikzcd}[column sep=large, row sep=large]
  A \otimes B \arrow[r, "f\otimes g"] \arrow[d, "\mu"'] & A' \otimes B' \arrow[d, "\mu'"] \\
  C \arrow[r, "h"', color=pcred] & C'
\end{tikzcd}
```

A newly constructed map may use the accent colour; everything else is black. Use `'` to put a label on
the other side of the arrow so it does not collide with other arrows.

## 4. chemfig / mhchem

Template: `../examples/ex05_chemistry.tex`.

- Reaction conditions: reagents above the arrow; solvent, temperature and time below: `\arrow{->[\ce{MnO2}][CH$_2$Cl$_2$, rt, 2 h]}`.
- Put the functional group that changes in the accent colour: `\chemfig{*6(=-=(-\color{pcred}{CHO})-=-)}`.
- Atom labels use the body font: `\renewcommand*\printatom[1]{\ensuremath{\mathsf{#1}}}` (when the body text is sans-serif).
- Draw complex structures (macrocycles, proteins, crystals) in ChemDraw / ChemDoodle or Blender
  (`../../paper-blender`); use chemfig only for small and medium molecules.
- ACS journals usually require ChemDraw's ACS Document 1996 style (bond length 14.4 pt, line width 0.6 pt,
  **(unverified)**: follow the journal's author guidelines).

## 5. Externalizing to speed up compilation

```latex
\usetikzlibrary{external}\tikzexternalize[prefix=tikz-cache/]   % requires -shell-escape
```

Alternatively, as this skill does, make each figure a separate `standalone` file, compile it to PDF and `\includegraphics` it.
