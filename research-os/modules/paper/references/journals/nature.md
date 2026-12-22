# Nature (and the Nature journals)

## Positioning
A multidisciplinary journal read by scientists in **all fields**. The paper MUST let readers in neighboring fields understand why the result matters.

## Structure (official, Final submission page)
Title → authors and affiliations → **bold first paragraph (summary paragraph)** → main text → references → tables → figure legends → online Methods (ending with data and code availability statements) → acknowledgments, author contributions, competing interests → Extended Data legends.

- Divide the main text with short declarative-sentence subheadings.
- Methods are published online only and placed after the figure legends.
- **Extended Data**: each figure or table MUST fit on one page (maximum 18 × 24 cm); label multiple panels a, b and compress white space; RGB, ≤300 ppi, ≤10 MB.
- Supplementary Information contains no figures (all additional figures go into Extended Data).
- References: superscript numbers, numbered in order of first appearance.

### How to write the summary paragraph (common practice, following the same logic as Nature's official "how to write a summary paragraph" example)
Write the sentences in this order:
1. 1–2 sentences of background for readers in any discipline.
2. 1 sentence of field-specific background.
3. 1 sentence stating the current problem or gap.
4. 1 "Here we show …" sentence with the main result.
5. 2–3 sentences of result details, including the key numbers.
6. 1–2 sentences on the broader significance.

The whole paragraph is about 200 words (number unverified).

## Figure specifications (official, Nature Research Figure Guide + Final submission page)
- Widths: single column **89 mm**, 1.5 columns **120–136 mm**, double column **183 mm**; full-page height **247 mm**.
- Font: sans-serif (Helvetica or Arial), the same throughout the figure.
- Panel labels: **8 pt bold, lowercase, upright a, b, c**.
- Other text: maximum 7 pt, minimum 5 pt.
- Line width: 0.25–1 pt at final size.
- Do not rasterize text or lines or convert them to outlines; avoid placing text on images or shading where possible.
- Photographs ≥300 dpi (300–600 recommended); line art and charts as AI / EPS / PDF; images as layered PSD or TIFF.
- Amino-acid sequences in Courier, one-letter code.
- Image integrity: follow Nature's image integrity policy (see `../figures/integrity-and-statistics.md`).

## Aesthetics and distinctive features
- **Restrained color**: mostly gray and black plus 1–2 accent colors; colors carry meaning (the same sample has the same color in every figure).
- **Information-dense multi-panel figures**: 4–8 panels per figure, little white space, strict alignment.
- **Fig. 1 is often a concept figure**: a schematic plus a preview of one key data set, so that a non-specialist sees the problem at a glance.
- Clean axes: no top or right spines, ticks pointing outward, units in parentheses.
- Text: short paragraphs, active voice ("we show"), conclusion before details; fewer technical terms than a specialist journal.

## Sources
- Final submission: https://www.nature.com/nature/for-authors/final-submission
- Research figure guide: https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/
- Image integrity: https://www.nature.com/authors/policies/image.html

## Example

(picture in the repository, not installed: `extras/paper/gallery/images/g02_hero_multipanel.png`)

*Nature double-column main figure (183 mm): lowercase bold a–d, Helvetica 5–7 pt, gray plus one accent color (`extras/paper/gallery/scripts/g02_hero_multipanel.py`). For a single-column 89 mm example see g01; for 2D functions see g10; for a method schematic see g13.*

```python
fs.use_journal("nature")
fig, ax = fs.new_figure("single", height_mm=62)   # 89 mm
```
