"""API example: how many papers per year mention a topic (OpenAlex), drawn as a clean trend figure.

    python ex03_literature_trend.py "matrix multiplication tensor rank" 2000 2026

NOT RUN when this skill was built: the build machine had no access to api.openalex.org.
The code follows the OpenAlex documentation (group_by=publication_year); if the API has
changed, adjust `openalex_works` in scripts/fetch.py. Responses are cached in .cache/ and every
request is logged to gallery/ex03_provenance.json for the Methods / Data availability section.

Optional: export PAPER_DATA_CONTACT=you@example.org to join OpenAlex's "polite pool".
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "scripts"), os.path.join(HERE, "..", "..", "paper-craft", "scripts")]
import numpy as np
import figstyle as fs
from fetch import openalex_works, PROV

query = sys.argv[1] if len(sys.argv) > 1 else "tensor rank"
y0, y1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (2000, 2025)

groups = openalex_works(query, group_by="publication_year")
counts = {int(g["key"]): int(g["count"]) for g in groups if str(g["key"]).isdigit()}
years = np.arange(y0, y1 + 1)
n = np.array([counts.get(int(y), 0) for y in years])

fs.use_journal("nature")
fig, ax = fs.new_figure("single", height_mm=55)
ax.bar(years, n, width=0.8, color=fs.GREY_LIGHT, edgecolor="none")
peak = years[n.argmax()]
ax.bar([peak], [n.max()], width=0.8, color=fs.EDITORIAL[1])          # one accent: the peak year
ax.text(peak, n.max() * 1.03, f"{n.max():,}", ha="center", fontsize=6.5, color=fs.EDITORIAL[1])
ax.set_xlabel("Publication year"); ax.set_ylabel("Works per year")
ax.set_title(f'OpenAlex works matching "{query}"', fontsize=7, loc="left", color=fs.GREY_DARK)
fs.despine(ax)
fs.save(fig, "ex03_literature_trend", formats=("png", "pdf"), dpi=300,
        outdir=os.path.join(HERE, "..", "gallery"))
PROV.write(os.path.join(HERE, "..", "gallery", "ex03_provenance.json"))
print("note: the last year is incomplete; say so in the caption.")
