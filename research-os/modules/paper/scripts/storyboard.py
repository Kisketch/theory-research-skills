"""storyboard.py: step-by-step derivation figures ("storyboards") on top of figstyle.

A derivation figure shows one argument as a row (or grid) of panels: each panel is one step,
drawn on the same concrete instance, with the same coordinates and colours, and an arrow between
consecutive panels that names the operation. Rules for when and how:
../references/figures/explanatory-figures.md.

    import sys; sys.path.insert(0, "<skill_dir>/scripts")
    import figstyle as fs, storyboard as sb
    fs.use_journal("math")
    fig, axes = sb.new_storyboard(["Bars of height 1/k", "Gaps between bars and 1/x",
                                   "Slide gaps into [0,1]", "Partial sums converge"],
                                  column="wide", height_mm=58)
    ...                                    # draw each step in axes[i]
    sb.connect(fig, axes, ["shade", "translate", "sum"])   # labelled arrows between panels
    sb.callout(axes[1], (2.5, 0.42), "area = 1/k - ln(1 + 1/k)", (3.6, 0.8))
    print(sb.caption_skeleton(["...", "...", "...", "..."]))   # one sentence per panel
    fs.save(fig, "fig_derivation")

Functions
    new_storyboard(titles, column, nrows, height_mm, sharex, sharey)  -> fig, axes (flat list)
    connect(fig, axes, labels)             arrows between consecutive panels, labelled by operation
    callout(ax, xy, text, xytext)          annotation with a thin leader line, figure font sizes
    mark(ax, x, y, label)                  a labelled point (the label uses the symbol from the text)
    caption_skeleton(steps, takeaway)      caption text: takeaway sentence + one sentence per panel
"""
from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

import figstyle as fs


def new_storyboard(titles, column: str = "double", nrows: int = 1, height_mm: float | None = None,
                   sharex: bool = False, sharey: bool = False, label: bool = True, wspace: float = 0.2):
    """One panel per step. Titles read 'a  Step title' (journal panel-label style).

    Keep the same axis limits in panels that show the same object (sharex/sharey or set them
    yourself): the reader compares panels, and a changed scale reads as a changed object.
    """
    n = len(titles)
    ncols = int(np.ceil(n / nrows))
    fig, axes = fs.new_figure(column, nrows=nrows, ncols=ncols, height_mm=height_mm,
                              sharex=sharex, sharey=sharey, layout="constrained")
    eng = fig.get_layout_engine()
    if eng is not None and hasattr(eng, "set"):
        eng.set(wspace=wspace)            # room between panels for the step arrows of connect()
    axes = list(np.ravel(axes))
    for ax in axes[n:]:
        ax.set_visible(False)
    axes = axes[:n]
    if label:
        j = fs.current()
        letters = "abcdefghijklmnopqrstuvwxyz"
        labs = []
        for i, t in enumerate(titles):
            l = letters[i].upper() if j.label_upper else letters[i]
            labs.append(j.label_fmt.format(l) + "  " + t)
        fs.label_panels(fig, axes, labels=labs)
    return fig, axes


def connect(fig, axes, labels, color: str = fs.GREY_DARK, fontsize: float | None = None):
    """Draw an arrow from each panel to the next (same row only) and write the operation on it.

    labels[i] names what turns panel i into panel i+1 ("translate", "sum over k", "apply (2.3)").
    Use verbs or equation numbers from the text, never decoration. None means no arrow.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()
    fs_ = fontsize or max(fs.current().min_pt, 6)
    for i, lab in enumerate(labels):
        if i + 1 >= len(axes):
            break
        if lab is None:
            continue
        a, b = axes[i].get_position(), axes[i + 1].get_position()
        if abs(a.y0 - b.y0) > 1e-3:          # next panel is on a new row: no arrow
            continue
        y = a.y0 + 0.5 * a.height
        tb = axes[i + 1].get_tightbbox(renderer).transformed(inv)   # includes the next panel's tick labels
        x0, x1 = a.x1 + 0.006, min(b.x0, tb.x0) - 0.006
        if x1 - x0 < 0.01:                    # no room between panels
            x0, x1 = a.x1 - 0.02, b.x0 + 0.02
        arr = FancyArrowPatch((x0, y), (x1, y), transform=fig.transFigure, arrowstyle="-|>",
                              mutation_scale=7, lw=0.8, color=color, zorder=10)
        fig.patches.append(arr)
        if lab:
            fig.text(0.5 * (x0 + x1), y + 0.02, lab, ha="center", va="bottom", fontsize=fs_,
                     color=color, rotation=90 if x1 - x0 < 0.03 else 0)


def callout(ax, xy, text, xytext, color: str = fs.INK, fontsize: float | None = None, **kw):
    """Annotation with a thin leader line from the text to the point it explains."""
    size = fontsize or max(fs.current().min_pt, 6)
    return ax.annotate(text, xy=xy, xytext=xytext, fontsize=size, color=color,
                       arrowprops=dict(arrowstyle="-", lw=0.5, color=color, shrinkA=1, shrinkB=1),
                       **kw)


def mark(ax, x, y, label, color: str = fs.INK, offset=(3, 3), size: float = 9):
    """A point with its name. Use the exact symbol the text uses ($p_k$, not 'point')."""
    ax.plot([x], [y], "o", ms=size ** 0.5 * 1.3, color=color, zorder=5)
    ax.annotate(label, (x, y), xytext=offset, textcoords="offset points",
                fontsize=max(fs.current().min_pt, 6), color=color)


def caption_skeleton(steps, takeaway: str = "<One sentence: what the figure shows and why it matters.>") -> str:
    """Caption text with one sentence per panel, in the journal's panel-label style.

    Fill every <...>: say what is drawn, what changed from the previous panel, what to notice,
    and define every symbol, colour and line style. See explanatory-figures.md, section 5.
    """
    j = fs.current()
    letters = "abcdefghijklmnopqrstuvwxyz"
    parts = [takeaway]
    for i, s in enumerate(steps):
        l = letters[i].upper() if j.label_upper else letters[i]
        parts.append(f"{j.label_fmt.format(l)} {s}")
    parts.append("<Define every symbol, colour and line style not defined above; say which "
                 "features are special to this instance and which hold in general.>")
    return " ".join(parts)
