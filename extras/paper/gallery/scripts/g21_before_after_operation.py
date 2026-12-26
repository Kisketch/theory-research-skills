"""G21 - Before / after: the same proof step drawn as labelled boxes and as an operation figure.

Before (top): what an unguided model draws for "sum the degrees, each edge is counted twice": four boxes
of words with square corners, joined by straight arrows. Every box is true, but the reader learns nothing
the sentence did not already say, and nothing in the picture can be checked.
After (bottom): the operation itself on one small graph, in the soft style of diagram.py: the incidence
table counted by rows (degrees) and by columns (2 per edge), the same colours in the graph and the table,
values written where they are read. Rules: research-os/modules/paper/references/figures/operation-figures.md.
"""
from matplotlib.patches import Rectangle
from _common import OUT
import figstyle as fs
import diagram as dg
import concrete as cc

fs.use_journal("nature")
fig, ax = dg.canvas("double", height_mm=82)

# ---- before: abstract boxes, square corners, straight arrows
dg.tag(ax, 1, 79, "before", fontsize=8, fontweight="bold", ha="left", color=fs.GREY_DARK)
words = ["vertex degrees\n$d(v)$", "sum over\nall vertices", "each edge is\ncounted twice", "$\\sum_v d(v) = 2|E|$"]
x, y, w, h, gap = 12, 58, 30, 13, 14
for k, t in enumerate(words):
    ax.add_patch(Rectangle((x + k * (w + gap), y), w, h, fc="#DDE6F0", ec="#1F3B5A", lw=1.2, zorder=2))
    ax.text(x + k * (w + gap) + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7, zorder=3)
    if k:
        ax.annotate("", xy=(x + k * (w + gap), y + h / 2), xytext=(x + k * (w + gap) - gap, y + h / 2),
                    arrowprops=dict(arrowstyle="->", lw=1.2, color="black"))
ax.plot([4, 179], [48, 48], color=dg.tint("#9A9A9A", 0.5), lw=0.5)

# ---- after: the operation on a concrete graph
dg.tag(ax, 1, 44, "after", fontsize=8, fontweight="bold", ha="left", color=fs.INK)
V = ["a", "b", "c", "d", "e"]
E = [("a", "b"), ("a", "c"), ("b", "c"), ("b", "d"), ("c", "d"), ("d", "e")]
names = [f"$e_{k + 1}$" for k in range(len(E))]
deg = {v: sum(v in e for e in E) for v in V}
assert sum(deg.values()) == 2 * len(E)
pos = {"a": (12, 22), "b": (27, 31), "c": (27, 11), "d": (44, 21), "e": (58, 11)}
cc.graph(ax, pos, E, highlight_vertices=["b"], highlight_edges=[("b", "d")], edge_color=cc.SECOND,
         vertex_text={v: f"{deg[v]}" for v in V}, edge_text={e: n for e, n in zip(E, names)})
marks = {(v, n) for e, n in zip(E, names) for v in e}
cc.incidence(ax, 96, 31, V, names, marks, cell=4.4, highlight_row="b", highlight_col=names[3],
             row_title="vertex", col_title="edge")
dg.flow_arrow(ax, (66, 24), (86, 24), lw=0.7, label="mark both ends\nof every edge", fontsize=6.5)
W = 4.4 * len(E)
dg.tag(ax, 96 + W + 8, 23, "rows: degrees", fontsize=6.5, color=cc.ACCENT, ha="left")
dg.tag(ax, 96 + W + 8, 17, "columns: 2 each", fontsize=6.5, color=cc.SECOND, ha="left")
dg.tag(ax, 96 + W + 8, 9, "$\\sum_v d(v) = 12 = 2|E|$", fontsize=7, ha="left")
fs.save(fig, "g21_before_after_operation", formats=("png",), outdir=OUT, labels=False, check=False)
