#!/usr/bin/env python3
"""Draw the gallery images of the venue module from data/corpus.json and the specimens.

    python extras/venue/make_gallery.py       # writes extras/venue/gallery/*.png

Images (all drawn here, none copied from any paper):
  corpus-anatomy.png       which parts each corpus paper's introduction has, by family
  abstract-length.png      abstract words against sentences, by family
  theorem-position.png     the paragraph of the introduction where the main theorem is first displayed
  page-one-blueprints.png  wireframes of a typical first page in each family
  specimen-first-pages.png the first pages of extras/venue/examples/ekr/{before,journal,conference}.pdf with notes
                           (needs the PDFs: run extras/venue/examples/ekr/build.py first)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "research-os" / "modules" / "venue"   # the venue module
OUT = HERE / "gallery"
CORPUS = json.loads((ROOT / "data" / "corpus.json").read_text(encoding="utf-8"))
FAM = {"math-journal": ("Math journals", "#1d4ed8"), "tcs-conference": ("TCS conferences", "#b45309"),
       "ml-conference": ("ML conferences", "#15803d")}
INK, MUTED = "#1f2933", "#6b7280"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False})


def short(p):
    au = [x.strip().split()[-1] for x in p["authors"].replace(" et al.", "").split(",")]
    who = "-".join(au) if len(au) <= 2 and "et al" not in p["authors"] else f"{au[0]} et al."
    return f"{who} {p['year']}"


def anatomy():
    cols = [("history", "History"), ("results", "Result\nstated"), ("overview", "Idea\noverview"),
            ("prior_comparison", "Compared\nwith prior"), ("organization", "Organi-\nzation"),
            ("open_problems", "Open\nproblems"), ("tos", "Overview\nsection"), ("fig", "Figures")]
    papers = [p for f in FAM for p in CORPUS["papers"] if p["family"] == f]
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    for r, p in enumerate(papers):
        y = len(papers) - 1 - r
        for c, (key, _) in enumerate(cols):
            v = (p["technical_overview_section"] if key == "tos" else
                 (None if p["figures"] is None else p["figures"] > 0) if key == "fig" else p["intro"][key])
            color = FAM[p["family"]][1]
            if v is None:
                ax.text(c, y, "?", ha="center", va="center", color=MUTED)
            elif v:
                ax.plot(c, y, "o", ms=11, color=color)
            else:
                ax.plot(c, y, "o", ms=11, mfc="white", mec="#d1d5db")
        ax.text(-0.6, y, short(p), ha="right", va="center", fontsize=8.5)
    ax.set_xlim(-0.6, len(cols) - 0.5)
    ax.set_ylim(-0.7, len(papers) - 0.3)
    ax.set_xticks(range(len(cols)), [c[1] for c in cols], fontsize=7.8)
    ax.xaxis.tick_top()
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    y0 = len(papers)
    for f, (name, color) in FAM.items():
        n = sum(1 for p in papers if p["family"] == f)
        ax.text(len(cols) - 0.3, y0 - n / 2 - 0.5, name, rotation=270, va="center", ha="left", color=color,
                fontsize=9, fontweight="bold")
        y0 -= n
        if y0 > 0:
            ax.axhline(y0 - 0.5, color="#e5e7eb", lw=0.8)
    fig.text(0.01, 0.01, "Filled: the introduction has it (last two columns: the paper has it). Open: it does not. ?: not visible. "
             "Source: data/corpus.json (13 papers, read December 2026).", fontsize=7.5, color=MUTED)
    fig.subplots_adjust(left=0.2, right=0.95, top=0.84, bottom=0.06)
    fig.savefig(OUT / "corpus-anatomy.png", dpi=170)
    plt.close(fig)


OFFSETS = {"huang2019": (-7, 2), "kelleymeka2023": (-7, 4), "maynard2015": (7, -2), "parkpham2024": (-7, 3),
           "greenelobb2021": (7, -6), "chen2022": (-7, 2), "ho2020": (7, -6), "cgms2026": (7, -4)}


def abstract_length():
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    for p in CORPUS["papers"]:
        name, color = FAM[p["family"]]
        ax.plot(p["abstract_sentences"], p["abstract_words"], "o", ms=7, color=color, alpha=0.9)
        dx, dy = OFFSETS.get(p["key"], (6, -2))
        ax.annotate(short(p), (p["abstract_sentences"], p["abstract_words"]), xytext=(dx, dy),
                    textcoords="offset points", fontsize=7, color=INK, ha="right" if dx < 0 else "left")
    ax.axhline(200, color=MUTED, lw=0.8, ls=(0, (4, 3)))
    ax.text(11.3, 205, "Annals guideline: about 200 words or less", fontsize=7, color=MUTED, ha="right")
    ax.set_xlabel("sentences in the abstract")
    ax.set_ylabel("words in the abstract")
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 270)
    for f, (name, color) in FAM.items():
        ax.plot([], [], "o", color=color, label=name)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_title("Math abstracts state the result in 1 to 4 sentences;\nconference abstracts add method and "
                 "numbers", fontsize=9.5, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "abstract-length.png", dpi=170)
    plt.close(fig)


def theorem_position():
    fig, ax = plt.subplots(figsize=(6.2, 2.6))
    ps = [p for p in CORPUS["papers"] if p["family"] != "ml-conference"]
    for i, p in enumerate(sorted(ps, key=lambda p: (p["main_result_para"] or 0))):
        x = p["main_result_para"]
        color = FAM[p["family"]][1]
        if x is None:
            ax.text(0.1, i, f"{short(p)}: the bound is stated inline in paragraph 7, not displayed",
                    va="center", fontsize=7.5, color=color)
            continue
        ax.barh(i, x, color=color, alpha=0.85, height=0.6)
        ax.text(x + 0.1, i, short(p), va="center", fontsize=7.5)
    ax.axvline(3.5, color="#d1d5db", lw=0.8, ls=(0, (4, 3)), zorder=0)
    ax.set_ylim(-0.7, len(ps) - 0.4)
    ax.set_yticks([])
    ax.set_xlim(0, 8)
    ax.set_xticks(range(1, 8))
    ax.set_xlabel("paragraph of the introduction where the main theorem is first displayed")
    shown = [p["main_result_para"] for p in ps if p["main_result_para"]]
    ax.set_title(f"{sum(1 for x in shown if x <= 3)} of the {len(shown)} math and TCS papers that display their "
                 "main theorem do it by paragraph 3", fontsize=9.5, loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "theorem-position.png", dpi=170)
    plt.close(fig)


def block(ax, x, y, w, h, label, color="#e5e7eb", text_color=INK, size=7.5, edge=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", lw=0.8,
                                facecolor=color, edgecolor=edge or color))
    if label:
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=size, color=text_color,
                linespacing=1.2)


def lines(ax, x, y, w, n, gap=0.022, color="#d1d5db"):
    for i in range(n):
        ax.plot([x, x + w * (0.97 if i < n - 1 else 0.6)], [y - i * gap] * 2, color=color, lw=2.2,
                solid_capstyle="round")


def blueprints():
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 4.9))
    titles = ["Math journal (Annals, JAMS)", "TCS conference (STOC, FOCS)", "ML conference (NeurIPS)"]
    for ax, t, (f, (_, color)) in zip(axes, titles, FAM.items()):
        ax.set_xlim(0, 1); ax.set_ylim(0, 1.32); ax.axis("off"); ax.set_aspect("equal")
        ax.add_patch(Rectangle((0.02, 0.02), 0.96, 1.26, facecolor="white", edgecolor="#9ca3af", lw=1))
        ax.set_title(t, fontsize=9.5, color=color, fontweight="bold")
    # math journal
    ax = axes[0]; c = FAM["math-journal"][1]
    block(ax, 0.2, 1.18, 0.6, 0.04, "Title", "#f3f4f6")
    block(ax, 0.14, 1.02, 0.72, 0.12, "Abstract: 1-4 sentences,\nthe result first", "#dbeafe", edge=c)
    block(ax, 0.08, 0.9, 0.84, 0.08, "1 paragraph: the question\nand its history", "#f3f4f6")
    block(ax, 0.08, 0.72, 0.84, 0.15, "Theorem 1.1 (displayed)\nby paragraph 2-3", "#bfdbfe", edge=c, size=8)
    lines(ax, 0.08, 0.66, 0.84, 5)
    block(ax, 0.08, 0.36, 0.84, 0.15, "Then: sharpness, credit by name,\nthe idea in a sentence; for long\n"
          "papers an overview and roadmap", "#f3f4f6")
    lines(ax, 0.08, 0.3, 0.84, 6)
    # TCS
    ax = axes[1]; c = FAM["tcs-conference"][1]
    block(ax, 0.2, 1.18, 0.6, 0.04, "Title", "#f3f4f6")
    block(ax, 0.1, 0.98, 0.8, 0.16, "Abstract: 3-8 sentences:\nresult, previous bound,\nkey technique", "#fef3c7", edge=c)
    block(ax, 0.08, 0.89, 0.84, 0.06, "1 Introduction: the problem", "#f3f4f6")
    block(ax, 0.08, 0.75, 0.84, 0.11, "Theorem 1.1 by paragraph 2-3", "#fde68a", edge=c, size=8)
    block(ax, 0.08, 0.62, 0.84, 0.1, "History of bounds, with numbers", "#f3f4f6")
    block(ax, 0.08, 0.44, 0.84, 0.15, "1.x Technical overview\n(or Section 2): the key idea\nin the first 12 pages",
          "#fde68a", edge=c)
    block(ax, 0.08, 0.35, 0.84, 0.06, "1.y Organization", "#f3f4f6")
    lines(ax, 0.08, 0.29, 0.84, 6)
    # ML
    ax = axes[2]; c = FAM["ml-conference"][1]
    block(ax, 0.2, 1.18, 0.6, 0.04, "Title", "#f3f4f6")
    block(ax, 0.1, 0.96, 0.8, 0.18, "Abstract: 5-10 sentences,\nwith benchmark numbers", "#dcfce7", edge=c)
    block(ax, 0.08, 0.7, 0.84, 0.22, "A figure of the method or the\nresults by page 3 (2 of 3 papers)", "#bbf7d0", edge=c,
          size=8)
    block(ax, 0.08, 0.5, 0.84, 0.16, "Introduction: problem, gap,\nidea, contributions list", "#f3f4f6")
    lines(ax, 0.08, 0.44, 0.84, 4)
    block(ax, 0.08, 0.1, 0.84, 0.22, "Comparison table / ablations\n(main text: 9 pages)", "#dcfce7", edge=c)
    fig.text(0.5, 0.01, "Schematic first pages drawn from the patterns in data/corpus.json; not copies of any paper.",
             ha="center", fontsize=7.5, color=MUTED)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.04, wspace=0.05)
    fig.savefig(OUT / "page-one-blueprints.png", dpi=170)
    plt.close(fig)


def specimens():
    ex = HERE / "examples" / "ekr"
    pdfs = [ex / f"{n}.pdf" for n in ("before", "journal", "conference")]
    if not all(p.exists() for p in pdfs):
        print("specimen PDFs missing: run extras/venue/examples/ekr/build.py first")
        return
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    import numpy as np
    imgs = []
    for p in pdfs:
        pix = fitz.open(p)[0].get_pixmap(dpi=110)
        imgs.append(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[..., :3])
    notes = [("Before: 9 checks flagged", "#b91c1c",
              ["opens with 'we study'", "8-sentence abstract that cites", "theorem in paragraph 7",
               "'Main Results', 'Lemmas', 'Proofs'", "separate counters", "figure never referred to"]),
             ("Journal house style: 0 flagged", FAM["math-journal"][1],
              ["2-sentence abstract, result first", "theorem in paragraph 2", "credit by name, then the idea",
               "2 sections for a 2-page paper", "figure where the argument is"]),
             ("Conference house style: 0 flagged", FAM["tcs-conference"][1],
              ["abstract: result, then the two steps", "theorem in paragraph 2", "technical overview, numbered",
               "organization paragraph", "preliminaries before the proof"])]
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 5.6))
    for ax, im, (title, color, bullets) in zip(axes, imgs, notes):
        H, W = im.shape[:2]
        ax.imshow(im[int(H * 0.08):int(H * 0.6), int(W * 0.1):int(W * 0.9)], interpolation="lanczos")
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(color); s.set_linewidth(2)
        ax.set_title(title, fontsize=10, color=color, fontweight="bold")
        ax.text(0.0, -0.03, "\n".join("• " + b for b in bullets), transform=ax.transAxes, va="top", fontsize=8.3,
                color=INK, linespacing=1.45)
    fig.text(0.5, 0.005, "Same theorem (Erdos-Ko-Rado, Katona's proof), three layouts. Upper half of page 1 of "
             "examples/ekr/*.pdf; checks by scripts/style_match.py.", ha="center", fontsize=8, color=MUTED)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.94, bottom=0.25, wspace=0.06)
    fig.savefig(OUT / "specimen-first-pages.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    anatomy(); abstract_length(); theorem_position(); blueprints(); specimens()
    print("gallery written to", OUT)
