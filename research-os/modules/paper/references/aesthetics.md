# Top-journal aesthetics compared

This page summarizes the style of papers published in each journal (editorial observation plus each journal's official figure requirements). Use it to decide what your paper should look like before you draw any figure or write any section.

| Dimension | Nature | Science | Cell | PRL | JACS / Angewandte | Top mathematics journals |
|---|---|---|---|---|---|---|
| Readers | all disciplines | all disciplines | life sciences | all physicists | all chemists | mathematicians in the field and neighboring fields |
| Opening | bold summary paragraph | short abstract + one-sentence summary | Summary + graphical abstract + Highlights | short abstract | abstract + TOC graphic | abstract + main theorem on the first page |
| Narrative | problem → key evidence → significance | one conclusion, minimal chain of evidence | phenomenon → mechanism → function → model | results first, clear physical picture | new reaction/material → scope → mechanism | theorem → idea → lemmas → proof |
| Number of figures | 4–6 main figures + Extended Data | 3–5 | 5–7 (many panels) | 3–4 (single column) | variable, including Schemes | few, as needed |
| Panel labels | **a** lowercase bold | **A** uppercase bold | **A** uppercase | (a) | a) / (a) | (a) |
| Figure font | Helvetica/Arial 5–7 pt | Helvetica ≈7 pt | Arial 6–8 pt | often matching the LaTeX text | Arial/Helvetica | TeX fonts |
| Color | gray + 1–2 accent colors | vivid but restrained | rich, consistent | physics look: colormaps, heat maps, many curves | structures in black and white, accent colors sparingly | mostly black and white |
| Methods | online Methods at the end | Supplementary Materials | STAR Methods | End Matter / Supplementary Material | SI (characterization data) | the main text is the proof |

## What "good-looking" has in common
1. **Order**: grid alignment, uniform font sizes, uniform line widths.
2. **Restraint**: each figure has exactly one visual focus; zero decorative elements.
3. **Consistency**: the same variable has the same color and the same symbol has the same meaning throughout the paper.
4. **Readability**: minimum font size ≥5–6 pt at final size; readable by color-blind readers.
5. **Honesty**: axes do not mislead; raw data are visible.

## How to learn a journal's style
1. From the target journal's papers of the past year, pick the 5 closest to your field.
2. For each, record: title sentence pattern, the five steps of the abstract, number of introduction paragraphs, number of figures and panels per figure, color scheme, panel label style, position of the methods.
3. Enter the records in the "Model papers" field of `templates/outline.md` and build your own structure from them.

For mathematics, also record the page-level items listed in `journals/math-journals.md` ("What strong papers in these journals look like on the page") and follow `writing/layout.md`.

## Examples: one example figure per journal style

| Journal style | Example figure | What to look at |
|---|---|---|
| Nature | (picture in the repository, not installed: `extras/paper/gallery/images/g02_hero_multipanel.png`) | lowercase bold a/b, Helvetica 5–7 pt, gray + one accent color, 183 mm grid |
| Science | (picture in the repository, not installed: `extras/paper/gallery/images/g05_small_multiples.png`) | uppercase bold A/B, small multiples, minimal |
| Cell | (picture in the repository, not installed: `extras/paper/gallery/images/g12_graphical_abstract.png`) | graphical abstract, consistent color, icon style |
| PNAS | (picture in the repository, not installed: `extras/paper/gallery/images/g07_dose_response.png`) | data points + fitted curve + key number written on the figure |
| JACS / ACS | (picture in the repository, not installed: `extras/paper/gallery/images/g06_stacked_spectra.png`) | (a) labels, stacked spectra, peak assignments labeled directly |
| Top mathematics journals | (picture in the repository, not installed: `extras/paper/gallery/images/g08_math_tensor.png`) | TeX fonts, black and white + one color, (a) labels |

The rules that turn "good-looking" into concrete values (three font sizes, three line widths, color roles, white space, direct labeling, etc.) are in `figures/aesthetic-principles.md`; the index of all example figures is `figures/gallery.md`.
