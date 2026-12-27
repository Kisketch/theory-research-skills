# Generalization: from many small results to few reusable ones

![Synthesis loop](figures/synthesis-loop.png)

## The failure this prevents

An agent is good at running the same derivation again and again, and that is exactly what goes wrong: it
proves the case n = 3, then n = 4, then characteristic 2, each from scratch with the most laborious method,
and never asks what the cases have in common. After twenty rounds the project holds twenty special cases,
no lemma, and possibly a general theorem nobody noticed. Two mechanisms stop this, one small and immediate,
one at milestones.

## 1. Induction: done by the agent at the third use (cheap, triggered, not a loop)

**Trigger.** `rlog.py attempt` counts uses of one method: the same `--pattern` name, or `--method` texts
that match once numbers and one-letter names are erased (policy `[generalize]` `method_similarity`), in
one round or several. Use 2 prints one line: write in `--lesson` what differs. Use 3 (`induce_at`), or three
ledger claims of the same shape, makes an induction card due: `state.py start` lists it and `round close`
refuses the round until the card exists. Nothing else triggers it, so it costs one card per method, not one
per step. Once a card covers a method, later uses reuse it and are not counted again.

**The card** (`generalize.py induce`, a few lines, no subagent, no review):

| Field | Write |
|---|---|
| `--common` | What every member actually does, in one sentence: the step that repeats, not the topic |
| `--varies` | What changes from member to member: that is the parameter |
| `--general` | The statement or procedure with the varying part as an explicit parameter and range. If the members produce numbers or formulas, put them side by side as a function of the parameter: one closed form across all members is a candidate theorem |
| `--known` | Is it already known? The closest known general theorem with its source, or the search that found none (`kb.py prior`, a literature query). If a known theorem gives the family, cite it: the members are corollaries and the method stops being re-derived |
| `--check`, `--result` | A cheap test of the general form before any proof: the next value of the parameter outside the family, small cases, a random search (pass, fail, untested). A fail narrows the statement; record a new card |
| `--claim` | For a general statement: an open ledger claim (`ledger.py add C### --type lemma --generalizes ...`). `generalize.py status` lists these universal candidates with their checks until they are proved or broken |
| `--when`, `--steps` | For a general method: a reusable template, filed in `log/methods.md`; the librarian distils it into the methodology through the usual write chain |

`--skip` with a reason of 8 words or more closes a card when the members really share no useful common
form. The card goes in `ideas/induction/I###.md`; `kb.py search` finds it.

## 2. Synthesis: the milestone pass

Generalizing across all results is a separate job, done by a separate role: the **synthesizer** (the
methodology and command team), every `review_every` closed rounds and only when there is something to lift.
It reads the cards, the families and the results together and lifts them. Its loop:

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

- `rlog.py attempt` and `round close` enforce the induction card (§1).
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
