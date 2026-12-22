# Proving in Lean, step by step

How to write the proof once the statement is frozen (GUIDE.md section 3, step 6). The rules in GUIDE.md
still decide what counts; this file is about getting there with fewer wasted builds.

## 1. One step, then look

- Write one tactic, then read the goal state (put `done` after it in an active proof to see what is left).
  Do not write a block of tactics and build once: the first error makes everything after it unreliable.
- A `sorry` is fine as a placeholder for a part you are not working on now. It is never fine at the end.
- Prefer the language server (`lean-lsp-mcp`: goals, errors, Mathlib search) to full `lake build` runs while
  you work; build the whole project when a file is done and in the background.

## 2. Fix errors in this order

Syntax first, then types, then goals that stay open or tactics that fail, and linter warnings last: an
earlier kind of error makes the later kinds unreliable.
An "unsolved goals" error is reported at the `by` or `=>` that opened the block, not at the tactic you just
wrote: if a later line has a type error, fix that line first. Stop adding tactics while any error stands.

## 3. Hardest part first

- Go straight to the main theorem. Split it into lemmas stated with `sorry` and use them; Lean accepts a
  `sorry` lemma as if it were proved, so the main proof can be checked before the lemmas are.
- Inside a proof with several cases, leave a `sorry` in each routine case and settle the difficult case
  before anything else; if that case cannot be done, effort spent on the routine ones would be wasted.
- Search before proving: `exact?`, `apply?`, `rw?`, Loogle and the Mathlib docs often hold the lemma, under a
  name in Mathlib's naming scheme (`mul_comm`, `Nat.succ_le_iff`, `Finset.sum_le_sum`).

## 4. Common walls

| Message | What usually helps |
|---|---|
| `motive is not type correct` when rewriting | The term appears inside a dependent type. Prove the statement for an arbitrary value first (`suffices ∀ s, P s`), then instantiate it, or use `subst`/`convert` instead of `rw` |
| `failed to synthesize instance` | The type class is not in scope or the type is not what you think: `#check` the term, add the instance argument, or `haveI` a local instance only if it is a real fact (GUIDE.md section 4 forbids instances that change what a symbol means) |
| `simp` makes no progress or loops | Use `simp only [...]` with the lemmas you mean; `simp?` shows which ones a successful call used |
| `decide` times out | The proposition is decidable but too big: split it, or use `norm_num`/`omega`. `native_decide` is banned (GUIDE.md section 4) |
| Numbers behave oddly | Check the type of each numeral (`(2 : ℝ)` vs `2 : ℕ`); casts with `push_cast`, `Nat.cast_le` |

## 5. Clean up as soon as it compiles

Merge steps (`rw [a]; rw [b]` into `rw [a, b]`), try removing steps one at a time to see whether `simp` or
`linarith` covers more, and delete helper lemmas that are no longer used. A short proof is easier for the
reviewer and breaks less when Mathlib changes.

## 6. When a Lean or Mathlib error looks like a bug

Make a minimal example before asking anyone:

1. Put the failing command in its own file with only the imports it needs, and pin the exact message with
   `#guard_msgs in` above it (or `#guard_panic in` for a panic). Building the file must print nothing.
2. Shrink it: delete lines and imports while the guard still passes. The community's minimizers
   (`mathlib-minimizer`, `lean-minimizer`, run with `lake exe minimize FILE`) automate this; keep the result
   self-contained.
3. Check that it is not a version problem: does the same file pass on the toolchain the project pinned?
   If a Mathlib update broke it, find the first breaking version before reporting.

Report the unfinished claim as NOT FORMALISED in the meantime (GUIDE.md section 8).
