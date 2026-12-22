"""G11 - Biology imaging: two fluorescence channels shown separately in
greyscale (most sensitive for the eye), then merged in magenta/green
(colour-blind safe, unlike red/green), with a scale bar, channel names in
the channel colour, and a zoomed inset box. Cell Press style labels.
Synthetic image: replace with your own data, keep the layout.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter
from _common import RNG, OUT
import figstyle as fs

fs.use_journal("cell")
N = 400; px_um = 0.1                       # 400 px = 40 um field
yy, xx = np.mgrid[0:N, 0:N]
nuclei = np.zeros((N, N)); membrane = np.zeros((N, N))
centres = RNG.uniform(40, 360, (14, 2))
for cy, cx in centres:
    r = np.hypot(yy - cy, xx - cx)
    nuclei += np.exp(-(r / 16) ** 4)
    membrane += np.exp(-((r - 34) / 3.5) ** 2) * (0.6 + 0.4 * RNG.random())
puncta = np.zeros((N, N)); idx = RNG.integers(0, N, (300, 2)); puncta[idx[:, 0], idx[:, 1]] = 1
membrane = gaussian_filter(membrane + 6 * gaussian_filter(puncta, 1.2) * (membrane > 0.2), 1)
def norm(a):
    a = a + RNG.normal(0, 0.03, a.shape); lo, hi = np.percentile(a, [1, 99.7]); return np.clip((a - lo) / (hi - lo), 0, 1)
ch1, ch2 = norm(gaussian_filter(nuclei, 1.5)), norm(membrane)
merge = np.dstack([ch2, ch1, ch2])          # magenta = ch2, green = ch1
merge = np.dstack([ch2 * 1.0, ch1 * 1.0, ch2 * 1.0]); merge[..., 1] = np.clip(ch1, 0, 1)

fig, axes = fs.new_figure("double", ncols=4, height_mm=50)
panels = [(ch1, "gray", "DAPI", "#4DAF4A"), (ch2, "gray", "Membrane-GFP", "#E040FB"),
          (merge, None, "Merge", fs.INK)]
ext = (0, N * px_um, N * px_um, 0)
for ax, (img, cmap, name, c) in zip(axes[:3], panels):
    ax.imshow(img, cmap=cmap, extent=ext, interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.text(1.2, 2.5, name, color=c if name != "Merge" else "white", fontsize=6.5, va="top", fontweight="bold")
fs.scalebar(axes[2], 10, "10 µm", loc="lower right", color="white", fontsize=6)
zx, zy, zw = 14, 14, 9
axes[2].add_patch(Rectangle((zx, zy), zw, zw, fill=False, ec="white", lw=0.7, ls=(0, (2, 1.5))))
ax = axes[3]
sl = (slice(int(zy / px_um), int((zy + zw) / px_um)), slice(int(zx / px_um), int((zx + zw) / px_um)))
ax.imshow(merge[sl], extent=(zx, zx + zw, zy + zw, zy), interpolation="nearest")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values(): s.set_color("white"); s.set_linestyle((0, (2, 1.5)))
fs.scalebar(ax, 2, "2 µm", loc="lower right", color="white", fontsize=6)
ax.text(zx + 0.4, zy + 0.6, "Zoom", color="white", fontsize=6.5, va="top", fontweight="bold")
fs.label_panels(fig, axes)
fs.save(fig, "g11_micrograph_channels", formats=("png",), dpi=300, outdir=OUT)
print("\n".join(fs.report(fig)) or "report clean")
