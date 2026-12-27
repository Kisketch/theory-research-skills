# Methods distilled from upstream projects

The practices below were distilled from the projects you listed, paraphrased and adapted to research; no
upstream text is copied. Each section names its source. The full upstream versions can be read after
installing them with `install_upstream.py` (optional); licences are listed in `integrations.md`. The
table at the end shows where each practice is enforced in research-os. The working versions an agent follows
are in `../../research-os/modules/methods/GUIDE.md`, `../../research-os/modules/math-check/GUIDE.md` and `../../research-os/modules/lean/references/proving.md`.

## 1. Think before acting (Karpathy-style coding guidelines, multica-ai/andrej-karpathy-skills)

- **Think before writing**: state your assumptions. If a request has two readings, write down both instead
  of silently picking one; if something is unclear, ask.
- **Simplicity first**: write only the code the problem needs; add no abstraction for imagined needs.
- **Surgical changes**: change only what the goal requires; no refactoring on the side.
- **Goal-driven**: write every step as "do X → check: Y", where Y is a check that can be run. In research, Y
  is the "check" column of the plan table.

## 2. No completion claim without fresh evidence (obra/superpowers: verification-before-completion)

Before saying "it holds / it is fixed / the computation is done", MUST rerun the check on the **current**
state and put its output into the evidence. "It was right when I ran it earlier" does not count; after any
change, rerun. research-os makes this a hard rule through evidence hashes.

## 3. Find the root cause first (obra/superpowers: systematic-debugging)

When something fails: reproduce it, narrow it down, find the root cause, then fix it. Two or more
"fixed, then broken again" cycles in a row mean the underlying assumption is wrong: stop and re-understand
the problem. For the research log this means `--why` MUST state the root cause.

## 4. Diverge, then converge; plans must be executable (obra/superpowers: brainstorming, writing-plans)

When framing a problem, first list several possible routes with the cost of each, then choose. Write the
plan down to the level where every step has a defined output and a check, so that someone else could
execute it from the plan alone.

## 5. Settle decisions one question at a time (mattpocock/skills: grilling)

Arrange the decisions to be made as a decision tree. Ask one question at a time, each with a recommended
answer and the reason for it. Look up facts yourself; ask the human only for decisions that need a human.
P0 framing in research-os fills `RESEARCH.md` this way.

## 6. Smallest complete change (DietrichGebert/ponytail)

Every change is the smallest step that stands on its own and can be checked as soon as it is done. Split a
large change into a series of small ones, each leaving the work in a working state.

## 7. Rhythm of Lean proofs (leanprover/skills: lean-proof; cameronfreer/lean4-skills)

- Advance one step at a time and look at the goal state after each step.
- Fix errors in this order: syntax → types → unsolved goals → linter warnings.
- Do the hardest case first; it decides the shape of the whole proof.
- Errors like "motive is not type correct" often require generalizing the goal before the induction.
- Search Mathlib before starting a proof.
- Compile after every step. A Lean file you have not compiled is a draft; never report it as a proof
  (`lean_audit.py verify`, the lean module R1).
- **Never change the statement**: when a proof will not go through, MUST NOT quietly weaken the theorem.
- Cycle: plan → work → checkpoint → review → replan. When trying to disprove something, first try to
  construct a counterexample.

## 8. The proof must match the formal statement (project-numina/numina-lean-agent; Axiomatic-AI/ax-prover-base)

- Check, as a separate step, whether the proof really proves the given formal statement.
- Try to disprove (find a counterexample) before investing in a proof.
- Separate the roles: the one who proposes the proof, the compiler check, and the reviewer (who checks only
  that the statement is preserved and that there is no `sorry` or cheating).
- Keep failures as a lab notebook and read it before the next attempt. In research-os, the log and the blue
  team implement these four roles.

## 9. At least two independent checking methods (Wholiver/Math.Skill)

Available checking methods:

| Code | Method | Code | Method |
|---|---|---|---|
| A | Substitute back into the original | G | Limits and special cases |
| B | Domain and conditions | H | An independent second solution |
| C | Boundary and extreme values | I | Counterexample search |
| D | Reverse derivation | J | Logic and quantifier check |
| E | Numerical sampling | K | Computational consistency |
| F | Dimensions (units) | | |

Every claim MUST be checked with at least two mutually independent methods, and the record MUST name the
two. This corresponds to the V1 `self-check` and the V2 independent evidence in the ledger.

## 10. Discipline for counterexample search and numerical evidence (chaobo8484/MathX-math-model-skills: counterexample-search, numerical-verification)

- Counterexample search: search a declared, bounded space; justify every pruning; fix the seeds; recheck
  every candidate with an independent method and shrink it to a minimal counterexample where possible. When
  nothing is found, the only allowed statement is "not found in this space within this budget", never "the
  assertion holds".
- Numerical verification: grade the outcome SUPPORTED / OPEN / REFUTED with a coverage map; test extremes
  first; write the numerical statement and the statement to be proved separately.

## 11. Scientific critique (K-Dense-AI/scientific-agent-skills: scientific-critical-thinking, hypothesis-generation)

Separate observation, inference and hypothesis. For each hypothesis, write down an observation that would
refute it. Guard against confirmation bias by deliberately looking for evidence that disagrees with your own
conclusion.

## Where these practices live in research-os

| Practice | Where it is enforced |
|---|---|
| Think before writing; goal-driven steps | The "check" and "stop-loss" columns of `plan/plan.md` |
| No completion claim without fresh evidence | Evidence hashes; a changed file voids its evidence; `ledger.py check` |
| Root cause; failure notebook | `rlog.py attempt --why --lesson`; `log/dead-ends.md` |
| One-question-at-a-time framing | P0 and `RESEARCH.md` |
| Prover, checker and reviewer kept separate | The independence rule; the blue-team subagent |
| Never change the statement | `ledger.py restate` voids old evidence; `lean_audit.py freeze` / `statements` |
| Two independent checks | The evidence combinations the gate requires |
| Search ≠ proof | `nonexistence` does not accept a search as its main evidence |
