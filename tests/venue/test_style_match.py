#!/usr/bin/env python3
"""Self-test for style_match.py. Run: python tests/venue/test_style_match.py (no pytest needed)."""
import json, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "research-os" / "modules" / "venue"
SM = ROOT / "scripts" / "style_match.py"
EX = REPO / "extras" / "venue" / "examples" / "ekr"
fails = 0


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, str(SM), *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


def checks(out):
    return {l.split()[1]: l.startswith("OK") for l in out.splitlines() if l[:5] in ("OK   ", "CHECK")}


corpus = json.loads((ROOT / "data" / "corpus.json").read_text())
need = {"key", "title", "authors", "venue", "year", "family", "arxiv", "pages", "abstract_words",
        "abstract_sentences", "abstract_roles", "main_result_para", "main_result_displayed", "intro",
        "top_sections", "technical_overview_section", "figures", "tables", "numbering", "note"}
expect("corpus has 13 papers with every field",
       len(corpus["papers"]) == 13 and all(need <= set(p) for p in corpus["papers"]))
expect("every paper's family is known", all(p["family"] in corpus["families"] for p in corpus["papers"]))
expect("abstract sentences never exceed words", all(p["abstract_sentences"] * 5 <= p["abstract_words"]
                                                    for p in corpus["papers"]))
expect("venue rules cite their sources", all(v["source"].startswith("https://") for v in corpus["venue_rules"]))

rc, out = run("profile", "math-journal")
expect("profile prints the family's papers", rc == 0 and "Huang" in out and "24-80" in out, out)
rc, out = run("families")
expect("families lists three families", rc == 0 and out.count("\n") == 3, out)

rc, out = run(EX / "before.tex", "--family", "math-journal", "--pages", "2")
c = checks(out)
expect("before.tex fails V1 V2 V3 V4 V8 V9 V10 V11 V12", rc == 1 and all(not c.get(k, True) for k in
       ["V1", "V2", "V3", "V4", "V8", "V9", "V10", "V11", "V12"]), out)
expect("before.tex: theorem found in paragraph 7", "paragraph 7" in out, out)
rc, out = run(EX / "journal.tex", "--family", "math-journal", "--pages", "2")
expect("journal.tex passes math-journal", rc == 0 and "0 check(s)" in out, out)
rc, out = run(EX / "conference.tex", "--family", "tcs-conference", "--pages", "3")
expect("conference.tex passes tcs-conference", rc == 0, out)
rc, out = run(EX / "journal.tex", "--family", "tcs-conference", "--pages", "2")
c = checks(out)
expect("journal.tex lacks the TCS overview and organization", rc == 1 and not c["V6"] and not c["V7"], out)

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    long_tex = (EX / "journal.tex").read_text().replace("\\input{refs}", "\\input{" + str(EX / "refs") + "}")
    (t / "long.tex").write_text(long_tex)
    rc, out = run(t / "long.tex", "--family", "math-journal", "--pages", "30")
    c = checks(out)
    expect("a 30-page paper without overview or roadmap gets V6 and V7", not c["V6"] and not c["V7"], out)
    body = long_tex.replace("\\section{Counting intervals of a cyclic order}",
                            "\\subsection{Overview of the proof}\nThe idea is to average over cyclic orders.\n\n"
                            "\\subsection{Organization}\nThe paper is organized as follows.\n\n"
                            "\\section{Counting intervals of a cyclic order}")
    (t / "long2.tex").write_text(body)
    rc, out = run(t / "long2.tex", "--family", "math-journal", "--pages", "30")
    c = checks(out)
    expect("adding an overview and an organization subsection clears V6 and V7", c["V6"] and c["V7"], out)
    sub = long_tex.replace("\\section{Counting intervals", "\\input{part}\n\\section{Counting intervals")
    (t / "part.tex").write_text("\\begin{figure}\\caption{x}\\label{fig:orphan}\\end{figure}\n")
    (t / "inc.tex").write_text(sub)
    rc, out = run(t / "inc.tex", "--family", "math-journal", "--pages", "2")
    expect("\\input files are read (an orphan figure in an included file is found)",
           "fig:orphan" in out, out)
    ml = long_tex.replace("\\begin{abstract}", "\\begin{abstract}We study ")
    (t / "ml.tex").write_text(ml)
    rc, out = run(t / "ml.tex", "--family", "ml-conference", "--pages", "12")
    c = checks(out)
    expect("ML family: a theorem in the introduction counts as stating the contribution; 12 pages are flagged",
           c["V4"] and not c["V13"] and "9 content pages" in out, out)
    ml2 = ml.replace("\\begin{theorem}", "\\begin{lemma}").replace("\\end{theorem}", "\\end{lemma}")
    (t / "ml2.tex").write_text(ml2)
    rc, out = run(t / "ml2.tex", "--family", "ml-conference", "--pages", "8")
    c = checks(out)
    expect("ML family: no theorem and no contributions list is flagged (V4)", not c["V4"], out)
    rc, out = run(t / "ml.tex", "--family", "ml-conference", "--pages", "12", "--json")
    j = json.loads(out)
    expect("--json gives the analysis and the checks", "analysis" in j and len(j["checks"]) >= 8, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
