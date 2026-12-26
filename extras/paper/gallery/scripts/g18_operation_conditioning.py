"""G18 - Operation figure: conditioning, drawn two ways on the same numbers.

"P(ill | positive) = P(ill and positive) / P(positive)" is one line of algebra; what it does is throw away
everything outside the event "positive" and re-measure what is left. The tree (a) gives the four path
probabilities; the unit square (b) draws them as areas, so the reader sees that the ill-and-positive
piece (dark) is only a third of all positive area (dark + light). Same numbers in both panels, all
computed below. Rules: research-os/modules/paper/references/figures/operation-figures.md (probability).
"""
from fractions import Fraction
from _common import OUT
import figstyle as fs
import diagram as dg
import concrete as cc

fs.use_journal("nature")
p_ill, sens, fpr = 0.1, 0.9, 0.2
p_ip, p_hp = p_ill * sens, (1 - p_ill) * fpr
post = p_ip / (p_ip + p_hp)
assert abs(post - 1 / 3) < 1e-12 and Fraction(post).limit_denominator(10) == Fraction(1, 3)

fig, ax = dg.canvas("double", height_mm=48)
dg.tag(ax, 1, 45, "(a)", fontsize=8, fontweight="bold", ha="left")
cc.prob_tree(ax, 6, 38, [("ill", p_ill, [("positive", sens, []), ("negative", 1 - sens, [])]),
                         ("healthy", 1 - p_ill, [("positive", fpr, []), ("negative", 1 - fpr, [])])],
             dx=20, dy=8)
dg.tag(ax, 40, 4, "right column: product along each path", fontsize=6.5, color=fs.GREY_DARK)

dg.tag(ax, 84, 45, "(b)", fontsize=8, fontweight="bold", ha="left")
x0, y0, w, h = 100, 6, 44, 34
c = cc.prob_area(ax, x0, y0, w, h, p_ill, sens, fpr, A="ill", B="positive")
dg.tag(ax, x0 + w + 2, y0 + fpr * h / 2, f"healthy and positive: {p_hp:.2f}", ha="left", fontsize=6.5,
       color=cc.ACCENT)
ax.annotate(f"ill and positive: {p_ip:.2f}", xy=(x0 + p_ill * w / 2, y0 + sens * h * 0.75),
            xytext=(x0 - 3, y0 + sens * h * 0.75), ha="right", va="center", fontsize=6.5, color=cc.ACCENT,
            arrowprops=dict(arrowstyle="-", lw=0.5, color=cc.ACCENT, shrinkA=1, shrinkB=0), zorder=5)
dg.tag(ax, x0 + w + 2, y0 + h - 4,
       f"$P(\\mathrm{{ill}}\\mid +) = \\frac{{{p_ip:.2f}}}{{{p_ip:.2f} + {p_hp:.2f}}} = \\frac{{1}}{{3}}$",
       ha="left", fontsize=7)
dg.tag(ax, x0 + w / 2, y0 - 2.5, "shaded: positive", fontsize=6.5, color=fs.GREY_DARK)
fs.save(fig, "g18_operation_conditioning", formats=("png", "pdf"), outdir=OUT, labels=False)
