"""G01 - Before / after: the same data drawn with matplotlib defaults and
with the paper module rules (final size, direct labels, grey context, one
accent colour, honest log axis, slope guide).

Rule shown: figure-design.md principles 2, 3, 5, 6; aesthetic-principles.md 1-4.
"""
import io
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from _common import RNG, OUT
import figstyle as fs

# ---- data: relaxation time vs system size for four models -----------------
L = np.array([8, 12, 16, 24, 32, 48, 64, 96, 128])
models = {"Model A": 2.0, "Model B": 2.17, "Model C (ours)": 1.62, "Model D": 2.35}
data = {k: 0.8 * L ** z * np.exp(RNG.normal(0, 0.06, L.size)) for k, z in models.items()}

# ---- BEFORE: library defaults ----------------------------------------------
with mpl.rc_context(mpl.rcParamsDefault):
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    cmap = plt.get_cmap("jet")
    for i, (k, y) in enumerate(data.items()):
        ax.plot(L, y, "o-", color=cmap(i / 3), label=k)
    ax.set_xlabel("L"); ax.set_ylabel("tau")
    ax.grid(True); ax.legend(loc="upper left"); ax.set_title("Relaxation time")
    buf_before = io.BytesIO(); fig.savefig(buf_before, dpi=110); plt.close(fig)

# ---- AFTER: the paper module ------------------------------------------------------
fs.use_journal("nature")
fig, ax = fs.new_figure("single", height_mm=62)
for k, y in data.items():
    ours = "ours" in k
    ax.plot(L, y, "-o", ms=2.6 if ours else 2.0, lw=1.2 if ours else 0.7,
            color=fs.EDITORIAL[1] if ours else fs.GREY, zorder=3 if ours else 2,
            mfc=fs.EDITORIAL[1] if ours else "white", mew=0.6, label=k)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("System size $L$")
ax.set_ylabel(r"Relaxation time $\tau$ (MC sweeps)")
ax.set_xlim(6, 135)
ax.set_xticks([10, 20, 50, 100]); ax.set_xticklabels(["10", "20", "50", "100"])
ax.xaxis.set_minor_formatter(mpl.ticker.NullFormatter())
fs.despine(ax)
fs.label_lines(ax, fontsize=6)
fs.slope_triangle(ax, 14, 9, 2.0, width_decades=0.35, label="$z=2$")
ax.text(0.03, 0.97, "Model C: $\\tau \\propto L^{1.62}$,\nthe slowest growth of the four",
        transform=ax.transAxes, va="top", ha="left", fontsize=6, color=fs.INK)
buf_after = io.BytesIO(); fig.savefig(buf_after, dpi=300); plt.close(fig)

# ---- side by side, with captions ---------------------------------------------
a = Image.open(buf_before).convert("RGB"); b = Image.open(buf_after).convert("RGB")
h = 900
a = a.resize((int(a.width * h / a.height), h)); b = b.resize((int(b.width * h / b.height), h))
pad, top = 40, 90
canvas = Image.new("RGB", (a.width + b.width + 3 * pad, h + top + pad), "white")
canvas.paste(a, (pad, top)); canvas.paste(b, (2 * pad + a.width, top))
fig = plt.figure(figsize=(canvas.width / 100, canvas.height / 100), dpi=100)
fig.figimage(np.asarray(canvas), 0, 0)
fig.text(pad / canvas.width, 1 - 45 / canvas.height, "Before: library defaults",
         fontsize=22, color="#B22222", va="center", family="sans-serif")
fig.text((2 * pad + a.width) / canvas.width, 1 - 45 / canvas.height,
         "After: the paper module rules (Nature single column, 89 mm)",
         fontsize=22, color="#2E7D32", va="center", family="sans-serif")
fig.savefig(f"{OUT}/g01_before_after_lines.png", dpi=100)
print("ok")
