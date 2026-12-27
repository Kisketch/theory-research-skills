# Verification: what counts as a sufficient check

## 1. Levels

| Level | Name | Evidence kind | What it requires |
|---|---|---|---|
| V0 | Idea | — | Just written down |
| V1 | Self-check | `self-check` | The author re-derived it, computed small examples, checked limits and units |
| V2 | Independent check | `exact-check` | Exact arithmetic (integers, rationals, finite fields, symbolic); no conclusion drawn from floating point |
| | | `independent-method` | A different algorithm or derivation reached the same result |
| | | `independent-implementation` | Separately written code (not a re-run of the same code, and sharing no core functions) |
| | | `independent-review` | A reviewer with a fresh context read every line of the proof and left no gap |
| | | `coverage-map` | Numerical probe with parameter ranges, sample counts, seeds and edges all recorded |
| V3 | Survived attack | `counterexample-search` | Bounded search over a declared space, pruning justified, nothing found |
| | | `blue-team` | Blue-team report with 0 open critical and 0 open major issues |
| V4 | Machine-checkable | `certificate` | A certificate that a small independent checker verifies |
| | | `formal` | `lean_audit.py verify` passed: the project compiled with `lake build`, no `sorry` or banned construct, only standard axioms, only Mathlib-level libraries, the statement is not vacuous (non-vacuity witness) and was compared with the informal one and frozen by someone other than the prover (the `lean` module) |
| V5 | External confirmation | `external` | Peer-reviewed publication, or independent reproduction by another person |
| L | Literature | `source-read` | The statement and all its conditions were read in the original source, and the conditions were confirmed to apply |

**Independent** means: a different person, or an agent session with a fresh context, that did not see the
author's own proof write-up or log entries first. An independent implementation shares no core code with the first one. Two checks
in the same session count as one.

## 2. What each claim type needs (`policy.toml` defaults)

| Type | What kind of claim | Required evidence | Minimum level |
|---|---|---|---|
| `computation` | A finite, exactly checkable fact ("this decomposition is correct") | exact-check + (independent method or independent implementation) + blue team | V2 |
| `counterexample` | An explicit object that refutes a statement | exact-check + independent implementation | V2 |
| `lemma` / `theorem` | A proof | self-check + independent review + (counterexample search or exact-check) + blue team; a theorem should also have `formal`, otherwise it is stamped NOT FORMALISED | V3 |
| `nonexistence` | "No object with property P exists (in space S)" | one of: certificate, formal, independently reviewed proof; plus blue team | V3 |
| `numerical` | Numerical evidence | coverage-map + (independent implementation or method); always stamped SUPPORTED (not a proof) | V2 |
| `literature` | Someone else's result. Needs `--source` (with the theorem number), `--ref-id` (DOI, arXiv id, ISBN or publisher URL), `--standing` (grades in `sources.md` §3) and, for a formula, `--spot` with a value the source itself states | source-read + reference-check; standing formalized, peer-reviewed or checked | L |

**A search that found nothing does not show nonexistence.** `nonexistence` does not accept
`counterexample-search` as its main evidence. An exhaustive search MUST be turned into a certificate: state
the space, prove the symmetry reduction, and keep the enumeration code and a record that a small independent
checker can replay.

## 3. Checklists by claim type

Each box MUST be ticked, or the claim's notes MUST say why the item does not apply.

### Computation claims
- [ ] Exact arithmetic; if floating point was used along the way, the final result is rechecked exactly.
- [ ] A second, independent implementation (preferably a different language or a different algorithm) gives
      the same result.
- [ ] The hash and source of the input data are recorded.
- [ ] Small cases agree with known results.
- [ ] The assertion is the right one: the code checks the property to be proved, not a weaker property.

### Proofs
- [ ] The order and range of every quantifier match the definitions in `RESEARCH.md`.
- [ ] Every external result used is a `literature` claim whose conditions were checked one by one.
- [ ] Boundary and degenerate cases are checked separately (n = 0, 1; the zero matrix; the empty set;
      characteristic 2; ...).
- [ ] No circular reasoning (nothing depends on the statement being proved or an equivalent of it).
- [ ] Small cases are verified by computation.
- [ ] At least two independent checking methods were used, and the claim's notes name them (methods A–K in
      `../modules/math-check/GUIDE.md` §1).

### Numerical claims
- [ ] Extremes and boundaries are tested before typical values.
- [ ] Coverage map: which regions were tested and which were not; seeds and precision.
- [ ] The outcome is graded SUPPORTED / OPEN / REFUTED; only REFUTED can become a counterexample, and only
      after an exact recheck.
- [ ] The numerical statement and the statement to be proved are written separately.

### Literature claims
- [ ] The theorem itself was read in the original source (not an abstract or someone else's paraphrase).
- [ ] Theorem number, page and every hypothesis are recorded.
- [ ] Each hypothesis is confirmed to hold in this project (field, characteristic, dimension,
      commutativity, ...).
- [ ] The authors, title, year and identifier match Crossref, arXiv or the publisher (`integrity.md` §1).

## 4. What MUST NOT raise a level

- A longer explanation, more confidence, or more re-runs of the same code.
- Another model "agreeing" (without an independent derivation it is not `independent-review`).
- A claim found online (unless it is a reliable primary source, which is then handled as `literature`).
