---
name: paper-blender
description: >-
  3D scientific illustrations for papers made with Blender (bpy, runs headless): ball-and-stick
  molecules, crystal lattices, knots and surfaces, tensors and grid structures, device schematics.
  White-background studio style, journal sizes, reproducible scripts. Use when the user needs a 3D
  scientific illustration, a molecule / crystal / knot / surface render, a cover-art style image, or a
  graphical-abstract 3D element for a paper, and when matplotlib 3D is not good enough.
license: Apache-2.0 (see LICENSE)
---

# Paper Blender: 3D illustrations for papers

Use a 3D figure **only when the 3D structure itself is the point** (molecular conformation, crystal
packing, a knot, a surface, the layers of a device). Data that a 2D figure can show MUST NOT be made 3D
(see `../paper-craft/references/figures/figure-design.md`).

In the introduction (Figure 1 of the paper), a 3D picture helps the reader follow the reasoning only when
the object they must imagine is itself 3D; otherwise draw the small case in 2D
(`../paper-craft/references/writing/line-of-thought.md` §4).

Decision test before starting: can a reader answer the figure's question from a 2D projection or a
2D plot? If yes, draw it in 2D (`../paper-craft`, `../paper-latex`). If the answer depends on depth,
crossings, stacking or an embedding in space, use this skill.

## 0. Environment

```bash
pip install bpy            # Blender's Python module, headless rendering; the Python version must match the bpy release
python examples/molecule_ballstick.py              # run directly
blender -b -P examples/molecule_ballstick.py -- in.xyz out.png   # or with an installed Blender
```

All 4 examples in this skill were actually rendered with bpy 5.3 + Cycles (CPU), about 20 seconds each.

## 1. Procedure (get the final size right the first time)

1. **Set the size**: `render_setup(width_mm=89 or 183, aspect=..., dpi=300)`. Render at the journal
   column width; MUST NOT rescale afterwards.
2. **Build the geometry**: `sphere / cylinder_between / cube / curve_tube`, or read coordinates with
   `read_xyz` + `bonds_by_distance`.
3. **Materials**: `material(name, color, roughness)`. Take colours from the same `EDITORIAL` palette as
   the 2D figures so the whole paper uses one colour scheme.
4. **Studio lighting**: `ground()` (a white floor that only receives shadows) + `studio_lights()` (key,
   fill and rim area lights).
5. **Camera**: `camera(target, distance, elev_deg, azim_deg, lens_mm)` + `frame_objects(cam, objs, margin)`.
   Use a long lens (85 mm) or an orthographic camera to avoid wide-angle distortion. Objects whose grid
   must be read (lattices, tensors) use the orthographic camera.
6. **Render**: `render(path)` renders with transparency first, then composites onto pure white, so the
   image blends seamlessly with a white page.
7. **Annotate outside Blender**: add panel letters, arrows and scale bars with matplotlib / Inkscape /
   TikZ, in the same font as the other figures (see `references/aesthetics-3d.md`, section 6).

## 2. Examples (each one is a template you can adapt directly)

| Example | Script | Output | Suits |
|---|---|---|---|
| Ball-and-stick molecule (benzene) | `examples/molecule_ballstick.py` | `gallery/molecule_ballstick.png` | Chemical structures, ligands, catalytic centres |
| Crystal lattice (NaCl rock-salt structure) | `examples/crystal_lattice.py` | `gallery/crystal_lattice.png` | Materials, solid-state physics |
| Trefoil knot | `examples/trefoil_knot.py` | `gallery/trefoil_knot.png` | Topology, knots, closed curves |
| Matrix multiplication tensor ⟨3,3,3⟩ | `examples/tensor_cube.py` | `gallery/tensor_cube.png` | Tensors, 3D arrays, sparse structures |

To adapt an example to your own object, replace only the geometry block. Keep lighting, camera and
rendering unchanged, so that every 3D figure in the paper has one style.

## 3. Aesthetics and honesty

Read `references/aesthetics-3d.md`: lighting, camera, materials, colour, size, annotation, and the honesty
rules for 3D figures (a schematic MUST be labelled as schematic, scaling of atomic radii MUST be stated in
the caption, the source of the coordinates MUST be stated).

When a 3D render explains a construction step by step (for example, a tensor before and after a
transformation), render each step with the same camera and lighting and assemble the steps as panels, as
described in `../paper-craft/references/figures/explanatory-figures.md`.

## 4. Tool API overview (`scripts/scistudio.py`)

| Function | Purpose |
|---|---|
| `reset()` | Clear the scene |
| `render_setup(width_mm, aspect, dpi, samples, transparent, engine)` | Size, Cycles samples, denoising, AgX colour management |
| `material(name, color, roughness, metallic, transmission, alpha, emission)` | Principled BSDF material |
| `sphere / cylinder_between / cube / curve_tube` | Basic geometry |
| `ground(z, shadow_only=True)` | Shadow-catching floor |
| `studio_lights(target, scale, key_power)` | Three-point area lighting |
| `camera(target, distance, elev_deg, azim_deg, lens_mm, ortho_scale)` | Camera; passing `ortho_scale` makes it orthographic |
| `frame_objects(cam, objs, margin)` | Automatic framing |
| `render(path, background="#FFFFFF")` | Render and composite onto a white PNG |
| `read_xyz(path)`, `bonds_by_distance(atoms, tol)` | Read molecular coordinates; add bonds from covalent radii |
| `EDITORIAL`, `ELEMENTS` | Palette; element colours and radii |

## 5. Where coordinates come from

- Molecules: PubChem 3D conformers (SDF), CCDC/CSD crystal structures, your own DFT output; convert
  formats with `obabel in.sdf -O out.xyz`.
- Crystals: CIF files (Materials Project, COD, ICSD); read atomic coordinates with ASE or pymatgen.
- Surfaces and curves: write the parametric equations directly (`trefoil_knot.py` is an example).
- Python methods for fetching the data: `../paper-data/SKILL.md`.

The benzene in the example uses idealized D6h geometry (C–C 1.39 Å, C–H 1.09 Å), not a measured structure.
