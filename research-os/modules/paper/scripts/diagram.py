"""Soft, consistent diagram primitives on top of matplotlib (boxes, curved arrows, labels, mind maps).

Every schematic in a paper (roadmap, symbol map, logic map, mind map, explainer, operation figure) is
drawn from the same few shapes, so the figures look like one family:

    soft_box(ax, x, y, w, h, kind="derived")          rounded box with a light fill and a thin edge
    flow_arrow(ax, p, q, out=(1, 0), into=(1, 0))      smooth S-curve that leaves p and enters q along
                                                       the given directions, never a kinked elbow
    bend_arrow(ax, p, q, bend=0.25)                    gentle arc (feedback loops, mappings)
    tag(ax, x, y, text)                                free-floating label with a halo, no box around it
    mindmap(ax, centre, title, branches)               balanced mind map with curved, tapering branches
    canvas(column, height_mm)                          a figure in data units of millimetres, axes off

Rules these primitives encode (references/figures/aesthetic-principles.md section 16):
corner radius about 1.6 mm whatever the box size; round line caps and joins; arrows that start and end on
box edges, leave and enter at right angles to the edge, and curve smoothly between; arrowheads small and
in proportion to the line; labels on arrows set free with a halo instead of a boxed tag; light fills
instead of heavy outlines; one ink colour for text.

Units: canvas() makes one data unit = 1 mm at print size, so sizes below are in mm.
"""
from __future__ import annotations

import math

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, PathPatch
from matplotlib.path import Path

import figstyle as fs

RADIUS_MM = 1.6                 # corner radius of every box
LINE = {"focus": 1.0, "data": 0.7, "context": 0.5}   # line widths in pt (three levels)
HEAD = 5.5                      # arrowhead size (mutation_scale) for 0.7 pt lines


def tint(hexcol: str, a: float) -> str:
    """Opaque blend of a colour with white (a = 0: white, 1: the colour)."""
    r, g, b = (int(hexcol.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4))
    return "#%02X%02X%02X" % tuple(round(255 - a * (255 - c)) for c in (r, g, b))


def kinds() -> dict:
    """Fill and edge colour of each box kind; one meaning per colour, shared by every schematic."""
    navy, red, amber, sky = fs.EDITORIAL
    return {
        "plain": (tint("#9A9A9A", 0.10), tint("#555555", 0.55)),
        "data": ("#FFFFFF", tint("#555555", 0.65)),
        "parameter": (tint(sky, 0.18), tint(sky, 0.85)),
        "assumption": (tint(amber, 0.22), tint(amber, 0.90)),
        "derived": (tint(navy, 0.10), tint(navy, 0.75)),
        "output": (tint(red, 0.14), red),
        "accent": (tint(red, 0.14), red),
        "quiet": ("#FFFFFF", tint("#555555", 0.35)),
    }


def canvas(column: str = "single", height_mm: float = 50.0, margin_mm: float = 1.0):
    """Figure at journal width whose data units are millimetres; returns (fig, ax)."""
    fig, ax = fs.new_figure(column, height_mm=height_mm)
    w = fig.get_size_inches()[0] * 25.4
    ax.set_position([0, 0, 1, 1])
    ax.set_xlim(-margin_mm, w - margin_mm)
    ax.set_ylim(-margin_mm, height_mm - margin_mm)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")
    if hasattr(fig, "set_layout_engine"):
        fig.set_layout_engine(None)
    return fig, ax


def soft_box(ax, x: float, y: float, w: float, h: float, kind: str = "plain", lw: float | None = None,
             radius: float = RADIUS_MM, zorder: float = 2, **kw):
    """Rounded box with lower-left corner (x, y). Radius in data units (mm on a canvas)."""
    fc, ec = kinds()[kind]
    r = min(radius, 0.45 * min(w, h))
    patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r:.3f}",
                           fc=kw.pop("fc", fc), ec=kw.pop("ec", ec),
                           lw=lw if lw is not None else (LINE["focus"] if kind in ("output", "accent") else LINE["context"]),
                           joinstyle="round", capstyle="round", zorder=zorder, **kw)
    ax.add_patch(patch)
    return patch


def _unit(v):
    n = math.hypot(*v) or 1.0
    return (v[0] / n, v[1] / n)


def flow_arrow(ax, p, q, out=(1, 0), into=(1, 0), color: str | None = None, lw: float = LINE["data"],
               reach: float = 0.45, head: bool = True, label: str | None = None, label_at: float = 0.5,
               fontsize: float | None = None, label_color: str | None = None, zorder: float = 1, **kw):
    """Smooth cubic curve from p to q: leaves p along `out`, arrives at q along `into`.

    reach is the share of the p-q distance the curve keeps its end directions (0.3 tight, 0.6 loose).
    Returns the patch. A label is placed on the curve with a halo (no box)."""
    color = color or fs.GREY_DARK
    d = math.dist(p, q)
    o, i = _unit(out), _unit(into)
    v = (q[0] - p[0], q[1] - p[1])
    # keep the end directions over a share of the distance travelled ALONG them, so a long sideways
    # offset bends gently instead of looping out
    r1 = max(reach * abs(v[0] * o[0] + v[1] * o[1]), 0.12 * d)
    r2 = max(reach * abs(v[0] * i[0] + v[1] * i[1]), 0.12 * d)
    c1 = (p[0] + o[0] * r1, p[1] + o[1] * r1)
    c2 = (q[0] - i[0] * r2, q[1] - i[1] * r2)
    path = Path([p, c1, c2, q], [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4])
    style = mpl.patches.ArrowStyle("-|>", head_length=0.45, head_width=0.22) if head else "-"
    patch = FancyArrowPatch(path=path, arrowstyle=style, mutation_scale=HEAD * max(lw, 0.5) / 0.7 * 1.6,
                            color=color, lw=lw, capstyle="round", joinstyle="round", zorder=zorder,
                            shrinkA=0, shrinkB=0, **kw)
    ax.add_patch(patch)
    if label:
        t = label_at
        pt = [(1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * e
              for a, b, c, e in zip(p, c1, c2, q)]
        tg = [-3 * (1 - t) ** 2 * a + 3 * (1 - 4 * t + 3 * t * t) * b + 3 * (2 * t - 3 * t * t) * c + 3 * t * t * e
              for a, b, c, e in zip(p, c1, c2, q)]
        beside(ax, pt, tg, label, color=label_color or (color if color != fs.GREY_DARK else fs.INK),
               fontsize=fontsize, zorder=zorder + 2)
    return patch


def beside(ax, xy, direction, text, gap_pt: float = 2.5, color: str | None = None, fontsize: float | None = None,
           zorder: float = 4):
    """Label next to a line at xy, on the left of the travel direction (above a rightward arrow, right of
    a downward one), so the line never runs through the letters."""
    dx, dy = direction
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n, dx / n                       # left normal
    if ny < -0.01 or (abs(ny) <= 0.01 and nx < 0):  # prefer above / right
        nx, ny = -nx, -ny
    ha = "left" if nx > 0.5 else "right" if nx < -0.5 else "center"
    va = "bottom" if ny > 0.5 else "top" if ny < -0.5 else "center"
    t = ax.annotate(text, xy=xy, xytext=(nx * gap_pt, ny * gap_pt), textcoords="offset points", ha=ha, va=va,
                    color=color or fs.INK, fontsize=fontsize or mpl.rcParams["font.size"], zorder=zorder)
    fs.halo(t, width_pt=2.2)
    return t


def bend_arrow(ax, p, q, bend: float = 0.25, color: str | None = None, lw: float = LINE["data"],
               head: bool = True, label: str | None = None, fontsize: float | None = None, zorder: float = 1,
               **kw):
    """Gentle circular arc from p to q (bend > 0 curves to the left of the direction of travel)."""
    color = color or fs.GREY_DARK
    style = mpl.patches.ArrowStyle("-|>", head_length=0.45, head_width=0.22) if head else "-"
    patch = FancyArrowPatch(p, q, connectionstyle=f"arc3,rad={bend}", arrowstyle=style,
                            mutation_scale=HEAD * max(lw, 0.5) / 0.7 * 1.6, color=color, lw=lw,
                            capstyle="round", joinstyle="round", shrinkA=0, shrinkB=0, zorder=zorder, **kw)
    ax.add_patch(patch)
    if label:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        tag(ax, mx - bend * dy, my + bend * dx, label, color=color if color != fs.GREY_DARK else fs.INK,
            fontsize=fontsize, zorder=zorder + 2)
    return patch


def tag(ax, x, y, text, color: str | None = None, fontsize: float | None = None, ha: str = "center",
        va: str = "center", halo: bool = True, zorder: float = 4, **kw):
    """Free-floating text with a thin halo in the background colour (no box around it)."""
    t = ax.text(x, y, text, color=color or fs.INK, ha=ha, va=va,
                fontsize=fontsize or mpl.rcParams["font.size"], zorder=zorder, **kw)
    if halo:
        fs.halo(t, width_pt=2.2)
    return t


def edge_point(box, side: str, at: float = 0.5):
    """Point on a box (x, y, w, h) edge: side in left/right/top/bottom, at = 0..1 along the edge."""
    x, y, w, h = box
    return {"left": (x, y + at * h), "right": (x + w, y + at * h),
            "bottom": (x + at * w, y), "top": (x + at * w, y + h)}[side]


SIDE_DIR = {"left": (-1, 0), "right": (1, 0), "top": (0, 1), "bottom": (0, -1)}


def connect(ax, a, b, side_a: str = "right", side_b: str = "left", at_a: float = 0.5, at_b: float = 0.5,
            **kw):
    """Curved arrow from a box edge to another box edge, leaving and entering at right angles."""
    p, q = edge_point(a, side_a, at_a), edge_point(b, side_b, at_b)
    into = tuple(-c for c in SIDE_DIR[side_b])
    return flow_arrow(ax, p, q, out=SIDE_DIR[side_a], into=into, **kw)


def card(ax, x, y, w, h, title: str, lines=(), kind: str = "derived", title_color: str | None = None,
         fontsize: float | None = None, small: float | None = None, pad: float = 1.6, line_gap: float = 1.25):
    """A rounded box with a title and a few short lines, all left-aligned; returns the box (x, y, w, h)."""
    fs_big = fontsize or mpl.rcParams["font.size"] + 1
    fs_small = small or mpl.rcParams["font.size"]
    soft_box(ax, x, y, w, h, kind=kind)
    _, ec = kinds()[kind]
    pt = 0.3528
    ax.text(x + pad, y + h - pad, title, ha="left", va="top", fontsize=fs_big,
            color=title_color or (ec if kind in ("output", "accent") else fs.INK), zorder=3)
    yy = y + h - pad - fs_big * pt * 1.35
    for ln in lines:
        ax.text(x + pad, yy, ln, ha="left", va="top", fontsize=fs_small, color=fs.GREY_DARK, zorder=3)
        yy -= fs_small * pt * line_gap
    return (x, y, w, h)


def mindmap(ax, centre, title: str, branches: list, radius: float = 30.0, child_dx: float = 16.0,
            line_gap: float = 4.2, colors=None, fontsize: float | None = None):
    """Balanced mind map: the central idea in the middle, branches clockwise from the top right,
    each a tapering S-curve in its own colour, and the branch's leaves stacked beside it as free text on
    thin curves. branches: [(label, [leaf, ...]), ...]. Colours from `colors` (default EDITORIAL).
    radius is the horizontal distance from the centre to a branch label, child_dx from a branch label to
    its leaves, line_gap the vertical distance between leaves (mm)."""
    colors = colors or (fs.EDITORIAL + [fs.GREY_DARK])   # a fifth branch in grey keeps four accents at most
    fsz = fontsize or mpl.rcParams["font.size"]
    cx, cy = centre
    t = tag(ax, cx, cy, title, fontsize=fsz + 1, fontweight="bold", zorder=6)
    r = ax.figure.canvas.get_renderer()
    bb = t.get_window_extent(r).transformed(ax.transData.inverted())
    half_w = bb.width / 2 + 2.0
    soft_box(ax, cx - half_w, cy - bb.height / 2 - 1.6, 2 * half_w, bb.height + 3.2, kind="plain", zorder=5)
    half = (len(branches) + 1) // 2               # read clockwise: right side top to bottom, then left
    sides = {1: list(enumerate(branches))[:half], -1: list(enumerate(branches))[half:][::-1]}
    for side, items in sides.items():
        heights = [max(1, len(kids)) * line_gap + line_gap for _, (_, kids) in items]
        total = sum(heights)
        y = cy + total / 2
        for (k, (label, kids)), hgt in zip(items, heights):
            yb = y - hgt / 2
            col = colors[k % len(colors)]
            bx = cx + side * radius
            start = (cx + side * half_w, cy)
            _taper(ax, start, (bx - side * 1.0, yb), col, w0=1.3, w1=0.45, bend=0.0, s_curve=True)
            lab = tag(ax, bx, yb, label, color=col, fontsize=fsz + 0.5, fontweight="bold",
                      ha="left" if side > 0 else "right", zorder=6)
            lw = lab.get_window_extent(r).transformed(ax.transData.inverted()).width
            lx = bx + side * (lw + 1.2)
            m = len(kids)
            for j, kid in enumerate(kids):
                ky = yb + (m - 1) * line_gap / 2 - j * line_gap
                kx = lx + side * child_dx
                _taper(ax, (lx, yb), (kx - side * 0.8, ky), col, w0=0.4, w1=0.22, bend=0.0, s_curve=True, alpha=0.75)
                tag(ax, kx, ky, kid, fontsize=fsz, ha="left" if side > 0 else "right", zorder=6)
            y -= hgt


def _taper(ax, p, q, color, w0=1.2, w1=0.4, bend=0.15, alpha=1.0, steps=32, s_curve=False):
    """A curved stroke from p to q whose width shrinks from w0 to w1 mm (a filled shape, round ends).
    s_curve=True: leave and arrive horizontally (a cubic S), as mind-map branches do."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    mx, my = (x0 + x1) / 2 + bend * L * nx, (y0 + y1) / 2 + bend * L * ny
    c1, c2 = (x0 + 0.5 * dx, y0), (x1 - 0.5 * dx, y1)
    left, right = [], []
    for s in range(steps + 1):
        t = s / steps
        if s_curve:
            bx = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * c1[0] + 3 * (1 - t) * t ** 2 * c2[0] + t ** 3 * x1
            by = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * c1[1] + 3 * (1 - t) * t ** 2 * c2[1] + t ** 3 * y1
            tx = 3 * (1 - t) ** 2 * (c1[0] - x0) + 6 * (1 - t) * t * (c2[0] - c1[0]) + 3 * t ** 2 * (x1 - c2[0])
            ty = 3 * (1 - t) ** 2 * (c1[1] - y0) + 6 * (1 - t) * t * (c2[1] - c1[1]) + 3 * t ** 2 * (y1 - c2[1])
        else:
            bx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t ** 2 * x1
            by = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t ** 2 * y1
            tx = 2 * (1 - t) * (mx - x0) + 2 * t * (x1 - mx)
            ty = 2 * (1 - t) * (my - y0) + 2 * t * (y1 - my)
        tl = math.hypot(tx, ty) or 1.0
        w = (w0 + (w1 - w0) * t) / 2
        left.append((bx - ty / tl * w, by + tx / tl * w))
        right.append((bx + ty / tl * w, by - tx / tl * w))
    verts = left + right[::-1] + [left[0]]
    codes = [Path.MOVETO] + [Path.LINETO] * (len(verts) - 2) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec=color, lw=0.3, alpha=alpha, joinstyle="round",
                           capstyle="round", zorder=2))
