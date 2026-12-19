"""G13 - A method / pipeline schematic drawn in matplotlib: consistent box
style, one arrow style, left-to-right flow, numbered stages, the novel step
in the accent colour, inputs and outputs as a different shape. Use the same
grammar in TikZ (see the paper-latex skill) or Inkscape.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from _common import OUT
import figstyle as fs

fs.use_journal("nature")
fig = plt.figure(figsize=(fs.width_mm("double") * fs.MM, 52 * fs.MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 183); ax.set_ylim(0, 52); ax.axis("off")
H = 15; y = 22
stages = [("Raw data", "arXiv, PDB,\nOEIS ...", "io"),
          ("1  Clean", "dedupe, units,\nquality filters", "std"),
          ("2  Embed", "physics-informed\nfeatures", "new"),
          ("3  Fit", "Bayesian model,\n4 chains", "std"),
          ("4  Validate", "held-out set,\nablations", "std"),
          ("Figures +\ntables", "fig 2–4", "io")]
w_std, gap = 23.5, 6.2
x = 3
centres = []
for title, sub, kind in stages:
    w = 21 if kind == "io" else w_std
    if kind == "io":
        box = FancyBboxPatch((x, y), w, H, boxstyle="round,pad=0,rounding_size=7.5", fc="white", ec=fs.GREY, lw=0.8, ls=(0, (3, 1.5)))
        col = fs.GREY_DARK
    else:
        new = kind == "new"
        box = FancyBboxPatch((x, y), w, H, boxstyle="round,pad=0,rounding_size=1.8",
                             fc=fs.EDITORIAL[1] if new else "#EEF2F6", ec="none")
        col = "white" if new else fs.INK
    ax.add_patch(box)
    ax.text(x + w / 2, y + H * 0.66, title, ha="center", va="center", fontsize=7, fontweight="bold", color=col)
    ax.text(x + w / 2, y + H * 0.27, sub, ha="center", va="center", fontsize=5.5,
            color="white" if kind == "new" else fs.GREY_DARK, linespacing=1.1)
    centres.append((x, x + w))
    x += w + gap
for (a0, a1), (b0, b1) in zip(centres[:-1], centres[1:]):
    ax.add_patch(FancyArrowPatch((a1 + 0.8, y + H / 2), (b0 - 0.8, y + H / 2), arrowstyle="-|>",
                                 mutation_scale=7, color=fs.INK, lw=0.8))
# feedback loop from Validate back to Embed
v0, v1 = centres[4]; e0, e1 = centres[2]
ax.add_patch(FancyArrowPatch(((v0 + v1) / 2, y), ((e0 + e1) / 2, y), connectionstyle="arc3,rad=-0.28",
                             arrowstyle="-|>", mutation_scale=7, color=fs.EDITORIAL[0], lw=0.8, ls=(0, (3, 1.5))))
ax.text(((v0 + v1) / 2 + (e0 + e1) / 2) / 2, 9.0, "refine features if validation fails",
        ha="center", fontsize=5.5, color=fs.EDITORIAL[0])
ax.text(3, 47.5, "Pipeline", fontsize=8, fontweight="bold", color=fs.INK)
ax.text(24, 47.5, "accent = new in this work;  dashed outline = input / output", fontsize=5.5,
        color=fs.GREY_DARK, va="baseline")
fig.savefig(f"{OUT}/g13_method_schematic.png", dpi=300)
print("ok")
