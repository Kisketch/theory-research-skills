#!/usr/bin/env python3
"""Plant one known error in a copy of a LaTeX submission, to test whether the panel catches it.

    seed.py plant SUBMISSION OUT_COPY --key KEY.json [--seed N] [--kind flip|constant|any]
    seed.py reveal KEY.json

The copy gets one change inside a theorem, lemma, proposition or corollary statement, or in a displayed
equation of a proof: an inequality reversed (<= to >=, < to >, \\le to \\ge ...) or an integer constant
changed by one. The key (what changed, where, and the sha256 of the changed file) is written OUTSIDE the
copy: keep it away from the reviewers. Run the panel on the copy, then `calibrate.py` with the key.

A seeded error is a test of the reviewers, never a change to the real submission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

ENVS = r"(theorem|lemma|proposition|corollary|claim|conjecture)"
FLIPS = [(r"\\leq?\b", r"\\ge"), (r"\\geq?\b", r"\\le"), (r"(?<![<\\])<(?![=<])", ">"), (r"(?<![>\\])>(?![=>])", "<")]


def sites(text: str):
    """(start, end, label) spans where a change is meaningful."""
    out = []
    for m in re.finditer(r"\\begin\{" + ENVS + r"\*?\}(.*?)\\end\{\1\*?\}", text, re.S):
        out.append((m.start(2), m.end(2), m.group(1)))
    for m in re.finditer(r"\\begin\{proof\}(.*?)\\end\{proof\}", text, re.S):
        for e in re.finditer(r"\\\[(.*?)\\\]|\\begin\{(equation|align)\*?\}(.*?)\\end\{\2\*?\}", m.group(1), re.S):
            out.append((m.start(1) + e.start(), m.start(1) + e.end(), "proof equation"))
    return out


def candidates(text: str, kind: str):
    cands = []
    for s, e, label in sites(text):
        seg = text[s:e]
        # only inside math: $...$, \(...\), display
        math_spans = [(mm.start(), mm.end()) for mm in re.finditer(r"\$[^$]+\$|\\\(.*?\\\)|\\\[.*?\\\]", seg, re.S)]
        if label == "proof equation":
            math_spans = [(0, len(seg))]
        for ms, me in math_spans:
            sub = seg[ms:me]
            if kind in ("flip", "any"):
                for pat, rep in FLIPS:
                    for m in re.finditer(pat, sub):
                        cands.append((s + ms + m.start(), s + ms + m.end(), rep.replace("\\\\", "\\"), "flip", label))
            if kind in ("constant", "any"):
                for m in re.finditer(r"(?<![\w.\\^_{])(\d+)(?![\w.])", sub):
                    n = int(m.group(1))
                    if n > 1000:
                        continue
                    cands.append((s + ms + m.start(), s + ms + m.end(), str(n + 1), "constant", label))
    return cands


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def cmd_plant(a) -> None:
    src, dst = Path(a.submission).resolve(), Path(a.out).resolve()
    key = Path(a.key).resolve()
    if dst.exists():
        sys.exit(f"seed: {dst} exists")
    if dst == key.parent or dst in key.parents:
        sys.exit("seed: put the key outside the copy")
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "referee"))
    rng = random.Random(a.seed)
    texs = sorted(dst.rglob("*.tex"))
    pool = []
    for p in texs:
        t = p.read_text(encoding="utf-8")
        pool += [(p, c) for c in candidates(t, a.kind)]
    if not pool:
        shutil.rmtree(dst)
        sys.exit("seed: no theorem statement or proof equation with an inequality or small constant found")
    p, (s, e, rep, how, label) = rng.choice(pool)
    t = p.read_text(encoding="utf-8")
    before = t[s:e]
    t2 = t[:s] + rep + t[e:]
    p.write_text(t2, encoding="utf-8")
    ln = line_of(t2, s)
    rec = {"file": str(p.relative_to(dst)), "line": ln, "change": how, "where": label,
           "before": before, "after": rep, "context": t2.splitlines()[ln - 1].strip()[:200],
           "sha256": hashlib.sha256(t2.encode()).hexdigest(), "seed": a.seed}
    key.parent.mkdir(parents=True, exist_ok=True)
    key.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"planted one {how} change in {rec['file']} ({label}); key sealed in {key}")
    print("run the panel on the copy; do not show the key to any seat")


def cmd_reveal(a) -> None:
    print(Path(a.key).read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plant")
    p.add_argument("submission")
    p.add_argument("out")
    p.add_argument("--key", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--kind", default="any", choices=("flip", "constant", "any"))
    p = sp.add_parser("reveal")
    p.add_argument("key")
    a = ap.parse_args()
    {"plant": cmd_plant, "reveal": cmd_reveal}[a.cmd](a)


if __name__ == "__main__":
    main()
