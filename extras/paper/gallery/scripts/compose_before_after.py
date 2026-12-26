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


def trim(im, pad=24):
    """Cut the white margin around the content (a PDF page is mostly margin), keep a small pad."""
    from PIL import ImageChops
    bg = Image.new("RGB", im.size, "white")
    box = ImageChops.difference(im, bg).getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def main(a, b, out):
    A, B = trim(load(a)), trim(load(b))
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
