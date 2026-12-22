<!-- research-os module `math-check`. Paths below are relative to this module's folder. -->
# Checking mathematics: methods, computation, conjectures

Load this module in P3-P6 when you check a derivation, a computation or a conjecture. It is the toolbox; the
rules for what counts as evidence stay in `../../references/verification.md` and the ledger's gate. The
exact, reproducible computation rules are in `../../references/computation.md`; this module does not repeat them.

## 1. Every result passes at least two different checks

A check that repeats the method that produced the result finds nothing new. Pick two that fail differently:

| Method | What it catches | Typical use |
|---|---|---|
| A. Substitute back | wrong solution, lost root | equations, systems, ODEs, identities |
| B. Domain | division by zero, log or root of a negative, parameter outside its range | every step |
| C. Boundary and degenerate cases | endpoints, n = 0 or 1, empty set, degenerate shapes | inequalities, optimisation, geometry |
| D. Derive backwards | a forward step that only works one way | proofs, algebraic derivations |
| E. Numerical sampling | algebra slips | any formula: plug in 0, 1, -1, a fraction, an extreme |
| F. Units or degrees | terms that cannot be added | applied formulas, homogeneity in variables |
| G. Limits and special cases | wrong asymptotics, wrong constant | analysis, series, families with a parameter |
| H. An independent method | errors shared by one route | anything with two routes; the strongest check |
| I. Counterexample hunt | a statement that is false somewhere | proofs, conjectures, "for all" claims |
| J. Logic | quantifier order, hidden assumptions, circularity, a contradiction set up wrongly | every proof |
| K. Recompute differently | arithmetic or numerical error | linear algebra, statistics, numerics |

Record which two (or more) you used in the attempt (`rlog.py attempt ... --method`), so the reviewer does not
repeat them and the evidence kinds in the ledger say what was actually done.

## 2. Symbolic and exact computation

- Declare symbols with their assumptions (`x = symbols('x', positive=True)`, `n = symbols('n', integer=True)`):
  simplification and solving depend on them.
- Keep numbers exact: `Rational(1, 3)`, `sqrt(2)`, `Integer(...)`. Use floating point only at the end, for
  plotting or for a numerical check, and never as the evidence for an exact claim.
- Prefer `solveset` for the full solution set with conditions; check every solution by substitution (method A)
  because solvers can return spurious or incomplete answers.
- `simplify` may not reach a canonical form: test equality with `simplify(a - b) == 0` and, when that is
  inconclusive, with `expand`, `factor`, `trigsimp` or exact evaluation at random rational points.
- For many numerical evaluations, convert once with `lambdify` instead of calling `subs` in a loop.
- Graphs: `networkx` gives isomorphism tests, cliques, colourings, spectra and generators of standard families;
  check a graph claim on every graph of a small order before trusting it (the `graph-atlas` holds all graphs
  up to 7 vertices).
- Matrices and tensors over finite fields or the rationals: compute ranks with exact arithmetic (`sympy`
  `Matrix.rank`, or `galois`/Sage over GF(p)), never with `numpy.linalg.matrix_rank` on floats.
- Scripts used as evidence assert the property they claim (the ledger refuses one that only prints).

## 3. Hunting a counterexample

The full procedure is `../../references/computation.md` section 5. In short: state the claim and its domain;
bound the space you search and justify each symmetry you use to prune it; search small sizes first (a small
counterexample is worth more); fix the seeds and the budget before you run; check a candidate with an
independent implementation and exact arithmetic, and shrink it to the smallest one that still breaks the
claim. An empty search is reported as "none in [space] within [budget]", never as "the claim holds". A
candidate that only fails within floating-point noise is not a counterexample.

## 4. Grading numerical evidence

Grade as SUPPORTED, OPEN or REFUTED (`../../references/computation.md` section 6) with a coverage map. Spend
the probes on the places where claims die: domain edges, degenerate inputs, very large or very small
parameters, near singularities. Fix the tolerance before looking at the results. A failure within tolerance
is a near miss and is reported as one, with the tolerance analysis. Write what the computation shows and
what is still unproved in two separate sentences, so nobody later quotes the computation as a theorem.

## 5. Turning a pattern into a conjecture

1. Keep what you saw (data, range, how many cases) apart from what you claim.
2. Write the claim with every quantifier explicit and in order, the domain stated, no "for large n" without
   a threshold and no "usually".
3. Write first what would refute it: the observation or computation that would kill it. If you cannot name
   one, it is not yet a conjecture.
4. Compute the edge cases inside the domain (smallest, largest, degenerate) and report which survive. If one
   kills it, narrow the domain openly, as a revision, not silently.
5. Place it: the closest known theorem it generalises, specialises or contradicts, with a reference, or the
   search you ran that found none.
6. Label its strength honestly: a guess (weak evidence), a conjecture (the killer test was tried and it
   survived), or a statement with a proof outline. Register it in the ledger with a credence (`ledger.py
   belief`); the credence is a lead, never evidence.

## 6. Thinking about competing explanations

When data suggest a mechanism (why a sequence grows, why a search keeps failing):

- Write at least two rival explanations before testing any of them.
- For each, derive a prediction on which the rivals disagree; test that one first.
- Decide the test and its pass threshold before running it; a threshold chosen after seeing the result is
  not a test. Record a change of plan as a change, with the reason.
- Rate the evidence for the claim actually made (an observed pattern, a mechanism, a general law) and say
  which of these it is.

## 7. Reading a claimed result critically

Before using someone's result, or your own from an earlier session: Is the statement exactly what is used
(hypotheses, quantifiers, constants)? Was it proved, computed or only observed? Is the evidence independent
of the claim's author? Does the conclusion go beyond what the evidence covers? Where is it weakest, and
would that weakness change what you do next? Write the answers in the claim's notes or the literature note.
