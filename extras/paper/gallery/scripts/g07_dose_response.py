"""G07 - Biology / pharmacology: dose-response curves on a log axis with
replicate points, fitted Hill curves, EC50 marked and written on the curve,
and a second panel that turns the curves into the one number readers want.
"""
import numpy as np
from scipy.optimize import curve_fit
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("pnas")
def hill(x, bottom, top, ec50, n): return bottom + (top - bottom) / (1 + (ec50 / x) ** n)
dose = np.logspace(-9, -4, 11)
drugs = {"vehicle": None, "drug A": 3e-7, "drug B": 2.5e-6, "A + B": 6e-8}
cols = {"vehicle": fs.GREY, "drug A": fs.EDITORIAL[0], "drug B": fs.EDITORIAL[3], "A + B": fs.EDITORIAL[1]}
fig, axes = fs.new_figure("double", ncols=2, height_mm=62, width_ratios=[1.7, 1])
ax = axes[0]; xx = np.logspace(-9.2, -3.8, 300); ec = {}
for name, e in drugs.items():
    c = cols[name]
    if e is None:
        y = 3 + RNG.normal(0, 3, (3, dose.size))
        ax.plot(dose, y.mean(0), "o", ms=2.5, color=c, mfc="white", mew=0.7)
        ax.axhline(3, color=c, lw=0.7, ls=(0, (3, 2)))
        ax.text(1.3e-4, 8, name, color=c, fontsize=6.5, va="bottom", ha="right")
        continue
    y = hill(dose, 2, 98, e, 1.2)[None] + RNG.normal(0, 4, (3, dose.size))
    p, _ = curve_fit(hill, np.tile(dose, 3), y.ravel(), p0=[0, 100, e, 1])
    ec[name] = p[2]
    ax.plot(xx, hill(xx, *p), color=c, lw=1.1)
    ax.errorbar(dose, y.mean(0), yerr=y.std(0, ddof=1), fmt="o", ms=2.6, color=c, mfc="white",
                mew=0.7, elinewidth=0.6, capsize=0)
    ax.plot([p[2]] * 2, [0, hill(p[2], *p)], color=c, lw=0.5, ls=":")
    ax.text(p[2] * 0.75, hill(p[2], *p) + 3, name, color=c, ha="right", fontsize=6.5)
ax.set_xscale("log"); ax.set_xlim(5e-10, 2e-4); ax.set_ylim(-8, 108)
ax.set_xlabel("Concentration (M)"); ax.set_ylabel("Inhibition (%)"); fs.despine(ax)
ax.set_yticks([0, 25, 50, 75, 100])

ax = axes[1]
names = list(ec)[::-1]
vals = [ec[n] for n in names]
ax.hlines(range(len(names)), 1e-8, vals, color=fs.GREY_LIGHT, lw=2)
ax.scatter(vals, range(len(names)), s=26, color=[cols[n] for n in names], zorder=3)
for i, v in enumerate(vals):
    ax.text(v * 1.6, i, f"{float(f'{v * 1e9:.2g}'):g} nM", va="center", fontsize=6.5, color=fs.INK)
ax.set_yticks(range(len(names))); ax.set_yticklabels(names)
ax.set_xscale("log"); ax.set_xlim(1e-8, 3e-5); ax.set_xlabel(r"EC$_{50}$ (M)")
ax.set_ylim(-0.6, len(names) - 0.4); fs.despine(ax, keep=("bottom",)); ax.tick_params(axis="y", length=0)
fs.label_panels(fig, axes)
fs.save(fig, "g07_dose_response", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
