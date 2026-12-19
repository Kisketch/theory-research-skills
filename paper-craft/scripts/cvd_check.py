#!/usr/bin/env python3
"""Colour-vision-deficiency and greyscale preview for a figure or a palette.

    python cvd_check.py fig1.png                  # writes fig1_cvd.png (original | protan | deutan | tritan | grey)
    python cvd_check.py --palette "#0072B2,#D55E00,#009E73"   # prints the closest pair under each simulation

Simulation: Machado, Oliveira & Fernandes (2009) matrices at severity 1.0,
applied in linear RGB. Distances: CIE76 Delta E in CIELAB. As a rule of thumb,
Delta E < ~10 between two categories means they are hard to tell apart.
"""
import argparse
import itertools
import sys

import numpy as np

MACHADO = {
    "protanopia": np.array([[0.152286, 1.052583, -0.204868],
                            [0.114503, 0.786281, 0.099216],
                            [-0.003882, -0.048116, 1.051998]]),
    "deuteranopia": np.array([[0.367322, 0.860646, -0.227968],
                              [0.280085, 0.672501, 0.047413],
                              [-0.011820, 0.042940, 0.968881]]),
    "tritanopia": np.array([[1.255528, -0.076749, -0.178779],
                            [-0.078411, 0.930809, 0.147602],
                            [0.004733, 0.691367, 0.303900]]),
}


def srgb_to_linear(c):
    c = np.asarray(c, dtype=float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def simulate(rgb, kind):
    """rgb: (..., 3) sRGB in [0, 1]."""
    if kind == "grey":
        lin = srgb_to_linear(rgb)
        y = lin @ np.array([0.2126, 0.7152, 0.0722])
        return linear_to_srgb(np.repeat(y[..., None], 3, axis=-1))
    lin = srgb_to_linear(rgb)
    return linear_to_srgb(lin @ MACHADO[kind].T)


def to_lab(rgb):
    lin = srgb_to_linear(rgb)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def check_palette(colors):
    rgb = np.array([hex_to_rgb(c) for c in colors])
    worst = {}
    for kind in ["normal", "protanopia", "deuteranopia", "tritanopia", "grey"]:
        sim = rgb if kind == "normal" else simulate(rgb, kind)
        lab = to_lab(sim)
        pairs = [(np.linalg.norm(lab[i] - lab[j]), colors[i], colors[j])
                 for i, j in itertools.combinations(range(len(colors)), 2)]
        worst[kind] = min(pairs)
    return worst


def check_image(path, out=None):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=float) / 255
    panels = [arr] + [simulate(arr, k) for k in ("protanopia", "deuteranopia", "tritanopia", "grey")]
    h, w = arr.shape[:2]
    if w > 1.5 * h:   # wide figure: stack the versions vertically
        gap = np.ones((max(4, h // 20), w, 3))
        strip = np.concatenate(sum([[p, gap] for p in panels], [])[:-1], axis=0)
    else:
        gap = np.ones((h, max(4, w // 50), 3))
        strip = np.concatenate(sum([[p, gap] for p in panels], [])[:-1], axis=1)
    out = out or path.rsplit(".", 1)[0] + "_cvd.png"
    Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8)).save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", nargs="?", help="PNG/JPG/TIFF of the figure")
    ap.add_argument("--palette", help="comma-separated hex colours")
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    if not a.image and not a.palette:
        ap.error("give an image or --palette")
    if a.palette:
        cols = [c for c in a.palette.split(",") if c.strip()]
        for kind, (d, c1, c2) in check_palette(cols).items():
            flag = "  <-- hard to distinguish" if d < 10 else ""
            print(f"{kind:13s} closest pair {c1} vs {c2}: dE = {d:5.1f}{flag}")
    if a.image:
        print("wrote", check_image(a.image, a.out), "(original, protanopia, deuteranopia, tritanopia, greyscale)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
