# Write rules

General principle: **anything that a later session or the paper may treat as "known" MUST pass the
promotion gate first.** Ideas, drafts and failures may be written freely, but only in places where they
cannot be mistaken for claims.

## 1. Kinds of place

| Kind | Place | When you may write | Usable as evidence? |
|---|---|---|---|
| Free zone | `scratch/` (including `scratch/figures/`), `ideas/` | Any time | No |
| Record zone | `log/`, `ledger/` | Append only, and only through `rlog.py` / `ledger.py` | A factual record of what happened, not a claim |
| Knowledge zone | `knowledge/` | Append only, through `kb.py`; every entry MUST cite real log or ledger ids | No: clues only. A theorem entry's credence is that of the ledger claim it cites |
| Evidence zone | `evidence/C###/`, `blueteam/`, `code/`, `data/derived/`, `formal/` | Any time; once the ledger references a file, MUST NOT change it | Yes, but only for the claim it belongs to |
| Review zone | `redteam/` | Only the red team, one new file per review; never edited | No: a red-team GO decides time, not truth |
| Results zone | `results/` | Only through `ledger.py promote`, after the gate passes | Yes: may be cited and written into the paper |
| Read-only zone | `data/raw/` | Written once, at import | Raw facts |

`paper/` (including `paper/figures/`) may be written at any time, but what it states is governed by
section 6.

The hook `guard_writes.py` blocks, inside Claude Code: direct writes to `results/`, `log/events.jsonl` and
`ledger/claims.jsonl`; changes to existing files in `data/raw/`; and shell commands that appear to write to
these paths. The hook is a safety net, not the whole rule: the rules hold for every tool, including ones the
hook cannot see.

## 2. When a claim may be promoted to `results/`

`ledger.py promote C###` writes to `results/` only when all of the following hold:

1. The claim's type has rules in `policy.toml`, and every entry in its `require` list has matching evidence.
2. The evidence level reaches the type's `min_level`.
3. Evidence of the kinds that must be independent (`independent-*`, `blue-team`) was not given by the claim's
   author.
4. The latest blue-team report has 0 open critical and 0 open major issues.
5. Every piece of evidence was given for the **current statement**, and every file it cites still has the
   hash recorded with it.
6. Every claim it depends on is verified.
7. The claim has not been retracted or refuted; if it was retracted and reopened, only evidence added after
   the reopen counts.

When promotion is refused, the ledger records a `refused` entry with the reasons. That entry is itself part
of the research record.

## 3. When NOT to promote even though the gate would pass

The gate checks that the required evidence exists, not that the evidence is right. In each of the following
cases, MUST NOT run `promote` even if the evidence is complete; fix the cause first:

- `lean_audit.py verify` did not end with `lean_audit verify: PASS` in a run you can show: the Lean files
  were not compiled, contain `sorry`, `admit`, a user-added `axiom`, native evaluation or another banned
  construct, use a library outside Lean core, Mathlib and what Mathlib pins, or a frozen statement is
  vacuous (lean-formal).
- The statement was changed after formalization, or nobody other than the prover has compared the formal
  statement with the informal one.
- A numerical result lies too close to the decision boundary (for example the criterion is > 0 and the
  computed value is 1e-12).
- There is really only one implementation: the "independent implementation" reuses the same library
  function or the same code.
- The "independent reviewer" read the author's reasoning before starting the review (it is no longer
  independent).
- The claim contradicts the literature or an existing claim, and the contradiction is not explained.
- The basis is "no counterexample found", but the claim is worded as "holds" or "does not exist".
- Something from `scratch/` or `ideas/` is used as a basis.

## 4. When re-verification is required

| Trigger | Consequence |
|---|---|
| The statement changes (`ledger.py restate`) | All old evidence is void; a verified claim becomes suspended. |
| An evidence file changes or disappears | That piece of evidence is void; `ledger.py check` reports the verified claim as "no longer passes the gate". |
| A definition changes (`RESEARCH.md`) | Every claim that uses the definition MUST be restated or re-verified. Ask the human before changing a definition. |
| A claim it depends on is retracted or refuted | The dependent claim is suspended automatically; its banner states the reason. |
| A tool version change gives a different result (Lean/Mathlib, CAS, solver) | Rerun and record the new run. |

## 5. Retraction and refutation

- `ledger.py demote C### --reason "..."`: retract (a gap was found, or the evidence does not hold). The
  result file is kept with a "retracted" banner; it is never deleted.
- `ledger.py refute C### --by-claim C###`: refuted by a **verified counterexample** claim.
- `ledger.py reopen C### --why "..."`: start verification again after a retraction; all earlier evidence is
  void.
- A refuted claim is never reopened. Enter the corrected statement as a new claim (new id), and state the
  relation between the two in the log.

## 6. The paper

| What the paper says | Allowed only if |
|---|---|
| "Theorem", "Proposition", "we prove" | The claim is verified in `results/`; cite its id. |
| A claim of type `numerical` | Worded as "numerical evidence suggests ...", never as a theorem. |
| A claim stamped NOT FORMALISED | Written as an ordinary proof; MUST NOT be described as "formally verified". |
| A conjecture, an open case, a failed route | Allowed, labelled explicitly as what it is. |
