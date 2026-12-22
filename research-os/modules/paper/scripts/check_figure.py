#!/usr/bin/env python3
"""Pre-submission check of an exported figure against a journal's specs.

    python check_figure.py fig1.pdf --journal nature
    python check_figure.py fig1.png --journal cell --dpi 300

PDF: page width/height vs. the journal's column widths and max height;
     fonts embedded (needs `pypdf`: pip install pypdf); raster images inside.
PNG/TIFF/JPG: pixel size and effective dpi at each column width.
Text size and line widths are best checked before export with
figstyle.report(fig).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figstyle import JOURNALS  # noqa: E402

PT_PER_MM = 72 / 25.4


def near(x, targets, tol=1.0):
    return [k for k, v in targets.items() if abs(x - v) <= tol]


def check_pdf(path, j):
    msgs = []
    try:
        from pypdf import PdfReader
    except ImportError:
        return ["pypdf not installed: pip install pypdf (needed for PDF checks)"]
    r = PdfReader(path)
    for n, page in enumerate(r.pages, 1):
        w = float(page.mediabox.width) / PT_PER_MM
        h = float(page.mediabox.height) / PT_PER_MM
        cols = near(w, j.widths_mm)
        msgs.append(f"page {n}: {w:.1f} x {h:.1f} mm -> "
                    + (f"matches {j.name} '{cols[0]}' width" if cols else f"NOT a {j.name} width {j.widths_mm}"))
        if j.max_height_mm and h > j.max_height_mm + 0.5:
            msgs.append(f"  height exceeds {j.max_height_mm} mm")
        fonts, unembedded, images = set(), set(), 0
        res = page.get("/Resources") or {}
        fdict = res.get("/Font") or {}
        for f in fdict.values():
            f = f.get_object()
            name = str(f.get("/BaseFont", "?"))
            fonts.add(name)
            desc = f.get("/FontDescriptor")
            if desc is None and "/DescendantFonts" in f:
                desc = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
            desc = desc.get_object() if desc is not None else {}
            if not any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                if f.get("/Subtype") != "/Type3":
                    unembedded.add(name)
        xobj = res.get("/XObject") or {}
        for x in xobj.values():
            if x.get_object().get("/Subtype") == "/Image":
                images += 1
        msgs.append(f"  fonts: {', '.join(sorted(fonts)) or 'none (text may be outlined)'}")
        if unembedded:
            msgs.append(f"  NOT EMBEDDED: {', '.join(sorted(unembedded))}")
        if any("Type3" in str(fdict.get(k, {}).get_object().get('/Subtype', '')) for k in fdict):
            msgs.append("  Type 3 fonts present: set rcParams['pdf.fonttype'] = 42")
        if images:
            msgs.append(f"  {images} raster image(s) embedded: check their resolution")
    return msgs


def check_raster(path, j, dpi_min):
    from PIL import Image
    im = Image.open(path)
    wpx, hpx = im.size
    msgs = [f"{wpx} x {hpx} px, mode {im.mode}"]
    meta = im.info.get("dpi")
    if meta:
        msgs.append(f"stored dpi {meta[0]:.0f} -> printed width {wpx / meta[0] * 25.4:.1f} mm")
    for col, wmm in j.widths_mm.items():
        eff = wpx / (wmm / 25.4)
        ok = "ok" if eff >= dpi_min else f"LOW (< {dpi_min})"
        msgs.append(f"  at {col} width {wmm} mm: {eff:.0f} dpi {ok}")
    if im.mode == "CMYK":
        msgs.append("  CMYK image: most journals now want RGB")
    return msgs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--journal", default="nature", choices=sorted(JOURNALS))
    ap.add_argument("--dpi", type=int, default=300, help="minimum dpi for raster files (line art: use 1000+)")
    a = ap.parse_args(argv)
    j = JOURNALS[a.journal]
    print(f"{a.file} vs {j.name}  ({j.notes})")
    ext = a.file.lower().rsplit(".", 1)[-1]
    msgs = check_pdf(a.file, j) if ext == "pdf" else check_raster(a.file, j, a.dpi)
    print("\n".join(msgs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
