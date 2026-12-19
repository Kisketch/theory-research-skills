"""G08 - Mathematics: the 3x3 matrix multiplication tensor <3,3,3>.

(a) its 27 non-zero entries shown as the nine 9x9 slices T[:, :, k];
(b) the known upper bound on rank over the years, a step plot with the
current open interval shaded. Serif/TeX-like fonts, black + one accent:
the restrained style of Annals / Inventiones / AMS journals.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from _common import OUT
import figstyle as fs

fs.use_journal("math")
n = 3
T = np.zeros((9, 9, 9), int)            # T[a_ij, b_jk, c_ki] = 1
for i in range(n):
    for j in range(n):
        for k in range(n):
            T[i * n + j, j * n + k, k * n + i] = 1

fig = plt.figure(figsize=(fs.width_mm("wide") * fs.MM, 64 * fs.MM), layout="constrained")
sub = fig.subfigures(1, 2, width_ratios=[1.35, 1], wspace=0.04)
axs = sub[0].subplots(3, 3)
names = [f"$c_{{{k // 3 + 1}{k % 3 + 1}}}$" for k in range(9)]
for s, ax in enumerate(axs.flat):
    M = T[:, :, s]
    ax.imshow(np.zeros_like(M), cmap="Greys", vmin=0, vmax=1)
    for (r, c) in zip(*np.nonzero(M)):
        ax.add_patch(Rectangle((c - .5, r - .5), 1, 1, color=fs.EDITORIAL[0], lw=0))
    ax.set_xticks(np.arange(-.5, 9, 3), minor=False); ax.set_yticks(np.arange(-.5, 9, 3))
    ax.grid(True, color=fs.GREY_LIGHT, lw=0.4); ax.tick_params(length=0, labelleft=False, labelbottom=False)
    for sp in ax.spines.values(): sp.set_color(fs.GREY); sp.set_linewidth(0.5)
    ax.set_title(names[s], fontsize=7, pad=2)
sub[0].supxlabel(r"rows $a_{ij}$, columns $b_{jk}$ (9 each)", fontsize=7)

ax = sub[1].subplots()
# Bounds on R(<3,3,3>) over C, with their sources (verified DOIs in CREDITS.md):
#   upper 23  Laderman, Bull. AMS 82 (1976)      doi:10.1090/s0002-9904-1976-13988-2
#   lower 19  Blaser, J. Complexity 19 (2003)    doi:10.1016/s0885-064x(02)00007-9
#   27 = n^3  the schoolbook algorithm
ax.axvspan(18.5, 23.5, color=fs.EDITORIAL[1], alpha=0.10, lw=0)
ax.hlines(0, 14.5, 27.5, color=fs.GREY, lw=0.6)
for r in range(15, 28):
    known = r < 19 or r > 23
    ax.plot(r, 0, "o", ms=4.2, mfc="white" if not known else fs.GREY_LIGHT,
            mec=fs.GREY if known else fs.EDITORIAL[1], mew=0.7)
    ax.text(r, -0.16, f"{r}", ha="center", va="top", fontsize=6.5,
            color=fs.GREY if known else fs.INK)
marks = [(19, "lower bound\nBl$\\ddot{\\mathrm{a}}$ser 2003", fs.EDITORIAL[1]),
         (23, "Laderman 1976", fs.INK), (27, "schoolbook", fs.GREY_DARK)]
for r, txt, c in marks:
    ax.annotate(txt, xy=(r, 0.08), xytext=(r, 0.55), ha="center", va="bottom",
                fontsize=6.5, color=c, arrowprops=dict(arrowstyle="-", lw=0.5, color=c))
ax.text(21, -0.62, "rank is one of 19, ..., 23", ha="center", color=fs.EDITORIAL[1], style="italic")
ax.set_xlim(14.3, 27.7); ax.set_ylim(-0.9, 1.1); ax.axis("off")
ax.text(21, 1.05, r"rank of $\langle 3,3,3\rangle$ over $\mathbb{C}$", ha="center", va="top", fontsize=7.5)

fs.label_panels(fig, [axs.flat[0]], labels=["(a)"])
ax.text(14.3, 1.05, "(b)", ha="left", va="top", fontsize=fs.current().label_pt)
fig.savefig(f"{OUT}/g08_math_tensor.png", dpi=300)
print("ok")
