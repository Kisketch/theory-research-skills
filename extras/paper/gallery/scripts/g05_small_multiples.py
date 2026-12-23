"""G05 - Small multiples instead of a spaghetti plot: one panel per
condition, shared axes labelled once, the reference curve repeated in grey
in every panel so each comparison is local.
"""
import numpy as np
import matplotlib.pyplot as plt
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("science")
t = np.linspace(0, 48, 49)
temps = [20, 25, 30, 33, 36, 39, 42, 45]
def growth(T):
    r = 0.25 * np.exp(-((T - 34) / 6.5) ** 2)
    return 1 / (1 + np.exp(-r * (t - 18 + (T - 34) * 0.15)))
ref = growth(34)
W = fs.width_mm("double")
fig, axes = plt.subplots(2, 4, figsize=(W * fs.MM, 72 * fs.MM), sharex=True, sharey=True,
                         layout="constrained")
for ax, T in zip(axes.flat, temps):
    y = growth(T) + RNG.normal(0, 0.02, t.size)
    ax.plot(t, ref, color=fs.GREY_LIGHT, lw=1.2, zorder=1)
    hot = T > 40
    ax.plot(t, y, color=fs.EDITORIAL[1] if hot else fs.EDITORIAL[0], lw=0.9, zorder=2)
    ax.text(0.04, 0.93, f"{T} °C", transform=ax.transAxes, va="top", fontsize=6.5,
            color=fs.EDITORIAL[1] if hot else fs.INK, fontweight="bold")
    ax.set_xticks([0, 24, 48]); ax.set_yticks([0, 0.5, 1]); fs.despine(ax)
    ax.set_ylim(-0.05, 1.1)
fs.halo(axes[0, 1].text(47, 0.05, "grey: 34 °C reference", color=fs.GREY_DARK, fontsize=5.5, ha="right", va="bottom"))   # crosses the grey tail: halo (rule F12)
fig.supxlabel("Time (h)", fontsize=7); fig.supylabel("Normalised density", fontsize=7)
fs.save(fig, "g05_small_multiples", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
