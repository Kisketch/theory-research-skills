"""G02 - A Nature-style 'hero' figure: schematic + main result + mechanism
+ quantification, on one 183 mm grid with mixed panel widths.

Rules shown: multi-panel layout (figure-design.md), reading order a->d,
shared colour semantics across panels, inset, direct labels, CI bands.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("nature")
W = fs.width_mm("double")
fig = plt.figure(figsize=(W * fs.MM, 105 * fs.MM), layout="constrained")
gs = fig.add_gridspec(2, 3, width_ratios=[1.15, 1, 1], height_ratios=[1, 1])
ax_a = fig.add_subplot(gs[0, 0]); ax_b = fig.add_subplot(gs[0, 1:])
ax_c = fig.add_subplot(gs[1, 0]); ax_d = fig.add_subplot(gs[1, 1]); ax_e = fig.add_subplot(gs[1, 2])
C_CTRL, C_TREAT, C_THEORY = fs.GREY, fs.EDITORIAL[0], fs.EDITORIAL[1]

# a  schematic: driven oscillator chain -----------------------------------------
ax = ax_a; ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.3, 0.6), 9.4, 4.8, boxstyle="round,pad=0,rounding_size=0.4",
                            fc="#F4F6F8", ec="none"))
xs = np.linspace(1.4, 8.6, 6)
for i, x in enumerate(xs):
    if i < len(xs) - 1:
        t = np.linspace(x + 0.35, xs[i + 1] - 0.35, 60)
        ax.plot(t, 3 + 0.22 * np.sin((t - t[0]) / (t[-1] - t[0]) * 8 * np.pi), color=fs.GREY_DARK, lw=0.7)
    ax.add_patch(Circle((x, 3), 0.35, fc=C_TREAT if i in (2, 3) else "white", ec=fs.INK, lw=0.8, zorder=3))
ax.add_patch(FancyArrowPatch((xs[2], 4.6), (xs[2], 3.5), arrowstyle="-|>", mutation_scale=7, color=C_THEORY, lw=1))
ax.text(xs[2], 4.75, "drive $F\\cos\\omega t$", ha="center", va="bottom", color=C_THEORY)
ax.text(5, 1.25, "$N=6$ coupled resonators, sites 3–4 tuned", ha="center", color=fs.GREY_DARK)

# b  main result: response spectra with theory -----------------------------------
ax = ax_b
w = np.linspace(0.6, 1.6, 400)
def lorentz(w, w0, g): return 1 / np.sqrt((w0**2 - w**2)**2 + (g * w)**2)
th = lorentz(w, 1.08, 0.06) + 0.6 * lorentz(w, 1.22, 0.05)
ctrl = lorentz(w, 1.0, 0.18)
for y, c, lab in [(ctrl / th.max(), C_CTRL, "untuned"), (th / th.max(), C_THEORY, "theory")]:
    ax.plot(w, y, color=c, lw=0.9 if c == C_THEORY else 0.8, label=lab, zorder=2)
wm = np.linspace(0.65, 1.55, 40)
ym = (lorentz(wm, 1.08, 0.06) + 0.6 * lorentz(wm, 1.22, 0.05)) / th.max() * (1 + RNG.normal(0, 0.04, wm.size))
ax.errorbar(wm, ym, yerr=0.04 * ym + 0.01, fmt="o", ms=2.2, color=C_TREAT, mfc="white", mew=0.7,
            elinewidth=0.5, capsize=0, label="experiment", zorder=3)
ax.set_xlabel(r"Drive frequency $\omega/\omega_0$"); ax.set_ylabel("Amplitude (norm.)")
ax.set_ylim(0, 1.12); ax.set_xlim(0.6, 1.6); fs.despine(ax)
ax.annotate("two hybridised modes", xy=(1.23, 0.70), xytext=(1.30, 0.98), color=fs.INK,
            arrowprops=dict(arrowstyle="-", lw=0.5, color=fs.GREY_DARK))
leg = ax.legend(loc="upper left", frameon=False, handlelength=1.4)
ins = ax.inset_axes([0.74, 0.36, 0.24, 0.28])
ww = np.linspace(1.0, 1.3, 200)
ins.plot(ww, np.angle(1 / (1.08**2 - ww**2 + 0.06j * ww)), color=C_THEORY, lw=0.8)
ins.set_xticks([1.0, 1.3]); ins.set_yticks([-np.pi, 0]); ins.set_yticklabels([r"$-\pi$", "0"])
ins.tick_params(labelsize=5, length=1.5); ins.set_title("phase", fontsize=5, pad=1)
for s in ("top", "right"): ins.spines[s].set_visible(False)

# c  heat map: amplitude vs detuning and frequency -----------------------------------
ax = ax_c
det = np.linspace(-0.2, 0.2, 120); W2, D = np.meshgrid(w, det)
Z = lorentz(W2, 1.08 + D, 0.06) + 0.6 * lorentz(W2, 1.22 - 0.5 * D, 0.05)
im = ax.pcolormesh(w, det, Z / Z.max(), cmap="cividis", shading="auto", rasterized=True, vmin=0, vmax=1)
ax.set_xlabel(r"$\omega/\omega_0$"); ax.set_ylabel(r"Detuning $\delta$")
cb = fig.colorbar(im, ax=ax, shrink=0.85, pad=0.02, ticks=[0, 0.5, 1]); cb.outline.set_visible(False)
cb.set_label("Amplitude")
ax.axhline(0, color="white", lw=0.5, ls=(0, (3, 2)))

# d  distributions with every point visible ------------------------------------------
ax = ax_d
groups = {"untuned": RNG.normal(1.0, 0.12, 12), "tuned": RNG.normal(1.42, 0.13, 12)}
for i, (k, v) in enumerate(groups.items()):
    c = C_CTRL if i == 0 else C_TREAT
    x = i + RNG.uniform(-0.12, 0.12, v.size)
    ax.scatter(x, v, s=7, color=c, alpha=0.85, lw=0, zorder=3)
    m, ci = v.mean(), 1.96 * v.std(ddof=1) / np.sqrt(v.size)
    ax.errorbar(i + 0.28, m, yerr=ci, fmt="o", ms=3, color=fs.INK, elinewidth=0.8, capsize=0)
ax.plot([0, 1], [1.93, 1.93], color=fs.INK, lw=0.5)
ax.text(0.5, 1.95, "$P = 3\\times10^{-6}$", ha="center", va="bottom", fontsize=5.5)
ax.set_xticks([0, 1]); ax.set_xticklabels(groups); ax.set_xlim(-0.5, 1.6)
ax.set_ylabel(r"Peak gain $G$"); ax.set_ylim(0.6, 2.1); fs.despine(ax)
ax.text(1.0, 0.65, "$n=12$ devices each", ha="center", fontsize=5.5, color=fs.GREY_DARK)

# e  scaling with fit and 95% band ----------------------------------------------------
ax = ax_e
N = np.arange(2, 13); g = 0.9 * np.sqrt(N) * (1 + RNG.normal(0, 0.05, N.size))
p = np.polyfit(np.sqrt(N), g, 1); xx = np.linspace(2, 12, 100)
res = g - np.polyval(p, np.sqrt(N)); s = res.std(ddof=2)
ax.fill_between(xx, np.polyval(p, np.sqrt(xx)) - 2 * s, np.polyval(p, np.sqrt(xx)) + 2 * s,
                color=C_THEORY, alpha=0.15, lw=0)
ax.plot(xx, np.polyval(p, np.sqrt(xx)), color=C_THEORY, lw=0.9)
ax.plot(N, g, "o", ms=2.6, color=C_TREAT, mfc="white", mew=0.7)
ax.set_xlabel("Number of resonators $N$"); ax.set_ylabel(r"Splitting $\Delta$ (a.u.)")
ax.text(0.05, 0.95, r"$\Delta\propto\sqrt{N}$", transform=ax.transAxes, va="top", color=C_THEORY)
fs.despine(ax)

fs.label_panels(fig, [ax_a, ax_b, ax_c, ax_d, ax_e])
fs.save(fig, "g02_hero_multipanel", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
