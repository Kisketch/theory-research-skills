# Exploring on your own: figures, conjectures, analogies, being stuck

The rules and the gate govern what counts as established. This file governs what to do next. The aim is
an agent that finds its own direction the way a researcher does, while every claim still goes through the
ledger and the gate.

Be clear about one limit first: **a skill does not change the model's ability.** It cannot make the model
cleverer or teach it mathematics it does not know. It can do three things: lay out the steps of exploring,
keep what has been learned from being lost, and make self-assessment checkable. Every item below ends in a
file or a command, so the next session can pick it up and a human can check it.

## 1. Two modes

| | Exploration mode | Proof mode |
|---|---|---|
| Purpose | Find directions, conjectures, counterexamples | Make one claim solid |
| Where it goes | `scratch/` (figures in `scratch/figures/`), `ideas/inbox.md`; attempts are still logged | `evidence/`, the ledger |
| Speed | Fast, rough is allowed | Slow, every step checkable |
| Output | Conjectures (`ledger.py add`, with a credence) and exploratory figures | Claims that pass the gate |

Every round MUST state its mode at the start of `--hypothesis`. Nothing from exploration mode is ever
evidence.

## 2. Draw before you derive

Human researchers draw constantly: they plot the quantity, drag a point in GeoGebra, sketch the
three smallest cases, and only then start a derivation. An agent that goes straight to symbols loses the
main source of ideas and leaves nothing for the reader to see. So in exploration mode:

1. For every new object, function or inequality, make **at least one** figure before attempting a proof.
   What to draw for each kind of problem:

   | Problem | First figure |
   |---|---|
   | Inequality `f ≤ g` | `f` and `g` (or `g − f`, or `f/g`) over the parameter range; mark where equality or near-equality occurs |
   | Sequence or sum | Terms and partial sums on linear and log-log axes; the error against the conjectured asymptotic |
   | Geometry | The configuration for 3–4 different parameter values side by side (small multiples) |
   | Combinatorics | All objects for `n = 1, 2, 3, 4`, drawn; a table of counts next to them |
   | Extremal problem | The best configurations found by search, drawn; the objective against a parameter |
   | Dynamics or iteration | Orbits from several starting points; a phase portrait or cobweb plot |
   | Algebraic structure | A matrix or tensor drawn as a coloured grid; how it changes under the operations involved |

2. **A parameter sweep replaces dragging.** You cannot drag a slider, so draw 6–12 values of the parameter
   as a grid of small panels with shared axes, or animate them. Look for what changes and what does not.
3. **Dynamic-geometry tools.** When the human would benefit from playing with the configuration, write
   a GeoGebra or Desmos command list they can paste (`explanatory-figures.md` §3 gives the format) and
   save it as `scratch/figures/<name>.ggb.txt` or `.desmos.txt`. You cannot operate those programs
   yourself; do not claim you did.
4. Save each figure in `scratch/figures/` with a name that says what it shows (`ratio-n1-10.png`, not
   `fig1.png`) and keep the script next to it.
5. Write down, in one sentence, what you see: "the ratio approaches 1/2 from below", "equality only at the
   regular triangle". That sentence becomes a conjecture (§3) or a lesson.
6. If the figure led to an attempt, pass it with `--artifact` and name it in `--origin`. Tag the attempt
   that made the figure `move:draw`.

The same figures, redrawn carefully, become the explanatory figures of the paper (P8). How to turn an
exploratory figure into a multi-step derivation figure is in
`../modules/paper/references/figures/explanatory-figures.md`.

## 3. Where conjectures come from

1. **Data and figures**: compute a batch of small cases exactly (`move:compute`), draw them (`move:draw`),
   look for a pattern. Write the pattern as a precise statement that could be refuted.
2. **Transformations**: try each of these on the current problem, and for each write one line
   "does it hold? can I prove it?": specialize, generalize, converse, drop a hypothesis, strengthen the
   conclusion, quantitative version, asymptotic version, average version, change of domain
   (ℤ → 𝔽_p → ℝ → ℂ), discrete ↔ continuous, dual.
3. **Analogies**: `kb.py analogies <keywords of the problem>` finds structurally similar methods, theorems
   and pitfalls in this project's handbook and the cross-project library. For each, ask: what in my problem
   plays the role of its objects? Does my problem satisfy the hypotheses it needs?
4. **Failures**: the reason a method failed is often a new conjecture ("this method fails because X exists").

Register a conjecture:

```bash
python tools/research-os/ledger.py add C021 --type lemma --statement "..." --author agent-A
python tools/research-os/ledger.py belief C021 --p 0.6 --why "holds for all n ≤ 7; no theoretical reason yet"
```

**Falsify before proving.** The first thing to do with a new conjecture is a cheap counterexample search
(small cases, random cases, extreme cases). Log the search even when it finds nothing.

**A search is a check, not a strategy.** Exhaustive or random search over small cases checks a proof and
hunts for counterexamples. A plan whose success rests on searching or enumerating a space (cases,
decompositions, coefficients) needs, before it starts, an estimate of the size of that space and of the
time, written in the bet. If the search cannot finish in the budget, do not start it; look for structure
that shrinks the space, or ask the human. "Not found" in a search is never evidence that none exists.

## 4. Record where each idea came from

A paper that only states results reads as if they fell from the sky. Researchers write "we first noticed
… when …" and "this suggested …", and readers learn most from those sentences. They can only be written
honestly if the origin was recorded at the time.

- Every attempt SHOULD carry `--origin` naming the concrete source: `analogy with KM004 (Cauchy–Schwarz
  on a weighted sum)`, `special case n=3 of C012`, `pattern in scratch/figures/ratio-n1-10.png`,
  `failure of S02.R01.A2: the error term was always the boundary term`, `[Smith 2019, Lemma 3]`.
- The origin MUST name the thing (an id, a file, a reference), not a feeling. "Intuition",
  "standard technique" and "it seemed natural" are not origins.
- If you do not know where an idea came from, omit `--origin`. Never fill it in afterwards with a
  plausible story; `log/provenance.md` marks the gap as "(not recorded)" and the paper must not invent one.
- `rlog.py render` writes `log/provenance.md`: one row per attempt with its result, method, origin and
  figures. P8 uses it directly (`../modules/paper/references/writing/exposition.md`).

## 5. Write the uncertainty down

- **Credence of a claim**: `ledger.py belief`. Update it with a reason whenever new evidence arrives.
  Credence decides what to do first; **the gate never looks at it**.
- **Prediction for an attempt**: write `--expected worked|failed|...` before doing it.
  `rlog.py calibration` shows whether your predictions are right. If you are always optimistic, do more
  cheap falsification; if always pessimistic, try bold directions earlier.
- **Once claims are settled**: `ledger.py calibration` computes the Brier score over claims that were
  verified or refuted and had a credence (0 is best; always saying 0.5 scores 0.25).
- Wording MUST match credence: for anything with p < 0.9, a report does not say "clearly" or "certainly".

## 6. When stuck: `kb.py stuck S03`

Run it when a step has made no real progress for two consecutive rounds. It:

1. puts all failures of the step side by side and asks whether they share one cause (the same cause three
   times usually means the formulation of the problem has to change);
2. lists the open claims with credence closest to 0.5, and suggests testing them cheaply first, because
   their answers would change the plan most;
3. lists the approaches not yet used in this step (counted from `--tag move:<name>`): specialize,
   compute, draw, generalize, represent, analogy, weaken, strengthen-hyp, decompose, backward, falsify;
4. lists related methods from the handbook and knowledge base not yet tried in this step;
5. when the round budget is exceeded, first suggests narrowing the scope or abandoning.

**How to choose**: first read the failures side by side and name their common cause, if there is one; an
approach that does not touch that cause will fail the same way. Then pick the candidate whose reason to
work is strongest for the information it costs. The usual order is: cheap falsification > special case >
compute examples > draw > analogy > change representation > generalize > direct attack. Write one
sentence in the round's `--hypothesis` saying why you chose it over the others, and tag the attempt
`move:<name>`.

### Before you pick: two or three options, each with a reason

Whatever `kb.py stuck` ranks first, write two or three candidate approaches before choosing, each with the
mechanism by which it could work and the quickest observation that would show it cannot. Do not add an
option for its payoff alone. Anything you commit more than one round to becomes a bet with that reason
(`--why-it-could-work`), a budget and kill criteria, reviewed by the red team: `roles.md`. When the
step has gone `max_rounds_without_progress` rounds without closing, do not pick another option: step back
and report to the human (`persistence.md` §3b).

## 7. When to widen and when to narrow the scope

| Signal | Action | Who decides |
|---|---|---|
| A special case was easy and its proof did not use the special structure | Generalize (open a new step) | The agent; record in `plan/decisions.md` |
| Repeatedly over budget, and the failures point to the same obstacle | Narrow: add a hypothesis, take a special case, prove a weaker version first | The agent; record in `plan/decisions.md` |
| Signs that the original problem is false (a near-counterexample) | Switch to falsification | The agent |
| Changing the question, definitions or success criterion in `RESEARCH.md` | Stop and ask the human, with a recommendation | The human |

Narrowing is not failure: "holds under the extra hypothesis H", proved, is worth more than "the general
case is not yet proved". Externally (papers, reports) always state exactly which version was proved.

## 8. Thirty-second review at the end of each round

Before closing a round, answer these four questions in `--summary`:

1. Which claim's credence changed in this round, and by how much?
2. Did any result contradict the prediction? (Surprises are the most worth chasing.)
3. Is the current plan still the best? If starting from scratch, would I order it this way?
4. Is there something for the knowledge base, or a figure worth keeping for the paper? (Curate at a
   curation point.)

## 9. How this fits with the rest

- Conjectures, credences, predictions and figures live in the ledger, the log and `scratch/`; they are
  **not** claims. `results/` is still written only through `ledger.py promote` and the gate.
- A theorem found through an analogy is a lead: before using it, it MUST be verified in this project or be
  a literature claim read in the original.
- Autonomy does not mean never asking: the last row of §7 and the "stop and ask" list in `SKILL.md` still
  apply.
