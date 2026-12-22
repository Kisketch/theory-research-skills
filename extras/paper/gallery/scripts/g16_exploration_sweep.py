"""G16 - Exploratory figure: how plotting finds the next term of H_n = ln n + gamma + ...

This is the kind of figure that is drawn during research (research-os phase P3, saved in
scratch/figures/ and logged as an attempt's --artifact), not a polished result figure. It shows the
exploration loop of research-os/modules/paper/references/figures/explanatory-figures.md, section 2: plot the error, read off a
pattern, rescale to test the pattern, plot the next error.

  (a) e_n = H_n - ln n - gamma on log-log axes is a straight line of slope -1: e_n ~ c/n.
  (b) Rescaling, n e_n -> 1/2: conjecture e_n = 1/(2n) + smaller terms.
  (c) The next error, n^2 (e_n - 1/(2n)), tends to -1/12: the next term is -1/(12 n^2).
These are the first terms of the classical asymptotic expansion of the harmonic numbers; the figure
shows how one would be led to them, which is what a "how we found this" remark reports.
All values are computed with 40-digit arithmetic (mpmath), so the rescaled errors are not rounding noise.
"""
import numpy as np
import mpmath as mp
from _common import OUT
import figstyle as fs
import storyboard as sb

mp.mp.dps = 40
fs.use_journal("math")
N = 4000
ns = np.unique(np.round(np.logspace(0, np.log10(N), 70)).astype(int))
H, e, k = mp.mpf(0), {}, 0
for n in range(1, N + 1):
    H += mp.mpf(1) / n
    if n in set(ns.tolist()):
        e[n] = H - mp.log(n) - mp.euler
E = np.array([float(e[n]) for n in ns])
R1 = np.array([float(n * e[n]) for n in ns])
R2 = np.array([float(n * n * (e[n] - mp.mpf(1) / (2 * n))) for n in ns])

fig, axes = sb.new_storyboard(["plot the error", "rescale by $n$", "next error"],
                              column="wide", height_mm=56)
ax1, ax2, ax3 = axes
C = fs.EDITORIAL[0]

ax1.loglog(ns, E, "o", ms=2.2, color=C)
ax1.loglog(ns, 0.5 / ns, color=fs.GREY, lw=0.6, ls="--")
ax1.set_xlabel("$n$"); ax1.set_ylabel(r"$e_n = H_n - \ln n - \gamma$")
sb.callout(ax1, (300, 0.5 / 300), "slope $-1$:\n$e_n \\approx c/n$", (2.2, 4e-4))

ax2.semilogx(ns, R1, "o", ms=2.2, color=C)
ax2.axhline(0.5, color=fs.EDITORIAL[1], lw=0.7, ls="--")
ax2.set_xlabel("$n$"); ax2.set_ylabel(r"$n\,e_n$"); ax2.set_ylim(0.40, 0.60)
sb.callout(ax2, (1000, 0.5), r"tends to $\frac{1}{2}$: guess $e_n \approx \frac{1}{2n}$", (3, 0.56))

ax3.semilogx(ns, R2, "o", ms=2.2, color=C)
ax3.axhline(-1 / 12, color=fs.EDITORIAL[1], lw=0.7, ls="--")
ax3.set_xlabel("$n$"); ax3.set_ylabel(r"$n^2\,(e_n - \frac{1}{2n})$"); ax3.set_ylim(-0.095, -0.07)
sb.callout(ax3, (1000, -1 / 12), r"tends to $-\frac{1}{12}$", (30, -0.075))

for ax in axes:
    fs.despine(ax)
sb.connect(fig, axes, ["multiply\nby $n$", "subtract\n$1/(2n)$"])
fig.savefig(f"{OUT}/g16_exploration_sweep.png", dpi=300)
print(f"n e_n at n={N}: {R1[-1]:.6f};  n^2(e_n - 1/2n): {R2[-1]:.6f}  (1/12 = {1/12:.6f})")
