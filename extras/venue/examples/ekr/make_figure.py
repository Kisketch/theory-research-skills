#!/usr/bin/env python3
"""Draw the cyclic-order figure for Katona's proof (n = 8, k = 3). Writes fig-cycle.pdf."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc

HERE = Path(__file__).resolve().parent
plt.rcParams.update({"font.family": "serif", "font.size": 8, "mathtext.fontset": "cm",
                     "pdf.fonttype": 42, "ps.fonttype": 42})   # outline fonts: venues reject Type 3
n, k = 8, 3
ang = lambda i: np.pi / 2 - 2 * np.pi * i / n
fig, axes = plt.subplots(1, 2, figsize=(4.6, 2.3))
for ax in axes:
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1.55, 1.55); ax.set_ylim(-1.45, 1.45)
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(t), np.sin(t), color="#9ca3af", lw=0.6)
    for i in range(n):
        ax.plot(np.cos(ang(i)), np.sin(ang(i)), "o", ms=4, color="#1f2933")
        ax.text(1.22 * np.cos(ang(i)), 1.22 * np.sin(ang(i)), f"$\\sigma({i})$", ha="center", va="center", fontsize=7)


def arc(ax, start, color, r, lw=2.6, ls="-"):
    a0, a1 = np.degrees(ang(start + k - 1)), np.degrees(ang(start))
    ax.add_patch(Arc((0, 0), 2 * r, 2 * r, theta1=a0 - 6, theta2=a1 + 6, color=color, lw=lw, ls=ls))


arc(axes[0], 0, "#b91c1c", 0.86)
axes[0].set_title("(a) the arc $A_0$ belongs to $\\mathcal{F}$", fontsize=8)
arc(axes[1], 0, "#b91c1c", 0.86)
arc(axes[1], 1, "#1d4ed8", 0.72)
arc(axes[1], 1 - k, "#1d4ed8", 0.72, ls=(0, (3, 2)))
axes[1].set_title("(b) $A_1$ and $A_{1-k}$ both meet $A_0$\nbut not each other", fontsize=8)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.86, wspace=0.05)
fig.savefig(HERE / "fig-cycle.pdf")
fig.savefig(HERE / "fig-cycle.png", dpi=200)
