#!/usr/bin/env python3
"""Self-test for the talk module's checker talk_audit.py (T1-T8). Run: python tests/talk/test_talk_audit.py"""
import re, subprocess, sys, tempfile
from pathlib import Path

MOD = Path(__file__).resolve().parents[2] / "research-os/modules/talk"
A = MOD / "scripts/talk_audit.py"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def audit(tex, *args, tmp):
    f = Path(tmp) / "talk.tex"
    f.write_text(tex)
    r = subprocess.run([sys.executable, str(A), str(f), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def ids(out):
    return set(re.findall(r"^(T\d)", out, re.M))


expect("the guide and the template exist", (MOD / "GUIDE.md").exists() and (MOD / "templates/talk.tex").exists())

with tempfile.TemporaryDirectory() as tmp:
    tpl = (MOD / "templates/talk.tex").read_text()
    rc, out = audit(tpl, "--minutes", 8, tmp=tmp)
    expect("the template passes everything but the length of its placeholder notes", ids(out) <= {"T3"}, out)

    paper = Path(tmp) / "main.tex"
    paper.write_text("\\newcommand{\\rk}{\\operatorname{rk}}\\newcommand{\\T}{\\mathcal{T}}\n"
                     "\\begin{theorem}\\label{thm:main} $\\rk(\\T)\\ge 20$\\end{theorem}\n")
    bib = Path(tmp) / "refs.bib"
    bib.write_text("@article{Smith2021, title={x}}\n")
    words = " ".join(["word"] * 80)
    good_note = "\\note{" + " ".join(["spoken"] * 130) + "}"
    frames = ["\\begin{frame}{Title}\\titlepage" + good_note + "\\end{frame}"]
    frames += ["\\begin{frame}{Crowded}" + words + " \\cite{Smith2021,Jones2020}" + good_note + "\\end{frame}"]
    frames += ["\\begin{frame}{No note} Fine text.\\end{frame}"]
    frames += ["\\begin{frame}{Filler %d} short%s\\end{frame}" % (i, good_note) for i in range(3)]
    frames += ["\\begin{frame}{Main}\\begin{theorem}\n% paper: thm:missing\n$\\rk(\\T)\\ge 20$\\end{theorem}"
               + good_note + "\\end{frame}"]
    frames += ["\\begin{frame}{Lemma}\\begin{lemma} x \\end{lemma}\\begin{proof}\n" + "line\n" * 10 + "\\end{proof}"
               + good_note + "\\end{frame}"]
    bad = "\\documentclass{beamer}\\begin{document}\n" + "\n".join(frames) + "\n\\end{document}\n"
    rc, out = audit(bad, "--minutes", 4, "--paper", paper, "--bib", bib, tmp=tmp)
    got = ids(out)
    expect("too many frames for the length (T1)", "T1" in got, out)
    expect("a crowded frame (T2)", "T2" in got and "Crowded" in out, out)
    expect("a frame without a spoken note (T3)", "No note" in out, out)
    expect("a theorem whose paper label does not exist, and a lemma without one (T4)",
           "thm:missing" in out and "lemma on the slides without" in out, out)
    expect("the main theorem comes too late (T5)", "T5" in got, out)
    expect("a long proof on a slide (T6)", "T6" in got, out)
    expect("a macro of the paper missing from the talk (T7)", "\\rk is defined in the paper" in out
           and "\\T is defined" in out, out)
    expect("a citation missing from the bibliography (T8)", "Jones2020" in out and "Smith2021" not in out.split("T8")[-1], out)
    expect("exit code 1 when there are findings", rc == 1)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
