"""G19 - Operation figure: one matrix product read two ways.

(a) Entry view: c_ij is row i of A times column j of B; the highlighted row and column give c_21 = 43.
(b) Rank-one view: AB is the sum over k of (column k of A)(row k of B); each term is a rank-one matrix and
the two terms add up to the same C. Counting multiplications in (b) is how rank arguments for matrix
multiplication start, so the reader sees the object the algebra talks about. All entries computed below.
Rules: research-os/modules/paper/references/figures/operation-figures.md (linear algebra).
"""
from _common import OUT
import figstyle as fs
import diagram as dg
import concrete as cc

fs.use_journal("nature")
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]
C = [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
T = [[[A[i][k] * B[k][j] for j in range(2)] for i in range(2)] for k in range(2)]
assert C == [[19, 22], [43, 50]]
assert all(T[0][i][j] + T[1][i][j] == C[i][j] for i in range(2) for j in range(2))

fig, ax = dg.canvas("double", height_mm=32)
cell = 5.5
dg.tag(ax, 1, 29, "(a)", fontsize=8, fontweight="bold", ha="left")
y = 24
cc.matrix(ax, 8, y, A, cell=cell, rows=[1], name="$A$")
dg.tag(ax, 22, y - cell, "$\\cdot$", fontsize=8)
cc.matrix(ax, 26, y, B, cell=cell, cols=[0], color=cc.SECOND, name="$B$")
dg.tag(ax, 41, y - cell, "$=$", fontsize=8)
cc.matrix(ax, 45, y, C, cell=cell, cells=[(1, 0)], name="$C = AB$")
dg.tag(ax, 60, y - 1.5 * cell, f"$c_{{21}} = 3\\cdot 5 + 4\\cdot 7 = {C[1][0]}$", ha="left", fontsize=7)

dg.tag(ax, 96, 29, "(b)", fontsize=8, fontweight="bold", ha="left")
x = 103
for k in range(2):
    col = cc.ACCENT if k == 0 else cc.SECOND
    a_k = f"({A[0][k]},{A[1][k]})^{{\\top}}"
    b_k = f"({B[k][0]},{B[k][1]})"
    cc.matrix(ax, x, y, T[k], cell=cell, rows=[0, 1], color=col, name=f"${a_k}\\,{b_k}$")
    x += 2 * cell + 2.5
    dg.tag(ax, x + 1.5, y - cell, "$+$" if k == 0 else "$=$", fontsize=8)
    x += 5.5
cc.matrix(ax, x, y, C, cell=cell, name="$C$")
dg.tag(ax, 103, 3, "column $k$ of $A$ times row $k$ of $B$: one rank-one term per $k$", fontsize=6.5,
       color=fs.GREY_DARK, ha="left")
fs.save(fig, "g19_operation_matrix_product", formats=("png", "pdf"), outdir=OUT, labels=False)
