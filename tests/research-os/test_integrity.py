#!/usr/bin/env python3
"""Self-test for literature standing and spot checks, claim sizes, script assertions, paper_claims.py,
generalize.py and lean_audit.py stats. Run: python tests/research-os/test_integrity.py (no pytest needed)."""
import json, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t")
    # these checks open many failed probes on one step on purpose; the probe limit is tested in test_bets.py
    pol = p / "policy.toml"
    pol.write_text(pol.read_text().replace("max_probes_per_step = 4", "max_probes_per_step = 0")
                   .replace("max_rounds_without_progress = 8", "max_rounds_without_progress = 0")
                   # statement locks and seeded-error trials are tested in test_lock_seed.py
                   .replace("lock_statements = true", "lock_statements = false")
                   .replace('required_for = ["theorem"]', "required_for = []"))
    T = p / "tools/research-os"
    L, R, G, PC = T / "ledger.py", T / "rlog.py", T / "generalize.py", T / "paper_claims.py"
    expect("rinit copies generalize.py, paper_claims.py and the synthesizer agent",
           G.exists() and PC.exists() and (p / ".claude/agents/synthesizer.md").exists())
    pol = (p / "policy.toml").read_text()
    expect("policy has [literature] and [generalize], literature needs reference-check",
           "[literature]" in pol and "[generalize]" in pol and '"reference-check"' in pol)

    # ---------------- literature
    rc, out = run(p, L, "add", "C1", "--type", "literature", "--author", "A", "--statement", "R(<3,3,3>) >= 19")
    expect("literature without source, standing, ref-id is refused", rc != 0 and "--source" in out, out)
    base = ["--type", "literature", "--author", "A", "--source", "Blaser 2003, J. Complexity 19, Thm 1",
            "--standing", "peer-reviewed"]
    rc, out = run(p, L, "add", "C1", *base, "--statement", "x", "--ref-id", "Blaser 2003")
    expect("a ref-id that is not a DOI/arXiv/ISBN/URL is refused", rc != 0 and "doi:" in out, out)
    rc, out = run(p, L, "add", "C1", *base, "--ref-id", "doi:10.1016/S0885-064X(02)00007-9",
                  "--statement", "R(<n,n,n>) >= 5/2 n^2 - 3n", "--spot", "5/2*n**2 - 3*n @ n=3 == 19")
    expect("a formula that does not reproduce the source's value is refused at add (13.5 vs 19)",
           rc != 0 and "13.5" in out and "19" in out and "copied wrongly" in out, out)
    rc, out = run(p, L, "add", "C1", *base, "--ref-id", "doi:10.1016/S0885-064X(02)00007-9", "--ref-key", "Blaser2003",
                  "--statement", "R(<n,n,n>) >= 5/2 n^2 - 3n for n >= 2", "--spot", "5/2*n^2 - 3*n @ n=4 == 28")
    expect("literature with a passing spot check is added", rc == 0, out)
    (p / "methodology/prior/notes").mkdir(parents=True, exist_ok=True)
    (p / "methodology/prior/notes/blaser.md").write_text("Read Thm 1 and its hypotheses.\n")
    run(p, L, "evidence", "C1", "--kind", "source-read", "--by", "A", "--artifact", "methodology/prior/notes/blaser.md")
    rc, out = run(p, L, "promote", "C1")
    expect("literature needs reference-check evidence too", rc == 2 and "reference-check" in out, out)
    (p / "methodology/prior/notes/blaser-crossref.json").write_text('{"title": "On the complexity ..."}\n')
    run(p, L, "evidence", "C1", "--kind", "reference-check", "--by", "A", "--artifact", "methodology/prior/notes/blaser-crossref.json")
    rc, out = run(p, L, "promote", "C1")
    expect("literature with source-read and reference-check is promoted", rc == 0 and "PROMOTED" in out, out)

    rc, out = run(p, L, "add", "C2", "--type", "literature", "--author", "A", "--source", "X 2025, announced in a talk",
                  "--standing", "announced", "--ref-id", "https://example.org/talk", "--ref-key", "X2025",
                  "--statement", "R(<3,3,3>) <= 21")
    run(p, L, "evidence", "C2", "--kind", "source-read", "--by", "A", "--artifact", "methodology/prior/notes/blaser.md")
    run(p, L, "evidence", "C2", "--kind", "reference-check", "--by", "A", "--artifact", "methodology/prior/notes/blaser-crossref.json")
    rc, out = run(p, L, "promote", "C2")
    expect("an announced result is never promoted", rc == 2 and "announced" in out and "--assumes" in out, out)

    def prove(cid, author="A"):
        (p / f"evidence/{cid}").mkdir(parents=True, exist_ok=True)
        for f in ("rev.md", "bt.md"):
            (p / f"evidence/{cid}/{f}").write_text("ok\n")
        (p / f"evidence/{cid}/check.py").write_text("x = 2\nassert x + x == 4\n")
        run(p, L, "evidence", cid, "--kind", "self-check", "--by", author)
        run(p, L, "evidence", cid, "--kind", "independent-review", "--by", "B", "--artifact", f"evidence/{cid}/rev.md")
        run(p, L, "evidence", cid, "--kind", "exact-check", "--by", author, "--artifact", f"evidence/{cid}/check.py")
        return run(p, L, "evidence", cid, "--kind", "blue-team", "--by", "C", "--open-critical", "0", "--open-major", "0",
                   "--artifact", f"evidence/{cid}/bt.md")

    run(p, L, "add", "C3", "--type", "theorem", "--author", "A", "--depends", "C2", "--statement", "Corollary of C2")
    prove("C3")
    rc, out = run(p, L, "promote", "C3")
    expect("--depends on an announced result is refused, with a hint to use --assumes",
           rc == 2 and "--assumes" in out, out)
    run(p, L, "add", "C4", "--type", "theorem", "--author", "A", "--assumes", "C2", "--statement", "If C2 then Y")
    prove("C4")
    ks_ = [run(p, T / "kb.py", "add", "search", "--query", q_, "--where", "arXiv, zbMATH", "--found", "nothing")[1].split()[0]
           for q_ in ("C4 first wording", "C4 second wording")]
    run(p, T / "survey.py", "novelty", "C4", "--searched", ",".join(ks_), "--verdict", "new")
    rc, out = run(p, L, "promote", "C4")
    res = (p / "results/C4.md").read_text() if (p / "results/C4.md").exists() else ""
    expect("--assumes an announced result: promoted and stamped CONDITIONAL", rc == 0 and "CONDITIONAL on C2" in res, out + res)

    # ---------------- script assertions
    run(p, L, "add", "C5", "--type", "computation", "--author", "A", "--statement", "p and q are coprime")
    (p / "evidence/C5").mkdir(parents=True, exist_ok=True)
    (p / "evidence/C5/show.py").write_text("p = 'x+1'\nq = 'x+1'\nprint(p, q)\n")
    rc, out = run(p, L, "evidence", "C5", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/C5/show.py")
    expect("a script that only prints is refused as exact-check evidence", rc != 0 and "assert" in out, out)
    (p / "evidence/C5/check.py").write_text("import math\nassert math.gcd(6, 35) == 1\n")
    rc, out = run(p, L, "evidence", "C5", "--kind", "exact-check", "--by", "A", "--artifact", "evidence/C5/check.py")
    expect("a script that asserts the property is accepted", rc == 0, out)

    # ---------------- size
    rc, out = run(p, L, "size", "C4", "--size", "major", "--by", "A", "--why", "it is very important to the whole field")
    expect("the author cannot rate the size of their own claim", rc != 0 and "someone other" in out, out)
    rc, out = run(p, L, "size", "C4", "--size", "minor", "--by", "red-team-1", "--why", "small")
    expect("a size needs a comparison in --why", rc != 0, out)
    rc, out = run(p, L, "size", "C4", "--size", "moderate", "--by", "red-team-1",
                  "--why", "improves the constant of the previous best bound by one but uses its method")
    expect("the red team rates the size", rc == 0, out)
    rc, out = run(p, L, "count", "--status", "verified")
    expect("ledger.py count prints one number", rc == 0 and out.strip() == "2", out)

    # ---------------- paper_claims
    (p / "paper").mkdir(exist_ok=True)
    good = r"""\documentclass{amsart}
\begin{document}
Assuming the bound announced in [X], we prove that Y holds. % claim: C4

We give a short proof of a known bound. % claim: C1

The ledger holds 2 verified statements. % count: python tools/research-os/ledger.py count --status verified
\end{document}
"""
    (p / "paper/good.tex").write_text(good)
    rc, out = run(p, PC, "paper/good.tex")
    expect("a paper whose claims match the ledger passes", rc == 0 and "0 finding" in out, out)
    bad = r"""\documentclass{amsart}
\begin{document}
We prove that Y holds in full generality.

This breakthrough resolves the famous conjecture completely. % claim: C4

We prove the main estimate. % claim: C3

We formalized 1370 theorems in Lean.

All 69 branches are closed. % count: python tools/research-os/ledger.py count --status verified
\end{document}
"""
    (p / "paper/bad.tex").write_text(bad)
    rc, out = run(p, PC, "paper/bad.tex")
    expect("P1: a claim without a ledger marker", "P1" in out, out)
    expect("P2: a claim marked with an unverified ledger claim", "C3 is" in out and "not verified" in out, out)
    expect("P2: a conditional claim stated without 'assuming'", "CONDITIONAL" in out, out)
    expect("P3: 'breakthrough' for a claim the red team rated moderate", "P3" in out and "moderate" in out, out)
    expect("P4: a count without a command, and a count the command contradicts",
           out.count("P4") == 2 and "1370" in out and "69" in out, out)

    # ---------------- generalize
    for cid, n in (("C10", 3), ("C11", 4), ("C12", 5)):
        run(p, L, "add", cid, "--type", "lemma", "--author", "A",
            "--statement", f"The tensor T_{n} has border rank at most {2*n} over every field of characteristic {n}")
    run(p, L, "add", "C13", "--type", "lemma", "--author", "A", "--statement", "Every planar graph is 4-colourable")
    rc, out = run(p, G, "candidates")
    expect("candidates finds the family C10, C11, C12 and leaves C13 out",
           "FAMILY C10, C11, C12" in out and "C13" not in out.split("FAMILY")[1].split("\n")[0], out)
    run(p, R, "step", "open", "S01", "--title", "t", "--goal", "g")
    run(p, R.parent / "survey.py", "step", "S01", "--not-needed", "test fixture")
    closes, notes = [], []
    for i in range(1, 7):
        run(p, R, "round", "open", "S01", "--goal", f"case {i}")
        for j in range(2):
            notes.append(run(p, R, "attempt", f"S01.R0{i}", "--method", f"Gaussian elimination over GF({i+j}) on the 9x9 system",
                             "--result", "failed", "--why", "rank too high for this field", "--lesson", "the field matters")[1])
        rc, out = run(p, R, "round", "close", f"S01.R0{i}", "--summary", "s", "--next", "n")
        closes.append((rc, out))
        if i == 2:
            expect("induction: the second use of a reworded method gets a one-line note", "note: same method as" in notes[1], notes[1])
            expect("induction: the third use says a card is due", "INDUCTION due" in notes[2], notes[2])
            expect("induction: round close waits for the card", rc != 0 and "generalize.py induce" in out, out)
            ids = "S01.R01.A1,S01.R01.A2,S01.R02.A1,S01.R02.A2"
            rc, out = run(p, G, "induce", "--members", ids, "--name", "elimination over GF(q)", "--common", "c",
                          "--varies", "q", "--general", "g", "--known", "none", "--check", "c", "--result", "pass")
            expect("induction: --known must name a theorem or the search", rc != 0 and "--known" in out, out)
            rc, out = run(p, G, "induce", "--members", ids, "--skip", "too short")
            expect("induction: --skip needs a reason", rc != 0 and "8 words" in out, out)
            rc, out = run(p, G, "induce", "--members", ids, "--name", "elimination over GF(q)",
                          "--common", "the same 9x9 linear system reduced over a prime field",
                          "--varies", "the field size q", "--general", "rank of the 9x9 system over GF(q) for all q",
                          "--known", "searched kb.py prior 'rank over finite fields': nothing general",
                          "--check", "q = 2..13 by script", "--result", "pass",
                          "--when", "a linear system is solved field by field", "--steps", "parametrise q; reduce once")
            expect("induction: a card is recorded with a method template", rc == 0 and "I001" in out
                   and (p / "ideas/induction/I001.md").exists(), out)
            rc, out = run(p, R, "round", "close", "S01.R02", "--summary", "s", "--next", "n")
            expect("induction: after the card the round closes", rc == 0, out)
    expect("induction: later uses of an inducted method are not nagged",
           all(rc == 0 for rc, _ in closes[2:]) and "INDUCTION" not in "".join(notes[4:]), "".join(notes[4:]))
    out = closes[-1][1]
    expect("rlog reminds about a synthesis review after 6 closed rounds when there is a family", "synthesis:" in out, out)
    run(p, R, "render")
    expect("induction: the method template lands in log/methods.md", "elimination over GF(q)" in (p / "log/methods.md").read_text())
    rc, out = run(p, R, "round", "open", "S01", "--goal", "same round twice")
    for k in range(3):
        rc, out = run(p, R, "attempt", "S01.R07", "--method", f"blow up at point {k}", "--pattern", "Blow-up at a point",
                      "--result", "failed", "--why", "w", "--lesson", "l")
    expect("induction: three uses of one --pattern inside one round count", "INDUCTION due: 'blow up at a point'" in out, out)
    rc, out = run(p, T / "state.py", "start")
    expect("induction: state.py start lists the due card", "induction due" in out, out)
    run(p, L, "add", "C30", "--type", "lemma", "--author", "A", "--statement", "blow-ups at any point keep the rank")
    run(p, G, "induce", "--members", "S01.R07.A1,S01.R07.A2,S01.R07.A3", "--name", "blow-up at a point",
        "--common", "each attempt blows up one point and recomputes", "--varies", "the point", "--general", "C30",
        "--known", "none found: kb.py prior blow-up rank", "--check", "five random points", "--result", "untested",
        "--claim", "C30")
    rc, out = run(p, G, "status")
    expect("induction: status lists the universal candidate and its check", "universal candidate C30" in out and "untested" in out, out)
    rc, out = run(p, T / "kb.py", "search", "blow")
    expect("induction: kb search finds the card", "I002" in out, out)
    rc, out = run(p, R, "round", "close", "S01.R07", "--summary", "s", "--next", "n")
    expect("induction: the round closes once the pattern has a card", rc == 0, out)
    rc, out = run(p, G, "candidates")
    expect("candidates reports a method repeated across rounds", "REPEATED METHOD" in out, out)
    rc, out = run(p, L, "add", "C20", "--type", "lemma", "--author", "synthesizer-1", "--generalizes", "C10,C11,C99",
                  "--statement", "x")
    expect("--generalizes refuses an unknown claim", rc != 0 and "C99" in out, out)
    run(p, L, "add", "C20", "--type", "lemma", "--author", "synthesizer-1", "--generalizes", "C10,C11,C12",
        "--statement", "For every n >= 3, T_n has border rank at most 2n over every field of characteristic n")
    rc, out = run(p, G, "candidates")
    expect("a family covered by a general claim is no longer listed", "FAMILY C10" not in out, out)
    rc, out = run(p, G, "status")
    expect("status shows the general claim and what it covers", "C20" in out and "C10, C11, C12" in out, out)
    (p / "ideas/synthesis/SR001.md").write_text("Families: C10-C12. Proposed C20.\n")
    rc, out = run(p, G, "review", "--by", "agent-A", "--report", "ideas/synthesis/SR001.md", "--proposed", "C20")
    expect("a synthesis review by a prover is refused", rc != 0 and "synthesizer" in out, out)
    rc, out = run(p, G, "review", "--by", "synthesizer-1", "--report", "ideas/synthesis/SR001.md")
    expect("a review that proposes nothing needs a reason", rc != 0 and "none-because" in out, out)
    rc, out = run(p, G, "review", "--by", "synthesizer-1", "--report", "ideas/synthesis/SR001.md", "--proposed", "C20")
    expect("the synthesizer's review is recorded", rc == 0, out)
    rc, out = run(p, G, "due")
    expect("after the review, no review is due", rc == 1 and "not due" in out, out)
    rc, out = run(p, L, "check")
    expect("ledger chain intact after all of this", rc == 0, out)
    rc, out = run(p, R, "check")
    expect("log chain intact after all of this", rc == 0, out)

    # ---------------- lean_audit stats
    f = p / "formal"
    f.mkdir(exist_ok=True)
    (f / "A.lean").write_text("import Mathlib\n\ntheorem b1 : 2 + 3 = 5 := by decide\n"
                              "lemma b2 : (7 : ℕ) * 6 = 42 := by norm_num\n"
                              "theorem real (n : ℕ) : n + 0 = n := by simp\n")
    rc, out = run(f, T / "lean_audit.py", "stats", "--json")
    j = json.loads(out.strip().splitlines()[-1])
    expect("lean_audit stats separates bookkeeping from substantive theorems",
           j == {"theorems": 3, "bookkeeping": 2, "substantive": 1, "frozen_statements": 0}, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
