"""G15 - Derivation storyboard: why H_n - ln n converges (to Euler's constant gamma), in four steps.

A worked example of a multi-step explanatory figure (research-os/modules/paper/references/figures/explanatory-figures.md):
one concrete instance (n = 6) carried through every panel, the same colours for the same objects,
each panel one step of the argument, arrows naming the operation, callouts with the actual numbers.

The argument (classical; every number drawn here is computed, not sketched):
  (a) On [k, k+1] the bar of height 1/k lies above the curve 1/x, so the bars' total area H_{n-1}
      exceeds the area ln n under the curve on [1, n].
  (b) The excess is a sum of slivers, sliver k having area a_k = 1/k - ln(1 + 1/k) > 0, so
      D_n := H_{n-1} - ln n = a_1 + ... + a_{n-1} is increasing in n.
  (c) Sliver k lies in the strip 1/(k+1) <= y <= 1/k. Sliding every sliver left onto [0, 1] stacks
      them without overlap inside the unit square, so D_n < 1. Each sliver also contains the
      triangle above the chord of 1/x (1/x is convex), which has half the strip's area, so
      D_n >= (1 - 1/n)/2.
  (d) Increasing and bounded, D_n converges; its limit is gamma = 0.5772..., and
      H_n - ln n = D_n + 1/n decreases to the same limit.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from _common import OUT
import figstyle as fs
import storyboard as sb

fs.use_journal("math")
N = 6                                   # the concrete instance carried through the panels
GAMMA = float(np.euler_gamma)
BAR, CURVE, SLIV, TRI = fs.GREY_LIGHT, fs.INK, fs.EDITORIAL[1], fs.EDITORIAL[0]
x = np.linspace(1, N, 600)

fig, axes = sb.new_storyboard(["bars above the curve", "the gaps are slivers",
                               "slide slivers onto $[0,1]$", "the sums converge"],
                              column="wide", nrows=2, height_mm=118)
ax_a, ax_b, ax_c, ax_d = axes


def sliver(k, shift=0.0):
    """Polygon between the bar top y = 1/k and the curve y = 1/x on [k, k+1], shifted left by `shift`."""
    xs = np.linspace(k, k + 1, 60)
    pts = [(k - shift, 1 / k), (k + 1 - shift, 1 / k)] + [(t - shift, 1 / t) for t in xs[::-1]]
    return pts


# (a) bars and curve
for k in range(1, N):
    ax_a.add_patch(Rectangle((k, 0), 1, 1 / k, fc=BAR, ec=fs.GREY, lw=0.5))
    ax_a.text(k + 0.5, 1 / k + 0.03, rf"$\frac{{1}}{{{k}}}$", ha="center", va="bottom", fontsize=8)
ax_a.plot(x, 1 / x, color=CURVE, lw=1.0)
sb.callout(ax_a, (4.2, 1 / 4.2), r"$y = 1/x$", (4.3, 0.55))
ax_a.text(1.15, 0.12, rf"bars: $H_{{{N-1}}} = {sum(1/k for k in range(1, N)):.3f}$" "\n"
          rf"under curve: $\ln {N} = {np.log(N):.3f}$", fontsize=8, va="bottom")

# (b) slivers = bars minus area under the curve
ax_b.plot(x, 1 / x, color=CURVE, lw=1.0)
for k in range(1, N):
    ax_b.add_patch(Rectangle((k, 0), 1, 1 / k, fc="none", ec=fs.GREY, lw=0.5))
    ax_b.add_patch(Polygon(sliver(k), closed=True, fc=SLIV, ec="none", alpha=0.85))
a = [1 / k - np.log(1 + 1 / k) for k in range(1, N)]
sb.callout(ax_b, (1.22, 0.93), rf"$a_1 = 1 - \ln 2 = {a[0]:.3f}$", (2.1, 0.88))
sb.callout(ax_b, (2.15, 0.49), rf"$a_2 = {a[1]:.3f}$", (2.9, 0.62))
ax_b.text(1.15, 0.12, rf"$D_{N} = a_1 + \dots + a_{N-1} = {sum(a):.3f}$", fontsize=8)

# (c) slide sliver k left by k: strips [1/(k+1), 1/k] are disjoint, all inside the unit square
ax_c.add_patch(Rectangle((0, 0), 1, 1, fc="none", ec=fs.GREY_DARK, lw=0.8, ls="--"))
for k in range(1, N):
    ax_c.add_patch(Polygon(sliver(k, shift=k), closed=True, fc=SLIV, ec="white", lw=0.4, alpha=0.85))
    ax_c.add_patch(Polygon([(0, 1 / k), (1, 1 / k), (1, 1 / (k + 1))], closed=True,
                           fc="none", ec=TRI, lw=0.5, hatch="///", alpha=0.8))
    ax_c.axhline(1 / (k + 1), xmin=0.0, xmax=1.05 / 1.85, color=fs.GREY_LIGHT, lw=0.4, zorder=0)
ax_c.text(1.06, 0.75, "sliver $k$ lies\nbetween $y=\\frac{1}{k+1}$\nand $y=\\frac{1}{k}$", fontsize=8, va="center")
ax_c.text(1.06, 0.30, "hatched: triangle\nabove the chord,\nhalf of each strip", fontsize=8, va="center", color=TRI)
ax_c.text(0.5, -0.12, "unit square: area 1", ha="center", fontsize=8, color=fs.GREY_DARK)

# (d) D_n increases, H_n - ln n decreases, both to gamma; bounds from (c)
n = np.arange(1, 41)
H = np.cumsum(1 / n)
D = H - 1 / n - np.log(n)              # H_{n-1} - ln n
U = H - np.log(n)                      # H_n - ln n
ax_d.axhspan(0.5, 1.0, color=fs.GREY_LIGHT, alpha=0.35, lw=0)
ax_d.axhline(GAMMA, color=fs.GREY_DARK, lw=0.6, ls="--")
ax_d.plot(n, U, "o", ms=2.2, color=fs.EDITORIAL[2])
ax_d.plot(n, D, "o", ms=2.2, color=SLIV)
ax_d.text(40, 0.64, r"$H_n - \ln n$  (decreasing)", ha="right", va="bottom", fontsize=8, color=fs.EDITORIAL[2])
ax_d.text(40, 0.535, r"$D_n = H_{n-1} - \ln n$  (increasing)", ha="right", va="top", fontsize=8, color=SLIV)
ax_d.text(1.2, GAMMA + 0.006, r"$\gamma = 0.5772\ldots$", ha="left", va="bottom", fontsize=8, color=fs.GREY_DARK)
ax_d.text(40, 0.97, "bounds from (c): $\\frac{1}{2}(1-\\frac{1}{n}) \\leq D_n < 1$", ha="right", va="top", fontsize=8)
ax_d.plot([N], [D[N - 1]], "s", ms=4, mfc="none", mec=fs.INK, mew=0.7)
sb.callout(ax_d, (N, D[N - 1]), rf"$n = {N}$: panels (a)-(c)", (11, 0.33))

for ax in (ax_a, ax_b):
    ax.set_xlim(0.8, N + 0.2); ax.set_ylim(0, 1.18)
    ax.set_xticks(range(1, N + 1)); ax.set_yticks([0, 0.5, 1]); ax.set_xlabel("$x$")
    fs.despine(ax)
ax_c.set_xlim(-0.05, 1.8); ax_c.set_ylim(-0.18, 1.08); ax_c.set_aspect("auto")
ax_c.set_xticks([0, 1]); ax_c.set_yticks([0, 0.5, 1]); fs.despine(ax_c)
ax_d.set_xlim(0, 41); ax_d.set_ylim(0.2, 1.02); ax_d.set_xlabel("$n$"); fs.despine(ax_d)

sb.connect(fig, axes, ["subtract\narea", None, None])
fig.savefig(f"{OUT}/g15_derivation_storyboard.png", dpi=300)

print(sb.caption_skeleton([
    f"Bars of height $1/k$ on $[k,k+1]$ ($k=1,\\dots,{N-1}$) lie above $y=1/x$, so their area $H_{{{N-1}}}$ exceeds $\\ln {N}$.",
    "The excess is a union of slivers (red); sliver $k$ has area $a_k = 1/k - \\ln(1+1/k) > 0$, so $D_n = H_{n-1} - \\ln n$ increases with $n$.",
    "Sliding sliver $k$ left by $k$ puts it in the strip $1/(k+1) \\le y \\le 1/k$ of the unit square; the strips are disjoint, so $D_n < 1$, and each sliver contains the hatched triangle above the chord (half its strip), so $D_n \\ge (1-1/n)/2$.",
    "$D_n$ increases and $H_n - \\ln n = D_n + 1/n$ decreases; both converge to Euler's constant $\\gamma = 0.5772\\ldots$, inside the shaded band of bounds from (c).",
], takeaway=f"The slivers between the bars $1/k$ and the curve $1/x$ explain why $H_n - \\ln n$ converges; every panel uses the instance $n = {N}$."))
