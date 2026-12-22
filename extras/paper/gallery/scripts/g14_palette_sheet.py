"""G14 - Palette sheet: the recommended colour sets with hex codes, and how
each looks to protanopes, deuteranopes, tritanopes and in greyscale
(Machado et al. 2009 simulation, same code as research-os/modules/paper/scripts/cvd_check.py).
Use it to pick colours and to show co-authors why.
"""
import importlib.util, os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from _common import OUT, PAPER
import figstyle as fs

spec = importlib.util.spec_from_file_location("cvd", os.path.join(PAPER, "scripts", "cvd_check.py"))
cvd = importlib.util.module_from_spec(spec); spec.loader.exec_module(cvd)
fs.use_journal("nature")
sets = {"Editorial (the paper module)": fs.EDITORIAL + [fs.GREY_DARK, fs.GREY],
        "Okabe–Ito": fs.OKABE_ITO_LINES,
        "Tol bright": fs.TOL_BRIGHT,
        "Avoid: red / green": ["#E41A1C", "#4DAF4A", "#377EB8", "#FF7F00"]}
views = ["normal", "protanopia", "deuteranopia", "tritanopia", "grey"]
fig, ax = plt.subplots(figsize=(fs.width_mm("double") * fs.MM, 78 * fs.MM), layout="constrained")
ax.set_xlim(-0.2, 7.0); ax.set_ylim(len(sets) * 6 - 0.5, -1.3); ax.axis("off")
for j, v in enumerate(views):
    ax.text(1.95 + j * 1.1, -0.9, v, ha="center", fontsize=6, color=fs.GREY_DARK)
row = 0
for name, cols in sets.items():
    bad = name.startswith("Avoid")
    ax.text(-0.1, row - 0.15, name, fontsize=7, fontweight="bold", color="#B22222" if bad else fs.INK, va="center")
    rgb = np.array([to_rgb(c) for c in cols])
    for i, c in enumerate(cols):
        yy = row + 0.65 + i * 0.72
        ax.text(0.15, yy, c.upper(), fontsize=5.5, family="monospace", va="center", color=fs.GREY_DARK)
        for j, v in enumerate(views):
            sim = rgb[i] if v == "normal" else cvd.simulate(rgb[i][None, None, :], v)[0, 0]
            ax.add_patch(plt.Rectangle((1.5 + j * 1.1, yy - 0.3), 0.9, 0.6, color=np.clip(sim, 0, 1), lw=0))
    row += max(len(cols), 4) * 0.72 + 1.2
fig.savefig(f"{OUT}/g14_palette_sheet.png", dpi=300)
print("ok")
