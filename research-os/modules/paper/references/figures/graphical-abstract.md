# Graphical abstracts and TOC graphics

| Journal | Name | Specification | Source |
|---|---|---|---|
| Cell Press | Graphical abstract | square 1200×1200 px, 300 dpi; TIFF/PDF/JPG; Arial 12–16 pt | official blog |
| ACS (JACS etc.) | TOC / abstract graphic | see the ACS TOC guidelines (commonly about 3.25 × 1.75 in, unverified) | unverified |
| Angewandte | TOC graphic + TOC text | 5.5 × 5.0 cm or 11.0 × 2.5 cm; text ≤50 words | unverified |
| Elsevier journals | Graphical abstract | minimum 531 × 1328 px (height × width), readable at 5 × 13 cm | official (Cell Insight guidelines) |

## Design principles
1. **One picture tells one story**: it reads left to right or top to bottom; it starts at the problem/input and ends at the finding/output.
2. **No data plots** (Cell requires this explicitly): state the conclusion in graphic language.
3. **Minimal text**: only the labels that are needed; no jargon, no abbreviations.
4. **Different from the main-text figures**: it is not Fig. 1 scaled down.
5. **Readable as a thumbnail**: it is shown very small on table-of-contents pages and social media; at 25% size the main subject MUST still be recognizable.
6. No white borders, no frame; no cartoonish animals (Cell recommendation).
7. Colors match the main text; use only one accent color.

## Workflow
1. Write one sentence: input → process → output.
2. Sketch three frames on paper.
3. Build it in BioRender / Inkscape / Illustrator / ChemDraw / Blender; check the license of any commercial assets.
4. Export at the journal's pixel size, then shrink it to 25% and check that it is still readable.

## Example

(picture in the repository, not installed: `extras/paper/gallery/images/g12_graphical_abstract.png`)

*Cell-style graphical abstract, 1200 × 1200 px: problem → intervention → result in three steps, left to right, very little text, accent color only on what is new. Script `extras/paper/gallery/scripts/g12_graphical_abstract.py`; all icons are drawn from simple geometric shapes and can be replaced directly with your own content.*

TOC graphics (JACS, Angewandte) use the same grammar, but the canvas follows the journal's size (see `../journals/acs-jacs.md`). Molecular structures can be drawn with chemfig from the `latex` module (ex05) or rendered as ball-and-stick models with the `blender` module and pasted in.
