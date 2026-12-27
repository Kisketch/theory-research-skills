# Write rules

General principle: **anything that a later session or the paper may treat as "known" MUST pass the
promotion gate first.** Ideas, drafts and failures may be written freely, but only in places where they
cannot be mistaken for claims.

## 1. Kinds of place

| Kind | Place | When you may write | Usable as evidence? |
|---|---|---|---|
| Free zone | `scratch/` (including `scratch/figures/`), `ideas/` | Any time; never deleted (archive instead) | No |
| Record zone | `log/`, `ledger/` | Append only, and only through `rlog.py` / `ledger.py` | A factual record of what happened, not a claim |
| Methodology, prior | `methodology/prior/` | Through `kb.py add ... --lit --read-source` and `kb.py add search`; notes by hand | No: what others claim, with its source. A result used in a proof is also a `literature` claim |
| Methodology, own | `methodology/own/` | Through `kb.py add`, and for an own theorem or method only after the write chain (section 7) | No: an index. A theorem entry's credence is that of the ledger claim it cites |
| Run zone | `runs/` | Only through `keep.py run`; written once | Yes, as an artifact the log or the ledger cites |
| Archive | `archive/` | Only through `keep.py archive`; written once | No |
| Evidence zone | `evidence/C###/`, `code/`, `data/derived/`, `formal/` | Any time. A proof is corrected in place while its claim is open: the ledger drops what the change voids until it is re-reviewed (`review.md` §2). Once the claim is verified, its evidence is frozen | Yes, but only for the claim it belongs to |
| Review zone | `redteam/`, `blueteam/` | Only the reviewer, one new file per review; never edited (the author answers in `evidence/C###/`) | A blue-team report, yes; a red-team GO decides time, not truth |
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
5. Every piece of evidence was given for the **current statement**, and every file it cites or read is unchanged since,
   or its change was re-reviewed.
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
  vacuous (the lean module).
- The statement was changed after formalization, or nobody other than the prover has compared the formal
  statement with the informal one.
- A numerical result lies too close to the decision boundary (for example the criterion is > 0 and the
  computed value is 1e-12).
- There is really only one implementation: the "independent implementation" reuses the same library
  function or the same code.
- The "independent reviewer" read the author's own proof write-up or log entries before starting the review (it is no longer
  independent).
- The claim contradicts the literature or an existing claim, and the contradiction is not explained.
- The basis is "no counterexample found", but the claim is worded as "holds" or "does not exist".
- Something from `scratch/` or `ideas/` is used as a basis.

## 4. When re-verification is required

| Trigger | Consequence |
|---|---|
| The statement changes (`ledger.py restate`) | All old evidence is void; a verified claim becomes suspended. Once the statement is locked (its proof started), the change needs a red-team unlock review; a weaker statement is stamped WEAKENED and does not meet the goal (`review.md` §5). |
| A proof changes after a review | The claim cannot be promoted until one re-review of the changed lines; its clean report keeps the earlier self-check and independent review (`review.md` §2). |
| A script or another evidence file changes or disappears | That piece of evidence is void; `ledger.py check` reports a verified claim as "no longer passes the gate". |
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

## 7. The write chain: what goes into the methodology

Not everything true is worth keeping. The methodology (`methodology/`) is what a later session, a later
project or a reader of the paper will reuse, so an own theorem or method goes in only after two
independent reviews, and only if it matters.

| Step | Who | Checks | Record |
|---|---|---|---|
| 1. Correct | blue team, fresh context | the proof or computation holds; independent evidence agrees | `blueteam/BT###-C###.md`, then `ledger.py promote` (the gate) |
| 2. Worth keeping | red team, fresh context, without reading the blue team's report | what is new compared with `methodology/prior/`; what it unlocks; why it is not routine | `redteam/RT###-C###.md` from `redteam/significance-review.md`, verdict `keep` or `log-only` |
| 3. Written | anyone | `kb.py add theorem --claim C### --review RT###` (method: `--source M### --claim C### --review RT###`) | `methodology/entries.jsonl` → `own/OWN.md`, `METHODOLOGY.md` |

The two reviews run at the same time and independently: the blue team does not see the red team's
judgement of importance, and the red team does not see the blue team's report, so neither anchors on the
other. A finding from either is answered before step 3: a blue-team issue sends the claim back to proof; a
red-team `log-only` keeps it in the log and the ledger.

`kb.py add` refuses, with the reason:

- an own theorem or method whose claim is not verified;
- one without a red-team review, or with a review about another claim, of another kind, with the verdict
  `log-only`, or with `new`, `unlocks` or `not-routine` left empty;
- a theorem whose statement is an existing theorem's with only its numbers changed.

What the red team gives `log-only`: a constant factor or a rescaling of a known result ("a term times a
coefficient"); a change of variables; a special case of a known result; a restatement; a step that follows
from a known result in one line; a computation that only confirms a published value. These stay in the log
and the ledger, where the paper can still cite them as lemmas; they are not findings.

Prior work goes in without the chain, because its correctness is the source's, but it says what was read:
`--lit` (author, year, theorem number) and `--read-source original|cited`, with a note in
`methodology/prior/notes/` that gives the statement exactly as the source does. Only the statements the
project uses are copied, with their source; proofs and surrounding text are summarized in your own words,
never copied, and no whole paper or long passage is kept (`kb.py add` refuses a copied statement over 150
words; `kb.py check` warns on a long note). `methodology/prior/` holds quotations from other people's work:
before the project folder is published or shared, look through it, and leave it out of a submission package
(`package_check.py` K10). Every literature search is recorded
(`kb.py add search`), and `kb.py prior <words>` is run before searching again.

Cases and pitfalls (lessons from attempts) need only the log ids they came from (`--source`).

`write_chain = true` under `[knowledge]` in `policy.toml` turns the chain on (the default). Turning it off
is a human decision.

## 8. Nothing the project made is deleted

Lean files, figures, runs, code, evidence, the paper, drafts, notes and the record are kept. Files leave
the project only through `keep.py archive` (moved, with the reason), and caches through `keep.py tidy`.
`keep.py check` flags a kept file that is missing, or a frozen one (runs, raw data, reviews, the archive, the
evidence of verified claims) that changed; the Stop hook sends the agent back while it does. Details and the list of
caches: `project-layout.md`, "What is kept".

