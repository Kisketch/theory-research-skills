# Computation: exact, reproducible, independently checkable

In theoretical research a computation is evidence, not a demonstration. It MUST be:

- **exact**: no conclusion rests on floating point;
- **reproducible**: command, seed, versions and output hashes are recorded;
- **independently checkable**: a second implementation or a small checker can confirm it.
- **self-checking**: the script asserts the property it claims, so it fails when the property fails. A
  script that prints two polynomials and calls them "a coprime pair" is not a check;
  `assert sympy.gcd(p, q) == 1` (over the ring you claim, and modulo each prime you claim) is. When the claim
  is geometric ("the two loci meet in codimension at least 2"), assert that, not a weaker proxy such as the
  sets being different. `ledger.py evidence` refuses a script with no assertion.

## 1. Exact arithmetic

| Objects | Tools |
|---|---|
| Integers, rationals | Python `int` / `fractions.Fraction`, SymPy `Rational`, PARI/GP, SageMath |
| Finite fields | Hand-written mod-p arithmetic, or `galois`, SageMath `GF(p)`, FLINT |
| Polynomials, symbolic expressions | SymPy, SageMath, Singular, Macaulay2 |
| Linear algebra | SymPy `Matrix` (over the rationals), SageMath, FLINT (`python-flint`) |
| When floating point cannot be avoided | `mpmath` interval arithmetic, or floating point to find candidates and exact arithmetic to decide |

Rule: every decision (equality, being zero, rank, positive definiteness, ...) MUST be made with exact
arithmetic. Floating point may only be used to **find** candidates.

## 2. Reproducible

Each computation appears in the log's `--artifact` list with at least the script and its output file. The
script MUST start with a header like this:

```python
# S03.R02.A1  purpose: ...   run: python code/search_rank6.py --seed 1 --budget 1e7
# requires: python 3.12, sympy 1.13   input: data/raw/tensor.json (sha256 ...)
```

Fix and record the seed of every random process; record how parallel work was split; write checkpoints for
long computations.

Before a search or enumeration that a line of attack depends on, write down the size of the space and the
expected running time. If it cannot finish within the budget, do not start it: find structure that shrinks
the space, or ask the human. A search that cannot be completed proves nothing (`exploration.md` §3).

Exploratory plots made from a computation (parameter sweeps, small-case pictures) go in `scratch/figures/`
and are logged with `--artifact` on the attempt they informed. A plot that is part of a claim's evidence
(for example a coverage map) goes in `evidence/C###/` instead. See `project-layout.md`, "Where figures go".

## 3. Independent implementation

"Independent" MUST mean really independent:

- a different algorithm (for example, one implementation expands the polynomials, the other substitutes
  random integers and reduces modulo several primes);
- or a different language or library;
- no reuse of the first implementation's core functions, and no code copied from it;
- preferably written by another session (a fresh context) that is given only the statement, not the first
  implementation's code.

Record `independent-implementation` only when both implementations give the same result.

## 4. Certificates

Produce a certificate whenever one exists. A certificate is a small file that a **very short, easily read**
checker can verify. Examples:

| Claim | Certificate | Checker |
|---|---|---|
| A tensor decomposition exists (rank ≤ r) | The factor matrices (integers) | Expand the sum and compare term by term (a few dozen lines) |
| A polynomial identity | The expanded coefficients | Symbolic expansion and comparison |
| Infeasibility (linear programming / SAT) | A Farkas certificate / a DRAT proof | An existing proof checker (drat-trim, etc.) |
| Irreducible, nonzero | A witness modulo p | Recompute with modular arithmetic |

Put the checker itself in `evidence/C###/` and keep it as short as possible; its correctness MUST be
confirmable by reading its code.

## 5. Counterexample search

Run it as a bounded, auditable procedure:

1. **Declare the space**: the set searched (field, size, coefficient range), which symmetry reductions are
   used, and why each reduction loses no solution.
2. **Extremes before typical cases**: boundary, degenerate and smallest-size cases first.
3. **Fix the seeds** and record the budget (number of trials, time).
4. **If a candidate is found**: recheck it with exact arithmetic and an independent implementation; shrink
   it to a minimal counterexample where possible.
5. **If nothing is found**: the only allowed conclusion is "no counterexample found in [space] within
   [budget]". Record it as `counterexample-search` evidence and **never write "therefore it holds"**. It can
   raise the credence of a conjecture; it cannot turn a conjecture into a theorem.

## 6. Grading numerical evidence

| Grade | Meaning | Where it goes |
|---|---|---|
| SUPPORTED | Everything agrees within the recorded coverage | A `numerical` claim, stamped "not a proof" |
| OPEN | Results disagree, precision is insufficient, or coverage is incomplete | The log, as `inconclusive` |
| REFUTED | A point that disagrees was found | After an exact recheck, a `counterexample` claim |

The coverage map MUST state: parameter ranges, sampling method, number of samples, precision, and the
regions skipped. Keep the numerical statement separate from the mathematical statement to be proved.

## 7. Common errors (all on the blue-team checklist)

- The code checks a weaker assertion than the one to be proved (only the diagonal entries, only one random
  point).
- Integer overflow; a forgotten reduction mod p; ignoring that 1 + 1 = 0 in characteristic 2.
- A symmetry reduction used without proof.
- Floating-point comparison `== 0`.
- Treating "the search program finished without error" as "the search space was covered" (check the counts).
