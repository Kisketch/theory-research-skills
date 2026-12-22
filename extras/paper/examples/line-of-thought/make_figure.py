"""Figure 1 of the flowing version: the failed per-vertex bound, the per-edge bound, and equality.

    python make_figure.py        # writes fig-first-example.pdf

Every fact drawn is checked here: the star K_{1,5} is triangle-free with a vertex of degree 5 > 6/2; in the
graph of panel (b) (a 5-cycle with one pendant vertex, triangle-free and not bipartite) the two ends of
every edge have disjoint neighbourhoods, so d(x) + d(y) <= 6; in K_{3,3} every edge has d(x) + d(y) = 6.
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "research-os", "modules", "paper", "scripts"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import figstyle as fs  # noqa: E402
import storyboard as sb  # noqa: E402

STUDY, EXTREMAL = "#2E5C8A", "#C8553D"
N = 6


def nbrs(edges, v):
    return {b if a == v else a for a, b in edges if v in (a, b)}


def triangle_free(edges):
    E = {frozenset(e) for e in edges}
    V = {v for e in edges for v in e}
    return not any(all(frozenset(p) in E for p in itertools.combinations(t, 2)) for t in itertools.combinations(V, 3))


# (a) the star
STAR = [(0, k) for k in range(1, 6)]
ring = {k: (np.cos(np.radians(90 - 72 * (k - 1))), np.sin(np.radians(90 - 72 * (k - 1)))) for k in range(1, 6)}
POS_A = {0: (0.0, 0.0)} | ring
assert triangle_free(STAR) and len(nbrs(STAR, 0)) == 5 > N / 2
# (b) a 5-cycle 1-2-3-4-5 with a pendant vertex 0 attached to 1: triangle-free, not bipartite
C5P = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (0, 1)]
POS_B = ring | {0: (0.0, 1.85)}
assert triangle_free(C5P)
for x, y in C5P:
    assert not (nbrs(C5P, x) & nbrs(C5P, y)) and len(nbrs(C5P, x)) + len(nbrs(C5P, y)) <= N
X, Y = 1, 2
# (c) K_{3,3}
L, R = [0, 1, 2], [3, 4, 5]
K33 = [(u, v) for u in L for v in R]
POS_C = {v: (-0.8, 1 - v) for v in L} | {v: (0.8, 4 - v) for v in R}
assert triangle_free(K33) and all(len(nbrs(K33, x)) + len(nbrs(K33, y)) == N for x, y in K33)


def draw(ax, edges, pos, red=(), styles=None):
    for u, v in edges:
        hot = (u, v) in red
        ax.plot(*zip(pos[u], pos[v]), color=EXTREMAL if hot else fs.GREY, lw=1.4 if hot else 0.6, zorder=1)
    for v, (px, py) in pos.items():
        st = (styles or {}).get(v)
        if st == "filled":
            ax.scatter(px, py, s=30, color=STUDY, lw=0, zorder=3)
        elif st == "open":
            ax.scatter(px, py, s=30, facecolor="white", edgecolor=STUDY, lw=1.0, zorder=3)
        else:
            ax.scatter(px, py, s=24, color=fs.INK, lw=0, zorder=3)
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.75, 2.15)
    ax.set_aspect("equal")
    ax.axis("off")


fs.use_journal("math")
TITLES = ["per vertex: fails", "per edge: holds", "equality"]
fig, (a0, a1, a2) = sb.new_storyboard(TITLES, column="text", height_mm=52, wspace=0.14, label=False)
draw(a0, STAR, POS_A, red={(0, 1)}, styles={0: "filled"})
a0.text(0, -1.45, r"$d(v) = 5 > 6/2$", ha="center", va="top")
draw(a1, C5P, POS_B, red={(X, Y)},
     styles={v: "filled" for v in nbrs(C5P, X)} | {v: "open" for v in nbrs(C5P, Y)})
a1.text(POS_B[X][0] + 0.17, POS_B[X][1] + 0.02, "$x$", ha="left", va="bottom")
a1.text(POS_B[Y][0] + 0.15, POS_B[Y][1], "$y$", ha="left", va="center")
a1.text(0, -1.45, rf"$d(x)+d(y) = {len(nbrs(C5P, X))}+{len(nbrs(C5P, Y))} \leq 6$", ha="center", va="top")
draw(a2, K33, POS_C)
a2.text(0, -1.45, r"$K_{3,3}$: $d(x)+d(y)=6$, $e=9$", ha="center", va="top", color=EXTREMAL)
j = fs.current()
fs.label_panels(fig, [a0, a1, a2], labels=[j.label_fmt.format(c) + "  " + t for c, t in zip("abc", TITLES)])
out = fs.save(fig, "fig-first-example", formats=("pdf",), outdir=HERE)
plt.close(fig)
print(out)
