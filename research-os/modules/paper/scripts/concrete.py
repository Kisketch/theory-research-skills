"""Operation figures: draw an abstract step of a proof on a small concrete object.

Many steps in a theory paper act on a concrete structure (a graph, a probability space, a matrix, a double
sum, a map between two sets) but are written only as formulas. Each helper below draws one such object at
a size a reader can check by eye, in the soft style of diagram.py, and returns the positions it used so
callouts and arrows can point at the parts. Which picture fits which operation:
references/figures/operation-figures.md.

    graph(ax, pos, edges, ...)              small graph: round vertices, highlighted edges/vertices
    incidence(ax, x, y, rows, cols, marks)  incidence grid with row and column sums (double counting)
    prob_area(ax, x, y, w, h, pA, pBA, pBnA) unit square cut by A and B (conditioning, Bayes)
    prob_tree(ax, x, y, tree)               probability tree, products at the leaves
    matrix(ax, x, y, M, ...)                matrix as a grid of cells, rows/columns/cells highlighted
    sum_grid(ax, x, y, T, ...)              table of terms with row sums, column sums and the total
    bijection(ax, left, right, pairs, ...)  two sets and the map between them
    sets(ax, circles, ...)                  overlapping sets with region counts (union bound, inclusion-exclusion)

Units are millimetres on a diagram.canvas(); values are written on the figure, so the text can read them.
"""
from __future__ import annotations

import math

import matplotlib as mpl
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

import diagram as dg
import figstyle as fs

ACCENT = fs.EDITORIAL[1]     # the one thing the step is about
SECOND = fs.EDITORIAL[0]     # its partner (the other side of a count, the event B)
CONTEXT = "#9A9A9A"


def _fs(k: float = 0.0) -> float:
    return mpl.rcParams["font.size"] + k


def graph(ax, pos: dict, edges, highlight_edges=(), highlight_vertices=(), labels: bool = True,
          r: float = 2.2, vertex_text: dict | None = None, edge_text: dict | None = None,
          dim_others: bool = False, bends: dict | None = None, edge_color: str | None = None):
    """Draw a small graph. pos: {v: (x, y)} in mm. Edges are (u, v) pairs; highlighted ones are drawn in
    the accent colour (or edge_color) and thicker. vertex_text: {v: str} written next to each vertex (e.g. its degree)."""
    hl_e = {frozenset(e) for e in highlight_edges}
    hl_v = set(highlight_vertices)
    bends = {frozenset(k): v for k, v in (bends or {}).items()}
    for u, v in edges:
        key = frozenset((u, v))
        on = key in hl_e
        col = (edge_color or ACCENT) if on else (dg.tint(CONTEXT, 0.45) if dim_others and hl_e else CONTEXT)
        if key in bends:
            dg.bend_arrow(ax, pos[u], pos[v], bend=bends[key], head=False, color=col,
                          lw=1.3 if on else 0.7, zorder=1)
        else:
            ax.plot(*zip(pos[u], pos[v]), color=col, lw=1.3 if on else 0.7, solid_capstyle="round", zorder=1)
        if edge_text and (u, v) in edge_text:
            mx, my = (pos[u][0] + pos[v][0]) / 2, (pos[u][1] + pos[v][1]) / 2
            dg.beside(ax, (mx, my), (pos[v][0] - pos[u][0], pos[v][1] - pos[u][1]), edge_text[(u, v)],
                      color=(edge_color or ACCENT) if on else fs.GREY_DARK, fontsize=_fs(-0.5))
    for v, (x, y) in pos.items():
        on = v in hl_v
        ax.add_patch(Circle((x, y), r, fc=dg.tint(ACCENT, 0.18) if on else "white",
                            ec=ACCENT if on else fs.GREY_DARK, lw=1.0 if on else 0.6, zorder=3))
        if labels:
            ax.text(x, y, str(v), ha="center", va="center", fontsize=_fs(-0.5), color=fs.INK, zorder=4)
        if vertex_text and v in vertex_text:
            cx = sum(p[0] for p in pos.values()) / len(pos)
            cy = sum(p[1] for p in pos.values()) / len(pos)
            dx, dy = x - cx, y - cy
            n = math.hypot(dx, dy) or 1.0
            dg.tag(ax, x + dx / n * (r + 2.6), y + dy / n * (r + 2.6), vertex_text[v],
                   color=ACCENT if on else fs.GREY_DARK, fontsize=_fs(-0.5))
    return pos


def incidence(ax, x: float, y: float, rows, cols, marks, cell: float = 4.2, row_title: str = "",
              col_title: str = "", highlight_row=None, highlight_col=None, sums: bool = True):
    """Grid with one row per element of the first family and one column per element of the second; a dot
    where they are incident. Row sums on the right, column sums below: the two ways of counting the dots.
    (x, y) is the top-left corner of the grid. Returns {(row, col): (cx, cy)}."""
    marks = set(marks)
    out = {}
    W, H = len(cols) * cell, len(rows) * cell
    ax.add_patch(FancyBboxPatch((x, y - H), W, H, boxstyle=f"round,pad=0,rounding_size={dg.RADIUS_MM}",
                                fc=dg.tint(CONTEXT, 0.06), ec=dg.tint(CONTEXT, 0.5), lw=0.5, zorder=0))
    for j, c in enumerate(cols):
        cx = x + (j + 0.5) * cell
        on = c == highlight_col
        if on:
            ax.add_patch(FancyBboxPatch((x + j * cell + 0.4, y - H + 0.4), cell - 0.8, H - 0.8,
                                        boxstyle="round,pad=0,rounding_size=1.2", fc=dg.tint(SECOND, 0.14),
                                        ec="none", zorder=0.5))
        ax.text(cx, y + 1.2, str(c), ha="center", va="bottom", fontsize=_fs(-0.5), color=SECOND if on else fs.GREY_DARK)
    for i, rw in enumerate(rows):
        cy = y - (i + 0.5) * cell
        on = rw == highlight_row
        if on:
            ax.add_patch(FancyBboxPatch((x + 0.4, y - (i + 1) * cell + 0.4), W - 0.8, cell - 0.8,
                                        boxstyle="round,pad=0,rounding_size=1.2", fc=dg.tint(ACCENT, 0.14),
                                        ec="none", zorder=0.5))
        ax.text(x - 1.2, cy, str(rw), ha="right", va="center", fontsize=_fs(-0.5), color=ACCENT if on else fs.GREY_DARK)
        for j, c in enumerate(cols):
            cx = x + (j + 0.5) * cell
            out[(rw, c)] = (cx, cy)
            if (rw, c) in marks:
                ax.add_patch(Circle((cx, cy), 0.95, fc=fs.INK, ec="none", zorder=2))
    if sums:
        for i, rw in enumerate(rows):
            n = sum((rw, c) in marks for c in cols)
            ax.text(x + W + 1.6, y - (i + 0.5) * cell, str(n), ha="left", va="center", fontsize=_fs(-0.5),
                    color=ACCENT)
        for j, c in enumerate(cols):
            n = sum((rw, c) in marks for rw in rows)
            ax.text(x + (j + 0.5) * cell, y - H - 1.4, str(n), ha="center", va="top", fontsize=_fs(-0.5), color=SECOND)
    if row_title:
        ax.text(x - 1.2, y + 1.2, row_title, ha="right", va="bottom", fontsize=_fs(-0.5), color=fs.GREY_DARK, style="italic")
    if col_title:
        ax.text(x + W / 2, y + 1.2 + _fs() * 0.3528 * 1.4, col_title, ha="center", va="bottom", fontsize=_fs(-0.5),
                color=fs.GREY_DARK, style="italic")
    return out


def prob_area(ax, x: float, y: float, w: float, h: float, pA: float, pBA: float, pBnA: float,
              A: str = "A", B: str = "B", show_values: bool = True):
    """Unit square of probability: the left strip of width P(A) is A, and in each strip the bottom part is
    B, of height P(B|A) or P(B|not A). Areas are probabilities; B is shaded. Returns region centres."""
    r = dg.RADIUS_MM
    frame = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc="none",
                           ec=fs.GREY_DARK, lw=0.6, zorder=3)
    ax.add_patch(frame)
    wa = pA * w
    for patch in (Rectangle((x, y), wa, pBA * h, fc=dg.tint(ACCENT, 0.60), ec="none", zorder=0.8),
                  Rectangle((x + wa, y), w - wa, pBnA * h, fc=dg.tint(ACCENT, 0.22), ec="none", zorder=0.8)):
        ax.add_patch(patch)
        patch.set_clip_path(frame)                 # shading follows the rounded corners
    ax.plot([x + wa, x + wa], [y, y + h], color=fs.GREY_DARK, lw=0.6, zorder=2, solid_capstyle="round")
    ax.plot([x, x + wa], [y + pBA * h] * 2, color=ACCENT, lw=0.8, zorder=2, solid_capstyle="round")
    ax.plot([x + wa, x + w], [y + pBnA * h] * 2, color=ACCENT, lw=0.8, zorder=2, solid_capstyle="round")
    cen = {"AB": (x + wa / 2, y + pBA * h / 2), "nAB": (x + wa + (w - wa) / 2, y + pBnA * h / 2),
           "AnB": (x + wa / 2, y + (1 + pBA) * h / 2), "nAnB": (x + wa + (w - wa) / 2, y + (1 + pBnA) * h / 2)}
    if show_values:
        ax.text(x + wa / 2, y + h + 1.2, f"{A}: {pA:g}", ha="center", va="bottom", fontsize=_fs(-0.5), color=fs.INK)
        ax.text(x + wa + (w - wa) / 2, y + h + 1.2, f"not {A}: {1 - pA:g}", ha="center", va="bottom",
                fontsize=_fs(-0.5), color=fs.GREY_DARK)
    return cen


def _text_w(ax, t) -> float:
    """Width of a drawn Text in data units."""
    r = ax.figure.canvas.get_renderer()
    bb = t.get_window_extent(r).transformed(ax.transData.inverted())
    return bb.width


def prob_tree(ax, x: float, y: float, tree, dx: float = 20.0, dy: float = 9.0, leaf_products: bool = True,
              gap: float = 1.5):
    """Probability tree drawn left to right. tree = [(label, p, subtree), ...]; subtree has the same form
    or is []. Branches are gentle curves with p written beside them; leaves show the product of the ps in
    one aligned column. Returns {path tuple: (x, y)} (the start of each label)."""
    pos, leaves_at = {}, []

    def leaves(t):
        return sum(leaves(s) if s else 1 for _, _, s in t)

    def place(t, start, y_top, prefix, prod):
        yy = y_top
        for label, p, sub in t:
            k = leaves(sub) if sub else 1
            yc = yy - (k - 1) * dy / 2
            x1 = start[0] + dx
            dg.flow_arrow(ax, start, (x1 - gap, yc), out=(1, 0), into=(1, 0), reach=0.5, head=False, lw=0.7,
                          color=CONTEXT, label=f"{p:g}", label_at=0.55, fontsize=_fs(-0.5),
                          label_color=fs.GREY_DARK)
            txt = dg.tag(ax, x1, yc, label, ha="left", fontsize=_fs(-0.5), color=fs.INK)
            pos[prefix + (label,)] = (x1, yc)
            end = (x1 + _text_w(ax, txt) + gap, yc)
            if sub:
                place(sub, end, yy, prefix + (label,), prod * p)
            else:
                leaves_at.append((end, prod * p))
            yy -= k * dy

    root = (x, y - (leaves(tree) - 1) * dy / 2)
    pos[()] = root
    ax.add_patch(Circle(root, 0.9, fc=fs.INK, ec="none", zorder=3))
    place(tree, root, y, (), 1.0)
    if leaf_products and leaves_at:
        col = max(e[0][0] for e in leaves_at) + 2.0
        for (ex, ey), v in leaves_at:
            dg.tag(ax, col, ey, f"{v:.3g}", ha="left", fontsize=_fs(-0.5), color=fs.GREY_DARK)
    return pos


def matrix(ax, x: float, y: float, M, cell: float = 5.0, fmt: str = "{:g}", rows=(), cols=(), cells=(),
           color: str = ACCENT, name: str | None = None, brackets: bool = True):
    """Matrix as a grid of rounded cells with its entries; (x, y) is the top-left corner. Highlight whole
    rows, whole columns or single cells (0-based). Returns {(i, j): centre}."""
    m, n = len(M), len(M[0])
    out = {}
    for i in range(m):
        for j in range(n):
            cx, cy = x + (j + 0.5) * cell, y - (i + 0.5) * cell
            out[(i, j)] = (cx, cy)
            on = i in rows or j in cols or (i, j) in cells
            strong = (i, j) in cells or (i in rows and j in cols)
            ax.add_patch(FancyBboxPatch((x + j * cell + 0.35, y - (i + 1) * cell + 0.35), cell - 0.7, cell - 0.7,
                                        boxstyle="round,pad=0,rounding_size=1.0",
                                        fc=dg.tint(color, 0.45 if strong else 0.16) if on else dg.tint(CONTEXT, 0.08),
                                        ec="none", zorder=1))
            ax.text(cx, cy, fmt.format(M[i][j]), ha="center", va="center", fontsize=_fs(-0.5),
                    color=fs.INK if on else fs.GREY_DARK, zorder=2)
    if brackets:                                    # round parentheses, not square corners
        from matplotlib.patches import PathPatch
        from matplotlib.path import Path as MPath
        H = m * cell
        for side in (0, 1):
            xs = x - 0.5 if side == 0 else x + n * cell + 0.5
            k = 1.0 if side == 0 else -1.0
            bow = min(1.6, 0.18 * H)
            verts = [(xs + k * bow * 0.55, y), (xs - k * bow * 0.45, y - H * 0.25), (xs - k * bow * 0.45, y - H * 0.75),
                     (xs + k * bow * 0.55, y - H)]
            ax.add_patch(PathPatch(MPath(verts, [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4]),
                                   fc="none", ec=fs.INK, lw=0.7, capstyle="round", zorder=2))
    if name:
        ax.text(x + n * cell / 2, y - m * cell - 1.4, name, ha="center", va="top", fontsize=_fs(), color=fs.INK)
    return out


def sum_grid(ax, x: float, y: float, T, cell: float = 6.0, fmt: str = "{:g}", row_names=None, col_names=None,
             highlight_row=None, highlight_col=None):
    """Table of terms t_ij with row sums (right) and column sums (below) and the total in the corner: summing
    rows first or columns first gives the same total. (x, y) is the top-left corner."""
    m, n = len(T), len(T[0])
    matrix(ax, x, y, T, cell=cell, fmt=fmt, rows=[highlight_row] if highlight_row is not None else (),
           cols=[highlight_col] if highlight_col is not None else (), brackets=False,
           color=ACCENT if highlight_row is not None else SECOND)
    for i in range(m):
        ax.text(x + n * cell + 2.0, y - (i + 0.5) * cell, fmt.format(sum(T[i])), ha="left", va="center",
                fontsize=_fs(-0.5), color=ACCENT)
    for j in range(n):
        ax.text(x + (j + 0.5) * cell, y - m * cell - 1.6, fmt.format(sum(T[i][j] for i in range(m))),
                ha="center", va="top", fontsize=_fs(-0.5), color=SECOND)
    tot = sum(map(sum, T))
    ax.text(x + n * cell + 2.0, y - m * cell - 1.6, fmt.format(tot), ha="left", va="top", fontsize=_fs(),
            color=fs.INK, fontweight="bold")
    if row_names:
        for i, nm in enumerate(row_names):
            ax.text(x - 1.4, y - (i + 0.5) * cell, nm, ha="right", va="center", fontsize=_fs(-0.5), color=fs.GREY_DARK)
    if col_names:
        for j, nm in enumerate(col_names):
            ax.text(x + (j + 0.5) * cell, y + 1.2, nm, ha="center", va="bottom", fontsize=_fs(-0.5), color=fs.GREY_DARK)


def bijection(ax, left, right, pairs, x0: float = 0.0, x1: float = 40.0, y: float = 0.0, gap: float = 5.0,
              left_title: str = "", right_title: str = "", highlight=()):
    """Two sets drawn as soft rounded regions with their elements, and curved arrows for the map."""
    def column(items, x, title):
        H = len(items) * gap + 2.0
        dg.soft_box(ax, x - 6.0, y - H, 12.0, H, kind="quiet", radius=5.0)
        pts = {}
        for k, it in enumerate(items):
            py = y - 1.0 - (k + 0.5) * gap
            pts[it] = (x, py)
            ax.add_patch(Circle((x, py), 0.8, fc=fs.INK, ec="none", zorder=3))
            ax.text(x + (-1.6 if x == x0 else 1.6), py, str(it), ha="right" if x == x0 else "left", va="center",
                    fontsize=_fs(-0.5), color=fs.INK, zorder=3)
        if title:
            ax.text(x, y + 1.2, title, ha="center", va="bottom", fontsize=_fs(), color=fs.INK)
        return pts

    L, R = column(left, x0, left_title), column(right, x1, right_title)
    for a, b in pairs:
        on = (a, b) in highlight
        p, q = (L[a][0] + 1.2, L[a][1]), (R[b][0] - 1.2, R[b][1])
        dg.flow_arrow(ax, p, q, out=(1, 0), into=(1, 0), reach=0.4, lw=1.0 if on else 0.6,
                      color=ACCENT if on else CONTEXT, zorder=2)
    return L, R


def sets(ax, circles, counts=None, alpha: float = 0.16):
    """Overlapping sets: circles = [(name, (x, y), r, colour), ...]; counts = [((x, y), text), ...] written in
    the regions (sizes, probabilities). For the union bound and inclusion-exclusion."""
    for name, (cx, cy), r, col in circles:
        ax.add_patch(Circle((cx, cy), r, fc=dg.tint(col, alpha * 2), ec=col, lw=0.8, alpha=0.9, zorder=1))
        ax.text(cx, cy + r + 1.0, name, ha="center", va="bottom", fontsize=_fs(), color=col)
    for (px, py), text in counts or []:
        dg.tag(ax, px, py, text, fontsize=_fs(-0.5))
