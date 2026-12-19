"""The 3x3 matrix multiplication tensor <3,3,3> as a 9x9x9 voxel cube:
the 27 non-zero entries are solid cubes, the remaining positions are a
faint lattice of dots. Orthographic camera, two-tone palette.

    python tensor_cube.py [out.png]
"""
import itertools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import scistudio as ss

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".png") else \
    os.path.join(here, "..", "gallery", "tensor_cube.png")
ss.reset(); ss.render_setup(width_mm=89, aspect=0.9, dpi=300, samples=96)
n, s = 3, 1.0
ones = set()
for i, j, k in itertools.product(range(n), repeat=3):
    ones.add((i * n + j, j * n + k, k * n + i))
full = ss.material("one", ss.EDITORIAL["blue"], roughness=0.45)
dot = ss.material("zero", "#C9C9C9", roughness=0.8)
frame = ss.material("frame", "#9A9A9A", roughness=0.7)
off = 4.0
for a, b, c in itertools.product(range(9), repeat=3):
    p = (a * s - off, b * s - off, c * s + 0.6)
    if (a, b, c) in ones:
        ss.cube(p, 0.82 * s, full, bevel=0.08)
    elif (a + b + c) % 2 == 0:
        ss.sphere(p, 0.045, dot, segments=12)
lo, hi = -off - 0.5, 8 * s - off + 0.5
corners = [(x, y, z) for x in (lo, hi) for y in (lo, hi) for z in (0.1, 9 * s + 0.1)]
for c1, c2 in itertools.combinations(corners, 2):
    if sum(abs(u - v) > 1e-6 for u, v in zip(c1, c2)) == 1:
        ss.cylinder_between(c1, c2, 0.03, frame, vertices=8)
ss.ground(z=0)
ss.studio_lights(target=(0, 0, 4.6), scale=2.5)
ss.camera(target=(0, 0, 4.6), distance=60, elev_deg=27, azim_deg=-55, ortho_scale=17.5)
ss.render(out); print("wrote", out)
