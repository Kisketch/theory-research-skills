# Severities, and what a referee on this panel does not report

The panel exists to answer one question before the work leaves: **does it hold, and is it good enough for
the venue?** It is the harshest referee the author will meet, and it is only harsh about that. A point that
does not change whether a claim holds, whether it is new, or whether a careful expert can follow it, is not
worth the author's time and is not sent.

## The four severities

| Severity | Means | Needs |
|---|---|---|
| **fatal** | A headline claim (a result the abstract or introduction promises) is false, or its proof does not establish it and no local repair is known; or a claim the paper calls formally verified is not what the formal file proves; or the data or computation do not support the headline claim (a table that the code does not produce, a numerical "proof" in floating point) | claim id, location of the step, `breaks:`, `evidence:`, `repair:` |
| **major** | A claim is unproved or false but the headline survives in a repairable form (a missing case, a hypothesis used and not stated, a lemma cited beyond what it proves, a constant that depends on what it must not); a fatal error in a non-headline claim that the headline does not need; the main result is already known (novelty seat) | the same fields |
| **minor** | Correct and complete, but a referee would ask for it: a missing citation for a used result, a definition a careful reader must reconstruct, an unchecked edge case that is clearly fine, a computation whose code is not provided | claim or `general`, location, `issue:` |
| **presentation** | How it reads and looks: figures, layout, notation, structure, exposition. Only the presentation seat raises these, and only after the gate passes | location, `issue:` |

A fatal point on a lemma names, in `propagates:`, the headline claim that falls with it. If the headline does
not need the lemma, the point is major.

## The test every fatal and major point must pass

Write `breaks:` as **"If this is true, then ___ no longer holds"** and fill the blank with a claim id and a
reason ("Theorem 2 is unproved: (3.5) does not follow from (3.4) when k = 1"). If the blank cannot be filled,
the point is not fatal or major.

`evidence:` is something another referee can check without trusting you:

- a counterexample with every value given, and the check that it violates the statement;
- a computation you ran: the command, the input and the output;
- the exact step that does not follow, with the inference it would need and why that inference fails;
- a quotation from the submission or a cited source that contradicts the claim (with its location).

"Seems unlikely", "not convincing", "needs more detail" and "I could not follow" are not evidence. If you
could not follow a step, try to prove it yourself; if you cannot, and you cannot refute it either, it is a
major point only if you can say exactly which inference is missing, and otherwise a minor point
("the step from (4.2) to (4.3) needs the argument written out").

## What no seat reports

- Wording, grammar, sentence rhythm, word choice, typos in prose. The only exception: wording that makes a
  statement mean something false or ambiguous between a true and a false reading. Then it is a statement
  point (type `statement`, with `meaning_changes:` saying both readings).
- Typos in formulas that a reader corrects without thinking. A typo that changes the mathematics (a wrong
  sign that is then used) is a real point.
- Taste: "I would have proved it differently", "the paper should also study X", a preferred notation.
- Requests for more results. The panel judges what is claimed.
- Repeats: one point per problem, raised where it starts; the consequences go in `breaks:`.
- Hedging and padding: no "the authors may wish to consider", no praise, no summary of the paper in a finding.

## Calibration

- Be as strict with a result you like as with one you do not. Read the statement before the proof and test
  it on your own small cases first: errors live in statements as often as in proofs.
- Do not soften a fatal point because the rest is good, and do not inflate a minor point because the rest is
  weak. Severity is fixed by the `breaks:` test alone.
- Give `confidence:` honestly (5 = checked every step and ran every computation; 3 = read but did not
  check every detail; 1 = outside my competence). A low-confidence fatal point is still raised; the
  cross-examination settles it.
- A disagreement with another seat is not settled by repetition. The cross-examination gives one round
  (`crossexam.md`), then the point goes to the author as disputed, with both sides' evidence.
