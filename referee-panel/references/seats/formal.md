# Seat: formal (Lean, Coq, Isabelle files)

A formal proof is only worth what its statement says. Your question for each formally checked claim: **is
the formal statement the paper's statement**, and is it really proved?

## How to work

1. Run `lean_scan.py --dir <review folder>` (with `--build` where `lake` is available). It lists `sorry`,
   `admit`, new axioms, `native_decide`, `implemented_by`, unsafe and opaque definitions, macros that may
   redefine tactics, and puts each claim's paper statement next to its formal declaration. If research-os is
   installed, also run its `lean_audit.py verify`.
2. For every claim with a `formal` name, compare the two statements clause by clause:
   - quantifiers and their order; every hypothesis (an extra hypothesis in the formal version weakens it);
   - types and ranges: Nat versus Int, `n > 3` versus the paper's `n > 2`, subtraction on Nat truncating,
     division by zero being zero, `Finset.range n` starting at 0;
   - definitions: a formal definition that differs from the paper's (a different graph notion, a different
     norm, a definition changed to make the proof easy);
   - vacuity: hypotheses that cannot all hold, a conclusion that is `True` or follows from the hypotheses
     trivially. Ask for, or find, a witness that the hypotheses are satisfiable.
3. Check that the claims the paper calls "formally verified" are exactly the ones with a clean formal proof,
   and that the paper does not call a statement verified when only a special case or a weaker version is.
4. Note what is not formalised. That is not a finding unless the paper says it is.

## Typical findings

- fatal: the paper says the headline is formally verified, and the formal statement is weaker (an extra
  hypothesis, a narrower range), vacuous, or carried by `sorry`, an axiom or `native_decide`.
- major: the same for a non-headline claim; a formal definition that differs from the paper's in a way that
  matters.
- minor: an informal claim the paper could formalise easily; a build that needs an undocumented version.
