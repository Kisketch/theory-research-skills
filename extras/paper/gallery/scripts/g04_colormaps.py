"""G04 - Colour maps: rainbow invents structure, perceptually uniform maps
do not (Crameri et al. 2020). Also shows a diverging map centred on zero and
a cyclic map for phase.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from _common import OUT
import figstyle as fs

fs.use_journal("nature")
x = np.linspace(0, 1, 300); X, Y = np.meshgrid(x, x)
smooth = X + 0.15 * np.sin(2 * np.pi * Y)                    # smooth ramp, no features
signed = np.sin(3 * np.pi * X) * np.cos(2 * np.pi * Y) * (0.3 + X) - 0.12
Zc = X + 1j * Y
phase = np.angle((Zc - (0.3 + 0.5j)) / (Zc - (0.7 + 0.5j)) * np.exp(2j * np.pi * X))  # vortex pair

fig, axes = fs.new_figure("double", ncols=4, height_mm=52)
specs = [
    (smooth, "jet", None, "jet: invents bands", "#B22222"),
    (smooth, "cividis", None, "cividis: honest ramp", "#2E7D32"),
    (signed, "RdBu_r", TwoSlopeNorm(0), "RdBu, centred on 0", "#2E7D32"),
    (phase, "twilight", None, "twilight: cyclic phase", "#2E7D32"),
]
for ax, (Z, cmap, norm, title, c) in zip(axes, specs):
    im = ax.imshow(Z, cmap=cmap, norm=norm, origin="lower", extent=(0, 1, 0, 1), interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(title, fontsize=6, color=c, loc="center")
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.06, pad=0.04)
    cb.outline.set_visible(False); cb.ax.tick_params(length=1.5, labelsize=5)
    if cmap == "twilight":
        cb.set_ticks([-np.pi, 0, np.pi]); cb.set_ticklabels([r"$-\pi$", "0", r"$\pi$"])
    else:
        cb.locator = plt.MaxNLocator(3); cb.update_ticks()
fs.label_panels(fig, axes)
fs.save(fig, "g04_colormaps", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
