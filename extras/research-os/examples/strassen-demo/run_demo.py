#!/usr/bin/env python3
"""Build and run a small research-os project end to end: Strassen's 2x2 algorithm.

    python run_demo.py /tmp/strassen-demo

It shows: steps, rounds and attempts (including two failed ones and why), a method record,
claims with evidence, a blue-team report, a dependency, and three refusals by the write gate:
  - C003 (literature) is refused because nobody has read the source yet;
  - C004 (nonexistence from a search) is refused because a search is not a proof;
  - C005 (rank = 7) is refused because it depends on C003.
At the end it records a credence for C005 and asks kb.py what to try next on the stuck step S02.
Needs: python 3.11+, sympy.
"""
import shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[3] / "research-os"
dest = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/strassen-demo").resolve()


def sh(*args, ok=(0,)):
    print("$", " ".join(str(a) for a in args))
    r = subprocess.run([str(a) for a in args], cwd=dest, capture_output=True, text=True)
    out = (r.stdout + r.stderr).rstrip()
    if out:
        print("  " + out.replace("\n", "\n  "))
    if r.returncode not in ok:
        sys.exit(f"unexpected exit {r.returncode}")
    return out


if dest.exists():
    sys.exit(f"{dest} exists; give a new folder")
subprocess.run([sys.executable, SKILL / "scripts" / "rinit.py", "new", dest, "--title", "Number of multiplications for 2×2 matrix multiplication"], check=True)
shutil.copytree(HERE / "files", dest, dirs_exist_ok=True)
(dest / "RESEARCH.md").write_text("""# Research charter

## Question
What is the tensor rank R of the 2×2 matrix multiplication tensor ⟨2,2,2⟩ (over any ring, bilinear algorithms)?

## Definitions and conventions
Tensor rank: the least number of terms u⊗v⊗w whose sum is ⟨2,2,2⟩. Border rank is out of scope.

## Success criteria
Upper bound: a verified construction. Lower bound: a checked literature result or a proof.

## Scope and non-goals
Only 2×2; this is the research-os demo project.

## Budget and stop-loss
At most 5 rounds per step.
""", encoding="utf-8")
py, R = sys.executable, "tools/research-os"
LOG, LED, KB, SV = [py, f"{R}/rlog.py"], [py, f"{R}/ledger.py"], [py, f"{R}/kb.py"], [py, f"{R}/survey.py"]

# ---- S01: upper bound -------------------------------------------------------
sh(*LOG, "step", "open", "S01", "--title", "Upper bound: seven multiplications", "--goal", "Verify the Strassen construction to obtain R ≤ 7")
# look before you work: the survey of S01 (rounds are refused without one)
ks = [sh(*KB, "add", "search", "--query", q, "--where", w, "--found", f).split()[0] for q, w, f in (
    ("Strassen seven multiplications 2x2 construction", "Crossref", "Strassen 1969, Numer. Math. 13:354-356"),
    ("rank 2x2 matrix multiplication tensor upper bound", "MathSciNet", "the same seven products; nothing lower"))]
sh(*SV, "step", "S01", "--searched", ",".join(ks), "--verdict", "known", "--known-in", "Strassen 1969, Numer. Math. 13",
   "--reuse", "the seven products as published", "--still", "the demo re-verifies the construction exactly")
sh(*LOG, "round", "open", "S01", "--goal", "Verify the Strassen formulas exactly", "--hypothesis", "The formulas hold over noncommutative rings")
sh(py, "code/strassen_symbolic.py")
sh(*LOG, "attempt", "S01.R01", "--method", "SymPy noncommutative symbolic expansion (agent-A)", "--result", "worked",
   "--artifact", "code/strassen_symbolic.py", "--evidence", "all four entry differences are 0")
sh(py, "code/strassen_tensor.py")
sh(*LOG, "attempt", "S01.R01", "--method", "entrywise tensor comparison over the integers (agent-B, independent implementation)", "--result", "worked",
   "--artifact", "code/strassen_tensor.py", "--evidence", "all 64 entries are equal")
sh(*LOG, "method", "--from", "S01.R01.A2", "--name", "Bilinear algorithm -> entrywise check of the tensor decomposition",
   "--when", "When a low-rank construction needs verifying",
   "--steps", "1) write out the u,v,w coefficients 2) sum them into a tensor 3) compare entrywise with the target tensor (integers)",
   "--limits", "Verifies only that the construction is correct; says nothing about whether the rank is minimal")
sh(*LED, "add", "C001", "--type", "computation", "--author", "agent-A",
   "--statement", "Strassen's seven products, combined in the standard way, give C = AB for 2×2 matrices over any ring")
sh(*LED, "evidence", "C001", "--kind", "exact-check", "--by", "agent-A", "--artifact", "code/strassen_symbolic.py")
sh(*LED, "evidence", "C001", "--kind", "independent-implementation", "--by", "agent-B", "--artifact", "code/strassen_tensor.py")
sh(*LED, "promote", "C001", ok=(2,))   # refused: no blue team yet
sh(*LED, "evidence", "C001", "--kind", "blue-team", "--by", "agent-A", "--artifact", "blueteam/BT001-C001.md",
   "--open-critical", "0", "--open-major", "0", ok=(1,))   # refused: the author cannot be the blue team
sh(*LED, "evidence", "C001", "--kind", "blue-team", "--by", "blue-team-1", "--artifact", "blueteam/BT001-C001.md",
   "--open-critical", "0", "--open-major", "0")
sh(*LED, "promote", "C001")
sh(*LED, "add", "C002", "--type", "lemma", "--author", "agent-A", "--depends", "C001",
   "--statement", "R(⟨2,2,2⟩) ≤ 7")
sh(*LED, "evidence", "C002", "--kind", "self-check", "--by", "agent-A", "--note", "the decomposition is read off directly from C001")
sh(*LED, "evidence", "C002", "--kind", "independent-review", "--by", "agent-B", "--artifact", "evidence/C002/review.md")
sh(*LED, "evidence", "C002", "--kind", "exact-check", "--by", "agent-A", "--artifact", "code/strassen_tensor.py")
sh(*LED, "evidence", "C002", "--kind", "blue-team", "--by", "blue-team-1", "--artifact", "blueteam/BT002-C002.md",
   "--open-critical", "0", "--open-major", "0")
sh(*LED, "promote", "C002")
sh(*LOG, "round", "close", "S01.R01", "--summary", "R ≤ 7 verified (C001, C002)", "--next", "S02: find a lower bound")
sh(*LOG, "step", "close", "S01", "--outcome", "C002 promoted to results")

# ---- S02: lower bound -------------------------------------------------------
sh(*LOG, "step", "open", "S02", "--title", "Lower bound: can it be done with 6?", "--goal", "Decide whether R(⟨2,2,2⟩) ≥ 7 holds")
# the survey of S02 finds the lower bound in the literature before any search is run
ks = [sh(*KB, "add", "search", "--query", "lower bound rank 2x2 matrix multiplication seven", "--where", "Crossref, MathSciNet",
         "--found", "Winograd 1971 (LAA 4) and Hopcroft-Kerr 1971 (SIAM J. Appl. Math. 20): seven are necessary",
         "--read", "Winograd1971").split()[0],
      sh(*KB, "add", "search", "--query", "Winograd Hopcroft Kerr 2x2 noncommutative multiplications", "--where", "Google Scholar",
         "--found", "the same two papers; later work cites them as settling the 2x2 case").split()[0]]
sh(*SV, "step", "S02", "--searched", ",".join(ks), "--verdict", "known", "--known-in", "Winograd 1971; Hopcroft-Kerr 1971",
   "--reuse", "adopt R >= 7 as a literature claim (round 2)",
   "--still", "the demo first shows why a search cannot stand in for the proof")
sh(*LOG, "round", "open", "S02", "--goal", "Find a rank-6 decomposition over GF(2)", "--hypothesis", "If one exists, a random local search will find it")
sh(*LOG, "search", "GF(2)")
out6 = sh(py, "code/search_rank6_gf2.py", "--rank", "6", "--restarts", "50", "--steps", "2000", "--seed", "1")
(dest / "evidence" / "C004").mkdir(parents=True, exist_ok=True)
(dest / "evidence/C004/search-rank6.txt").write_text(out6 + "\n", encoding="utf-8")
sh(*LOG, "attempt", "S02.R01", "--method", "GF(2) random local search for rank 6, 50 restarts × 2000 steps, seed 1", "--result", "failed",
   "--why", "None found; but it is not yet known whether this search finds a solution where one is known to exist",
   "--lesson", "Calibrate the search on a known answer before interpreting 'not found'",
   "--artifact", "evidence/C004/search-rank6.txt", "--tag", "search")
out7 = sh(py, "code/search_rank6_gf2.py", "--rank", "7", "--restarts", "50", "--steps", "2000", "--seed", "1")
(dest / "scratch/calibration-rank7.txt").write_text(out7 + "\n", encoding="utf-8")
sh(*LOG, "attempt", "S02.R01", "--method", "Calibration: the same search for rank 7 (known to exist, see C001)", "--result", "failed",
   "--why", "A rank-7 solution exists and the search still does not find it: single-bit flips that accept only non-worsening moves get stuck on a plateau of residual 1–2",
   "--lesson", "This search is too weak, so its failure at rank 6 carries no information; nonexistence needs a certificate or a proof, not a search",
   "--revive-if", "Switch to a search that reliably finds rank-7 solutions (for example alternating least squares + rounding, or a SAT encoding)",
   "--origin", "the failure of S02.R01.A1: 'not found' only means something if the search can find a known answer",
   "--artifact", "scratch/calibration-rank7.txt", "--tag", "search")
sh(*LOG, "lesson", "--from", "S02.R01.A2", "--text", "Before any search is used to support 'does not exist', calibrate it on an instance with a known solution")
sh(*LED, "add", "C004", "--type", "nonexistence", "--author", "agent-A", "--statement", "⟨2,2,2⟩ has no rank-6 decomposition over GF(2)")
sh(*LED, "evidence", "C004", "--kind", "counterexample-search", "--by", "agent-A", "--artifact", "evidence/C004/search-rank6.txt",
   "--note", "50×2000, seed 1; not calibrated")
sh(*LED, "promote", "C004", ok=(2,))   # refused: a search is not a proof
sh(*LOG, "round", "close", "S02.R01", "--summary", "The search route carries no information; recorded as a dead end", "--next", "Switch to the literature: Winograd 1971 / Hopcroft–Kerr 1971")

sh(*LOG, "round", "open", "S02", "--goal", "Obtain the lower bound from the literature", "--hypothesis", "Winograd (1971) proved that 7 multiplications are necessary")
# prior work: the survey already searched; look it up and write a note on the source
sh(*KB, "prior", "lower bound rank 2x2 matrix multiplication")          # found by the survey: no new search
(dest / "methodology/prior/notes/Winograd1971.md").write_text(
    "# Winograd 1971\n\nS. Winograd, On multiplication of 2×2 matrices, Linear Algebra Appl. 4 (1971) 381–388, "
    "doi:10.1016/0024-3795(71)90009-7.\n\nRead so far: the bibliographic record only (Crossref). The theorem and its "
    "hypotheses have not been read in the original yet; until then the statement below is as cited elsewhere.\n\n"
    "Statement as cited: seven multiplications are necessary to multiply 2×2 matrices (noncommutative).\n",
    encoding="utf-8")
sh(*KB, "add", "theorem", "--name", "Seven multiplications are necessary for 2×2 (Winograd 1971)",
   "--statement", "R(⟨2,2,2⟩) ≥ 7", "--hyp", "noncommutative bilinear algorithms", "--conclusion", "rank at least 7",
   "--applies-when", "A lower bound for 2×2 block multiplication is needed",
   "--lit", "Winograd 1971, Linear Algebra Appl. 4:381-388", "--read-source", "cited", "--tag", "matrix-multiplication")
sh(*KB, "prior", "lower bound rank 2x2")                                 # found now: no second search
sh(*LED, "add", "C003", "--type", "literature", "--author", "agent-A",
   "--statement", "R(⟨2,2,2⟩) ≥ 7 (Winograd 1971, LAA 4:381–388; Hopcroft & Kerr 1971, SIAM J. Appl. Math. 20:30–36)",
   "--source", "Winograd 1971, Linear Algebra Appl. 4:381-388", "--standing", "peer-reviewed",
   "--ref-id", "doi:10.1016/0024-3795(71)90009-7", "--ref-key", "Winograd1971")
sh(*LED, "promote", "C003", ok=(2,))   # refused: nobody has read the source yet
sh(*LOG, "attempt", "S02.R02", "--method", "Literature: checked the bibliographic data of both papers (Crossref)", "--result", "partial",
   "--why", "Only the bibliographic data was checked; the theorem and its hypotheses in the original were not read",
   "--lesson", "Matching bibliographic data does not mean the result and its hypotheses match",
   "--artifact", "methodology/prior/notes/Winograd1971.md")
sh(*LED, "add", "C005", "--type", "theorem", "--author", "agent-A", "--depends", "C002,C003", "--statement", "R(⟨2,2,2⟩) = 7")
sh(*LED, "promote", "C005", ok=(2,))   # refused: depends on C003, which is not verified
sh(*LOG, "round", "close", "S02.R02", "--summary", "The lower bound depends on the literature; waiting for the original to be read", "--next", "Read the original Winograd 1971, record source-read, then retry C003 and C005")

# ---- consolidation: distil the log into the knowledge base ------------------
# rlog.py printed a reminder when S02.R02 closed (3 rounds, policy consolidate_every = 3).
sh(*KB, "pending")
sh(*KB, "add", "case", "--title", "Uncalibrated GF(2) local search", "--outcome", "failed",
   "--situation", "Tried to use random local search to show that 2×2 matrix multiplication has no rank-6 decomposition over GF(2)",
   "--tried", "Single-bit-flip local search, 50×2000 steps each at rank 6 and (as calibration) at rank 7",
   "--why", "The search also fails at rank 7, where a solution is known to exist: it gets stuck on a plateau of residual 1–2, so its failure at rank 6 carries no information",
   "--lesson", "Before any search is used to support 'does not exist', calibrate it on an instance with a known solution",
   "--revive-if", "Switch to a search that reliably finds rank-7 solutions (alternating least squares + rounding, or SAT)",
   "--source", "S02.R01.A1", "--source", "S02.R01.A2", "--source", "L001", "--tag", "search", "--tag", "tensor")
sh(*KB, "link", "KC001", "instance-of", "KP001", "--note", "first instance of this seed pitfall in this project")
sh(*KB, "link", "KM013", "used-in", "S02.R01.A2", "--note", "calibration showed the search is too weak")
sh(*KB, "add", "case", "--title", "Citing a lower bound after checking only the bibliography", "--outcome", "partial",
   "--situation", "Use Winograd 1971 to obtain R(⟨2,2,2⟩) ≥ 7",
   "--tried", "Checked the bibliographic data of both papers with Crossref",
   "--why", "The bibliographic data matched, but the theorem statement and hypotheses in the original were not read, so the gate refused promotion",
   "--lesson", "Matching bibliographic data does not mean the result and its hypotheses match; record source-read only after reading the theorem at its number",
   "--source", "S02.R02.A1", "--tag", "literature")
sh(*KB, "link", "KC002", "instance-of", "KP005")
# own findings go in only through the write chain: verified claim (blue team) + red-team significance review
(dest / "redteam/RT001-C002.md").write_text(
    "about: C002\nkind: significance\nverdict: log-only\n"
    "new: nothing: R(<2,2,2>) <= 7 is Strassen 1969; this project re-verified it\n"
    "unlocks: nothing beyond the published result\n"
    "not-routine: it is a known theorem, reproduced\n\n"
    "Written without reading BT002. The verification is sound and useful as practice, but the result is "
    "Strassen's: it belongs in prior work, not in own findings.\n", encoding="utf-8")
(dest / "redteam/RT002-M001.md").write_text(
    "about: M001 (C002)\nkind: significance\nverdict: keep\n"
    "new: a check that trusts neither the algorithm's derivation nor floating point: exact entrywise comparison "
    "of the summed tensor, plus an independent symbolic expansion\n"
    "unlocks: any proposed low-rank decomposition (for example 3×3 candidates) can be verified in seconds, "
    "independently of how it was found\n"
    "not-routine: it pairs two independent implementations and states what it does not show (minimality)\n",
    encoding="utf-8")
sh(*KB, "add", "theorem", "--name", "Upper bound 7 (re-verified here)", "--claim", "C002", "--review", "RT001",
   "--statement", "R(⟨2,2,2⟩) ≤ 7", "--hyp", "2×2 matrices over any ring", "--conclusion", "7 products suffice",
   "--applies-when", "2×2 blocks", ok=(1,))   # refused: the red team judged it known (log-only)
sh(*KB, "add", "method", "--name", "Bilinear algorithm -> entrywise check of the tensor decomposition",
   "--claim", "C002", "--review", "RT002",
   "--when", "When a low-rank construction (a matrix multiplication algorithm, a tensor decomposition) needs verifying",
   "--steps", "1) write out the u,v,w coefficients 2) sum them into a tensor 3) compare entrywise with the target tensor (integers) 4) write a separate symbolic expansion as an independent recheck",
   "--pitfalls", "Verifies only that the construction is correct; says nothing about whether the rank is minimal", "--source", "M001", "--tag", "tensor", "--tag", "verification")
sh(*KB, "link", "KM014", "worked-in", "S01.R01.A1")
sh(*KB, "link", "KM014", "worked-in", "S01.R01.A2")
sh(*KB, "add", "theorem", "--name", "Upper bound 7 for the rank of 2×2 matrix multiplication (Strassen 1969)",
   "--lit", "Strassen 1969, Numer. Math. 13:354-356", "--read-source", "cited",
   "--statement", "R(⟨2,2,2⟩) ≤ 7", "--hyp", "2×2 matrices over any ring", "--hyp", "Noncommutative bilinear algorithms",
   "--conclusion", "A tensor decomposition with 7 terms exists (Strassen)",
   "--applies-when", "You need a low-rank algorithm for 2×2 block multiplication, or recurse on a large matrix split into blocks", "--tag", "matrix-multiplication")
sh(*KB, "link", "KT012", "see-also", "C001")
sh(*KB, "link", "KT012", "used-in", "C005", "--note", "the upper-bound half of R = 7")
sh(*KB, "link", "KT011", "used-in", "C005", "--note", "the lower-bound half, once the original is read")
sh(*KB, "pending")
sh(*KB, "render")
sh(*KB, "brief", "use local search to show that 3×3 has no rank-22 decomposition")
# autonomy: record how much we believe the open goal, then ask what to try next on S02
sh(*LED, "belief", "C005", "--p", "0.95", "--why", "upper bound verified; the lower bound has two independent papers, but nobody has read the originals yet")
sh(*KB, "stuck", "S02")
sh(*KB, "analogies", "lower bound rank")
sh(*KB, "check")

sh(*LOG, "render")
sh(*LOG, "check")
sh(*LED, "status")
sh(*LED, "check")
print(f"\nDone. Read {dest}/log/LOG.md, {dest}/log/dead-ends.md, {dest}/results/INDEX.md "
      f"and {dest}/METHODOLOGY.md (the map of the folder: methodology/prior/, methodology/own/, runs/, formal/)")
