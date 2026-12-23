"""Journal-ready matplotlib figures.

Usage
-----
    import sys; sys.path.insert(0, "<this skill>/modules/paper/scripts")
    from figstyle import use_journal, new_figure, label_panels, save, OKABE_ITO

    use_journal("nature")
    fig, axes = new_figure("double", nrows=1, ncols=3, height_mm=60)
    ...
    label_panels(fig, axes)
    save(fig, "fig1")            # fig1.pdf (vector) + fig1.png (600 dpi)

Journal numbers are taken from the journals' author guides; entries marked
"verify" in references/journals/quick-specs.md must be checked on the
journal's current website before submission.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import matplotlib as mpl
import matplotlib.pyplot as plt
import re

import numpy as np

MM = 1 / 25.4  # inches per millimetre

OKABE_ITO = [
    "#000000", "#E69F00", "#56B4E9", "#009E73",
    "#F0E442", "#0072B2", "#D55E00", "#CC79A7",
]
# Cycle without yellow/black first, which read better as lines on white.
OKABE_ITO_LINES = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000"]
TOL_BRIGHT = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]
MUTED_ACCENT = ["#333333", "#999999", "#0072B2", "#D55E00"]  # grey control + one accent pair
# "Editorial" palette: muted, print-friendly, passes the protan/deutan/tritan
# check of cvd_check.py (closest pair dE >= 20). Pair it with greys for context.
EDITORIAL = ["#2E5C8A", "#C8553D", "#E0A458", "#6BA8C8"]
INK = "#222222"        # text and primary lines (softer than pure black)
GREY_DARK = "#555555"
GREY = "#9A9A9A"       # context data, controls
GREY_LIGHT = "#D9D9D9" # bands, guides, de-emphasised fills


@dataclass
class Journal:
    name: str
    widths_mm: dict            # column name -> width in mm
    max_height_mm: float | None
    font: list                 # font family preference list
    serif: bool
    base_pt: float             # tick/label text size
    min_pt: float              # smallest text allowed at final size
    label_pt: float            # panel label size
    label_fmt: str             # format for panel labels, "{}" gets a/b/c
    label_upper: bool
    label_bold: bool
    line_pt: float             # default line width
    min_line_pt: float
    usetex_ok: bool = False
    mathfont: str = "dejavusans"   # matplotlib mathtext.fontset
    notes: str = ""
    extra_rc: dict = field(default_factory=dict)


SANS = ["Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"]

JOURNALS: dict[str, Journal] = {
    "nature": Journal(
        "Nature", {"single": 89, "onehalf": 120, "onehalf_max": 136, "double": 183}, 247,
        SANS, False, 7, 5, 8, "{}", False, True, 0.75, 0.25,
        notes="Official: 89/120-136/183 mm, 5-7 pt text, 8 pt bold lowercase labels, 0.25-1 pt lines."),
    "science": Journal(
        "Science", {"single": 57, "double": 121, "triple": 184}, None,
        SANS, False, 7, 5, 10, "{}", True, True, 0.75, 0.5,
        notes="Verify: 5.7/12.1/18.4 cm, ~7 pt (min 5), uppercase bold labels."),
    "cell": Journal(
        "Cell Press", {"single": 85, "onehalf": 114, "double": 174}, None,
        ["Arial", "Liberation Sans", "Helvetica", "DejaVu Sans"], False, 7, 6, 9, "{}", True, True, 0.75, 0.5,
        notes="Verify: 85/114/174 mm, Arial 6-8 pt, uppercase labels."),
    "aps": Journal(
        "APS (PRL/PR)", {"single": 86, "double": 178}, None,
        ["STIXGeneral", "Times New Roman", "Liberation Serif", "DejaVu Serif"], True, 8, 6, 9, "({})", False, False, 1.0, 0.5,
        usetex_ok=True, mathfont="stix",
        notes="Official: single column 8.5 cm (we use 86 mm), lines >= 0.5 pt, lettering >= 2 mm; double width verify."),
    "acs": Journal(
        "ACS (JACS)", {"single": 84.6, "double": 177.8}, 232.9,
        SANS, False, 7, 4.5, 8, "({})", False, True, 0.75, 0.5,
        notes="Official: single <= 3.33 in, double 4.17-7 in, depth <= 9.17 in incl. caption, text >= 4.5 pt, lines >= 0.5 pt."),
    "pnas": Journal(
        "PNAS", {"single": 87, "onehalf": 114, "double": 178}, 225,
        SANS, False, 7, 6, 9, "{}", True, True, 0.75, 0.5,
        notes="Verify: 8.7/11.4/17.8 cm, 6-8 pt, uppercase labels."),
    "springer": Journal(
        "Springer (e.g. Inventiones)", {"single": 84, "double": 174}, 234,
        SANS, False, 8, 6, 9, "({})", False, False, 0.75, 0.3,
        notes="Official: 84/174 mm, height <= 234 mm, lines >= 0.1 mm."),
    "math": Journal(
        "Mathematics (AMS/Annals style, TeX fonts)", {"single": 100, "text": 125, "wide": 150}, None,
        ["cmr10", "CMU Serif", "DejaVu Serif"], True, 9, 8, 10, "({})", False, False, 0.8, 0.5,
        usetex_ok=True, mathfont="cm", extra_rc={"axes.formatter.use_mathtext": True},
        notes="AMS graphics guide: match text fonts, lines >= 0.5 pt; size figures to the text block."),
}

_CURRENT: Journal | None = None


def use_journal(name: str = "nature", palette: list | None = None, usetex: bool = False) -> Journal:
    """Apply a journal style to matplotlib's rcParams and return its spec."""
    global _CURRENT
    key = name.lower()
    if key not in JOURNALS:
        raise KeyError(f"unknown journal {name!r}; choose from {sorted(JOURNALS)}")
    j = JOURNALS[key]
    _CURRENT = j
    pal = palette or (OKABE_ITO_LINES if not j.serif else ["#000000"] + OKABE_ITO_LINES[:-1])
    rc = {
        "font.family": "serif" if j.serif else "sans-serif",
        ("font.serif" if j.serif else "font.sans-serif"): j.font,
        "mathtext.fontset": j.mathfont,
        "font.size": j.base_pt,
        "axes.titlesize": j.base_pt,
        "axes.labelsize": j.base_pt,
        "xtick.labelsize": j.base_pt - 1 if j.base_pt - 1 >= j.min_pt else j.base_pt,
        "ytick.labelsize": j.base_pt - 1 if j.base_pt - 1 >= j.min_pt else j.base_pt,
        "legend.fontsize": j.base_pt - 1 if j.base_pt - 1 >= j.min_pt else j.base_pt,
        "legend.frameon": False,
        "legend.handlelength": 1.5,
        "axes.linewidth": max(j.min_line_pt, 0.6),
        "lines.linewidth": j.line_pt,
        "lines.markersize": 3.5,
        "patch.linewidth": max(j.min_line_pt, 0.5),
        "xtick.major.width": max(j.min_line_pt, 0.6),
        "ytick.major.width": max(j.min_line_pt, 0.6),
        "xtick.minor.width": max(j.min_line_pt, 0.4),
        "ytick.minor.width": max(j.min_line_pt, 0.4),
        "xtick.major.size": 3, "ytick.major.size": 3,
        "xtick.minor.size": 1.5, "ytick.minor.size": 1.5,
        "xtick.direction": "in" if j.serif else "out",
        "ytick.direction": "in" if j.serif else "out",
        "xtick.top": j.serif, "ytick.right": j.serif,      # physics/maths: box axes, ticks in
        "axes.spines.top": j.serif, "axes.spines.right": j.serif,
        "axes.prop_cycle": mpl.cycler(color=pal),
        "axes.grid": False,
        "image.cmap": "viridis",
        "savefig.dpi": 600,
        "savefig.bbox": "standard",   # keep the exact figure size
        "pdf.fonttype": 42,           # embed TrueType, keep text editable
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "figure.dpi": 150,
        "figure.constrained_layout.use": True,
        "text.usetex": bool(usetex and j.usetex_ok),
    }
    if j.mathfont == "dejavusans":
        # sans journals: typeset math in the same sans family as the text
        rc.update({"mathtext.fontset": "custom", "mathtext.rm": "sans", "mathtext.it": "sans:italic",
                   "mathtext.bf": "sans:bold", "mathtext.sf": "sans", "mathtext.cal": "sans:italic"})
    rc.update(j.extra_rc)
    mpl.rcParams.update(rc)
    return j


def first_available(families):
    """First font family in `families` that matplotlib can find on this machine."""
    from matplotlib import font_manager as fm
    names = {f.name for f in fm.fontManager.ttflist}
    for f in families:
        if f in names:
            return f
    return None


def current() -> Journal:
    if _CURRENT is None:
        return use_journal("nature")
    return _CURRENT


def width_mm(column: str = "single") -> float:
    j = current()
    if column not in j.widths_mm:
        raise KeyError(f"{j.name} widths: {j.widths_mm}")
    return j.widths_mm[column]


def new_figure(column: str = "single", nrows: int = 1, ncols: int = 1,
               height_mm: float | None = None, aspect: float = 0.75, **kw):
    """Create a figure at the journal's exact column width.

    height_mm defaults to width * aspect / ncols * nrows.
    Extra keyword arguments go to plt.subplots (e.g. sharex=True).
    """
    j = current()
    w = width_mm(column)
    if height_mm is None:
        height_mm = w / ncols * aspect * nrows
    if j.max_height_mm and height_mm > j.max_height_mm:
        raise ValueError(f"height {height_mm:.0f} mm exceeds {j.name} max {j.max_height_mm} mm")
    fig, axes = plt.subplots(nrows, ncols, figsize=(w * MM, height_mm * MM), **kw)
    return fig, axes


def label_panels(fig, axes, labels=None, pad_pt: float = 3):
    """Put a/b/c, A/B/C or (a)/(b) labels at the top-left of each axes, in journal style.

    Labels are drawn as left-aligned axes titles so that constrained layout keeps
    room for them, then moved left to line up with the y-axis label.
    (This uses the axes' title slot: put any panel title in the label text, e.g.
    labels=["a  Simulation", "b  Experiment"].)
    """
    j = current()
    axs = list(np.ravel(axes))
    if labels is None:
        letters = "abcdefghijklmnopqrstuvwxyz"
        labels = [j.label_fmt.format(letters[i].upper() if j.label_upper else letters[i]) for i in range(len(axs))]
    for ax, lab in zip(axs, labels):
        ax.set_title(lab, loc="left", fontsize=j.label_pt, pad=pad_pt,
                     fontweight="bold" if j.label_bold else "normal")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax in axs:
        t = ax._left_title
        pos = ax.get_position()
        # left edge of tick labels / y label, without the title itself
        t.set_visible(False)
        bb = ax.get_tightbbox(renderer).transformed(fig.transFigure.inverted())
        t.set_visible(True)
        x0 = max(bb.x0, 0.004)               # never outside the figure (axis-off panels have no tick labels)
        t.set_x((x0 - pos.x0) / pos.width)
    return labels


def save(fig, stem: str, formats=("pdf", "png"), dpi: int = 600, outdir: str = ".", check: bool = True,
         labels: bool = True):
    """Save vector + raster versions at the exact figure size; returns paths.

    With check=True (the default) it first prints the findings of critique(fig), so design problems are
    seen when the figure is made, not at submission. With labels=True it also writes <stem>.labels.json,
    the figure's words for figure_text_check.py (does every symbol and value on the figure match the
    paper?)."""
    os.makedirs(outdir, exist_ok=True)
    if check:
        for w in critique(fig):
            print(f"[figure {stem}] {w}")
    paths = []
    for ext in formats:
        p = os.path.join(outdir, f"{stem}.{ext}")
        fig.savefig(p, dpi=dpi if ext in ("png", "tif", "tiff", "jpg") else None)
        paths.append(p)
    if labels:
        p = os.path.join(outdir, f"{stem}.labels.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(figure_words(fig), fh, ensure_ascii=False, indent=1)
        paths.append(p)
    return paths


def figure_words(fig) -> dict:
    """Every piece of text a reader sees, except tick labels, split by role, for figure_text_check.py:
    callouts (ax.text, annotations, figure text), axis labels, legend entries and panel titles."""
    callouts, axis, legend, titles = [], [], [], []
    for t in fig.texts:
        if t.get_visible() and t.get_text().strip():
            callouts.append(t.get_text())
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        for t in list(ax.texts) + [c for c in ax.get_children() if isinstance(c, mpl.text.Annotation)]:
            if t.get_visible() and t.get_text().strip():
                callouts.append(t.get_text())
        for t in (ax.xaxis.label, ax.yaxis.label):
            if ax.axison and t.get_text().strip():
                axis.append(t.get_text())
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            legend += [t.get_text() for t in leg.get_texts() if t.get_text().strip()]
        for loc in ("center", "left", "right"):
            if ax.get_title(loc).strip():
                titles.append(ax.get_title(loc))
    uniq = lambda xs: list(dict.fromkeys(xs))
    return {"callouts": uniq(callouts), "axis_labels": uniq(axis), "legend": uniq(legend), "titles": uniq(titles)}


def report(fig) -> list[str]:
    """Return warnings for text smaller than the journal minimum and size mismatches."""
    j = current()
    warns = []
    w_in, h_in = fig.get_size_inches()
    widths = sorted(j.widths_mm.values())
    if not any(abs(w_in / MM - w) < 1.0 for w in widths):
        warns.append(f"figure width {w_in / MM:.1f} mm is not one of {j.name} widths {widths}")
    if j.max_height_mm and h_in / MM > j.max_height_mm + 0.5:
        warns.append(f"figure height {h_in / MM:.1f} mm exceeds {j.max_height_mm} mm")
    for t in fig.findobj(mpl.text.Text):
        if t.get_text().strip() and t.get_visible() and t.get_fontsize() < j.min_pt - 1e-6:
            warns.append(f"text {t.get_text()[:20]!r} is {t.get_fontsize():.1f} pt < {j.min_pt} pt")
    for ln in fig.findobj(mpl.lines.Line2D):
        if ln.get_visible() and ln.get_linestyle() not in ("None", "", " ") and 0 < ln.get_linewidth() < j.min_line_pt - 1e-6:
            warns.append(f"line width {ln.get_linewidth():.2f} pt < {j.min_line_pt} pt")
    return warns


# ---------------------------------------------------------------------------
# Aesthetic helpers (see references/figures/aesthetic-principles.md)
# ---------------------------------------------------------------------------

def despine(ax, offset_pt: float = 0, keep=("left", "bottom")):
    """Hide unused spines; optionally move the kept ones outwards by offset_pt."""
    for side, sp in ax.spines.items():
        if side in keep:
            if offset_pt:
                sp.set_position(("outward", offset_pt))
        else:
            sp.set_visible(False)
    # no tick marks on hidden sides (some styles mirror ticks on all four sides)
    ax.tick_params(which="both", top="top" in keep, right="right" in keep,
                   bottom="bottom" in keep, left="left" in keep)


def label_lines(ax, lines=None, labels=None, x=None, dx_pt: float = 3,
                min_gap_frac: float = 0.06, **text_kw):
    """Write each line's label at its right end, in the line's colour.

    Labels are nudged apart vertically so they never overlap
    (gap >= min_gap_frac of the axis height). Replaces a legend box.
    """
    from matplotlib.transforms import offset_copy
    lines = lines or [l for l in ax.get_lines() if not l.get_label().startswith("_")]
    labels = labels or [l.get_label() for l in lines]
    ylo, yhi = ax.get_ylim()
    logy = ax.get_yscale() == "log"
    f = (lambda v: np.log10(v)) if logy else (lambda v: v)
    finv = (lambda v: 10 ** v) if logy else (lambda v: v)
    pts = []
    for ln, lab in zip(lines, labels):
        xd, yd = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
        if x is None:
            i = np.nanargmax(xd)
        else:
            i = int(np.nanargmin(np.abs(xd - x)))
        pts.append([xd[i], f(yd[i]), lab, ln.get_color()])
    span = f(yhi) - f(ylo)
    order = sorted(range(len(pts)), key=lambda k: pts[k][1])
    ys = [pts[k][1] for k in order]
    for _ in range(50):  # simple repulsion
        moved = False
        for a in range(1, len(ys)):
            if ys[a] - ys[a - 1] < min_gap_frac * span:
                mid = (ys[a] + ys[a - 1]) / 2
                ys[a - 1] = mid - min_gap_frac * span / 2
                ys[a] = mid + min_gap_frac * span / 2
                moved = True
        if not moved:
            break
    tr = offset_copy(ax.transData, fig=ax.figure, x=dx_pt, y=0, units="points")
    kw = dict(va="center", ha="left", clip_on=False)
    kw.update(text_kw)
    for k, y in zip(order, ys):
        xv, _, lab, col = pts[k]
        ax.text(xv, finv(y), lab, color=col, transform=tr, **kw)


def slope_triangle(ax, x0, y0, slope, width_decades: float = 0.5, label=None,
                   color=GREY_DARK, below=True):
    """Draw a slope triangle on log-log axes with its exponent written beside it."""
    x1 = x0 * 10 ** width_decades
    y1 = y0 * (x1 / x0) ** slope
    if below:
        xs, ys = [x0, x1, x1, x0], [y0, y0, y1, y0]
        tx, ty, ha = x1 * 1.04, np.sqrt(y0 * y1), "left"
    else:
        xs, ys = [x0, x0, x1, x0], [y0, y1, y1, y0]
        tx, ty, ha = x0 / 1.04, np.sqrt(y0 * y1), "right"
    ax.plot(xs, ys, color=color, lw=0.6, solid_joinstyle="miter")
    ax.text(tx, ty, label if label is not None else f"{slope:g}", color=color,
            ha=ha, va="center", fontsize=mpl.rcParams["font.size"] * 0.9)


def scalebar(ax, length, label, loc="lower right", pad_frac=0.05, lw=1.5,
             color="white", fontsize=None):
    """Bar-style scale bar in data units (for micrographs / maps)."""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    w, h = x1 - x0, y1 - y0
    right = "right" in loc
    lower = "lower" in loc
    xa = (x1 - pad_frac * w - length) if right else (x0 + pad_frac * w)
    ya = (y0 + pad_frac * h) if lower else (y1 - pad_frac * h)
    ax.plot([xa, xa + length], [ya, ya], color=color, lw=lw, solid_capstyle="butt")
    # label sits on the inner side of the bar, whatever the y direction
    toward_inside = h if lower else -h
    ax.text(xa + length / 2, ya + 0.05 * toward_inside, label, color=color, ha="center",
            va="center", fontsize=fontsize or mpl.rcParams["font.size"])


def emphasise(ax, x0, x1, color=GREY_LIGHT, alpha=0.6, label=None):
    """Shade an x-interval to draw the eye (e.g. the regime the text discusses)."""
    ax.axvspan(x0, x1, color=color, alpha=alpha, lw=0, zorder=0)
    if label:
        ax.text((x0 + x1) / 2 if ax.get_xscale() != "log" else np.sqrt(x0 * x1),
                1.0, label, transform=ax.get_xaxis_transform(), ha="center",
                va="bottom", color=GREY_DARK, fontsize=mpl.rcParams["font.size"] * 0.9)


def halo(texts, color: str = "white", width_pt: float = 2.0):
    """Give text that sits on top of a line or a filled area a thin outline in the background colour, so
    the line stops just short of the letters (critique rule F12). Accepts one Text or a list."""
    from matplotlib import patheffects
    for t in ([texts] if isinstance(texts, mpl.text.Text) else texts):
        t.set_path_effects([patheffects.withStroke(linewidth=width_pt, foreground=color)])
    return texts


# ---------------------------------------------------------------------------
# Design critique (rules F1-F12 in references/figures/aesthetic-principles.md, section 13)
# ---------------------------------------------------------------------------

RAINBOW_MAPS = {"jet", "hsv", "rainbow", "gist_rainbow", "nipy_spectral", "gist_ncar", "spectral", "prism",
                "flag", "turbo"}


def _is_grey(rgba, tol: float = 0.04) -> bool:
    r, g, b = rgba[:3]
    return max(r, g, b) - min(r, g, b) <= tol


def _hex(rgba) -> str:
    return mpl.colors.to_hex(rgba[:3])


def _visible_texts(fig) -> list:
    """Texts a reader sees: figure and axes texts, titles, axis labels, legend entries, and the tick
    labels of axes that are switched on and inside the view limits."""
    out = list(fig.texts)
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        out += list(ax.texts) + [ax.title, ax._left_title, ax._right_title]
        out += [c for c in ax.get_children() if isinstance(c, mpl.text.Annotation)]
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            out += list(leg.get_texts())
        if ax.axison:
            out += [ax.xaxis.label, ax.yaxis.label]
            for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
                if not axis.get_visible():
                    continue
                lo, hi = min(lim), max(lim)
                for tick in axis.get_major_ticks():
                    if tick.get_visible() and tick.label1.get_visible() and lo <= tick.get_loc() <= hi:
                        out.append(tick.label1)
    seen, res = set(), []
    for t in out:
        if id(t) not in seen and t.get_visible() and t.get_text().strip():
            seen.add(id(t))
            res.append(t)
    return res


def critique(fig, palette=None, max_colors: int = 4, max_font_sizes: int = 3, max_line_widths: int = 3,
             max_ticks: int = 7) -> list[str]:
    """Design findings for a finished figure, each prefixed with its rule id.

    F1 overlapping text      F2 too many font sizes      F3 too many line widths
    F4 legend box            F5 rainbow colormap         F6 too many accent colours / off-palette colour
    F7 full box frame        F8 too many ticks           F9 axis without a label   F10 title inside a panel
    F11 two y-axes on one panel (twinx)                  F12 a callout drawn across a data line, no halo
    Also runs report() (journal size and minimum sizes). palette: allowed non-grey colours (hex strings);
    default: the active cycle + EDITORIAL + OKABE_ITO. The checks are heuristics; read every finding.
    """
    out = [f"F0 {w}" for w in (report(fig) if _CURRENT else [])]
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    texts = _visible_texts(fig)
    boxes = []
    for t in texts:
        try:
            bb = t.get_window_extent(renderer)
        except Exception:
            continue
        if bb.width > 0 and bb.height > 0:
            boxes.append((t, bb))
    seen = set()
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (t1, b1), (t2, b2) = boxes[i], boxes[j]
            ix = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
            iy = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
            if ix > 1 and iy > 1:   # more than about half a point of overlap in both directions
                key = (t1.get_text()[:15], t2.get_text()[:15])
                if key not in seen:
                    seen.add(key)
                    out.append(f"F1 text {t1.get_text()[:25]!r} overlaps {t2.get_text()[:25]!r}: move one of them")

    sizes = sorted({round(t.get_fontsize() * 2) / 2 for t, _ in boxes})
    if len(sizes) > max_font_sizes:
        out.append(f"F2 {len(sizes)} font sizes {sizes} pt: use at most {max_font_sizes} "
                   "(labels, ticks and annotations, panel letters)")

    widths = sorted({round(ln.get_linewidth(), 2) for ln in fig.findobj(mpl.lines.Line2D)
                     if ln.get_visible() and ln.get_linestyle() not in ("None", "", " ") and len(ln.get_xdata()) > 2})
    if len(widths) > max_line_widths:
        out.append(f"F3 {len(widths)} line widths {widths} pt: use at most {max_line_widths} (focus, data, context)")

    allowed = {mpl.colors.to_hex(c).lower() for c in
               (list(palette) if palette else
                list(mpl.rcParams["axes.prop_cycle"].by_key().get("color", [])) + EDITORIAL + OKABE_ITO + TOL_BRIGHT)}
    for ax in fig.axes:
        leg = ax.get_legend()
        if leg is not None and leg.get_visible() and 0 < len(leg.get_texts()) <= 4 and ax.lines:
            out.append(f"F4 legend box with {len(leg.get_texts())} entries: label the lines directly "
                       "(label_lines) unless the lines cross too often")
        for im in ax.get_images() + [c for c in ax.collections if hasattr(c, "get_cmap") and c.get_array() is not None]:
            name = getattr(im.get_cmap(), "name", "")
            if name.replace("_r", "") in RAINBOW_MAPS:
                out.append(f"F5 colormap '{name}' is not perceptually uniform: use viridis/cividis (sequential) "
                           "or a diverging map centred on the reference value")
        cols = set()
        for ln in ax.lines:
            if ln.get_visible():
                cols.add(_hex(mpl.colors.to_rgba(ln.get_color())))
        for c in ax.collections:
            if c.get_visible() and c.get_array() is None:
                for fc in c.get_facecolors()[:50]:
                    if fc[3] > 0:
                        cols.add(_hex(fc))
        for patch in ax.patches:
            if patch.get_visible() and patch.get_facecolor()[3] > 0:
                cols.add(_hex(patch.get_facecolor()))
        accents = {c for c in cols if not _is_grey(mpl.colors.to_rgba(c)) and c not in ("#ffffff",)}
        if len(accents) > max_colors:
            out.append(f"F6 panel uses {len(accents)} accent colours: grey for context plus at most "
                       f"{max_colors} colours with a meaning")
        foreign = sorted(c for c in accents if c not in allowed)
        if foreign and palette:
            out.append(f"F6 colours {foreign} are not in the paper's palette (design brief)")
        box_convention = mpl.rcParams["xtick.top"] and mpl.rcParams["ytick.right"]  # maths/physics box axes
        if ax.name == "rectilinear" and (ax.lines or ax.collections) and not box_convention and \
                ax.spines["top"].get_visible() and ax.spines["right"].get_visible() and ax.axison:
            out.append("F7 full box frame on a data panel: despine(ax) keeps only the axes that carry a scale")
        if ax.axison and ax.name == "rectilinear":
            for axis, name in ((ax.xaxis, "x"), (ax.yaxis, "y")):
                lo, hi = sorted(ax.get_xlim() if name == "x" else ax.get_ylim())
                ticks = [t for t in axis.get_major_ticks() if t.get_visible() and t.label1.get_visible()
                         and t.label1.get_text() and lo <= t.get_loc() <= hi]
                if len(ticks) > max_ticks:
                    out.append(f"F8 {len(ticks)} labelled {name}-ticks: {max_ticks} or fewer "
                               "(MaxNLocator(5))")
                if ticks and not axis.get_label_text().strip() and (ax.lines or ax.collections):
                    out.append(f"F9 {name}-axis has a scale but no label: name the quantity and its unit")
        for title in (ax.get_title(loc) for loc in ("center", "left", "right")):
            t = title.strip()
            labelled = re.match(r"^\(?[A-Za-z]\)?(\s{2}|$)", t)   # panel letter, optional step name
            if t and (not labelled or len(t.split()) > 7):
                out.append(f"F10 panel title {t[:30]!r}: put the message in the caption; a panel carries at "
                           "most its letter and a short step name")
    # F11: a second y (or x) axis drawn on the same panel (twinx / twiny)
    drawn = [ax for ax in fig.axes if ax.get_visible() and ax.axison and ax.name == "rectilinear"
             and (ax.lines or ax.collections or ax.patches)]
    for i in range(len(drawn)):
        for j in range(i + 1, len(drawn)):
            b1, b2 = drawn[i].get_position(), drawn[j].get_position()
            if max(abs(b1.x0 - b2.x0), abs(b1.y0 - b2.y0), abs(b1.x1 - b2.x1), abs(b1.y1 - b2.y1)) < 1e-3:
                out.append("F11 two y-axes on one panel: the reader cannot tell which curve uses which scale "
                           "and the crossing point is arbitrary; draw two aligned panels sharing x")
    # F12: a callout that crosses a data line, with no halo or background box
    from matplotlib.path import Path as _MPath
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        lines = []
        for ln in ax.lines:
            if ln.get_visible() and ln.get_linestyle() not in ("None", "", " ") and len(ln.get_xdata()) > 2:
                xy = ln.get_transform().transform(np.column_stack([ln.get_xdata(), ln.get_ydata()]).astype(float))
                xy = xy[np.all(np.isfinite(xy), axis=1)]
                if len(xy) > 1:
                    lines.append(_MPath(xy))
        if not lines:
            continue
        for t in list(ax.texts) + [c for c in ax.get_children() if isinstance(c, mpl.text.Annotation)]:
            if not t.get_visible() or not t.get_text().strip() or t.get_path_effects() or t.get_bbox_patch():
                continue
            try:
                bb = t.get_window_extent(renderer).shrunk(0.9, 0.7)
            except Exception:
                continue
            if any(path.intersects_bbox(bb, filled=False) for path in lines):
                out.append(f"F12 text {t.get_text()[:25]!r} is drawn across a data line: move it into empty "
                           "space or give it a halo (fs.halo(text))")
    return list(dict.fromkeys(out))   # same finding from two artists counts once
