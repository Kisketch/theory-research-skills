# Demo project: how many multiplications does 2×2 matrix multiplication need?

A small but complete research-os project that runs from start to finish with one command (about 10 seconds; needs sympy):

```bash
python run_demo.py /tmp/strassen-demo
```

The target folder must not exist yet. When the run ends, read `/tmp/strassen-demo/log/LOG.md`, `log/dead-ends.md`, `log/methods.md`, `results/INDEX.md` and `ledger/claims.jsonl`.

## What it demonstrates

| Feature | In the demo |
|---|---|
| Steps and rounds | S01 (upper bound): one round; S02 (lower bound): two rounds |
| Survey before each step | Two recorded searches per step (KS001-KS004); both steps are found `known` (Strassen 1969; Winograd 1971, Hopcroft-Kerr 1971), and each round opens only because `--still` says why the demo works on them anyway |
| Successful attempts and a method record | Noncommutative symbolic expansion + an independent entrywise tensor comparison; recorded as method M001 |
| Gate refusal: no blue team | The first `promote` of C001 is refused |
| Gate refusal: the author as their own blue team | `--by agent-A` is rejected outright by the ledger |
| Promotion | C001 (computation) and C002 (lemma, depends on C001) pass |
| Failed attempts and their root cause | A GF(2) random search for rank 6 finds nothing. **Calibration**: the same search cannot even find rank 7, which is known to exist, so "not found" carries no information |
| Lesson | L001: before a search is used to support "does not exist", calibrate it on an instance with a known solution |
| Gate refusal: a search is not a proof | C004 (nonexistence) has only search evidence and is refused |
| Gate refusal: the source was not read | C003 (literature lower bound) had only its bibliographic data checked, with no `source-read`, and is refused |
| Dependencies | C005 (R = 7) depends on the unverified C003 and is refused |

The final state is honest: the upper bound is verified, and the lower bound still needs the original paper to be read. This is what the rules are for: nothing unchecked reaches `results/`, and the log records why each item did not get in and what the next step is.

The bibliographic data of the two lower-bound papers was checked with Crossref:
Winograd, *On multiplication of 2 × 2 matrices*, Linear Algebra Appl. 4 (1971) 381–388, doi:10.1016/0024-3795(71)90009-7;
Hopcroft & Kerr, *On minimizing the number of multiplications necessary for matrix multiplication*, SIAM J. Appl. Math. 20 (1971) 30–36, doi:10.1137/0120004.
The upper-bound construction: Strassen, *Gaussian elimination is not optimal*, Numer. Math. 13 (1969) 354–356, doi:10.1007/BF02165411.

## Curation (long-term memory)

When the third round closes, `rlog.py` prints a reminder: 3 rounds closed since the last consolidation, 9 items not yet distilled. The demo then shows curation:

1. `kb.py pending` lists the 9 items: two successful computations, one method, two failed searches, one lesson, one literature attempt that checked only the bibliography, and two verified claims.
2. The failed searches become case KC001, linked to the seed pitfall KP001 (treating an uncalibrated search failure as nonexistence).
3. The bibliography-only attempt becomes case KC002, linked to KP005 (citing a theorem without checking its hypotheses).
4. The entrywise tensor check becomes own method KM014 through the write chain: C002 is verified (blue team)
   and the red team's significance review RT002 says keep (it verifies any proposed decomposition,
   independently of how it was found). It is recorded as having worked in two attempts.
5. The verified C002 itself is refused as an own theorem: the red team's review RT001 says `log-only`,
   because R(⟨2,2,2⟩) ≤ 7 is Strassen's 1969 result, reproduced. It goes into prior work instead (KT012,
   `--lit "Strassen 1969" --read-source cited`), next to Winograd's lower bound (KT011), which the survey of S02
   found (KS003, KS004) before any search was run, and a note in `methodology/prior/notes/`; a second `kb.py prior` finds
   both without searching again.
6. `kb.py render` writes `methodology/HANDBOOK.md`, the prior and own pages, and `METHODOLOGY.md`.
7. Finally, `kb.py brief "use local search to show that 3×3 has no rank-22 decomposition"` lists KP001 and KM013 (calibrate a search before trusting it) first, and this project's KC001 after them. This is exactly what the next problem (3×3) should see before work starts.

## Exploration aids at the end

- `ledger.py belief C005 --p 0.95` records a credence for the open goal; the gate never counts it as evidence.
- `kb.py stuck S02` reads the failures of the stuck step together and ranks the next approaches.
- `kb.py analogies "lower bound rank"` lists methods, theorems and pitfalls that look structurally similar.
