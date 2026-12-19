"""G06 - Chemistry: stacked spectra with vertical offsets, a shared x axis
(reversed for NMR), peak assignments written on the plot, and the key change
highlighted. JACS/ACS style: (a), sans-serif, compact.
"""
import numpy as np
import matplotlib.pyplot as plt
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("acs")
ppm = np.linspace(0, 10, 3000)
def peak(c, w, h): return h * w**2 / ((ppm - c)**2 + w**2)
base = peak(1.25, .02, .6) + peak(2.35, .02, .9) + peak(7.2, .015, .5) + peak(7.35, .015, .45)
steps = [("starting material", base + peak(9.8, .015, .8)),
         ("30 min", base + peak(9.8, .015, .45) + peak(4.6, .02, .35)),
         ("2 h", base + peak(9.8, .015, .1) + peak(4.6, .02, .75)),
         ("product", base + peak(4.6, .02, .9))]
fig, axes = fs.new_figure("double", ncols=2, height_mm=70, width_ratios=[2.2, 1])
ax = axes[0]
cmap = plt.get_cmap("cividis")
for i, (lab, y) in enumerate(steps):
    off = i * 1.05
    c = cmap(0.0 + 0.62 * i / (len(steps) - 1))
    ax.plot(ppm, y + off + RNG.normal(0, 0.004, ppm.size), color=c, lw=0.6)
    ax.text(10.05, off + 0.18, lab, color=c, ha="right", fontsize=6)
for x, txt in [(9.8, "CHO"), (4.6, "CH$_2$OH")]:
    ax.axvspan(x - 0.18, x + 0.18, color=fs.EDITORIAL[2], alpha=0.18, lw=0)
    ax.text(x, 4.35, txt, ha="center", fontsize=6, color=fs.INK)
ax.set_xlim(10.2, -0.2); ax.set_ylim(-0.1, 4.6)
ax.set_xlabel(r"$\delta$ (ppm)"); ax.set_yticks([])
for s in ("left", "top", "right"): ax.spines[s].set_visible(False)

ax = axes[1]
tm = np.array([0, 10, 20, 30, 45, 60, 90, 120, 180])
conv = 1 - np.exp(-tm / 38) + RNG.normal(0, 0.015, tm.size)
ax.plot(np.linspace(0, 180, 200), 1 - np.exp(-np.linspace(0, 180, 200) / 38), color=fs.GREY, lw=0.8)
ax.plot(tm, conv, "o", ms=3, color=fs.EDITORIAL[0], mfc="white", mew=0.8)
ax.set_xlabel("Time (min)"); ax.set_ylabel("Conversion")
ax.set_ylim(-0.06, 1.05); ax.set_yticks([0, 0.5, 1]); ax.set_yticklabels(["0", "50%", "100%"])
ax.text(95, 0.55, r"$k_\mathrm{obs}=0.026\ \mathrm{min}^{-1}$", fontsize=6, color=fs.GREY_DARK)
fs.despine(ax)
fs.label_panels(fig, axes)
fs.save(fig, "g06_stacked_spectra", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
