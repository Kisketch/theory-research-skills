#!/usr/bin/env python3
"""Self-test for the figure checks added from the look-and-subtract rules: figstyle.critique F11 and F12,
figstyle.halo, the <stem>.labels.json written by figstyle.save, and figure_text_check.py (T1-T3).

    python tests/paper/test_figure_text.py        (no pytest needed)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "research-os" / "modules" / "paper" / "scripts"
sys.path.insert(0, str(SCRIPTS))
CHECK = SCRIPTS / "figure_text_check.py"
EX = REPO / "extras" / "paper" / "examples"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


try:
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    import figstyle as fs
    have_mpl = True
except ImportError:
    have_mpl = False
    print("skip figstyle tests: matplotlib is not installed")

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    if have_mpl:
        fs.use_journal("nature")
        x = np.linspace(0, 1, 60)
        fig, ax = fs.new_figure("single")
        ax.plot(x, x)
        ax.twinx().plot(x, x ** 2)
        t = ax.text(0.5, 0.5, "crosses the line", ha="center", va="center")
        found = fs.critique(fig)
        expect("critique reports two y-axes on one panel (F11)", any(f.startswith("F11") for f in found), found)
        expect("critique reports a callout across a data line (F12)", any(f.startswith("F12") for f in found), found)
        fs.halo(t)
        expect("a halo clears F12", not any(f.startswith("F12") for f in fs.critique(fig)), fs.critique(fig))

        fig, ax = fs.new_figure("single")
        ax.plot(x, x, label="$H_n$")
        fs.label_lines(ax)
        ax.annotate(r"$\gamma=0.5772$", (0.1, 0.85))
        ax.set_xlabel("$n$"), ax.set_ylabel("value")
        fs.despine(ax)
        found = fs.critique(fig)
        expect("a clean figure has no F11/F12", not any(f[:3] in ("F11", "F12") for f in found), found)
        paths = fs.save(fig, "clean", outdir=str(tmp))
        side = tmp / "clean.labels.json"
        expect("save writes <stem>.labels.json", str(side) in paths and side.exists(), paths)
        words = json.loads(side.read_text()) if side.exists() else {}
        expect("labels hold callouts and axis labels, not ticks",
               "$H_n$" in words.get("callouts", []) and r"$\gamma=0.5772$" in words.get("callouts", [])
               and words.get("axis_labels") == ["$n$", "value"], words)
        fs.save(fig, "nolabels", outdir=str(tmp), labels=False, check=False)
        expect("save(labels=False) writes no sidecar", not (tmp / "nolabels.labels.json").exists())

    # ------------------------------------------------------------ figure_text_check on a small paper
    (tmp / "paper.tex").write_text(
        "\\documentclass{amsart}\\begin{document}\n"
        "We study $H_n-\\ln n$, which tends to $\\gamma \\approx 0.57721$. The kernel $K_{n}$ is positive.\n"
        "\\input{sec2}\n% a comment naming $\\beta$ and 0.4931\n\\end{document}\n")
    (tmp / "sec2.tex").write_text("Each step adds a sliver $a_k$.\n\\begin{equation} \\varepsilon_n = 1/(2n) \\end{equation}\n")
    good = {"callouts": ["$H_n-\\ln n$", "$\\gamma\\approx0.5772$", "kernel $K_n$", "$n = 6$", "results"],
            "axis_labels": ["$n$", "$k$", "$\\varepsilon_{n}$"], "legend": [], "titles": ["(a)  sliver"]}
    bad = {"callouts": ["$\\epsilon_n$", "Kernal", "$\\beta$", "slope 0.4931", "$m$"], "axis_labels": [],
           "legend": [], "titles": []}
    (tmp / "good.labels.json").write_text(json.dumps(good))
    (tmp / "bad.labels.json").write_text(json.dumps(bad))
    rc, out = run(CHECK, tmp / "paper.tex", "--labels", tmp / "good.labels.json")
    expect("figure_text_check passes a figure that matches the paper (rounding, \\input, indices, plurals)",
           rc == 0 and "0 finding(s)" in out, out)
    rc, out = run(CHECK, tmp / "paper.tex", "--labels", tmp / "bad.labels.json")
    expect("T1 reports \\epsilon_n where the paper writes \\varepsilon_n", "[T1 symbol] \\epsilon_n" in out, out)
    expect("T1 reads no symbol from a LaTeX comment", "[T1 symbol] \\beta" in out, out)
    expect("T1 reports a letter the paper never uses", "[T1 symbol] m " in out, out)
    expect("T2 reports 'Kernal' next to 'kernel'", "'Kernal'" in out and "'kernel'" in out, out)
    expect("T3 reports a value the text never states", "[T3 value] 0.4931" in out, out)
    expect("findings give exit code 1", rc == 1, out)

# ------------------------------------------------------------ the committed examples
sm = EX / "symbol-map"
if sorted(sm.glob("*.labels.json")):
    labels = sorted(sm.glob("*.labels.json"))
    rc, out = run(CHECK, sm / "after.tex", "--labels", *labels)
    expect("symbol-map example: after-version passes figure_text_check", rc == 0, out)
    rc, out = run(CHECK, sm / "before.tex", "--labels", *labels)
    expect("symbol-map example: before-version has the five unstated values (T3)",
           rc == 1 and out.count("[T3 value]") == 5, out)
lt = EX / "line-of-thought"
if sorted(lt.glob("*.labels.json")):
    labels = sorted(lt.glob("*.labels.json"))
    rc, out = run(CHECK, lt / "flowing.tex", "--labels", *labels)
    expect("line-of-thought example: flowing passes figure_text_check", rc == 0, out)
    rc, out = run(CHECK, lt / "jumpy.tex", "--labels", *labels)
    expect("line-of-thought example: jumpy uses K_{3,3} only on the figure (T1)", "K_{3,3}" in out, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
