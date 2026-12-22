#!/usr/bin/env python3
"""Self-test for pdf_audit.py on PDFs built here with PyMuPDF. Run: python tests/paper/test_pdf_audit.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    import fitz

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "research-os"   # the one installable skill
MOD = PKG / "modules"
PA = MOD / "paper" / "scripts" / "pdf_audit.py"
EKR = REPO / "extras" / "venue" / "examples" / "ekr"
fails = 0


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:1200])


def lines(page, y, rows, font="helv", size=10, x=72):
    for r in rows:
        page.insert_text((x, y), r, fontname=font, fontsize=size)
        y += size * 1.45
    return y


BODY = ("The model ranks three suppliers on five criteria and compares the result with simple baselines "
        "so that the reader can judge what the weighting adds to the raw table of measurements.")


def bad_pdf(path):
    d = fitz.open()
    p = d.new_page()
    p.insert_text((90, 80), "0.7412", fontname="hebo", fontsize=16)
    p.insert_text((260, 80), "99.9%", fontname="hebo", fontsize=16)
    p.insert_text((420, 80), "0.041", fontname="hebo", fontsize=16)
    y = lines(p, 120, ["Summary"], font="hebo", size=12)
    y = lines(p, y, ["Bold run-in label. " + BODY[:60]], font="hebo")
    y = lines(p, y, [BODY[i:i + 90] for i in range(0, len(BODY), 90)] * 3)
    y = lines(p, y, ["Rankings preserve 100.00% invariance (mean Kendall's tau = 1.0000), proving that the",
                     "method is robust. Verified benchmark matrix with a 0-100 rubric for compliance.",
                     "Core reasoning rises by +7.0% (30.95% -> 37.95%) between the two scenarios.",
                     "Scores 0.7412 0.4517 0.3384 0.2205 0.1041 0.1263 0.0611 0.2930 0.9127 0.4402",
                     "and 0.2113 0.1902 0.5874 0.7611 0.2715 0.1358 0.5203 0.8350 0.0861 0.0702.",
                     "The appendix gives the complete self-contained script."])
    for _ in range(3):
        y = lines(p, y, [BODY[:90], BODY[90:]])
    p.insert_text((300, 700), "0.95", fontname="helv", fontsize=7)        # two labels on top of each other
    p.insert_text((304, 700), "0.95", fontname="helv", fontsize=7)
    p2 = d.new_page()
    y = lines(p2, 72, ["References"], font="hebo", size=12)
    lines(p2, y, ["[1] Wang L, Zhao M, Liu P, et al. A comprehensive evaluation of large language models on",
                  "benchmark biomedical text processing tasks. Comput Biol Med, 2024. doi:10.1016/j.compbiomed.2024.108189",
                  "[2] Some Blog. Model pricing guide. 2025. https://www.helicone.ai/blog/model-guide",
                  "[3] Model Team. Model release notes. 2025. https://qwenlm.github.io/blog/release/"])
    code = ["import os", "import sys", "import numpy as np", "from scipy.stats import kendalltau",
            'sys.path.insert(0, "artifacts/file_generation/ttl=63d/intermediate/paper-craft/scripts")',
            "import figstyle as fs", "X = np.zeros(3)", "def score(w):", "    return X @ w",
            "for t in range(10):", "    print(score(np.ones(3)))", 'print("All figures generated successfully!")']
    pages = [code + [f"y{k} = X * {k}" for k in range(20)], [f"z{k} = score(np.ones(3)) + {k}" for k in range(30)]]
    n = 0
    for chunk in pages:
        pc = d.new_page()
        y = 72
        for c in chunk:
            n += 1
            k = n
            pc.insert_text((60, y), str(k), fontname="cour", fontsize=8)
            pc.insert_text((90, y), c, fontname="cour", fontsize=8)
            y += 12
    d.save(path)


def good_pdf(path):
    d = fitz.open()
    p = d.new_page()
    y = lines(p, 72, ["Choosing a supplier"], font="hebo", size=14)
    y = lines(p, y + 10, ["Abstract"], font="hebo", size=11)
    for _ in range(6):
        y = lines(p, y, [BODY[:90], BODY[90:]])
    y = lines(p, y, ["Supplier A comes first under 98.8% of random weightings; the weight on price rises by",
                     "7.0 percentage points (31.2% -> 38.1%) between the scenarios."])
    y = lines(p, y + 10, ["Use of AI tools"], font="hebo", size=11)
    y = lines(p, y, ["A language model helped draft the code with the research-os skill; the authors checked",
                     "every number against the data sheet."])
    y = lines(p, y + 10, ["References"], font="hebo", size=11)
    lines(p, y, ["[1] I. Jahan, M. T. R. Laskar, C. Peng and J. X. Huang, A comprehensive evaluation of large",
                 "language models on benchmark biomedical text processing tasks, Comput. Biol. Med. 173 (2024).",
                 "doi:10.1016/j.compbiomed.2024.108189"])
    d.save(path)


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    rec = t / "rec.json"
    rc, out = run(PA, "record", "1", "--first-author", "Jahan", "--title", "A comprehensive evaluation of large "
                  "language models on benchmark biomedical text processing tasks", "--year", "2024",
                  "--id", "doi:10.1016/j.compbiomed.2024.108189", "--by", "openalex", "--records", rec)
    expect("record stores an entry", rc == 0 and json.loads(rec.read_text())["1"]["first_author"] == "Jahan", out)

    bad_pdf(t / "bad.pdf")
    rc, out = run(PA, "check", t / "bad.pdf", "--records", rec, "--json", t / "r.json")
    codes = {f["code"] for f in json.loads((t / "r.json").read_text())}
    expect("bad PDF is flagged", rc == 1, out)
    expect("A1: invented first author on a real DOI", "[1] does not match" in out and "Jahan" in out, out)
    expect("A1: unverified entries are listed", "[2] not verified" in out, out)
    expect("A2: blog source flagged, the supplier's own release notes are not",
           "[2] is a blog" in out and "[3] is a blog" not in out, out)
    expect("A3: build path and tool names found", "artifacts/" in out and "generated successfully" in out, out)
    expect("A4: overclaim and 'verified' next to rubric scores", "proving that" in out and "'verified'" in out, out)
    expect("A5: false precision", "A5" in codes and "trivial value" in out, out)
    expect("A6: code pages counted", "2 of 4 pages are a code listing" in out, out)
    expect("A7: percentage points", "percentage points" in out, out)
    expect("A8: bold density", "A8" in codes, out)
    expect("A9: dashboard of big numbers on page 1", "A9" in codes, out)
    expect("A10: imported and unused kendalltau while the text reports Kendall's tau",
           "imports kendalltau but never calls it" in out, out)
    expect("A10: 'self-contained' code that edits sys.path", "self-contained" in out, out)
    expect("A11: overlapping labels", "A11" in codes, out)
    expect("A17: no statement on AI use (a reference title about language models does not count)",
           "A17" in codes, out)
    rc, out = run(PA, "refs", t / "bad.pdf")
    expect("refs lists entries with first author and identifier",
           "[1] first author: Wang" in out and "doi:10.1016/j.compbiomed.2024.108189" in out, out)

    good_pdf(t / "good.pdf")
    rc, out = run(PA, "check", t / "good.pdf", "--records", rec)
    expect("clean PDF with a verified reference and a statement on AI use passes; the tool named in that "
           "statement is not A3 leakage", rc == 0 and "0 finding" in out, out)

    rc, out = run(PA, "check", EKR / "journal.pdf", "--records", EKR / "refs-verified.json", "--no-intro",
                  "--no-ai-statement", "venue style specimen")
    expect("EKR specimen passes with ref_audit's records (accents, 'P. Erdos' style)", rc == 0, out)

    # ------------------------------------------------ A13-A16: the line of thought, on the sample
    RF = REPO / "extras" / "paper" / "examples" / "line-of-thought"
    rc, out = run(PA, "check", RF / "jumpy.pdf", "--json", t / "j.json", "--no-ai-statement", "writing sample")
    codes = [f["code"] for f in json.loads((t / "j.json").read_text())]
    expect("jumpy: A13 thin, A14 no figure, A15 no case / idea / failed attempt, A16 method not handed over",
           {"A13", "A14", "A15", "A16"} <= set(codes) and "the key idea in words" in out, out)
    expect("jumpy: theorem headings do not count as bold run-ins (no A8)", "A8" not in codes, out)
    rc, out = run(PA, "check", RF / "flowing.pdf", "--json", t / "g.json", "--no-ai-statement", "writing sample")
    codes = [f["code"] for f in json.loads((t / "g.json").read_text())]
    expect("flowing: no A13-A16 (only the two unverified classical references)",
           not ({"A13", "A14", "A15", "A16"} & set(codes)) and codes.count("A1") == 2, out)
    rc, out = run(PA, "check", RF / "flowing.pdf", "--min-intro-words", "5000")
    expect("--min-intro-words raises the bar", "A13" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
