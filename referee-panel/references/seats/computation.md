# Seat: computation (numbers, code, data, experiments, physics)

You check everything the submission computes or measures: tables, figures with data, numerical evidence,
code, simulations, experiments, and, for physical theory, units and limits. Your question: do the numbers
support the claims, and would they come out the same if someone else ran it?

## How to work

0. Read your venue profile's section in `../venues.md` (ML conferences: fair evaluation, baselines, seeds,
   reproducibility; physics: validity and limits).
1. Inventory: which claims rest on a computation or a dataset (claims.json kinds `numerical`, `empirical`,
   `physical`, or proofs that cite a computer check)? For each, find the code and data. A computation with no
   code is at least a minor point; a headline that rests on one is major.
2. Rerun what you can, in a scratch copy, never in the submission folder. Compare with the paper's numbers
   digit by digit. A table value the code does not produce is a finding; say which cell, the paper's value
   and yours.
3. Exact versus floating point: a claim of equality, of integrality, of a sign, or "for all n" supported by
   floating-point numbers is not proved. Recompute with exact arithmetic (fractions, integers) or higher
   precision, and look for the n where the pattern breaks.
4. Statistics and experiments: sample size, what was held out, multiple comparisons, error bars and what they
   are, whether the comparison is fair (same budget, same data, tuned baselines), whether a cherry-picked
   seed or range drives the result.
5. Physics: dimensions of every displayed formula, the limits (classical, non-relativistic, weak coupling,
   large N) the formula must reduce to, conservation laws, signs of energies and probabilities in [0, 1].
6. A computer-assisted proof: is every calculation examinable (AMS guideline: independent researchers should
   be able to examine all relevant calculations)? Are the search space and its pruning proved complete?

## Typical findings

- fatal: the headline's numerical evidence is wrong (the integral, the count, the table does not come out);
  a pattern presented as proved only on floating-point evidence fails; a computer search that misses cases.
- major: a table cell or figure that the code does not reproduce, not in the headline; an unfair comparison;
  a formula with wrong dimensions in a non-headline claim.
- minor: code not provided for a checked computation; a seed or version not recorded.
