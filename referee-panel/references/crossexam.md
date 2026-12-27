# Cross-examination: how the panel checks itself

Single reviewers raise false alarms; a panel that agrees with itself raises them in chorus. So every fatal
and major point is checked twice, by people with opposite jobs, once each, and then it is settled.

## Who takes part

- **The finder**: the seat that raised the point. Its report is fixed once written; it does not argue further.
- **The verifier**: another seat, competent for the point (`rp.py xexam plan` picks it: a proof point goes to
  the statement seat, a computation point to the statement seat, a formal point to the proof seat, and so on).
  It checks the point **from the submission, independently**: it reruns the computation, tests the
  counterexample, reads the step. It does not trust the finder's evidence.
- **The defender**: the author's advocate. Its one job is to find what in the submission answers the point:
  a lemma that covers the case, a hypothesis stated earlier, a definition that rules out the counterexample.
  It quotes the place. It may not invent text the submission does not have, argue taste, or promise fixes.

## Answers

| Role | `verdict:` | `evidence:` |
|---|---|---|
| verifier | `confirm` (real, checked independently) · `refute` (wrong, and exactly why) · `unclear` (could not decide, and what would decide it) | what you ran or read; optional `severity_suggested: major` for a fatal point that is real but locally repairable |
| defender | `full` (the submission answers it; quote where) · `partial` (part of it; which part) · `none` (nothing in the submission answers it) | the location and the quotation, or the check that shows the step holds |
| reply (verifier, only after a `full` defence of a confirmed point) | `confirm` (the answer does not resolve it: why) · `refute` (it does) | |

## How a point is settled (`rp.py xexam close`)

| Verifier | Defender | Reply | Status |
|---|---|---|---|
| refute | any | — | **refuted** (listed at the end of the report, nothing to do) |
| confirm | none / partial | — | **confirmed** |
| confirm | full | confirm | **confirmed** |
| confirm | full | refute | **refuted** |
| unclear | none | — | **confirmed** (only the finder checked it; the report says so), but **disputed** if the finder's own confidence was 1 or 2 |
| unclear | partial / full | — | **disputed** |

A verifier's `severity_suggested: major` lowers a fatal point only when the statement holds and only its
proof needs a local repair; a false headline stays fatal (`severity.md`).

That is the whole process: at most three short answers per point, no second round. A disputed point goes
into the report with both sides' evidence and the check that would decide it; a disputed **fatal** point
puts the verdict on hold ("0 if it holds") instead of starting another round. The human decides.

Two seats that found the same problem are merged before the briefs (`rp.py merge LATER EARLIER`); the
report shows it as found by both, which is stronger evidence than any verdict.

One session checks up to `xexam_batch` (4) points of the same reader, each on its own evidence and with its own
answer file, because the cost of a session is reading the paper, not answering. The verifier is still another seat than
the finder, and the defender is never a verifier.

Minor and presentation points are not cross-examined: they do not change the verdict, and checking them
would cost more than they are worth.
