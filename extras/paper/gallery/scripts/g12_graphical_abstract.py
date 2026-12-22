"""G12 - A Cell-style graphical abstract: square-ish canvas, one left-to-right
story in three beats (problem -> intervention -> outcome), very few words,
large icons drawn from simple shapes, one accent colour for the new thing.
Cell asks for 1200 x 1200 px (check the current guide); this script writes
1200 x 1200 px.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Wedge, Polygon
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("cell")
fig = plt.figure(figsize=(4, 4), dpi=300)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 12); ax.set_ylim(0, 12); ax.axis("off")
ACC, DIM = fs.EDITORIAL[1], fs.EDITORIAL[0]

def cell(x, y, r=1.0, fc="#EAF1F7", ec=DIM, inner=None):
    ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=1.2))
    ax.add_patch(Circle((x + 0.15 * r, y - 0.1 * r), 0.38 * r, fc=inner or DIM, ec="none", alpha=0.85))

# title strip
ax.text(6, 10.55, "Drug B restores autophagy in ageing neurons", ha="center", va="center",
        fontsize=9, fontweight="bold", color=fs.INK)
# three beats, each on a soft card
for i, (x0, head) in enumerate([(0.4, "Ageing"), (4.25, "Drug B"), (8.1, "Rescue")]):
    ax.add_patch(FancyBboxPatch((x0, 3.2), 3.5, 6.6, boxstyle="round,pad=0,rounding_size=0.35",
                                fc="#F6F7F9", ec="none"))
    ax.text(x0 + 1.75, 9.25, head, ha="center", fontsize=8.5, fontweight="bold",
            color=ACC if i == 1 else fs.INK)
# beat 1: cells clogged with aggregates
for (x, y) in [(1.5, 7.2), (2.8, 5.9), (1.6, 4.6)]:
    cell(x, y, 0.75)
    for _ in range(5):
        a, r = RNG.uniform(0, 2 * np.pi), RNG.uniform(0.35, 0.6)
        ax.add_patch(Circle((x + r * np.cos(a), y + r * np.sin(a)), 0.09, fc=fs.GREY_DARK, ec="none"))
# beat 2: pill + mechanism wedge
ax.add_patch(FancyBboxPatch((5.25, 6.6), 1.5, 0.7, boxstyle="round,pad=0,rounding_size=0.35", fc=ACC, ec="none"))
ax.add_patch(FancyBboxPatch((5.25, 6.6), 0.75, 0.7, boxstyle="round,pad=0,rounding_size=0.35", fc="white", ec=ACC, lw=1.2))
ax.add_patch(Wedge((6.0, 4.8), 1.0, 30, 330, width=0.35, fc=ACC, alpha=0.85))
ax.add_patch(Polygon([[6.95, 5.15], [7.35, 5.45], [7.25, 4.85]], fc=ACC))
ax.text(6.0, 4.8, "TFEB", ha="center", va="center", fontsize=6.5, color=fs.INK)
ax.text(6.0, 3.55, "activates lysosomes", ha="center", fontsize=6.5, color=fs.GREY_DARK)
# beat 3: clean cells
for (x, y) in [(9.4, 7.2), (10.7, 5.9), (9.5, 4.6)]:
    cell(x, y, 0.75, fc="#FCEDE8", ec=ACC, inner=ACC)
# arrows between beats
for x in (3.95, 7.8):
    ax.add_patch(FancyArrowPatch((x - 0.05, 6.5), (x + 0.35, 6.5), arrowstyle="-|>",
                                 mutation_scale=14, color=fs.INK, lw=1.4))
# outcome strip with the one number
ax.add_patch(FancyBboxPatch((0.4, 0.6), 11.2, 2.1, boxstyle="round,pad=0,rounding_size=0.35", fc="#EAF1F7", ec="none"))
ax.text(1.0, 1.65, "Aggregates", fontsize=8, va="center", color=fs.INK)
ax.barh(1.65, 5.2, height=0.55, left=3.8, color=fs.GREY)
ax.barh(1.65, 1.9, height=0.55, left=3.8, color=ACC)
ax.text(4.0, 1.65, "Drug B", va="center", fontsize=6.5, color="white", fontweight="bold")
ax.text(8.85, 1.65, "untreated", va="center", ha="right", fontsize=6.5, color="white")
ax.text(9.25, 1.65, "−64%", va="center", fontsize=9, fontweight="bold", color=ACC)
fig.savefig(f"{OUT}/g12_graphical_abstract.png", dpi=300)
print("ok")
