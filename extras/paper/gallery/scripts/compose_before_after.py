"""Put two figures (PDF or PNG) side by side with 'before' and 'after' over them.

    python compose_before_after.py old.pdf new.pdf ../images/style-before-after.png

style-before-after.png was made from extras/paper/examples/symbol-map/fig-symbols.pdf at commit 44b7903
(square-ish boxes, straight diagonal arrows into corners) and the same file after the soft style
(references/figures/aesthetic-principles.md section 16).
"""
import sys
from PIL import Image, ImageDraw, ImageFont


def load(path, dpi=200):
    if path.lower().endswith(".pdf"):
        import pymupdf
        pix = pymupdf.open(path)[0].get_pixmap(dpi=dpi)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return Image.open(path).convert("RGB")


def main(a, b, out):
    A, B = load(a), load(b)
    h = max(A.height, B.height)
    pad, top = 40, 70
    canvas = Image.new("RGB", (A.width + B.width + 3 * pad, h + top + pad), "white")
    canvas.paste(A, (pad, top))
    canvas.paste(B, (2 * pad + A.width, top))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    d.text((pad, 18), "before", fill="#777777", font=font)
    d.text((2 * pad + A.width, 18), "after", fill="#222222", font=font)
    x = pad + A.width + pad // 2
    d.line([(x, top), (x, top + h)], fill="#DDDDDD", width=2)
    canvas.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
