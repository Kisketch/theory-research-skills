# Color

## Rules
1. **MUST NOT use rainbow / jet.** Its lightness is not monotonic, so it creates false boundaries, hides real variation and is unreadable for readers with color-vision deficiency (Crameri et al. 2020).
2. For continuous data use a **perceptually uniform** colormap: sequential `viridis`, `cividis`, `batlow`; diverging `vik`, `RdBu` (centered on 0); cyclic `romaO`, `twilight`.
3. For categorical data use a **color-blind-safe** discrete palette (see below), with ≤7 categories. For more categories use shapes, line styles or direct labels.
4. **Never rely on color alone**: also use symbols, line styles or labels (APS, ACS and Springer require this explicitly).
5. Do not combine red and green of similar lightness. For two fluorescence channels use magenta/green, or show each channel in grayscale.
6. Every figure that encodes values with a colormap MUST have a **color bar** with units.
7. Run `scripts/cvd_check.py` to simulate the three color-vision deficiencies (protanopia, deuteranopia, tritanopia) and check grayscale.
8. Contrast: text against background ≥4.5:1, non-text elements ≥3:1 (the WCAG standard cited by ACS and Springer).

## Recommended discrete palettes
**Okabe–Ito** (recommended by Wong 2011 in Nature Methods):
| Name | Hex |
|---|---|
| black | `#000000` |
| orange | `#E69F00` |
| sky blue | `#56B4E9` |
| bluish green | `#009E73` |
| yellow | `#F0E442` |
| blue | `#0072B2` |
| vermillion | `#D55E00` |
| reddish purple | `#CC79A7` |

**Paul Tol "bright"**: `#4477AA` `#EE6677` `#228833` `#CCBB44` `#66CCEE` `#AA3377` `#BBBBBB`

**Restrained Nature-style scheme (common practice)**: dark gray `#333333` + mid gray `#999999` + one main color (e.g. `#0072B2`) + one contrast color (e.g. `#D55E00`). Controls in gray, the new result in color.

## Colormap sources (all open source)
- Built into matplotlib: `viridis`, `cividis` (optimized for color-vision deficiency by Nuñez et al. 2018), `twilight`.
- Scientific colour maps (Crameri): `pip install cmcrameri`, including `batlow`, `vik`, `roma`, etc.
- cmocean (oceanography colormaps), ColorBrewer (`RdBu`, `PuOr`, etc., built into matplotlib).

## Sources
- Crameri F, Shephard GE, Heron PJ. The misuse of colour in science communication. *Nat Commun* 11: 5444 (2020). doi:10.1038/s41467-020-19160-7
- Wong B. Points of view: Color blindness. *Nat Methods* 8: 441 (2011). doi:10.1038/nmeth.1618
- Nuñez JR, Anderton CR, Renslow RS. Optimizing colormaps with consideration for color vision deficiency … *PLoS ONE* 13(7): e0199239 (2018). doi:10.1371/journal.pone.0199239

## Examples

(picture in the repository, not installed: `extras/paper/gallery/images/g14_palette_sheet.png`)

*The recommended palettes and how they look under the three color-vision deficiencies and in grayscale (`extras/paper/gallery/scripts/g14_palette_sheet.py`). Use `fs.EDITORIAL` by default; use Okabe–Ito when you need more categories.*

(picture in the repository, not installed: `extras/paper/gallery/images/g04_colormaps.png`)

*jet creates false structure; cividis is perceptually uniform; signed data use RdBu centered on 0; phase uses the cyclic colormap twilight (`g04_colormaps.py`).*

(picture in the repository, not installed: `extras/paper/gallery/images/g11_micrograph_channels.png`)

*Micrographs: single channels in grayscale (to which the eye is most sensitive); the merged image uses magenta / green instead of red / green, which is color-blind friendly (`g11_micrograph_channels.py`).*

```python
import figstyle as fs
fs.use_journal("nature", palette=fs.EDITORIAL)   # or fs.OKABE_ITO_LINES
ax.plot(x, y_ctrl, color=fs.GREY)                # control: gray
ax.plot(x, y_new, color=fs.EDITORIAL[1])         # new result: accent color
```

The role of each color, the hex values and the "same variable, same color" rule are in section 2 of `aesthetic-principles.md`.
