#!/usr/bin/env python3
"""Example: a three-panel, double-column figure in a chosen journal style.

    python example_multipanel.py --journal nature --out out/
Panels: (a) theory line + data points with error bars, (b) points-with-spread
comparison instead of a bar chart, (c) perceptually uniform heat map with colour bar.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "research-os", "modules", "paper", "scripts"))
from figstyle import use_journal, new_figure, label_panels, save, report  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--journal", default="nature")
ap.add_argument("--out", default=".")
a = ap.parse_args()

j = use_journal(a.journal)
rng = np.random.default_rng(0)
col = "double" if "double" in j.widths_mm else max(j.widths_mm, key=j.widths_mm.get)
fig, axes = new_figure(col, nrows=1, ncols=3, height_mm=55)

# (a) model vs measurement, log-log with a power law
x = np.logspace(0, 2, 12)
y = 2 * x ** -0.5 * (1 + 0.08 * rng.standard_normal(x.size))
xx = np.logspace(0, 2, 200)
ax = axes[0]
ax.loglog(xx, 2 * xx ** -0.5, color="0.4", lw=0.8, label=r"$\propto L^{-1/2}$")
ax.errorbar(x, y, yerr=0.1 * y, fmt="o", ms=3, capsize=1.5, elinewidth=0.6, label="data")
ax.set_xlabel(r"System size $L$")
ax.set_ylabel(r"Gap $\Delta$ (meV)")
ax.set_yticks([0.2, 0.5, 1, 2], ["0.2", "0.5", "1", "2"])
ax.yaxis.set_minor_formatter("")
ax.legend(loc="lower left")

# (b) group comparison: every point + mean and 95% CI
ax = axes[1]
groups = ["Ctrl", "A", "B"]
for i, (g, mu) in enumerate(zip(groups, [1.0, 1.4, 2.1])):
    d = rng.normal(mu, 0.25, 8)
    ax.scatter(i + rng.uniform(-0.12, 0.12, d.size), d, s=8, color="0.55" if i == 0 else f"C{i - 1}",
               edgecolor="none", zorder=2)
    m, ci = d.mean(), 1.96 * d.std(ddof=1) / np.sqrt(d.size)
    ax.errorbar(i + 0.28, m, yerr=ci, fmt="_", color="k", ms=6, elinewidth=0.8, capsize=0)
ax.set_xticks(range(3), groups)
ax.set_xlim(-0.5, 2.7)
ax.set_ylim(0, None)
ax.set_ylabel("Response (a.u.)")

# (c) heat map with a perceptually uniform colour map and a labelled colour bar
ax = axes[2]
X, Y = np.meshgrid(np.linspace(-2, 2, 120), np.linspace(-2, 2, 120))
Z = np.exp(-(X ** 2 + Y ** 2)) * np.cos(3 * X)
im = ax.imshow(Z, extent=(-2, 2, -2, 2), origin="lower", cmap="RdBu_r", vmin=-1, vmax=1)  # diverging, centred on 0
cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.02, ticks=[-1, 0, 1])
cb.set_label(r"$\langle S_z \rangle$")
ax.set_xlabel(r"$k_x$ ($\pi/a$)")
ax.set_ylabel(r"$k_y$ ($\pi/a$)")

label_panels(fig, axes)
for w in report(fig):
    print("WARNING:", w)
print("saved", save(fig, f"example_{a.journal}", outdir=a.out))
