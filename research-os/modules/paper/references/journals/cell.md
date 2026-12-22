# Cell Press (Cell, Molecular Cell, Neuron, Immunity, Cell Reports …)

> When this page was written, cell.com required a human-verification check, so the author guidelines could not be read directly. The graphical abstract specifications come from the official Cell Press blog Crosstalk; all other numbers are **unverified**. Official page: https://www.cell.com/information-for-authors/figure-guidelines

## Positioning
Top life-science journals that value **mechanism** and a **complete story**: a Cell paper typically runs from a phenomenon to its mechanism and then to its function or physiological relevance.

## Structure (unverified)
- **Summary** (abstract, about 150 words or fewer).
- **Graphical abstract** (required; see below).
- **Highlights**: 3–4 bullet points, each about 85 characters or fewer.
- **eTOC blurb**: a short paragraph for a broader readership.
- Introduction → Results (declarative-sentence subheadings) → Discussion (including Limitations of the study) → **STAR Methods** (structured methods, including the Key Resources Table: source and identifier of every reagent, antibody, cell line and software package).
- Usually ≤7 main figures; supplementary figures are separate.

## Graphical abstract (official blog Crosstalk)
- A single panel, **square, 1200 × 1200 px, 300 dpi**; TIFF / PDF / JPG.
- Reads top to bottom or left to right; contains no data; does not repeat the Highlights; Arial 12–16 pt; no excess white space or white borders; no cartoonish animals.
- Differs from the main-text figures and foregrounds the new finding.

## Figures (unverified)
- Widths: single column 85 mm, 1.5 columns 114 mm, double column 174 mm.
- Arial, about 6–8 pt; panel labels are **uppercase A, B, C**.
- RGB; avoid using red and green together (for fluorescence use magenta/green or show each channel in grayscale).
- Color/grayscale ≥300 dpi; black-and-white ≥500 dpi; line art ≥1000 dpi.

## Statistics and data presentation (requirements shared by Cell Press author guidelines)
- When N is small, plot every data point.
- The caption MUST state whether error bars are SD or SEM and what N counts (biological or technical replicates).
- Apply statistical tests only to independent replicate experiments.
- Linear axes start at 0 (log axes excepted).
- Spliced gels MUST be marked with a thin line or a gap and explained in the caption (see `../figures/integrity-and-statistics.md`).

## Aesthetics and distinctive features
- **The strongest storytelling**: Fig. 1 presents the phenomenon, the middle figures peel back the mechanism layer by layer, and the last figure is often a **working-model schematic**.
- Very many panels (8–12 panels per figure is common); order comes from grid alignment and a uniform color scheme.
- Dot plots with mean ± error are standard; bar charts are being replaced by "bar plus scatter" or box plots.
- The graphical abstract is the paper's poster, usually in a flat illustration style (BioRender and similar tools are common).

## Sources
- Graphical abstract: https://crosstalk.cell.com/blog/attract-readers-at-a-glance-with-your-graphical-abstract
- Image splicing and other common errors: https://crosstalk.cell.com/blog/common-pitfalls-in-figure-preparation
- Sizes etc. (secondary): https://conceptviz.app/blog/how-to-make-figures-for-nature-science-journals

## Example

| Statistics plot | Micrograph | Graphical abstract |
|---|---|---|
| (picture in the repository, not installed: `extras/paper/gallery/images/g03_show_the_data.png`) | (picture in the repository, not installed: `extras/paper/gallery/images/g11_micrograph_channels.png`) | (picture in the repository, not installed: `extras/paper/gallery/images/g12_graphical_abstract.png`) |
| `g03_show_the_data.py` | `g11_micrograph_channels.py` | `g12_graphical_abstract.py` |

*Cell Press style: uppercase A/B/C, Arial, every data point shown, micrographs with scale bars, graphical abstract 1200 × 1200 px.*
