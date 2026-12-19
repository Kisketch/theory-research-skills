"""G09 - Graph theory / combinatorics: the Petersen graph drawn three ways.
Layout carries meaning: (a) symmetric drawing showing the 5-fold symmetry,
(b) a proper 3-colouring of the vertices (Okabe-Ito, CVD safe),
(c) a highlighted structure (a perfect matching). Equal aspect, no axes.
"""
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from _common import OUT
import figstyle as fs

fs.use_journal("math")
G = nx.petersen_graph()
outer = {i: (np.sin(2 * np.pi * i / 5), np.cos(2 * np.pi * i / 5)) for i in range(5)}
inner = {i + 5: (0.48 * np.sin(2 * np.pi * i / 5), 0.48 * np.cos(2 * np.pi * i / 5)) for i in range(5)}
pos = {**outer, **inner}
fig, axes = fs.new_figure("wide", ncols=3, height_mm=52)
node_kw = dict(node_size=46, edgecolors=fs.INK, linewidths=0.7)
edge_kw = dict(width=0.9, edge_color=fs.GREY_DARK)

ax = axes[0]
nx.draw_networkx_edges(G, pos, ax=ax, **edge_kw)
nx.draw_networkx_nodes(G, pos, ax=ax, node_color="white", **node_kw)
ax.set_title(r"$P$: 10 vertices, 15 edges", fontsize=7, loc="center")

ax = axes[1]
col = nx.greedy_color(G, strategy="DSATUR")
palette = [fs.OKABE_ITO[5], fs.OKABE_ITO[6], fs.OKABE_ITO[1]]
nx.draw_networkx_edges(G, pos, ax=ax, **edge_kw)
nx.draw_networkx_nodes(G, pos, ax=ax, node_color=[palette[col[v]] for v in G], **node_kw)
ax.set_title(rf"$\chi(P)={max(col.values()) + 1}$", fontsize=7, loc="center")

ax = axes[2]
M = nx.max_weight_matching(G, maxcardinality=True)
others = [e for e in G.edges if e not in M and e[::-1] not in M]
nx.draw_networkx_edges(G, pos, edgelist=others, ax=ax, width=0.7, edge_color=fs.GREY_LIGHT)
nx.draw_networkx_edges(G, pos, edgelist=list(M), ax=ax, width=2.0, edge_color=fs.EDITORIAL[1])
nx.draw_networkx_nodes(G, pos, ax=ax, node_color="white", **node_kw)
ax.set_title(f"a perfect matching ({len(M)} edges)", fontsize=7, loc="center")
for ax in axes:
    ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1.15, 1.15); ax.set_ylim(-1.05, 1.15)
for ax, lab in zip(axes, "abc"):
    ax.text(-1.15, 1.15, f"({lab})", va="top", fontsize=fs.current().label_pt)
fig.savefig(f"{OUT}/g09_graph_theory.png", dpi=300)
print("ok")
