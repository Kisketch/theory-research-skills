"""Rock-salt (NaCl) conventional unit cell, orthographic camera, ionic radii
to scale (Shannon radii, 6-coordinate: Na+ 1.02 A, Cl- 1.81 A) shrunk by 0.45
so the lattice stays readable; thin grey cell edges. a = 5.64 A.

    python crystal_lattice.py [out.png]
"""
import itertools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import scistudio as ss

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".png") else \
    os.path.join(here, "..", "gallery", "crystal_lattice.png")
a, shrink = 5.64, 0.45
ss.reset(); ss.render_setup(width_mm=89, aspect=0.85, dpi=300, samples=128)
na = ss.material("Na", ss.EDITORIAL["blue"], roughness=0.3)
cl = ss.material("Cl", ss.EDITORIAL["ochre"], roughness=0.3)
edge = ss.material("edge", "#8A8A8A", roughness=0.6)
objs = []
z0 = 1.2
for i, j, k in itertools.product(range(3), repeat=3):
    p = (i * a / 2 - a / 2, j * a / 2 - a / 2, k * a / 2 - a / 2 + a / 2 + z0)
    is_na = (i + j + k) % 2 == 0
    objs.append(ss.sphere(p, (1.02 if is_na else 1.81) * shrink, na if is_na else cl))
corners = [(x, y, z) for x in (-a / 2, a / 2) for y in (-a / 2, a / 2) for z in (z0, z0 + a)]
for c1, c2 in itertools.combinations(corners, 2):
    if sum(abs(u - v) > 1e-6 for u, v in zip(c1, c2)) == 1:
        ss.cylinder_between(c1, c2, 0.035, edge, vertices=12)
ss.ground(z=0)
ss.studio_lights(target=(0, 0, z0 + a / 2), scale=2.0)
ss.camera(target=(0, 0, z0 + a / 2), distance=30, elev_deg=22, azim_deg=-62, ortho_scale=a * 2.35)
ss.render(out); print("wrote", out)
