"""Shared setup for the gallery scripts: puts ../../scripts on sys.path and
gives every script the same output folder and random seed."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
OUT = os.path.abspath(os.path.join(HERE, "..", "images"))
os.makedirs(OUT, exist_ok=True)

import numpy as np  # noqa: E402

RNG = np.random.default_rng(20261216)


def out(stem):
    """Path stem inside gallery/images (save() adds the extension)."""
    return stem, OUT
