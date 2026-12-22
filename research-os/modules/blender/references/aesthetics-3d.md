# Aesthetic rules for 3D scientific illustrations

Each rule names the matching example in this skill; when changing a parameter, compare against the rendered output.

## 1. Lighting: three area lights + a white shadow-catching floor

- The **key light** sits about 45° above and to the side of the camera and defines the form. The **fill light**
  is on the other side at about 1/3 of the key power and lifts the shadows. The **rim light** is above and
  behind the object and separates its edges from the background. `studio_lights()` implements this setup.
- Use **area lights** (large and soft), not point lights (hard shadows, glaring highlights).
- Shadows only ground the object; keep them faint and soft. If a shadow is more prominent than the object,
  lower the key power or move the floor down.
- Examples: `extras/blender/gallery/molecule_ballstick.png` (soft contact shadow), `extras/blender/gallery/trefoil_knot.png` (the rim
  light makes the over/under order at each crossing readable at a glance).

## 2. Camera: long lens or orthographic, never wide-angle

- A perspective camera uses a 70–100 mm lens from far away, so perspective distortion is negligible.
- Objects whose grid or alignment must be read (lattices, tensors, meshes) use an **orthographic camera**,
  which keeps parallel lines parallel. Examples: `crystal_lattice.py` and `tensor_cube.py` both pass `ortho_scale`.
- Viewing angle: elevation 25–55°; avoid azimuths that look straight on (0°, 90°), which lose depth.
  For planar molecules (such as a benzene ring) turn the ring plane towards the camera with a larger
  elevation (the example uses 52°).
- The subject fills 70–85% of the frame, centred, with even margins: `frame_objects(margin=1.0–1.15)`.

## 3. Materials: mostly matte, restrained highlights

- Plastic or ceramic looks with roughness 0.35–0.6 read most clearly; metal, glass and strong reflections
  pull attention to the reflections.
- Use translucency (`transmission`, `alpha`) only for an "envelope" or a secondary layer, such as an
  electron cloud or a solvent shell.
- Objects of the same kind share a material; categories differ by colour only.

## 4. Colour: the same palette as the 2D figures

- Use `EDITORIAL` (dark blue #2E5C8A, brick red #C8553D, ochre #E0A458, sky blue #6BA8C8) + greys.
  It is identical to `EDITORIAL` in `<this skill>/modules/paper/scripts/figstyle.py`, so colours are consistent across the paper.
- In one figure only one object gets the accent colour; everything else is grey. Example: in
  `tensor_cube.png` the nonzero entries are brick red and the frame is light grey.
- Chemical elements use a softened version of the CPK convention (`ELEMENTS`): readers recognize it at
  once and it is not garish.
- Under AgX colour management the on-screen colour is close to the sRGB input colour. Do not use the
  "Standard" view transform; it blows out highlights to white.

## 5. Size and resolution

- Single column 89 mm, double column 183 mm (Nature specification; for other journals see
  `<this skill>/modules/paper/references/journals/quick-specs.md`), 300–600 dpi.
- 96–256 samples + denoising. Test the composition at 32 samples first; raise the samples for the final render.
- Output PNG (white background). To place the image on a coloured background, use
  `render(path, background=None)` to keep the alpha channel.

## 6. Annotation is done outside Blender

- Text placed inside Blender is affected by perspective and lighting, and its size will not match the other figures.
- Procedure: render a PNG without text, place it in a figure panel with matplotlib's `imshow`, and add
  panel letters, arrows and scale bars with `figstyle`, in exactly the same font and size as the other figures.
- Labels for atoms, crystal planes, indices and so on use thin leader lines from the object to empty space;
  a label MUST NOT sit on top of the object.
- A caption for a 3D figure states what is shown, the viewing direction when it matters (for example
  "viewed along [001]"), the radius scaling and the coordinate source (section 7).

## 7. Honesty rules

- A 3D render is a **schematic**, not data. Scaling of atomic radii, bond lengths and proportions MUST be
  stated in the caption, for example "atoms drawn at 0.45 × Shannon ionic radius" (as `crystal_lattice.py` does).
- State the source of the coordinates (experimental structure, computed structure, idealized geometry).
- MUST NOT use depth of field, fog or strong perspective to exaggerate the size or importance of one part.
- Cover art may be more artistic, but figures in the body text must correspond to the data.
- Do not draw a special or degenerate configuration as if it were the general case (for example a
  symmetric conformer standing in for a flexible molecule); if the figure shows a special case, the caption says so.

## 8. Common problems

| Symptom | Cause | Fix |
|---|---|---|
| The render shows nothing | Object matrices not updated, so automatic framing is wrong | Call `bpy.context.view_layer.update()` before `frame_objects` (built into the tool) |
| The background is grey, not white | AgX darkens the world colour | Render transparent, then composite onto white (built into `render()`) |
| The lattice is cropped | Orthographic range too small | Increase `ortho_scale` to about 2.3 × the lattice edge length |
| Dirty or speckled shadows | Too few samples or a key light that is too hard | Raise the samples, enlarge the light, lower the key power |
