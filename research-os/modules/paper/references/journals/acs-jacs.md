# ACS: JACS and other ACS journals

## Positioning
JACS is the flagship general chemistry journal. A Communication reports a single breakthrough that is "important and needs rapid publication"; an Article reports a complete study. Choose Communication only if the paper's core claim fits in one sentence and one reaction, material or measurement carries it.

## Structure (official, ACS general author guidelines)
- Order: title, authors, abstract, keywords, main text (Introduction, Experimental, Results, Discussion/Conclusions), acknowledgments, references.
- An initial submission may use Fast Format: figures, tables, schemes and equations are embedded in the text next to where they are first cited.
- **TOC / abstract graphic**: required for every article. Specifications are in ACS's "Guidelines for Table of Contents/Abstract Graphics" (a commonly cited size is about 3.25 in × 1.75 in; unverified).
- **Supporting Information** is a separate file. Before the references, list every SI file with a short description of its content, e.g. "¹H NMR spectra for compounds 1–5 (PDF)". MUST NOT write only "Figures S1–S3".
- Safety hazards MUST be stated: in the Experimental section (Article) or in the main text (Communication).
- Use of AI to generate text or images MUST be disclosed in the acknowledgments.

## Figures (official, appendix to the ACS guidelines)
| Parameter | Requirement |
|---|---|
| Single-column width | ≤240 pt (3.33 in) |
| Double-column width | 300–504 pt (4.167–7 in) |
| Maximum height | 660 pt (9.167 in), including the caption |
| Text | ≥4.5 pt at final size; Helvetica / Arial recommended |
| Line width | ≥0.5 pt |
| Resolution | black-and-white line art 1200 dpi; grayscale 600 dpi; color 300 dpi |
| Color | never rely on color alone (add symbols, labels or patterns); text contrast ≥4.5:1, non-text elements ≥3:1 (WCAG) |

- Place the caption below the figure. A reader MUST be able to understand the figure from the caption without the main text. Put the legend inside the plot area where it fits.
- Draw chemical structures in dedicated software such as ChemDraw. ChemDraw's built-in "ACS Document 1996" style is the de facto standard for structures in ACS journals (uniform bond length, line width and font size).
- Keep table titles short and put details in table footnotes. Do not merge or split cells.

## Common figure types in chemistry papers
- Reaction schemes (Scheme), substrate scope tables (a grid of structures with yield/ee under each), catalytic cycles.
- Spectra (NMR, IR, UV-vis, XRD, XPS): stack traces with a vertical offset, remove y-axis tick labels and keep only "Intensity (a.u.)".
- Crystal structures (ORTEP; state the ellipsoid probability level), DFT energy profiles (reaction-coordinate diagrams; ΔG in kcal/mol or kJ/mol).
- Electrochemistry: CV curves; state the scan rate and the reference electrode.

## Aesthetics and distinctive features
- **Structures are the protagonists**: the uniform ACS 1996 style makes every structure in the paper look identical in weight and scale.
- The TOC graphic is the paper's business card: one clear molecule or concept drawing with minimal text.
- Energy profiles and catalytic cycles are drawn symmetrically and with consistent color: the same intermediate has the same color in every figure.
- Text: Results and Discussion are often merged and advance compound by compound, using bold compound numbers (**1**, **2a**).

## Sources
- ACS author guidelines (JACS): https://researcher-resources.acs.org/publish/author_guidelines/pdf?coden=jacs
- ACS graphics and tables: https://axial.acs.org/publishing/graphics-and-tables

## Example

(picture in the repository, not installed: `extras/paper/gallery/images/g06_stacked_spectra.png`)

*JACS style: (a)/(b) labels, stacked NMR spectra (chemical-shift axis reversed), peak assignments written directly on the spectra (`extras/paper/gallery/scripts/g06_stacked_spectra.py`). For structures and reaction schemes use `<this skill>/modules/latex/examples/ex05_chemistry.tex` (chemfig + mhchem); for 3D molecule renderings use `<this skill>/modules/blender/examples/molecule_ballstick.py`.*
