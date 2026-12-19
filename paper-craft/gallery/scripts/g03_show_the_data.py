"""G03 - Show the distribution, not just the mean (Weissgerber et al. 2015).

Four groups with the same mean and SEM but different shapes. The bar chart
(a) hides it; dots + median/IQR (b) and a half-violin with raw points (c)
show it. Cell-style labels (A, B, C).
"""
import numpy as np
import matplotlib.pyplot as plt
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("cell")
n = 14
raw = {
    "normal": RNG.normal(10, 2.2, n),
    "bimodal": np.r_[RNG.normal(7.4, 0.6, n // 2), RNG.normal(12.6, 0.6, n - n // 2)],
    "outlier": np.r_[RNG.normal(9.0, 0.9, n - 1), [22.0]],
    "skewed": 6.5 + RNG.exponential(3.5, n),
}
# rescale every group to mean 10, same SD, so the bar chart looks identical
groups = {k: 10 + (v - v.mean()) / v.std(ddof=1) * 2.2 for k, v in raw.items()}
cols = [fs.EDITORIAL[0], fs.EDITORIAL[1], fs.EDITORIAL[2], fs.EDITORIAL[3]]

fig, axes = fs.new_figure("double", ncols=3, height_mm=62)
ax = axes[0]
m = [v.mean() for v in groups.values()]; se = [v.std(ddof=1) / np.sqrt(n) for v in groups.values()]
ax.bar(range(4), m, yerr=se, color=fs.GREY_LIGHT, edgecolor=fs.GREY_DARK, lw=0.6,
       error_kw=dict(lw=0.7, capsize=2, capthick=0.7), width=0.65)
ax.set_title("Bar ± SEM: all four look identical", loc="center", fontsize=6.5, color=fs.GREY_DARK)

ax = axes[1]
for i, (k, v) in enumerate(groups.items()):
    x = i + RNG.uniform(-0.14, 0.14, n)
    ax.scatter(x, v, s=8, color=cols[i], lw=0, alpha=0.9, zorder=3)
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    ax.plot([i - 0.25, i + 0.25], [med, med], color=fs.INK, lw=1.0, zorder=4)
    ax.plot([i, i], [q1, q3], color=fs.INK, lw=0.6, zorder=4)
ax.set_title("Every point + median and IQR", loc="center", fontsize=6.5, color=fs.GREY_DARK)

ax = axes[2]
for i, (k, v) in enumerate(groups.items()):
    parts = ax.violinplot(v, positions=[i], widths=0.8, showextrema=False, bw_method=0.4)
    for b in parts["bodies"]:
        verts = b.get_paths()[0].vertices
        verts[:, 0] = np.clip(verts[:, 0], -np.inf, i)       # keep the left half only
        b.set_facecolor(cols[i]); b.set_alpha(0.35); b.set_edgecolor("none")
    ax.scatter(i + 0.08 + RNG.uniform(0, 0.16, n), v, s=6, color=cols[i], lw=0, zorder=3)
ax.set_title("Half-violin + raw points", loc="center", fontsize=6.5, color=fs.GREY_DARK)

for ax in axes:
    ax.set_xticks(range(4)); ax.set_xticklabels(groups, rotation=0)
    ax.set_ylim(0, 19); fs.despine(ax)
axes[0].set_ylabel("Response (a.u.)")
for ax in axes[1:]: ax.set_yticklabels([])
fig.supxlabel(f"$n={n}$ per group; all four groups have identical mean and SD by construction",
              fontsize=6, color=fs.GREY_DARK)
fs.label_panels(fig, axes)
fs.save(fig, "g03_show_the_data", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
