"""Ball-and-stick render of any .xyz molecule (default: benzene).

    python molecule_ballstick.py [file.xyz] [out.png]
    blender -b -P molecule_ballstick.py -- file.xyz out.png

Get 3D coordinates from PubChem (3D SDF/conformer), the CCDC, or your own
DFT output; convert with Open Babel: obabel in.sdf -O out.xyz
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import scistudio as ss
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
here = os.path.dirname(os.path.abspath(__file__))
xyz = argv[0] if argv else os.path.join(here, "benzene.xyz")
out = argv[1] if len(argv) > 1 else os.path.join(here, "..", "gallery", "molecule_ballstick.png")

ss.reset(); ss.render_setup(width_mm=89, aspect=0.75, dpi=300, samples=128)
atoms = ss.read_xyz(xyz)
centre = sum((Vector(p) for _, p in atoms), Vector()) / len(atoms)
atoms = [(e, tuple(Vector(p) - centre + Vector((0, 0, 1.6)))) for e, p in atoms]
mats = {e: ss.material(e, c, roughness=0.35) for e, (c, _) in ss.ELEMENTS.items()}
bond_mat = ss.material("bond", "#BDBDBD", roughness=0.4)
objs = []
for e, p in atoms:
    col, r = ss.ELEMENTS.get(e, ("#FF00FF", 0.4))
    objs.append(ss.sphere(p, r * 0.9, mats.get(e)))
for i, j in ss.bonds_by_distance(atoms):
    objs.append(ss.cylinder_between(atoms[i][1], atoms[j][1], 0.11, bond_mat))
ss.ground(z=0)
ss.studio_lights(target=(0, 0, 1.6), scale=1.3)
cam = ss.camera(target=(0, 0, 1.6), distance=18, elev_deg=52, azim_deg=-70, lens_mm=85)
ss.frame_objects(cam, objs, margin=1.0)
ss.render(out); print("wrote", out)
