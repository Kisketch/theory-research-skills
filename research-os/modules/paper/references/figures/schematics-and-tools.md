# Drawing and design tools: which tool does what

## Principles for choosing a tool
- **Draw data figures with code** (reproducible; change the data and redraw): matplotlib / seaborn (Python), ggplot2 (R), Makie.jl (Julia), pgfplots (LaTeX).
- **Draw schematics in a vector editor or TikZ**: Inkscape (free), Adobe Illustrator, Affinity Designer, Figma. For mathematical and physics schematics prefer TikZ (its fonts match the text exactly).
- **Do the final assembly in a vector editor**: place the PDF/SVG panels exported from code in Inkscape/Illustrator, align them and add panel letters (or do it all in matplotlib; see `scripts/figstyle.py`).
- **Always keep the source files**: scripts, data, .svg/.ai, .tex. Revisions after submission need them.
- For exploration during research (dynamic geometry, parameter sweeps, small-case drawings) and for multi-step derivation figures, see `explanatory-figures.md`.

## Tool list

### Data visualization
| Tool | Best for | Notes |
|---|---|---|
| matplotlib | general purpose, most control | this skill's `styles/*.mplstyle` and `scripts/figstyle.py` are built on it |
| SciencePlots | journal style package for matplotlib (science / nature / ieee etc.) | MIT license, author John Garrett; `pip install SciencePlots` |
| seaborn | statistical plots (distributions, regression, heat maps) | built on matplotlib; this skill's styles can be layered on top |
| ggplot2 + ggpubr / cowplot / patchwork | statistical plots and panel assembly for R users | `theme_classic()` is close to journal style |
| pgfplots | data figures drawn directly in LaTeX | fonts match the text; suits mathematics and theoretical physics |
| Makie.jl | Julia, high performance, 3D | |
| Origin / GraphPad Prism | GUI tools common in labs | before export, set the journal's size and fonts; export PDF/EPS |
| ParaView / VMD / PyMOL / ChimeraX | volume data, molecule and protein structure rendering | use the rendering as a bitmap panel (≥300 dpi) |

### Schematics / illustrations
| Tool | Best for | Notes |
|---|---|---|
| TikZ / PGF | mathematical figures, physics schematics, flowcharts | templates in `templates/latex/tikz-snippets.tex` |
| tikz-cd | commutative diagrams | the standard in mathematics papers |
| Asymptote | 3D mathematical graphics | integrates with LaTeX |
| Inkscape | free vector editing, panel assembly | open source |
| Adobe Illustrator / Affinity Designer | professional vector editing | Nature accepts .ai source files |
| BioRender | biological schematics, graphical abstracts | commercial; publication is subject to its license terms (usually a paid plan or an acknowledgment); confirm before submission |
| ChemDraw | chemical structures, reaction schemes | the de facto standard for ACS / Wiley journals; use the "ACS Document 1996" style |
| Blender | high-quality, cover-grade 3D renderings | commonly used for covers and TOC graphics |
| Figma | layout, graphical abstracts | online collaboration |

### Checking tools
| Tool | Purpose |
|---|---|
| `scripts/cvd_check.py` (this skill) | color-vision-deficiency simulation + grayscale preview |
| `scripts/check_figure.py` (this skill) | size, font embedding and page size checks |
| Color Oracle | real-time desktop color-vision-deficiency simulation (free) |
| pdffonts (poppler) | check whether fonts in a PDF are embedded |

## Existing agent skills for paper writing and figures (can be combined with this skill; see each repository for its license)
| Project | Content | License |
|---|---|---|
| K-Dense-AI/claude-scientific-writer | scientific writing plugin: several skills, including searching and verifying literature before drafting, LaTeX to PDF, and peer-review scoring | MIT |
| scientific-visualization in K-Dense-AI/claude-scientific-skills | publication-grade matplotlib/seaborn figures, journal presets, color-blind-safe palettes | see repository |
| ChenLiu-1996/figures4papers (scientific-figure-making) | unified style and export conventions for matplotlib paper figures | see repository |
| anthropics/skills (skill-creator) | the Agent Skills format and how to write skills | see repository |

This skill does not copy content from the projects above. It only borrowed the ideas of "journal preset styles" and "verify the literature before writing", and acknowledges them in CREDITS.md.

## Examples

| Tool | Example | Source file |
|---|---|---|
| matplotlib schematic | (picture in the repository, not installed: `extras/paper/gallery/images/g13_method_schematic.png`) | `extras/paper/gallery/scripts/g13_method_schematic.py` |
| TikZ proof structure / commutative diagram | (picture in the repository, not installed: `extras/latex/gallery/ex04_proof_structure.png`) | `<this skill>/modules/latex/examples/ex04_proof_structure.tex` |
| TikZ energy-level diagram | (picture in the repository, not installed: `extras/latex/gallery/ex07_energy_levels.png`) | `<this skill>/modules/latex/examples/ex07_energy_levels.tex` |
| chemfig / mhchem | (picture in the repository, not installed: `extras/latex/gallery/ex05_chemistry.png`) | `<this skill>/modules/latex/examples/ex05_chemistry.tex` |
| Blender molecule | (picture in the repository, not installed: `extras/blender/gallery/molecule_ballstick.png`) | `<this skill>/modules/blender/examples/molecule_ballstick.py` |
| Blender mathematical surface | (picture in the repository, not installed: `extras/blender/gallery/trefoil_knot.png`) | `<this skill>/modules/blender/examples/trefoil_knot.py` |

All three tools share one color set (`fs.EDITORIAL` = LaTeX's `pcblue/pcred/pcochre/pcsky` = Blender's `scistudio.EDITORIAL`), so figures from different tools in the same paper look consistent.

## AI image generators

An image model (text-to-image or image editing) draws what looks right, not what is right: it invents
digits, bends axes, misspells labels and changes the geometry between versions. In a paper:

- **Never** for data, plots, formulas, diagrams that carry mathematics, or anything a reader measures.
- At most for a **layout sketch** (how to arrange the panels of a schematic) that is then redrawn from
  scratch in TikZ, matplotlib or Blender with verified geometry; the sketch is not in the paper.
- No text inside a raster image. Labels, symbols and arrows are drawn as vector text on top, outside the
  object, with thin leader lines (as for Blender renders, `../../../blender/references/aesthetics-3d.md`
  section 6).
- If a generated picture is used at all (a cover image, a graphical abstract), it is labelled as such
  where the journal requires it, and the journal's policy on generated images is checked first.
