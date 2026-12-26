"""G17 - Operation figure: double counting, drawn on one small graph.

The step "sum the degrees; every edge is counted twice, so sum_v d(v) = 2|E|" is a formula in the text,
but the operation behind it is concrete: a table of vertex-edge incidences counted by rows and by columns.
The figure shows that table for one graph with 5 vertices and 6 edges, next to the graph itself, with the
same colours for the same things (red: one vertex and its degree, blue: one edge and its two ends).
Every number on the figure is computed from the edge list below. Rules:
research-os/modules/paper/references/figures/operation-figures.md (graph theory: double counting).
"""
import matplotlib.pyplot as plt
from _common import OUT
import figstyle as fs
import diagram as dg
import concrete as cc

fs.use_journal("nature")
V = ["a", "b", "c", "d", "e"]
E = [("a", "b"), ("a", "c"), ("b", "c"), ("b", "d"), ("c", "d"), ("d", "e")]
names = [f"$e_{k + 1}$" for k in range(len(E))]
deg = {v: sum(v in e for e in E) for v in V}
assert sum(deg.values()) == 2 * len(E) == 12

fig, ax = dg.canvas("double", height_mm=50)
pos = {"a": (10, 31), "b": (26, 39), "c": (26, 19), "d": (44, 29), "e": (58, 19)}
cc.graph(ax, pos, E, highlight_vertices=["b"], highlight_edges=[("b", "d")], edge_color=cc.SECOND,
         vertex_text={v: f"{deg[v]}" for v in V},
         edge_text={e: n for e, n in zip(E, names)})
dg.tag(ax, 34, 6, "degree next to each vertex", fontsize=6.5, color=fs.GREY_DARK)

marks = {(v, n) for e, n in zip(E, names) for v in e}
cc.incidence(ax, 96, 38, V, names, marks, cell=4.6, highlight_row="b", highlight_col=names[3],
             row_title="vertex", col_title="edge")
W = 4.6 * len(E)
dg.tag(ax, 96 + W + 9, 38 - 2.3 * 5 / 2 - 1, "row sums:\ndegrees", fontsize=6.5, color=cc.ACCENT, ha="left")
dg.tag(ax, 96 + W / 2, 38 - 4.6 * 5 - 7.5, "column sums: 2 for every edge", fontsize=6.5, color=cc.SECOND)
dg.tag(ax, 96 + W + 9, 38 - 4.6 * 5 - 7.5, "both totals: $\\sum_v d(v) = 12 = 2|E|$", fontsize=7, ha="left")
dg.flow_arrow(ax, (64, 34), (86, 34), lw=0.7, label="mark every\nend of every edge", fontsize=6.5)
fs.save(fig, "g17_operation_double_counting", formats=("png", "pdf"), outdir=OUT, labels=False)
