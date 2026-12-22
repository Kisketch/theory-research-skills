"""G10 - When 3D helps: an energy landscape as a shaded surface with its
contour map projected underneath and the minimum-energy path drawn on both.
Keep 3D for genuinely 2D-function data; give a 2D contour twin (b) so values
can be read.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from _common import OUT
import figstyle as fs

fs.use_journal("nature")
x = np.linspace(-1.7, 1.7, 240); y = np.linspace(-1.3, 1.7, 240); X, Y = np.meshgrid(x, y)
def energy(X, Y):
    return (0.6 * (X**2 - 1) ** 2 + 0.5 * Y**2
            - 0.55 * np.exp(-(X**2 + (Y - 0.9) ** 2) / 0.25) + 0.12 * X)
E = energy(X, Y)
# valley-floor path: for each q1, the q2 that minimises E (a simple stand-in
# for a minimum-energy path; compute a real MEP with NEB/string methods)
from scipy.signal import savgol_filter
yf = np.linspace(-1.3, 1.7, 3000)
path_x = np.linspace(-1.05, 1.0, 160)
path_y = savgol_filter(yf[np.argmin(energy(path_x[None, :], yf[:, None]), axis=0)], 31, 3)
path_E = energy(path_x, path_y)
fig = plt.figure(figsize=(fs.width_mm("double") * fs.MM, 72 * fs.MM), layout="constrained")
gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1])
ax = fig.add_subplot(gs[0], projection="3d")
ls = LightSource(azdeg=315, altdeg=40)
rgb = ls.shade(E, cmap=plt.get_cmap("cividis"), vert_exag=0.4, blend_mode="soft")
ax.plot_surface(X, Y, E, facecolors=rgb, rstride=3, cstride=3, lw=0, antialiased=False, shade=False)
off = E.min() - 0.9
ax.contour(X, Y, E, levels=14, zdir="z", offset=off, cmap="cividis", linewidths=0.5)
ax.plot(path_x, path_y, path_E + 0.04, color=fs.EDITORIAL[1], lw=1.4, zorder=10)
ax.plot(path_x, path_y, np.full_like(path_x, off), color=fs.EDITORIAL[1], lw=1.0)
ax.set_zlim(off, E.max()); ax.view_init(elev=34, azim=-62)
ax.set_xlabel("$q_1$", labelpad=-8); ax.set_ylabel("$q_2$", labelpad=-8); ax.set_zlabel("$E$ (eV)", labelpad=-8)
ax.tick_params(pad=-3, labelsize=5)
for a in (ax.xaxis, ax.yaxis, ax.zaxis):
    a.pane.set_facecolor((1, 1, 1, 0)); a.pane.set_edgecolor(fs.GREY_LIGHT); a._axinfo["grid"]["color"] = (0.9, 0.9, 0.9, 1)
ax2 = fig.add_subplot(gs[1])
cs = ax2.contourf(X, Y, E, levels=20, cmap="cividis")
ax2.contour(X, Y, E, levels=20, colors="white", linewidths=0.25, alpha=0.6)
ax2.plot(path_x, path_y, color=fs.EDITORIAL[1], lw=1.4)
for xm, lab in [(path_x[0], "A"), (path_x[-1], "B")]:
    ax2.plot(xm, path_y[0 if lab == "A" else -1], "o", ms=4, mfc="white", mec=fs.INK, mew=0.7)
    ax2.text(xm, -0.22, lab, ha="center", va="top", color="white", fontweight="bold")
i = np.argmax(path_E); ax2.plot(path_x[i], path_y[i], "D", ms=3.5, color=fs.EDITORIAL[2], mec=fs.INK, mew=0.5)
ax2.text(path_x[i] + 0.1, path_y[i] + 0.12, "TS", color="white", fontweight="bold")
ax2.set_xlabel("$q_1$"); ax2.set_ylabel("$q_2$"); ax2.set_aspect("equal")
cb = fig.colorbar(cs, ax=ax2, shrink=0.8, pad=0.02); cb.set_label("$E$ (eV)"); cb.outline.set_visible(False)
cb.locator = plt.MaxNLocator(4); cb.update_ticks()
fs.label_panels(fig, [ax, ax2])
fig.savefig(f"{OUT}/g10_surface_3d.png", dpi=300)
print("ok")
