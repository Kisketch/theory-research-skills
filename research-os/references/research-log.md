# Research log rules

The research log answers five questions: **What was done in which step and which round? Which methods were
tried? Which worked and which did not? Why did the failures fail? What is the reusable method behind each
success?** Mistakes and failed ideas MUST be recorded with the same care as successes, because they decide
which paths the next round does not walk again.

Source of truth: `log/events.jsonl`, written only by `rlog.py`, append-only and hash-chained. The `.md`
files in `log/` are generated views; never edit them by hand.

## 1. Three levels

- **Step `S##`**: one row of the plan table (`plan/plan.md`), one sub-goal, with a check and a stop-loss
  condition.
- **Round `S##.R##`**: one cycle of plan → execute → check → review. Opening a round records its goal and
  hypothesis; closing it records a summary and the next move.
- **Attempt `S##.R##.A#`**: each method tried inside a round. Record it the moment it ends, before starting
  the next attempt.

```bash
python tools/research-os/rlog.py step open S03 --title "Exclude rank-21 case X" --goal "..."
python tools/research-os/rlog.py round open S03 --goal "..." --hypothesis "..."     # prints the new id, e.g. S03.R01
python tools/research-os/rlog.py attempt S03.R01 --method "..." --result ... [...]
python tools/research-os/rlog.py round close S03.R01 --summary "..." --next "..."
python tools/research-os/rlog.py step close S03 --outcome "..."
```

`round open` takes the step id (`S03`) and assigns the round number itself. It also runs `kb.py brief` on
the round's goal and hypothesis (see `knowledge.md`).

## 2. What every attempt MUST record

| `--result` | Meaning | Required flags |
|---|---|---|
| `worked` | The attempt reached its own goal | `--evidence` or at least one `--artifact` (script, output; its hash is recorded) |
| `failed` | The method itself does not work here | `--why` (root cause) and `--lesson` |
| `partial` | Part of the goal was reached | `--why` and `--lesson`; `--why` names the part that was not reached |
| `inconclusive` | It ran to the end but settles nothing | `--why` and `--lesson`; `--why` says why the outcome settles nothing |
| `abandoned` | Stopped before finishing | `--why` and `--lesson`; `--why` gives the reason (time, a better route found, ...) |

`rlog.py attempt` refuses an entry that lacks the required flags for its result.

Optional flags on `attempt`:

| Flag | What to put there |
|---|---|
| `--origin` | Where the idea for this attempt came from: analogy with X, special case of Y, pattern seen in figure F, failure of attempt A, literature [ref]. Name the concrete source (an attempt id, a figure path, a claim id, a reference), not "intuition". |
| `--artifact` (repeatable) | Every file the attempt produced or relied on: scripts, outputs, and **figures produced while exploring** (plots, small-case drawings, exported GeoGebra or Desmos screenshots). Each path is hashed. |
| `--pattern` | A short name for the reusable core of the method, the same each time it is used; the third use asks for an induction card (`generalization.md` §1). |
| `--revive-if` | The condition under which this route is worth trying again. |
| `--expected` | The result you predicted before running it (one of the five results above); `rlog.py calibration` scores these predictions. |
| `--tag` (repeatable) | Search words; use `--tag move:<name>` for the approach (specialize, generalize, analogy, ...), see `exploration.md`. |

The paper's motivation remarks ("why we considered this", "how this was found") are drawn from `--origin`
and from the figures recorded with `--artifact`; see `../modules/paper/references/writing/exposition.md`.
An attempt without `--origin` leaves the paper nothing to say about where its idea came from, so record
`--origin` whenever the source is known.

### `--why` MUST name the root cause

The root cause is the mechanism that made the method fail, stated so that a reader can predict which other
methods fail for the same reason. A symptom ("timed out", "wrong answer") is not a root cause.

| Rejected | Accepted |
|---|---|
| Timed out | The search space is 3^27; after symmetry reduction ~10^11 points remain; one core does 10^6 per second, so it needs 30 hours |
| The code has a bug | Addition over Z/2 was written as integer addition, so none of the "solutions" hold over Z |
| The proof is wrong | Step 3 swapped the order of ∀ε ∃δ, so it only proves pointwise convergence |
| Not found | 10^7 random searches over GF(2) found no rank-6 decomposition; this shows only that random search does not find one, not that none exists |

### `--lesson` MUST be about the problem, not the process

- Rejected: "Be more careful next time."
- Accepted: "Local search over GF(2) gets stuck on a rank-7 plateau for this tensor; either change the field
  or use algebraic constraints to cut most of the space first."

Test: a lesson is acceptable only if it would change what someone does on this problem or a similar one.

## 3. Methods (routes that worked)

When a `worked` attempt is reusable, record it as a method:

```bash
python tools/research-os/rlog.py method --from S03.R02.A2 --name "Symmetry reduction + exact recheck" \
  --when "The search space has a large symmetry group and candidates can be verified exactly" \
  --steps "1) reduce to orbit representatives 2) recompute each candidate over the rationals 3) recheck with an independent implementation" \
  --limits "Before reducing, prove that the symmetry group really preserves the target property"
```

`--when` MUST describe the problem features that make the method applicable, so that a later search on a
new problem finds it.

A standalone lesson is recorded with `rlog.py lesson --from S03.R01.A2 --text "..."`.

## 4. Search before you try

Before starting any method:

```bash
python tools/research-os/rlog.py search random search GF2
```

If the route is in `log/dead-ends.md`, MUST NOT retry it unless its revive-if condition now holds. When you
retry, write in `--method`: "Retry of S02.R03.A1 because <revive-if condition> now holds", and set
`--origin` to that attempt.

## 5. Correct, never delete

The log is append-only. To fix an entry use `rlog.py correct --target S03.R01.A2 --text "..."`; the
correction is shown under the original entry when rendered. Editing `events.jsonl` directly breaks the hash
chain, and `check` reports every changed, deleted or inserted line.

## 6. Render and check

- Closing a round or a step renders `LOG.md` (read by step), `dead-ends.md` (a table), `methods.md`, `lessons.md` and
  `provenance.md`; `rlog.py render` does it by hand.
- `rlog.py check` verifies the hash chain and reports open rounds and artifact files changed or missing since
  they were logged.
- `rlog.py calibration` compares `--expected` with the actual results.

## 7. A complete round (example)

```
S02.R01  goal: find a rank-6 decomposition of 2×2 matrix multiplication   hypothesis: random local search over GF(2) finds one
  A1 [FAILED] random local search over GF(2), 10^6 restarts, seeds 1..10^6
     origin: Strassen's rank-7 decomposition; asked whether one product can be removed
     why:    every run stops at rank 7; if a rank-6 solution exists, its basin is too small for random restarts to hit
     lesson: search cannot prove "does not exist"; a certificate is needed (or a citation of Winograd 1971's lower bound)
     revive if: a new constraint shrinks the space by a factor of 10^4 or more
  A2 [WORKED] literature: Winograd (1971) proves that 2×2 needs 7 multiplications
     origin: failure of A1 (search cannot settle nonexistence, so look for a proof)
     evidence: methodology/prior/notes/Winograd1971.md (theorem statement and conditions read)
  summary: rank 7 is exact; stop searching for rank 6     next: S03 write the exact verification of Strassen's construction
```

The full runnable version is in `extras/research-os/examples/strassen-demo/`.
