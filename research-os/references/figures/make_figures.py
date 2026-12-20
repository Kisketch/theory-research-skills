#!/usr/bin/env python3
"""Rebuild the diagrams used in research-os/references/*.md. Run: python make_figures.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
INK, MUTED, ACCENT, STOP, OK = "#1f2933", "#6b7280", "#1d4ed8", "#b91c1c", "#15803d"


def box(ax, x, y, w, h, text, edge=INK, fill="white", bold=False, size=10):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                linewidth=1.4, edgecolor=edge, facecolor=fill))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.3)


def arrow(ax, p, q, text="", color=INK, rad=0.0, tx=0, ty=0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13, linewidth=1.3, color=color,
                                 connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2 + tx, (p[1] + q[1]) / 2 + ty, text, ha="center", va="center", fontsize=9,
                color=color, style="italic")


def continuation_loop():
    fig, ax = plt.subplots(figsize=(8.4, 5.0))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    box(ax, 1.6, 5.1, 2.6, 0.9, "User's request\n→ goal.py set\n(end-state criteria)", bold=True)
    box(ax, 5.0, 5.1, 2.6, 0.9, "Do the next part\n(probe, round, lemma,\nsection, figure)")
    box(ax, 5.0, 3.3, 2.6, 0.9, "Log it\n(rlog.py attempt / close)")
    box(ax, 5.0, 1.5, 2.6, 0.9, "goal.py check-stop", bold=True)
    box(ax, 8.6, 1.5, 2.2, 0.9, "Goal met\n→ goal.py done\n→ report", edge=OK, fill="#ecfdf5")
    box(ax, 1.6, 1.5, 2.6, 1.0, "Valid pause only:\nneeds-human · blocked ·\nbudget · external-wait ·\nsession-limit",
        edge=MUTED, fill="#f9fafb", size=9)
    box(ax, 8.6, 4.1, 2.4, 1.3, "NOT a reason to stop:\n\"I formalized it\"\n\"here is a plan\"\n\"Lemma 1 is done\"\n\"shall I continue?\"",
        edge=STOP, fill="#fef2f2", size=9)
    arrow(ax, (2.9, 5.1), (3.7, 5.1))
    arrow(ax, (5.0, 4.65), (5.0, 3.75))
    arrow(ax, (5.0, 2.85), (5.0, 1.95))
    arrow(ax, (6.3, 1.5), (7.5, 1.5), "all criteria\npass", OK, ty=0.42)
    arrow(ax, (3.7, 1.5), (2.9, 1.5), "only\nthese", MUTED, ty=0.42)
    arrow(ax, (3.8, 1.8), (3.8, 4.8), "unmet: continue\nin the same turn", ACCENT, rad=-0.35, tx=-0.95)
    fig.tight_layout()
    fig.savefig(HERE / "continuation-loop.png", dpi=160)
    plt.close(fig)


def synthesis_loop():
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.6); ax.axis("off")
    # left: provers produce instances
    for i, (y, t) in enumerate([(4.6, "C003  n = 3"), (3.8, "C007  n = 4"), (3.0, "C012  n = 5")]):
        box(ax, 1.4, y, 2.2, 0.55, t, size=9)
    ax.text(1.4, 5.3, "Provers: one instance at a time", ha="center", fontsize=9, color=MUTED)
    box(ax, 1.4, 1.6, 2.2, 0.9, "same method run\nin S02, S04, S05", edge=STOP, fill="#fef2f2", size=9)
    # middle: synthesizer
    box(ax, 5.0, 3.8, 2.6, 1.3, "Synthesizer\n(methodology team)\nreads every result", bold=True, edge=ACCENT,
        fill="#eff6ff")
    box(ax, 5.0, 1.6, 2.6, 0.9, "generalize.py candidates\nfamilies + repeated methods", size=9)
    # right: outputs
    box(ax, 8.6, 4.4, 2.4, 0.95, "C020  for all n ≥ 3\n--generalizes C003,C007,C012", edge=OK, fill="#ecfdf5", size=8.5)
    box(ax, 8.6, 3.0, 2.4, 0.8, "counterexample search\nat n = 2, n = 6, ...", size=8.5)
    box(ax, 8.6, 1.6, 2.4, 0.9, "one method / tool,\ncited instead of redone", edge=OK, fill="#ecfdf5", size=8.5)
    for y in (4.6, 3.8, 3.0):
        arrow(ax, (2.5, y), (3.7, 3.8), color=MUTED)
    arrow(ax, (2.5, 1.6), (3.7, 1.6), color=MUTED)
    arrow(ax, (5.0, 2.05), (5.0, 3.15), color=MUTED)
    arrow(ax, (6.3, 4.0), (7.4, 4.4), color=OK)
    arrow(ax, (6.3, 3.6), (7.4, 3.0), color=INK)
    arrow(ax, (6.3, 1.6), (7.4, 1.6), color=OK)
    arrow(ax, (8.6, 3.92), (8.6, 3.4), color=INK)
    ax.text(5.0, 0.45, "The general claim goes through the same gate as any claim. Once verified, each instance "
            "becomes a one-line corollary.", ha="center", fontsize=8.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(HERE / "synthesis-loop.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    continuation_loop()
    synthesis_loop()
    print("wrote", HERE / "continuation-loop.png", HERE / "synthesis-loop.png")
