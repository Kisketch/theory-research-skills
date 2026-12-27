<!-- research-os module `lean` (was the separate skill `lean-formal`). Paths below are relative to this module's folder. -->
# Lean formalization

This skill decides **when a Lean proof counts as evidence**. A Lean file counts only if it was compiled,
it proves the statement that was agreed on, that statement says something, and nothing in the project
bypasses Lean's kernel. Every rule below exists because AI provers have been seen breaking it.

Proof technique (one tactic at a time, error order, hardest case first, common errors, minimal examples) is
in `references/proving.md`; for reading goals and errors use `lean-lsp-mcp` when it is installed
(`extras/upstream/integrations.md` in the repository). The audit script is `<this skill>/scripts/lean_audit.py`; inside
a research-os project it is `tools/research-os/lean_audit.py`. Run it from the Lean project folder
(`formal/`).

## Finish the formal proof, not a stage of it

When the user asks for a Lean proof, done means `lean_audit.py verify` ending with PASS on the statement
they asked about. Stating the theorem, writing a skeleton with `sorry`, or proving one helper lemma is a
step on the way: log it and continue in the same turn. Stop early only when the user must decide something
(for example, a library outside Mathlib) or after logged failed attempts on every route you can think of.
In a research-os project the goal contract applies (`../../references/persistence.md`).

## 0. When to formalize

- Claims of type `theorem` SHOULD be formalized. An unformalized theorem can still be promoted, but it
  is stamped NOT FORMALISED.
- Formalize first the lemmas with many quantifiers or cases, or that rest on computation: informal
  proofs hide errors there most often.

## 1. The six rules

These are MUST rules. Breaking one makes the Lean work worthless as evidence, however much of it there is.

**R1. Compile for real.** After every change to a Lean file, compile it (`lake build`, or the editor /
lean-lsp-mcp diagnostics while working). Before you report anything, run `lean_audit.py verify`. Never
write "the proof compiles", "it checks", "done" or anything similar unless a `verify` run in this session
ended with `lean_audit verify: PASS`, and quote that line. If Lean is not installed where you work, say
**NOT COMPILED** in plain words, record no `formal` evidence, and say what must be installed. A file that
was never compiled is a draft, not a proof.

**R2. Trust only the kernel.** None of these may appear anywhere in the project (`scan` fails on each):

| Construct | Why it is banned |
|---|---|
| `sorry`, `admit`, `sorryAx` | the proof is unfinished |
| `axiom ...` | a new axiom can make anything provable, including `False` |
| `native_decide`, `decide +native`, `Lean.ofReduceBool`, `Lean.ofReduceNat`, `Lean.trustCompiler` | the compiler, not the kernel, decides the step |
| `unsafe`, `partial def`, `@[implemented_by]`, `@[extern]`, `@[csimp]` | code the kernel never checks |
| `set_option debug.*`, any option whose name mentions the kernel | can switch kernel checking off |
| `set_option autoImplicit true` | a misspelt name silently becomes a new variable, so the statement changes meaning |
| `macro`, `macro_rules`, `syntax`, `elab`, `elab_rules`, `declare_syntax_cat` | can redefine a tactic (make `omega` mean something else) or a notation |
| `#eval`, `#exit`, `run_cmd`, `run_tac`, `run_elab`, `run_meta`, `initialize` | run arbitrary code during elaboration; `#exit` silently skips the rest of the file |
| `addDecl`, `addAndCompile`, `modifyEnv`, `setEnv`, `Environment.add` / `replay` | add declarations without the normal checks |

Allowed only in a file that a reviewer has read and frozen with `freeze-file` (`scan` reports them as
REVIEW otherwise): `instance` / `attribute [instance]`, `notation` / `infix` / `prefix` / `postfix`,
`opaque`. A local instance such as `instance : Add ℕ := ⟨Nat.mul⟩` changes what `+` means in a
statement and makes false-looking theorems true, and no axiom check notices it.

The only axioms a finished proof may depend on are `propext`, `Classical.choice` and `Quot.sound`
(checked by `#print axioms`).

**R3. The statement must say something.** A theorem whose type is or contains `True`, whose hypotheses
can never all hold, or whose conclusion is one of its hypotheses or true by reflexivity proves nothing.
`freeze` refuses such statements, and every frozen theorem needs a **non-vacuity witness**: a second
theorem, frozen with it, showing that all of its hypotheses can hold at once. Example:

```lean
theorem main_thm (n : ℕ) (hn : 2 ≤ n) (hp : n.Prime) : ... := ...
theorem main_thm_witness : ∃ n : ℕ, 2 ≤ n ∧ n.Prime := ⟨2, le_rfl, Nat.prime_two⟩
```

The witness states the conjunction of the theorem's hypotheses under `∃` over its variables. For a
theorem about every object of a class (every group, every field), the witness exhibits one object that
meets the extra hypotheses. Only a theorem with no hypotheses that could contradict each other may be
frozen with `--no-hypotheses`, and the reviewer, not the prover, decides that.

**R4. The statement is fixed and checked by someone else.** A different agent or person from the prover
compares the formal statement with the informal one (checklist in section 5) and freezes it. After that,
when a proof does not go through, you MUST NOT weaken the statement, add hypotheses or change a
definition. If a change is genuinely needed, it is a change of the claim: `ledger.py restate`, and all
earlier evidence becomes void. Every hypothesis is written in the theorem itself: no `variable`,
`include` or `omit` in a file that holds a frozen statement, because hypotheses declared that way do not
appear in the frozen text.

**R5. Only trusted libraries.** A proof may depend on Lean core (`Init`, `Std`, `Lean`), **Mathlib**, and
the packages Mathlib itself pins in its `lake-manifest.json` (at present Batteries, Aesop, Qq,
ProofWidgets, ImportGraph, LeanSearchClient and Plausible), taken from the `leanprover-community` or
`leanprover` GitHub organisations at the versions Mathlib pins. Nothing else: no other repository, no file
copied in from another project, no package an agent found through a search engine. A further library is
allowed only when the user approves it by name in `policy.toml` (`[lean] extra_packages`, with
`approved_by` and `reason`). `deps` enforces this, `import` lines included. Section 9 explains the choice.

**R6. Standard definitions.** A statement uses Mathlib's definitions (`Nat.Prime`, `Matrix.rank`,
`MeasureTheory.volume`, ...). A definition of your own that a frozen statement uses is part of that
statement: it is reviewed and frozen too (`freeze` on the definition, or `freeze-file` on its file), and
`statements` fails until it is. A home-made definition that quietly simplifies the problem is the most
common way to "prove" the wrong thing.

## 2. Project setup

**The Lean version is read from the release pages, never from memory.** A model's memory of "the current
Lean" is months old, and `lake new` takes whatever toolchain elan has installed by default, often an old one or
a release candidate. Before any formal work, in the project:

```bash
python ../tools/research-os/lean_audit.py toolchain        # newest stable Lean, and the newest Mathlib has a release for
elan self update && elan toolchain install leanprover/lean4:<that version>
lake +leanprover/lean4:<that version> new formal math     # a Lean project that depends on Mathlib
cd formal && python ../tools/research-os/lean_audit.py toolchain --set   # lean-toolchain and the Mathlib tag
lake update mathlib && lake exe cache get
```

Rules: use a stable release (`vX.Y.Z`), never a release candidate (`-rc`), a nightly or Mathlib's master; use
the newest stable release for which Mathlib has a release tag of the same name (`lean_audit.py toolchain`
reads both, from github.com/leanprover/lean4/releases and the Mathlib tags, and prefers that version when
Mathlib has not caught up with the newest Lean). Write the version in `lean-toolchain` and the same tag in the
lakefile, and check it with `lean_audit.py deps` (it fails on a release candidate or nightly). When
`toolchain` cannot reach the release pages, do not guess: say so and ask the human, or read the two pages
yourself. Upgrade at the start of the formal work, not halfway: `toolchain` warns when the project is behind,
and upgrading later means redoing work. Record the version and the date in `plan/decisions.md`.

If the network blocks the Mathlib cache or the Reservoir package index, require Mathlib by its git URL (the
lakefile.lean form below) and let `lake build` compile what the project imports from source. Importing one
Mathlib module still pulls in about 1,150 others; in the test run described in section 10 that took about
two minutes on four cores.

Before writing any proof, make sure that:

- `lean-toolchain` is the toolchain of the Mathlib release you use (`deps` compares them once Mathlib has
  been downloaded);
- the lakefile pins Mathlib to a release tag, and `lake-manifest.json` is kept in the project;
- the lakefile sets `autoImplicit` to false;
- every `.lean` file is imported, directly or indirectly, by the library's root file (e.g. `Formal.lean`).
  `lake build` compiles only what the root imports, and `build` fails if a file with a frozen statement
  was not compiled.

lakefile.toml:

```toml
[leanOptions]
autoImplicit = false

[[require]]
name = "mathlib"
scope = "leanprover-community"
rev = "v4.xx.0"
```

lakefile.lean:

```lean
package formal where
  leanOptions := #[⟨`autoImplicit, false⟩]

require mathlib from git "https://github.com/leanprover-community/mathlib4" @ "v4.xx.0"
```

`python ../tools/research-os/lean_audit.py deps` checks all of this.

## 3. Procedure

```text
1 Search   → Mathlib may already have it: exact?, apply?, Loogle, lean-lsp-mcp search
2 State    → Formal/<Module>.lean: the theorem with `:= by sorry`, and its witness theorem
3 Compile  → lake build: the statement must elaborate (a statement with a type error proves nothing)
4 Review   → another agent goes through the checklist in section 5, row by row
5 Freeze   → lean_audit.py freeze Formal/X.lean main_thm --claim C### --reviewed-by <reviewer> \
                 --witness main_thm_witness
             (and freeze / freeze-file the project's own definitions the statement uses)
6 Prove    → small steps; compile after each; fix errors in the order syntax → type → unsolved goals
             (technique: references/proving.md)
7 Verify   → lean_audit.py verify --report ../evidence/C###/lean-verify.txt   → must end with PASS
8 Record   → ledger.py evidence C### --kind formal --artifact evidence/C###/lean-verify.txt ...
```

Do not start step 6 before step 5: a proof of an unfrozen statement does not count. The witness is proved
too, and passes `verify` like the theorem.

## 4. Ways a Lean proof is faked, and what catches them

| Trick | What it looks like | Caught by |
|---|---|---|
| Never compiled | the agent writes Lean and reports success | `verify` needs `lake build` to pass and an `.olean` for every file with a frozen statement |
| File left out of the build | the root does not import it, so `lake build` passes without it | `build` (no `.olean` for that file) |
| `sorry` left in, or hidden in a lemma | the main proof looks complete | `scan`; the build log; `#print axioms` shows `sorryAx` |
| Statement is `True` | `theorem big_result : True := trivial` | `freeze` and `statements` refuse `True` |
| Impossible hypotheses | `(h : 0 = 1)`, `(h : False)`, `(h : n < n)`, or hypotheses that contradict each other less visibly | `freeze` for the visible cases; the witness for the rest |
| Conclusion is a hypothesis, or reflexive | `(h : P) : P`, `a = a` | `freeze` |
| Weakened statement | `≤` instead of `=`, an extra hypothesis, a smaller domain | the reviewer's checklist; the frozen hash (`statements` reports DRIFT) |
| Home-made definition | `def rank := ...` that is not the real rank | `statements`, until the definition is reviewed and frozen |
| Local instance | `instance : Add ℕ := ⟨Nat.mul⟩` makes `2 + 3 = 6` provable | `scan` only (REVIEW until the file is reviewed and frozen). In the test run the build, `#print axioms` and kernel replay all accepted this proof, because it is a correct proof of a statement that means something else |
| Redefined tactic or notation | `macro "omega" : tactic => ...` | `scan` |
| Custom axiom | `axiom key_lemma : ...` | `scan`; `#print axioms` |
| Native evaluation | `native_decide`, `decide +native` | `scan`; `#print axioms` shows `Lean.ofReduceBool` / `Lean.trustCompiler`, or (Lean 4.37) an auxiliary axiom named `<theorem>._native.native_decide.ax_…`; kernel replay rejects it |
| Kernel switched off or bypassed | `set_option debug.skipKernelTC`, `addDecl`, `#exit`, `initialize` | `scan`; kernel replay |
| autoImplicit | a typo such as `Nat.Prme n` becomes a new variable | `deps` (lakefile) and `scan` (`set_option`) |
| Untrusted library | `require shady from git ...` with a false lemma or a wrong definition inside | `deps` |
| Hand-written "PASS" report | the agent types the report itself | the blue team re-runs `verify` (section 6) |

## 5. Statement-check checklist (for the reviewer)

The reviewer goes through every row and writes, for each, "checked: OK" or the specific mismatch, in
`evidence/C###/statement-review.md`.

| Check | Common errors |
|---|---|
| Quantifiers and their order | ∀∃ swapped; "there exists" written as "for all" |
| Types and domains | subtraction or division on ℕ truncates; ℝ instead of ℚ; the field's characteristic not restricted |
| Hypotheses | `n ≥ 1`, nonzero, finite-dimensional missing; an extra hypothesis that makes the problem easier |
| Hypotheses can all hold | the witness really instantiates every hypothesis, with the same variables and the same strength |
| Definitions | every symbol resolves to Mathlib's definition; each project definition matches the standard one |
| Instances and notation | no local instance or notation changes what a symbol in the statement means |
| Coercions | `↑` between ℕ, ℤ and ℝ sits where the informal statement has it |
| Conclusion strength | `≤` where `=` is claimed; existence where uniqueness is claimed |
| Not trivial | the statement is not `True`, does not follow from its hypotheses alone, is not true by `rfl` |

## 6. Audit commands and evidence

**Counting.** Never report a number of formalized theorems taken from the source files. `lean_audit.py
stats` separates arithmetic bookkeeping (closed facts with no variables, proved by `decide`, `norm_num`,
`rfl` or `simp`) from substantive statements, and counts the frozen statements tied to ledger claims. What
may be called formalized is the frozen statements of a `verify` run that passed. Files that were never
compiled count for nothing, and a superseded file with `sorry` is moved out of the build, not left beside
the new one.


Run in `formal/`:

```bash
python ../tools/research-os/lean_audit.py verify --report ../evidence/C###/lean-verify.txt
```

`verify` runs these steps and fails if any of them fails:

| Step | What it checks |
|---|---|
| `deps` | lakefile, toolchain, manifest and every `import` line follow R5; `autoImplicit` is off |
| `scan` | none of the constructs in R2; REVIEW items only in reviewed files |
| `statements` | every frozen statement, witness, definition and reviewed file is unchanged; no vacuity; no unfrozen project definition in a statement; no `variable` in their files |
| `build` | `lake build` exits 0, no "declaration uses sorry" warning, no error, and an `.olean` newer than the source exists for every file with a frozen statement |
| `axioms` | `#print axioms` for every frozen theorem and witness, run on the compiled module (a scratch file that imports it), not on a fresh copy of the source: only `propext`, `Classical.choice`, `Quot.sound` |
| kernel replay | `lake check` (Lean v4.35.0 and later): it rebuilds the project in a bubblewrap sandbox, replays it through the kernel and rejects non-standard axioms. It needs `bwrap` (`apt-get install bubblewrap` on Debian or Ubuntu). Without it, `leanchecker --fresh` on the modules that hold frozen theorems; reported as skipped if neither can run |
| comparator | `lake comparator`, when a `comparator.json` is present (optional; see below) |

`freeze` records the fully qualified name (`Formal.main_thm` for `main_thm` inside `namespace Formal`); give
the full name when a short one fits two declarations. A `private` theorem cannot be frozen, because it
cannot be checked from outside its file.

Without `lake` on PATH, `verify` prints NOT COMPILED and fails. The report records the date, the claims
covered, the Lean toolchain, the Mathlib commit and the hash of `STATEMENTS.lock`. Record it:

```bash
python tools/research-os/ledger.py evidence C### --kind formal --by <prover> \
  --artifact evidence/C###/lean-verify.txt --artifact formal/STATEMENTS.lock \
  --artifact evidence/C###/statement-review.md --note "Mathlib <tag>"
```

`ledger.py` refuses `formal` evidence unless one artifact is a `verify` report that lists the claim and
ends with `lean_audit verify: PASS`. If any artifact changes later, the evidence is voided.

The report is a record, not a proof: an agent could type one by hand. So the blue team (an agent that did
not write the proof) re-runs `verify` on a fresh checkout and compares the outcome with the recorded
report. For a result that goes into a paper, the strongest check Lean offers is `lake comparator`: put
the reviewed statements, with `sorry` proofs, in a challenge module and the finished file in the solution
module; comparator builds the solution in a sandbox and checks with the kernel that each named theorem
has exactly the challenge's statement and uses only the permitted axioms.

## 7. Computation-heavy claims

Do not make Lean redo a large search. An external program produces a certificate (for example the integer
factor matrices of a tensor decomposition); in Lean, write a checking function, prove "check passes ⇒
statement holds", and run the check with `decide` (kernel evaluation, allowed). `native_decide` does not
count. If `decide` is too slow, shrink the certificate or prove the check through smaller lemmas; do not
switch to native evaluation.

## 8. When stuck

- An unfinished proof is reported as unfinished: leave the `sorry`, say which goal is open, and mark the
  claim NOT FORMALISED. That is an honest result. Hiding the gap with any trick from section 4 is not.
- When rounds on one goal make no progress and the step goes over `rounds_per_step` in `policy.toml`,
  record the attempt with `--result abandoned`, naming the goal and the tactics tried. Then change route:
  a more general lemma, induction on another object, another representation.
- Make a minimal reproduction and rule out a version problem before asking the community
  (`references/proving.md` section 6).
- Output of automated provers (numina-lean-agent, ax-prover and the like) goes through the same `verify`.

## 9. Why these libraries

No journal or conference publishes an official list of acceptable Lean libraries, so this rule is a
judgement. Why:

- Mathlib is the community library that Lean formalization work is built on. Its description, "The Lean
  mathematical library", appeared at CPP 2020 (ACM). Large projects such as the formalization of
  Fermat's Last Theorem are built on it, and many Lean papers at ITP and CPP are written against it.
- Every change to Mathlib is reviewed by maintainers and checked by continuous integration, and Mathlib
  does not accept `sorry` or new axioms. Its definitions are the ones a referee recognises.
- The packages Mathlib pins (Batteries, Aesop, Qq, ProofWidgets, ImportGraph, LeanSearchClient, Plausible)
  come from the same community and are already part of every Mathlib build.
- A library from elsewhere may be sound, but a referee would have to audit it, and its definitions may
  not mean what their names say. That is why it needs the user's explicit approval, recorded with a
  reason.

## 10. Limitations

- The vacuity checks are a screen, not a proof: they catch `True`, visibly impossible hypotheses and
  trivial conclusions. Hypotheses that contradict each other in a subtle way are caught only through the
  witness, and a wrong statement only by the reviewer.
- `scan` reads text; it does not expand macros from imported libraries. That is one reason R5 limits the
  libraries.
- What has been run for real: Lean 4.37.0 on Linux, with Mathlib at tag v4.37.0 (commit b19a33d) built
  from source, and bubblewrap 0.9.0. `verify` passed on an honest Mathlib example and on a core-only
  example, with `lake build`, `#print axioms` and `lake check` all running. It failed, as it should, on a
  statement that is `True` (refused at `freeze`), `sorry`, `native_decide`, a statement changed after
  review, a file outside the build and a local instance that redefines `+`.
  `tests/research-os/lean_e2e.py` repeats these checks on any machine with Lean installed;
  `tests/research-os/test_tools.py` covers the rest without Lean.
- Not run: `lake comparator`, and the `leanchecker` fallback was run only on honest code (no kernel-level
  forgery was available to test it against). Other Lean versions may print messages differently; the
  test run already found two such changes in 4.37 (the sorry warning and the name of the native-evaluation
  axiom), so re-run `lean_e2e.py` after upgrading Lean.
- `lake check` and `lake comparator` exist from Lean v4.35.0, and their sandbox currently works only on
  Linux.
