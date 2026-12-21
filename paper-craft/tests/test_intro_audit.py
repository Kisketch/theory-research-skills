#!/usr/bin/env python3
"""Self-test for intro_audit.py. Run: python tests/test_intro_audit.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IA = HERE.parent / "scripts" / "intro_audit.py"
RF = HERE.parent / "examples" / "line-of-thought"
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


def codes(path, *extra):
    with tempfile.TemporaryDirectory() as tmp:
        j = Path(tmp) / "r.json"
        rc, out = run(IA, path, "--json", j, *extra)
        rep = json.loads(j.read_text())
    return rc, out, [f["code"] for f in rep if f["flag"]], [f["code"] for f in rep if not f["flag"]]


rc, out, fl, notes = codes(RF / "jumpy.tex")
expect("jumpy draft is flagged", rc == 1, out)
expect("jumpy: I1-I6 (thin, no figure, no small case, no idea, no failed attempt, no clue)",
       {"I1", "I2", "I3", "I4", "I5", "I6"} <= set(fl), out)
expect("jumpy: I13 three statements with no lead-in, I14 one stacked run, I15 theorem with no why",
       fl.count("I13") == 3 and fl.count("I14") == 1 and "I15" in fl, out)
expect("jumpy: I12 sections without a bridge, I17 method never handed over, I9 acronym",
       fl.count("I12") == 2 and "I17" in fl and "I9" in fl and "TFG" in out, out)
expect("jumpy: I7 (practical use) and I16 (no failed route) are notes by default", {"I7", "I16"} <= set(notes), out)
rc, out, fl, notes = codes(RF / "jumpy.tex", "--practical")
expect("--practical turns I7 into a flag", "I7" in fl, out)

rc, out, fl, notes = codes(RF / "flowing.tex", "--practical")
expect("flowing version passes (only the I8 note: no background section, fine for experts)",
       rc == 0 and fl == [] and notes == ["I8"], out)

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    pad = " ".join(["The reader follows the argument on the small example."] * 70)
    doc = r"""\documentclass{article}\begin{document}
\section{Introduction}
We rank options with the Criteria Importance Through Intercriteria Correlation (CRITIC) method; CRITIC
weights are then combined with AHP weights. %s
\section{A first example}
For example, take $n=3$ options with prices 2, 3 and 4. The key idea is to compare each option with the
best one. The difficulty is that the obvious ranking fails when two criteria disagree. Our starting point
was a failed attempt with equal weights. Figure~\ref{fig:one} shows the three options. More generally, the
same argument applies whenever the criteria can be ordered; it fails when two options tie on every one.
\begin{figure}\caption{Three options.}\label{fig:one}\end{figure}
\section{Proof}
To compare the options we need one inequality.
\begin{lemma}A bound.\end{lemma}
\begin{proof}%s\end{proof}
\section{Proof again}
In this section we prove it a second way. The idea is to count twice.
\begin{lemma}One.\end{lemma}
\begin{lemma}Two.\end{lemma}
\begin{lemma}Three.\end{lemma}
\begin{proof}%s\end{proof}
\end{document}""" % (pad, " ".join(["Then x equals y by the lemma."] * 30), " ".join(["Then x equals y."] * 30))
    f = t / "p.tex"
    f.write_text(doc)
    rc, out, fl, notes = codes(f)
    expect("an overview-type section right after the introduction counts as part of it (no I2-I6)",
           not ({"I2", "I3", "I4", "I5", "I6"} & set(fl)), out)
    expect("I9: AHP used, never spelled out; CRITIC spelled out at first use is fine",
           "acronym AHP" in out and "acronym CRITIC" not in out, out)
    expect("I10: a long proof with no strategy is flagged once; the one after 'The idea is' is not",
           fl.count("I10") == 1, out)
    expect("I14: three lemmas in a row are one stacked run; I13: each lemma here has a lead-in nearby",
           fl.count("I14") == 1 and fl.count("I13") == 0, out)
    expect("I17: 'more generally ... applies whenever ... fails' hands the method over", "I17" not in fl, out)
    zh = t / "zh.tex"
    zh.write_text(r"""\documentclass{article}\begin{document}\section{引言}""" + "例如，取 3 个点。核心思想是逐条边计数。难点在于直接枚举行不通。同样的方法适用于其他图，但在稠密情形失效。" * 60
                  + r"""\begin{figure}\caption{例}\end{figure}这一想法来源于小例子的计算。\section{证明}本节在上一节例子的基础上给出完整证明，思路仍是逐条边计数。\end{document}""")
    rc, out, fl, notes = codes(zh)
    expect("Chinese introduction: words counted and keywords recognised", fl == [], out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
