"""Build the emphasis sample: both PDFs, a side-by-side page image, and the D11 / A18 counts.

    python build.py        # needs TeX Live (pdflatex), PyMuPDF and Pillow

loud.tex and quiet.tex hold the same words. loud.tex is set the way an unguided model sometimes sets a
page (paragraphs on coloured backgrounds, "Key insight" and "Takeaway" boxes, coloured sentences);
quiet.tex keeps the body black on white and frames only the theorem in light grey
(research-os/modules/paper/references/design/paper-design.md section 7b).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SCRIPTS = os.path.join(ROOT, "research-os", "modules", "paper", "scripts")
GALLERY = os.path.join(ROOT, "extras", "paper", "gallery", "scripts")


def main():
    for v in ("loud", "quiet"):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{v}.tex"], cwd=HERE,
                       check=True, capture_output=True)
        for ext in (".aux", ".log"):
            p = os.path.join(HERE, v + ext)
            if os.path.exists(p):
                os.remove(p)
    subprocess.run([sys.executable, os.path.join(GALLERY, "compose_before_after.py"), os.path.join(HERE, "loud.pdf"),
                    os.path.join(HERE, "quiet.pdf"),
                    os.path.join(ROOT, "extras", "paper", "gallery", "images", "emphasis-before-after.png")], check=True)
    for v in ("loud", "quiet"):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "design_audit.py"), "--tex", f"{v}.tex", "--paper",
                            f"{v}.pdf", "--summary"], cwd=HERE, capture_output=True, text=True)
        print(v, r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    main()
