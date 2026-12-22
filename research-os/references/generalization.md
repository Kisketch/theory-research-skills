# Generalization: from many small results to few reusable ones

![Synthesis loop](figures/synthesis-loop.png)

## The failure this prevents

An agent proving things one instance at a time reaches a local result (call it a second-level conclusion:
true, checked, and too narrow to reuse) and stops there. The next step needs the same fact for a slightly
different case, and the agent proves it again from scratch, with the most laborious method, because
nothing general was ever written down. After twenty rounds the project holds twenty special cases and no
lemma.

Generalizing is a separate job, done by a separate role: the **synthesizer** (the methodology and
command team). The agents doing proofs keep proving; the synthesizer reads across all of their results
and lifts them.

## The loop

1. **Find families.** `generalize.py candidates` groups claims whose statements have the same shape once
   numbers and one-letter parameters are erased, and attempts that ran the same method in more than one
   round. It also lists families already covered by a general claim.
2. **State the general form.** Write the common statement with the varying part as a parameter. Typical
   lifts, in the order to try them:

   | Lift | From | To |
   |---|---|---|
   | Parameter | the result for n = 3, 4, 5 | the result for all n ≥ 3, or for all n with a named property |
   | Structure | the same argument in characteristic 2 and 3 | the property of the field the argument actually used (for example, "q is odd") |
   | Hypothesis | three lemmas with the same conclusion | the weakest hypothesis the proofs all use |
   | Object | a computation repeated for several tensors | one statement about a class of tensors (for example, all with a given symmetry) |
   | Method | the same chain of steps run again and again | one lemma, or one tool in `code/` with a test |

3. **Check it against every member.** Each member must follow by substituting the parameter. If one does
   not, the general form is wrong or too wide.
4. **Try to break it.** Search for a counterexample just outside the family (the next value of n, the
   excluded characteristic) before trying to prove it. A failure narrows the statement and is logged.
5. **Register and prove.** The general statement is an ordinary open claim, added with
   `--generalizes C003,C007,C012`. It is proved, reviewed and promoted like any claim. A credence is not a
   proof.
6. **Re-derive the instances.** Once the general claim is verified, each member becomes a one-line
   corollary (`--instance-of C020`), and the methods page names the general lemma instead of the old
   case-by-case proofs. `generalize.py status` lists the members not yet re-derived.

## Cadence and enforcement

- `rlog.py` reminds you when `review_every` rounds (policy.toml `[generalize]`, default 6) have closed
  since the last synthesis review and `generalize.py` finds an uncovered family or a repeated method; with
  nothing to generalize no review is due. Hand the work to the `synthesizer` subagent.
- `generalize.py review` refuses a review that proposes nothing unless it says, in a sentence, why the
  families found have no useful common form.
- The red team asks at each review whether a bet is re-proving something a general lemma would give; the
  blue team checks that a general claim really implies each member it claims to cover.

## What not to do

- Do not generalize by changing words only ("for all suitable n"). The parameter and its range must be
  explicit.
- Do not promote a generalization because its instances are verified. Instances are evidence for a
  conjecture, not a proof.
- Do not let the synthesizer rate how important its own general lemma is: sizes come from the red team.
