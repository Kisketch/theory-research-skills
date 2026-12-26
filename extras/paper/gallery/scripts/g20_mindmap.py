"""G20 - Mind map of one paper's ideas: the result in the middle, one branch per idea, leaves with the
concrete fact each idea rests on.

Branches are tapering curves in one colour each (no boxes, no straight spokes); leaves are short phrases
with the actual number or object. The same colours are reused for the same ideas in the paper's other
figures. The content is Mantel's theorem from extras/paper/examples/line-of-thought.
Rules: research-os/modules/paper/references/figures/operation-figures.md section 1 (kinds of figure).
"""
from _common import OUT
import figstyle as fs
import diagram as dg

fs.use_journal("nature")
fig, ax = dg.canvas("double", height_mm=48)
dg.mindmap(ax, (91, 24), "triangle-free $\\Rightarrow$ $e \\leq n^2/4$", [
    ("first try", ["per vertex: $d(v) \\leq n/2$?", "fails on the star"]),
    ("clue", ["$xy$ an edge: no common neighbour", "$d(x) + d(y) \\leq n$"]),
    ("proof", ["sum the clue over all edges", "$\\sum_v d(v)^2 \\leq ne$", "Cauchy-Schwarz"]),
    ("equality", ["$K_{n/2,\\,n/2}$", "$e = n^2/4$ exactly"]),
    ("transfer", ["$t$ triangles per edge", "$e \\leq n(n+t)/4$"]),
], radius=30, child_dx=10, line_gap=4.0, fontsize=6.5)
fs.save(fig, "g20_mindmap", formats=("png", "pdf"), outdir=OUT, labels=False)
