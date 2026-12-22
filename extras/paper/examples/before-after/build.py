"""Build the before/after sample and print the checker numbers for both versions.

    python build.py            # figures, both PDFs, page images, checks
    python build.py --checks   # checks only (PDFs must exist)

Needs TeX Live (latexmk, pdflatex), poppler (pdftoppm), Pillow and PyMuPDF. The page images go to
paper-craft/gallery/images/before-after-{before,after}.png.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MOD = os.path.join(ROOT, "research-os", "modules")
GALLERY = os.path.join(ROOT, "extras", "paper", "gallery", "images")
VERSIONS = ("before", "after")


def run(cmd, cwd=None, check=True):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True)


def build():
    subprocess.run([sys.executable, os.path.join(HERE, "make_figures.py")], check=True)
    for v in VERSIONS:
        d = os.path.join(HERE, v)
        run(["latexmk", "-pdf", "-interaction=nonstopmode", "-quiet", f"{v}.tex"], cwd=d)
        run(["latexmk", "-c", "-quiet", f"{v}.tex"], cwd=d, check=False)
        pages_png(os.path.join(d, f"{v}.pdf"), os.path.join(GALLERY, f"before-after-{v}.png"))


def pages_png(pdf, out, dpi=60):
    """All pages side by side on one white strip, with a thin grey border around each page."""
    from PIL import Image, ImageOps
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", pdf, os.path.join(tmp, "p")], check=True)
        pages = [ImageOps.expand(Image.open(p).convert("RGB"), border=1, fill=(190, 190, 190))
                 for p in sorted(glob.glob(os.path.join(tmp, "p-*.png")))]
        gap = 12
        w = sum(p.width for p in pages) + gap * (len(pages) + 1)
        h = max(p.height for p in pages) + 2 * gap
        strip = Image.new("RGB", (w, h), "white")
        x = gap
        for p in pages:
            strip.paste(p, (x, gap))
            x += p.width + gap
        os.makedirs(os.path.dirname(out), exist_ok=True)
        strip.save(out, optimize=True)
        print("wrote", os.path.relpath(out, ROOT))
    finally:
        shutil.rmtree(tmp)


def checks():
    brief = os.path.join(HERE, "design.toml")
    for v in VERSIONS:
        d = os.path.join(HERE, v)
        tex, pdf = os.path.join(d, f"{v}.tex"), os.path.join(d, f"{v}.pdf")
        figs = sorted(glob.glob(os.path.join(d, "fig-*.pdf")))
        print(f"\n=== {v}")
        for cmd in ([sys.executable, os.path.join(MOD, "latex", "scripts", "proselint.py"), "--stats", tex],
                    [sys.executable, os.path.join(MOD, "latex", "scripts", "texlint.py"), "--layout", tex],
                    [sys.executable, os.path.join(MOD, "paper", "scripts", "design_audit.py"),
                     "--brief", brief, "--paper", pdf, "--tex", tex, "--figures", *figs]):
            r = subprocess.run(cmd, text=True, capture_output=True)
            print(r.stdout.rstrip())


if __name__ == "__main__":
    if "--checks" not in sys.argv:
        build()
    checks()
