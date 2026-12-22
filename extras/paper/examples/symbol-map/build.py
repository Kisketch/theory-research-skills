"""Build the symbol-map sample and print the checker counts for both versions.

    python build.py            # figure, both PDFs, page images, checks
    python build.py --checks   # checks only (PDFs must exist)

Needs TeX Live (latexmk, pdflatex), poppler (pdftoppm), Pillow and PyMuPDF. Page images go to
paper-craft/gallery/images/symbol-map-{before,after}.png.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SCRIPTS = os.path.join(ROOT, "research-os", "modules", "paper", "scripts")
sys.path.insert(0, os.path.join(HERE, "..", "before-after"))
from build import pages_png  # noqa: E402  (same page-strip helper as the before/after sample)

VERSIONS = ("before", "after")


def build():
    subprocess.run([sys.executable, os.path.join(HERE, "make_figures.py")], check=True)
    subprocess.run([sys.executable, os.path.join(SCRIPTS, "symbol_map.py"), "table", "spec.toml", "-o",
                    "notation.tex"], cwd=HERE, check=True)
    for v in VERSIONS:
        subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-quiet", f"{v}.tex"], cwd=HERE,
                       check=True, capture_output=True, text=True)
        subprocess.run(["latexmk", "-c", "-quiet", f"{v}.tex"], cwd=HERE, capture_output=True, text=True)
        pages_png(os.path.join(HERE, f"{v}.pdf"),
                  os.path.join(ROOT, "extras", "paper", "gallery", "images", f"symbol-map-{v}.png"))


def checks():
    for v in VERSIONS:
        for cmd in ([sys.executable, os.path.join(SCRIPTS, "intro_audit.py"), f"{v}.tex",
                     "--practical"],
                    [sys.executable, os.path.join(SCRIPTS, "pdf_audit.py"), "check", f"{v}.pdf"]):
            r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
            print(f"{v}: {os.path.basename(cmd[1])}: {r.stdout.strip().splitlines()[-1]}")
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "symbol_map.py"), "check", "spec.toml", f"{v}.tex"],
                           cwd=HERE, capture_output=True, text=True)
        print(f"{v}: symbol_map.py check: {r.stdout.strip().splitlines()[-1]}")


if __name__ == "__main__":
    if "--checks" not in sys.argv:
        build()
    checks()
