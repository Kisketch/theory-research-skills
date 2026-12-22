"""Figures for the before/after sample (Mantel's theorem).

    python make_figures.py          # writes before/fig-before.pdf, after/fig-explore.pdf, after/fig-proof.pdf

The "before" figure is what default matplotlib settings and no design decisions give: a box with a
legend, a title, a rainbow colour map, a grid and small sans-serif text, included at the wrong size.
The "after" figures follow research-os/modules/paper/references/figures/aesthetic-principles.md and the design brief
after/design.toml: Computer Modern like the text, grey for context, one colour per meaning
(blue = the graphs studied, red = the extremal graph, amber = the bound), direct labels, and a
storyboard that walks through the proof on one concrete graph (n = 8).
Every number drawn is computed here, not sketched.
"""
import itertools
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "research-os", "modules", "paper", "scripts"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RNG = np.random.default_rng(1907)  # Mantel's year
NS = list(range(4, 41, 2))
TRIALS = 12


def random_maximal_triangle_free(n: int, rng) -> int:
    """Edges of a random maximal triangle-free graph on n vertices (random greedy process)."""
    adj = [set() for _ in range(n)]
    pairs = list(itertools.combinations(range(n), 2))
    rng.shuffle(pairs)
    e = 0
    for u, v in pairs:
        if not (adj[u] & adj[v]):
            adj[u].add(v)
            adj[v].add(u)
            e += 1
    return e


def data():
    return {n: [random_maximal_triangle_free(n, RNG) for _ in range(TRIALS)] for n in NS}


# ---------------------------------------------------------------------------
# Before: the defaults
# ---------------------------------------------------------------------------

def before(d):
    plt.rcdefaults()
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    xs = [n for n in NS for _ in d[n]]
    ys = [e for n in NS for e in d[n]]
    sc = ax.scatter(xs, ys, c=ys, cmap="jet", label="random graphs")
    ax.plot(NS, [n * n / 4 for n in NS], label="n^2/4")
    ax.plot(NS, [max(d[n]) for n in NS], label="max")
    ax.plot(NS, [np.mean(d[n]) for n in NS], label="mean")
    fig.colorbar(sc)
    ax.legend()
    ax.grid(True)
    ax.set_title("Number of edges of triangle-free graphs (experiment results)")
    path = os.path.join(HERE, "before", "fig-before.pdf")
    import figstyle as fs   # only to show what the critique says about the defaults
    for w in fs.critique(fig):
        print(f"[figure fig-before] {w}")
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# After: the design brief
# ---------------------------------------------------------------------------

def after(d):
    import figstyle as fs
    import storyboard as sb
    fs.use_journal("math")
    import matplotlib as mpl
    mpl.rcParams.update({"xtick.top": False, "ytick.right": False,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "xtick.direction": "out", "ytick.direction": "out"})
    STUDY, EXTREMAL, BOUND = "#2E5C8A", "#C8553D", "#E0A458"
    outdir = os.path.join(HERE, "after")

    # Figure 1: what the greedy process reaches, against the bound
    fig, ax = fs.new_figure("single", height_mm=58)
    for n in NS:
        ys = np.array(d[n])
        jitter = RNG.uniform(-0.35, 0.35, size=len(ys))
        ax.scatter(n + jitter, ys, s=5, color=fs.GREY, lw=0, zorder=2)
    nn = np.linspace(NS[0], NS[-1], 200)
    ax.plot(nn, nn ** 2 / 4, color=BOUND, lw=1.0, zorder=1)
    ax.scatter(NS, [n * n // 4 for n in NS], s=9, color=EXTREMAL, zorder=3, lw=0)
    ax.set_xlabel("number of vertices $n$")
    ax.set_ylabel("number of edges $e(G)$")
    ax.set_xlim(2, 42)
    ax.set_ylim(0, 430)
    ax.xaxis.set_major_locator(mpl.ticker.MultipleLocator(10))
    ax.yaxis.set_major_locator(mpl.ticker.MultipleLocator(100))
    ax.text(31.5, 31.5 ** 2 / 4 + 22, r"$n^2/4$", color=BOUND, ha="right", va="bottom")
    sb.callout(ax, (36, 324), r"$K_{18,18}$: $324$ edges", (21.5, 365), color=EXTREMAL)
    hi = max(d[NS[-1]])
    sb.callout(ax, (NS[-1] - 0.3, hi), f"random maximal graphs,\n{TRIALS} per $n$", (33, 95), color=fs.GREY_DARK)
    f1 = fs.save(fig, "fig-explore", formats=("pdf",), outdir=outdir)
    plt.close(fig)

    # Figure 2: the proof on one graph, n = 8
    # A triangle-free graph that is NOT bipartite (it has an odd cycle), so the picture is not a special
    # case of the extremal construction; drawn on an octagon, vertex k at angle 90 - 45k degrees.
    G = [(0, 1), (0, 4), (0, 7), (1, 2), (1, 6), (2, 3), (2, 4), (2, 7), (3, 5), (4, 5), (5, 6), (6, 7)]
    import networkx as nx
    _g = nx.Graph(G)
    assert not nx.is_bipartite(_g) and sum(nx.triangles(_g).values()) == 0
    octagon = {k: (0.8 + 1.2 * np.cos(np.radians(90 - 45 * k)), 1.55 + 1.2 * np.sin(np.radians(90 - 45 * k)))
               for k in range(8)}
    left, right = [0, 1, 2, 3], [4, 5, 6, 7]
    columns = {v: (0.0, 3 - i) for i, v in enumerate(left)} | {v: (1.6, 3 - i) for i, v in enumerate(right)}
    pos = octagon
    x, y = 0, 4
    Nx = {b for a, b in G if a == x} | {a for a, b in G if b == x}
    Ny = {b for a, b in G if a == y} | {a for a, b in G if b == y}
    assert not (Nx & Ny)
    n = 8
    deg = {v: sum(v in e for e in G) for v in range(n)}
    e = len(G)
    assert sum(deg[a] + deg[b] for a, b in G) == sum(dv * dv for dv in deg.values())
    assert sum(dv * dv for dv in deg.values()) <= n * e

    fig, axes = sb.new_storyboard(["one edge $xy$", r"$N(x) \cap N(y) = \emptyset$", "equality: $K_{4,4}$"],
                                  column="text", height_mm=52, wspace=0.12)

    def draw(ax, edges, hl=(), hl_color=EXTREMAL, vstyle=None, ecolor=fs.GREY, pos=octagon):
        for a, b in edges:
            col, lw = (hl_color, 1.4) if (a, b) in hl else (ecolor, 0.6)
            ax.plot(*zip(pos[a], pos[b]), color=col, lw=lw, zorder=1, solid_capstyle="round")
        for v, (px, py) in pos.items():
            st = (vstyle or {}).get(v, "plain")
            if st == "filled":
                ax.scatter(px, py, s=26, color=STUDY, zorder=3, lw=0)
            elif st == "open":
                ax.scatter(px, py, s=26, facecolor="white", edgecolor=STUDY, lw=1.0, zorder=3)
            else:
                ax.scatter(px, py, s=22, color=fs.INK, zorder=3, lw=0)
        ax.set_xlim(-0.55, 2.15)
        ax.set_ylim(-0.6, 3.6)
        ax.set_aspect("equal")
        ax.axis("off")

    a0, a1, a2 = axes

    def name_xy(ax):
        ax.text(octagon[x][0], octagon[x][1] + 0.17, "$x$", ha="center", va="bottom")
        ax.text(octagon[y][0], octagon[y][1] - 0.17, "$y$", ha="center", va="top")

    draw(a0, G, hl={(x, y)})
    name_xy(a0)
    a0.text(0.8, -0.55, f"$n = {n}$, $e(G) = {e}$", ha="center", va="top")

    # N(x) filled, N(y) open: one colour (the graph studied), two marker styles, so the palette keeps
    # one meaning per colour (design brief)
    vst = {v: "filled" for v in Nx} | {v: "open" for v in Ny}
    draw(a1, G, hl={(x, y)}, vstyle=vst)
    name_xy(a1)
    a1.text(octagon[7][0] - 0.16, octagon[7][1] + 0.05, "$N(x)$", ha="right", va="bottom", color=STUDY)
    a1.text(octagon[2][0] + 0.16, octagon[2][1], "$N(y)$", ha="left", va="center", color=STUDY)
    a1.text(0.8, -0.55, rf"$d(x)+d(y) = {len(Nx)}+{len(Ny)} \leq {n}$", ha="center", va="top")

    K44 = [(a, b) for a in left for b in right]
    draw(a2, K44, ecolor=EXTREMAL, pos=columns)
    a2.text(0.8, -0.55, r"$K_{4,4}$: $e = 16 = 8^2/4$", ha="center", va="top", color=EXTREMAL)
    f2 = fs.save(fig, "fig-proof", formats=("pdf",), outdir=outdir)
    plt.close(fig)
    return f1, f2


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "before"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "after"), exist_ok=True)
    d = data()
    print(before(d))
    print(after(d))
    print("greedy edges at n=40: min", min(d[40]), "max", max(d[40]), "bound", 400)
