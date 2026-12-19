"""Maths data example: exact sequence vs. its asymptotic formula.

Catalan numbers C_n = binom(2n, n)/(n+1) ~ 4^n / (sqrt(pi) n^{3/2}).
The figure shows the ratio C_n / asymptotic -> 1 and the first correction 1 - 9/(8n).

    python ex01_sequence_asymptotics.py           # computes C_n exactly (no network)
    python ex01_sequence_asymptotics.py --oeis    # fetches A000108 from OEIS via fetch.py (cached)

Pattern to copy: exact data (dots) + leading asymptotic (grey) + refined asymptotic (accent),
log x-axis, direct labels, the formula written on the figure.
"""
import os, sys
from math import comb, exp, log, pi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "scripts"), os.path.join(HERE, "..", "..", "paper-craft", "scripts")]
import numpy as np
import figstyle as fs

N = 200
if "--oeis" in sys.argv:
    from fetch import oeis_sequence, PROV
    C = oeis_sequence("A000108")[:N + 1]
    PROV.write(os.path.join(HERE, "..", "gallery", "ex01_provenance.json"))
else:
    C = [comb(2 * n, n) // (n + 1) for n in range(N + 1)]

n = np.arange(1, N + 1)
# math.log works on arbitrarily large Python ints, so the ratio is exact to float precision
ratio = np.array([exp(log(C[k]) - (k * log(4) - 0.5 * log(pi) - 1.5 * log(k))) for k in n])

fs.use_journal("math")
fig, (ax, bx) = fs.new_figure("text", 1, 2, height_mm=58, width_ratios=[1.25, 1])

show = np.unique(np.round(np.geomspace(1, N, 28)).astype(int))     # log-spaced subset of points
ax.plot(n, 1 - 9 / (8 * n), color=fs.EDITORIAL[1], lw=1.4, zorder=1)
ax.plot(show, ratio[show - 1], "o", ms=3.2, mfc="white", mec=fs.INK, mew=0.7, zorder=3)
ax.axhline(1, color=fs.GREY, lw=0.8)
ax.set_xscale("log"); ax.set_xlim(0.9, 230); ax.set_ylim(0.0, 1.08)
ax.set_xlabel(r"$n$"); ax.set_ylabel(r"$C_n \,/\, (4^n \pi^{-1/2} n^{-3/2})$")
ax.text(1.0, 1.025, "leading term", color=fs.GREY_DARK, fontsize=8)
ax.text(3.4, 0.45, r"$1-\frac{9}{8n}$", color=fs.EDITORIAL[1], fontsize=9)
ax.text(1.2, 0.36, r"exact $C_n$", color=fs.INK, fontsize=8)
fs.despine(ax)

err = np.abs(ratio - (1 - 9 / (8 * n)))
bx.loglog(n, np.abs(ratio - 1), color=fs.GREY, lw=1.0)
bx.loglog(n, err, color=fs.EDITORIAL[1], lw=1.4)
fs.slope_triangle(bx, 25, 5e-3, -1, width_decades=0.4, label="1", color=fs.GREY_DARK, below=True)
fs.slope_triangle(bx, 14, 1.2e-4, -2, width_decades=0.4, label="2", color=fs.EDITORIAL[1], below=True)
bx.set_xlabel(r"$n$"); bx.set_ylabel("relative error")
bx.text(3, 0.35, "leading term only", color=fs.GREY_DARK, fontsize=8)
bx.text(1.3, 3e-3, r"with $1-\frac{9}{8n}$", color=fs.EDITORIAL[1], fontsize=8)
fs.despine(bx)

fs.label_panels(fig, [ax, bx])
fs.save(fig, "ex01_sequence_asymptotics", formats=("png",), dpi=300,
        outdir=os.path.join(HERE, "..", "gallery"))
print("\n".join(fs.report(fig)) or "report clean")
