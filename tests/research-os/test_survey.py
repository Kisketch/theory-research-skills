#!/usr/bin/env python3
"""Self-test for survey.py (look before you work) and the source grades. Run: python tests/research-os/test_survey.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, env=dict(os.environ))
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:800])


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    T = p / "tools/research-os"
    R, K, SV, L, ST = T / "rlog.py", T / "kb.py", T / "survey.py", T / "ledger.py", T / "state.py"
    expect("survey.py is copied into the project", SV.exists())

    def search(q, where):
        rc, out = run(p, K, "add", "search", "--query", q, "--where", where, "--found", "a paper")
        return out.split()[0]

    run(p, R, "step", "open", "S01", "--title", "rank", "--goal", "no rank-22 decomposition over quadratic fields")
    rc, out = run(p, R, "round", "open", "S01", "--goal", "g")
    expect("a round of a step without a survey is refused, and says how to survey",
           rc != 0 and "no survey" in out and "kb.py add search" in out and "--not-needed" in out, out)
    rc, out = run(p, ST, "render")
    expect("STATE.md lists the missing survey as a blocker", "no survey for S01" in (p / "STATE.md").read_text())

    a1 = search("rank 22 3x3 matrix multiplication quadratic field", "kb.py prior only")
    rc, out = run(p, SV, "step", "S01", "--searched", a1, "--verdict", "new", "--reuse", "none: nothing found")
    expect("one search is not a survey", rc != 0 and "at least 2" in out, out)
    a2 = search("rank 22 3x3 matrix multiplication quadratic field", "project log")
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a2}", "--verdict", "new", "--reuse", "x")
    expect("the same words twice count once", rc != 0 and "different words" in out, out)
    a3 = search("tensor rank <3,3,3> lower bound number field", "the project's own notes")
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a3}", "--verdict", "new", "--reuse", "x")
    expect("a survey that never left the project is refused", rc != 0 and "outside" in out, out)
    a4 = search("Laderman 23 border rank quadratic extension", "arXiv, zbMATH, Google Scholar")
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a4}", "--verdict", "partly-known", "--reuse", "their method")
    expect("partly-known needs the source", rc != 0 and "--known-in" in out, out)
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a4}", "--verdict", "new")
    expect("--reuse is required", rc != 0 and "--reuse" in out, out)
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a4}", "--verdict", "known",
                  "--known-in", "Ref 2020, Theorem 1", "--reuse", "adopt the theorem")
    expect("a known verdict is recorded and says to take the result over", rc == 0 and "literature" in out, out)
    rc, out = run(p, R, "round", "open", "S01", "--goal", "g")
    expect("a step found known gets no round without --still", rc != 0 and "known" in out, out)
    rc, out = run(p, SV, "step", "S01", "--searched", f"{a1},{a4}", "--verdict", "known", "--known-in", "Ref 2020, Thm 1",
                  "--reuse", "adopt it; its method for the cubic case", "--still", "the human asked for a Lean proof")
    rc, out = run(p, R, "round", "open", "S01", "--goal", "g")
    expect("with --still the round opens and shows what to reuse first",
           rc == 0 and "reuse first: adopt it" in out, out)

    run(p, R, "step", "open", "S02", "--title", "n=4", "--goal", "same for n = 4")
    rc, out = run(p, SV, "step", "S02", "--covered-by", "S01")
    expect("--covered-by needs --why", rc != 0, out)
    rc, out = run(p, SV, "step", "S02", "--covered-by", "S01", "--why", "same question")
    rc2, out2 = run(p, R, "round", "open", "S02", "--goal", "g")
    expect("a step covered by an earlier survey opens", rc == 0 and rc2 == 0, out + out2)
    run(p, R, "step", "open", "S03", "--title", "c", "--goal", "tabulate our own invariants")
    run(p, SV, "step", "S03", "--not-needed", "computation on our own definitions")
    rc, out = run(p, SV, "status")
    expect("status shows each open step and counts skipped surveys", "S03: not needed" in out and "1 not needed" in out, out)

    # novelty of an own theorem
    run(p, L, "add", "C1", "--type", "theorem", "--author", "A", "--statement", "X holds for all n")
    rc, out = run(p, L, "promote", "C1")
    expect("an own theorem without a novelty check is refused", rc != 0 and "novelty" in out, out)
    rc, out = run(p, SV, "novelty", "C1", "--searched", f"{a1},{a4}", "--verdict", "known", "--known-in", "Ref, Thm 2")
    rc, out = run(p, L, "promote", "C1")
    expect("a theorem found known is refused and sent to the literature", rc != 0 and "already known" in out, out)
    run(p, L, "restate", "C1", "--statement", "X holds for all n >= 2", "--why", "sharper")
    run(p, SV, "novelty", "C1", "--searched", f"{a1},{a4}", "--verdict", "new")
    run(p, L, "restate", "C1", "--statement", "X holds for all n >= 3", "--why", "again")
    rc, out = run(p, L, "promote", "C1")
    expect("a restated theorem needs a new novelty check", "no novelty check for the current statement" in out, out)

    # source grades
    base = ["add", "--type", "literature", "--author", "A", "--source", "Ref, Thm 1", "--ref-id", "arXiv:2401.00001"]
    rc, out = run(p, L, *base[:1], "Q1", *base[1:], "--statement", "s", "--standing", "formalized")
    expect("formalized needs --formal-ref", rc != 0 and "--formal-ref" in out, out)
    rc, out = run(p, L, *base[:1], "Q2", *base[1:], "--statement", "s", "--standing", "checked")
    expect("checked needs --checked-by", rc != 0 and "--checked-by" in out, out)
    rc, out = run(p, L, *base[:1], "Q3", *base[1:], "--statement", "s", "--standing", "dubious")
    expect("a dubious source can be recorded, with a note", rc == 0 and "never a basis" in out, out)
    run(p, L, "evidence", "Q3", "--kind", "source-read", "--by", "B", "--note", "read")
    rc, out = run(p, L, "promote", "Q3")
    expect("a dubious source is never promoted", rc != 0 and "dubious" in out, out)
    run(p, L, "add", "C2", "--type", "lemma", "--author", "A", "--assumes", "Q3", "--statement", "if Q3 then Y")
    rc, out = run(p, L, "promote", "C2")
    expect("a dubious source cannot even be assumed", rc != 0 and "dubious source" in out, out)
    rc, out = run(p, L, *base[:1], "Q4", *base[1:], "--statement", "s", "--standing", "checked",
                  "--checked-by", "re-proved in Later 2023")
    expect("checked with --checked-by is accepted", rc == 0, out)

    (p / "methodology/prior/notes/Ref2020.md").write_text("Problem: p\nMethod: m\nResult: r\nAssumptions: a\n"
                                                         "Limits: l\nOpen: o\nGrade: B, refereed journal\n")
    (p / "methodology/prior/notes/Pre2024.md").write_text("Problem: p\n")
    run(p, K, "table")
    tab = (p / "methodology/prior/TABLE.md").read_text()
    expect("kb.py table shows the grade and lists ungraded notes",
           "| `Ref2020` | B |" in tab and "without a grade" in tab and "`Pre2024.md`" in tab, tab)

    # an old project (no [survey] section) keeps its old behaviour until it is upgraded
    pol = (p / "policy.toml").read_text()
    (p / "policy.toml").write_text(pol.replace("gate = true", "gate = false"))
    run(p, R, "step", "open", "S04", "--title", "d", "--goal", "g")
    rc, out = run(p, R, "round", "open", "S04", "--goal", "g")
    expect("gate = false lets rounds open without a survey", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
