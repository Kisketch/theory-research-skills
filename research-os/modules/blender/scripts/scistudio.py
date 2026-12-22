"""scistudio - a small, opinionated helper for clean scientific renders with
Blender's Python API (bpy). Works both inside Blender (blender -b -P x.py)
and with the PyPI module (`pip install bpy`, Python version must match).

Design defaults (see ../references/aesthetics-3d.md):
  * white or transparent background, soft studio light, contact shadows
  * AgX view transform (Blender 4+), no harsh specular
  * matte "clay" materials in the paper module EDITORIAL palette
  * render size computed from the journal column width in mm and dpi
Labels, arrows and panel letters are added later in matplotlib / Inkscape /
TikZ, never baked into the 3D render.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

EDITORIAL = {"blue": "#2E5C8A", "red": "#C8553D", "ochre": "#E0A458", "sky": "#6BA8C8",
             "ink": "#222222", "grey": "#9A9A9A", "light": "#D9D9D9", "white": "#F4F4F4"}
# CPK-like element colours, softened to sit with the palette above
ELEMENTS = {"H": ("#F2F2F2", 0.25), "C": ("#4A4A4A", 0.40), "N": ("#3C6FB4", 0.38),
            "O": ("#D0453A", 0.37), "S": ("#E3C04A", 0.50), "P": ("#E58A3A", 0.50),
            "Na": ("#8A63B8", 0.55), "Cl": ("#4FA35A", 0.60), "Si": ("#B79A6A", 0.50)}


def hex_to_linear(h: str, alpha: float = 1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, alpha)


def reset():
    """Empty scene, metric units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def render_setup(width_mm: float = 89, aspect: float = 0.75, dpi: int = 300, samples: int = 96,
                 transparent: bool = False, engine: str = "CYCLES", background: str = "#FFFFFF"):
    """Size the render for a journal column (89 mm single, 183 mm double ...)."""
    sc = bpy.context.scene
    sc.render.engine = engine
    if engine == "CYCLES":
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
    px_w = round(width_mm / 25.4 * dpi)
    sc.render.resolution_x, sc.render.resolution_y = px_w, round(px_w * aspect)
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
    except TypeError:
        sc.view_settings.view_transform = "Filmic"
    for look in ("AgX - Punchy", "Punchy", "None"):   # a little more saturation
        try:
            sc.view_settings.look = look
            break
        except TypeError:
            continue
    world = bpy.data.worlds.new("World"); sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = hex_to_linear(background)
    bg.inputs[1].default_value = 0.9
    return sc


def material(name: str, color: str, roughness: float = 0.55, metallic: float = 0.0,
             transmission: float = 0.0, alpha: float = 1.0, emission: float = 0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = hex_to_linear(color)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    for key in ("Transmission Weight", "Transmission"):
        if key in p.inputs:
            p.inputs[key].default_value = transmission
            break
    p.inputs["Alpha"].default_value = alpha
    if emission and "Emission Strength" in p.inputs:
        p.inputs["Emission Color"].default_value = hex_to_linear(color)
        p.inputs["Emission Strength"].default_value = emission
    return m


def assign(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    return obj


def sphere(loc, r, mat, segments: int = 48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segments, ring_count=segments // 2)
    o = bpy.context.active_object; bpy.ops.object.shade_smooth()
    return assign(o, mat)


def cylinder_between(p1, p2, r, mat, vertices: int = 32):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(p1 + p2) / 2, vertices=vertices)
    o = bpy.context.active_object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    bpy.ops.object.shade_smooth()
    return assign(o, mat)


def cube(loc, size, mat, bevel: float = 0.06):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
    o = bpy.context.active_object
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel * size; mod.segments = 3
    return assign(o, mat)


def curve_tube(points, r, mat, closed: bool = True, resolution: int = 12):
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = resolution; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p, xyz in zip(sp.points, points):
        p.co = (*xyz, 1)
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new("tube", cu); bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat)
    return o


def ground(z: float = 0.0, size: float = 50, shadow_only: bool = True, color: str = "#FFFFFF"):
    """A floor that receives soft contact shadows; invisible itself if shadow_only."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.active_object
    assign(o, material("ground", color, roughness=0.9))
    if shadow_only and bpy.context.scene.render.engine == "CYCLES":
        o.is_shadow_catcher = True
    return o


def studio_lights(target=(0, 0, 0), scale: float = 1.0, key_power: float = 900):
    """Three soft area lights: key (upper left), fill (right, weaker), rim (behind)."""
    t = Vector(target)
    specs = [("key", (-4, -4, 6), key_power, 4), ("fill", (5, -3, 3), key_power * 0.35, 6),
             ("rim", (0, 6, 5), key_power * 0.5, 3)]
    for name, pos, power, size in specs:
        L = bpy.data.lights.new(name, "AREA"); L.energy = power * scale ** 2; L.size = size * scale
        o = bpy.data.objects.new(name, L); bpy.context.scene.collection.objects.link(o)
        o.location = t + Vector(pos) * scale
        o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()


def camera(target=(0, 0, 0), distance: float = 10, elev_deg: float = 25, azim_deg: float = -50,
           lens_mm: float = 85, ortho_scale: float | None = None):
    """Long lens (85 mm) = little perspective distortion, as in product photography.
    Pass ortho_scale for an orthographic camera (crystal structures, diagrams)."""
    cam = bpy.data.cameras.new("cam")
    if ortho_scale:
        cam.type = "ORTHO"; cam.ortho_scale = ortho_scale
    else:
        cam.lens = lens_mm
    o = bpy.data.objects.new("cam", cam); bpy.context.scene.collection.objects.link(o)
    e, a = math.radians(elev_deg), math.radians(azim_deg)
    t = Vector(target)
    o.location = t + distance * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def frame_objects(cam_obj, objs, margin: float = 1.15):
    """Move the camera along its view axis until all objs fit (perspective cams)."""
    bpy.context.view_layer.update()          # matrix_world is stale until this
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    centre = sum(pts, Vector()) / len(pts)
    radius = max((p - centre).length for p in pts) * margin
    fov = cam_obj.data.angle
    dist = radius / math.sin(fov / 2)
    fwd = cam_obj.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    cam_obj.location = centre - fwd * dist


def render(path: str, background: str | None = "#FFFFFF"):
    """Render to PNG. With background set, the scene is rendered with a
    transparent film and then flattened onto that colour, so the page is
    pure white (AgX would turn a white world grey) while shadow-catcher
    shadows are kept. background=None keeps the transparent PNG."""
    sc = bpy.context.scene
    if background is not None:
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if background is not None:
        import numpy as np
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
        h_ = background.lstrip("#"); bg = np.array([int(h_[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        a = px[..., 3:4]
        px[..., :3] = px[..., :3] * a + bg * (1 - a)
        px[..., 3] = 1.0
        img.pixels[:] = px.ravel()
        img.filepath_raw = path; img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)
    return path


def read_xyz(path: str):
    """Read an .xyz file -> list of (element, (x, y, z)) in angstrom."""
    with open(path) as f:
        n = int(f.readline()); f.readline()
        out = []
        for _ in range(n):
            el, x, y, z = f.readline().split()[:4]
            out.append((el, (float(x), float(y), float(z))))
    return out


def bonds_by_distance(atoms, tol: float = 0.45):
    """Covalent-radius rule: bond if d < r_i + r_j + tol (angstrom)."""
    cov = {"H": 0.31, "C": 0.76, "N": 0.71, "O": 0.66, "S": 1.05, "P": 1.07, "Si": 1.11}
    out = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            (ei, pi), (ej, pj) = atoms[i], atoms[j]
            d = (Vector(pi) - Vector(pj)).length
            if d < cov.get(ei, 0.8) + cov.get(ej, 0.8) + tol - 0.4:
                out.append((i, j))
    return out
