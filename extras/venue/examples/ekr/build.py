#!/usr/bin/env python3
"""Build the three specimens and check each against its house style.

    python build.py        # draws fig-cycle.pdf, compiles before/journal/conference.pdf, runs style_match.py

Expected: before.tex has CHECK lines against math-journal; journal.tex passes math-journal;
conference.tex passes tcs-conference.
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SM = HERE.parents[3] / "research-os" / "modules" / "venue" / "scripts" / "style_match.py"
subprocess.run([sys.executable, str(HERE / "make_figure.py")], check=True)
results = {}
for name, fam in (("before", "math-journal"), ("journal", "math-journal"), ("conference", "tcs-conference")):
    for _ in range(2):
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{name}.tex"], cwd=HERE,
                           capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{name}.tex did not compile:\n{r.stdout[-1500:]}")
    r = subprocess.run([sys.executable, str(SM), f"{name}.tex", "--family", fam, "--pdf", f"{name}.pdf"], cwd=HERE,
                       capture_output=True, text=True)
    results[name] = r.stdout.count("\nCHECK")
    print(f"--- {name}.tex against {fam}\n{r.stdout}")
for ext in ("aux", "log", "out"):
    for f in HERE.glob(f"*.{ext}"):
        f.unlink()
ok = results["before"] > 0 and results["journal"] == 0 and results["conference"] == 0
print("specimens:", results, "OK" if ok else "UNEXPECTED")
sys.exit(0 if ok else 1)
