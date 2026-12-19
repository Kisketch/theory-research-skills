"""Mathematical illustration: the trefoil knot as a smooth tube, with a
matte material, soft shadow and a single accent colour. Swap the
parametrisation for any space curve (torus knots, geodesics, Lissajous ...).

    python trefoil_knot.py [out.png]
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import scistudio as ss

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".png") else \
    os.path.join(here, "..", "gallery", "trefoil_knot.png")
ss.reset(); ss.render_setup(width_mm=89, aspect=0.8, dpi=300, samples=128)
n, z0 = 600, 2.2
pts = []
for k in range(n):
    t = 2 * math.pi * k / n
    pts.append((math.sin(t) + 2 * math.sin(2 * t), math.cos(t) - 2 * math.cos(2 * t), z0 - 0.9 * math.sin(3 * t)))
knot = ss.curve_tube(pts, 0.32, ss.material("knot", ss.EDITORIAL["red"], roughness=0.38), resolution=16)
ss.ground(z=0)
ss.studio_lights(target=(0, 0, z0), scale=1.6)
cam = ss.camera(target=(0, 0, z0), distance=21.5, elev_deg=48, azim_deg=-90, lens_mm=85)
ss.render(out); print("wrote", out)
