# Two temperaments: the optimistic explorer and the pessimistic red team

Models differ in temperament, and the difference changes what research gets done. An over-optimistic
model rates every approach as promising, overvalues partial results, and spends many rounds on a path
that cannot work. An over-pessimistic model finds a reason to reject almost every plan before it is
tried, so it makes few attempts, explores few paths, and never learns the things only a failed attempt
teaches. Both are costly, and the cost is different in each case: the first wastes time, the second
wastes the chances that were never taken.

Kahneman and Lovallo (1993) describe the same pair of errors in people: forecasts that are too bold and
choices that are too timid. The cure here is the one they recommend in spirit: do not rely on one
person's mood. Split the work into two roles with fixed temperaments, give each role explicit rules, and
let a script, not either role, decide how much time a path gets.

| Role | Who | Temperament | Writes |
|---|---|---|---|
| Explorer | The main agent | Optimistic: proposes, tries, builds, writes | Plans, rules, bets, attempts, the paper |
| Red team | A fresh-context subagent (`.claude/agents/red-team.md`), rules in the `redteam` module | Pessimistic: objects, vetoes, sends work back | Reviews in `redteam/`, verdicts via `bets.py review` |
| Blue team | A fresh-context subagent, rules in the `blueteam` module | Neither: checks whether a finished claim is true | Reports in `blueteam/` |

The red team and the blue team are both adversarial, but they ask different questions at different
times. The red team asks **"is this worth the time, and will it pay off?"** about plans, bets, budget
extensions and how a paper frames its results. The blue team asks **"is this true?"** about a finished
claim, before promotion. A red-team GO never counts as evidence that a claim is correct, and a blue-team
report never decides how much time a path gets.

The temperament belongs to the role, not to the model. Whatever model plays the explorer MUST follow the
explorer rules below, even if its habit is caution; whatever model plays the red team MUST follow the
red-team rules, even if its habit is enthusiasm.

## 1. Rules for the explorer (be optimistic, but bet in the open)

1. **Generate before you judge.** When choosing what to do next (a new step, being stuck, after a
   failure), write at least three candidate approaches before ranking any of them. At least one MUST be
   a long shot: low probability (p below 0.2) but a large payoff if it works. Record them in the round's
   `--hypothesis` or in `ideas/inbox.md`.
2. **Never drop an idea for being risky.** "It is risky", "it is hard" or "it probably will not work" is
   not a reason to drop an approach. An approach is dropped only by a probe that failed, a kill criterion
   that fired, or a red-team KILL that the explorer could not rebut (section 3).
3. **Probe freely.** A probe is a round opened without `--bet`: a quick, cheap try (small cases, a toy
   version, one computation, one figure). Probes need nobody's approval and are never gated. Prefer a probe
   to an argument about whether something might work. Log every probe as usual, with `--expected` and
   `--origin`.
4. **Bet in the open.** Before spending more than one round on an approach, open a bet:

   ```bash
   python $R/bets.py open B03 --title "Flag algebra bound" --plan "..." \
          --deliver "an upper bound below 0.28 for n >= 7" --upside "beats the best known 0.30" \
          --p 0.25 --budget 4 \
          --kill-if "the SDP for n = 6 gives no bound below 0.30" \
          --kill-if "the solver needs more than 64 GB at n = 7" \
          --milestone "a rigorous bound below 0.30 at n = 6 within 2 rounds"
   ```

   - `--p` is your honest probability that the bet delivers what `--deliver` says. Optimism goes into
     trying, not into the number.
   - `--upside` says what the result would be worth. A bet with no stated upside is not worth taking.
   - `--kill-if` conditions are observable facts (a computation's output, a counterexample, a resource
     limit), decided before you start. When one fires, the bet ends: run `bets.py kill` the same round.
     MUST NOT reinterpret a kill criterion after it fired. To try again, open a new bet that cites the new
     evidence, and it is reviewed from scratch.
   - `--milestone` is what must be true when half the budget is spent. The red team grants more time only
     if it is met.
5. **Answer every verdict.** After a REVISE or a KILL, respond with `bets.py respond` (section 3). Write
   the rebuttal as an experiment, not an argument.
6. **Keep exploring.** `bets.py status` warns when the last `exploration_window` rounds (default 4) all
   went to one bet. When it warns, the next round MUST be a probe of an approach not yet tried.

## 2. What the red team does (summary; the rules are in the `redteam` module)

The red team reviews at four points:

| When | What it reviews | Output |
|---|---|---|
| P2, before the plan is adopted | The plan: order of steps, which bets, budgets, kill criteria | `redteam/RT###-plan.md` (no verdict in the log; the explorer answers each objection in `plan/decisions.md`) |
| A bet's free rounds are spent | The bet | `bets.py review` with GO, REVISE or KILL |
| A bet's granted rounds are spent | Whether the milestone is met; an extension | `bets.py review` with `--extend N`, or KILL |
| P8, before a draft is shared | The paper's framing: claims of significance, novelty, generality | `redteam/RT###-paper.md` |

A first review gives at least `min_objections` objections (default 3; a re-review, which reads only what changed,
needs `min_objections_rereview`, default 1), strongest first, each naming a
mechanism and a cheap test; its own probability that the bet fails (`--p-fail`); and, for a GO, the
evidence it relied on.

## 3. How a veto is resolved: a KILL sends the work back, it does not end the exploration

The red team can stop a bet. It cannot stop the explorer from exploring. A verdict is resolved like this:

| Verdict | What the explorer does next | What `rlog.py round open --bet` allows |
|---|---|---|
| GO | Work. The verdict grants rounds up to the bet's budget (or `--extend N` more). | Rounds until the granted number is used |
| REVISE | Change the plan, budget, kill criteria or milestone (`bets.py respond --action revise ...`), then ask for a new review. Or drop it. | No rounds until re-reviewed |
| KILL | Choose one: **(a)** a rebuttal probe: one round designed so that the strongest objection would show up if it were true (`respond --action probe`), then ask for a new review with the result; **(b)** revise and ask for a new review; **(c)** drop the bet (`respond --action drop`, then `close --outcome dropped`) | (a) exactly one round, then no rounds until re-reviewed; (b) none until re-reviewed |
| A second KILL in a row | Close the bet as parked, with a revive-if. | None. The path can come back only as a new bet that cites new evidence |

Three things keep a pessimistic red team from shutting exploration down:

1. **Probes are never gated.** The red team reviews bets, not probes. Any idea can be tried cheaply.
2. **A KILL can be overturned by an experiment.** The rebuttal probe is aimed at the red team's own
   strongest objection, using the test the red team named. If the test comes out the other way, the
   objection is gone and the red team must say what else it still rests on.
3. **The red team is scored.** `bets.py calibration` counts how often a KILL was overturned by a probe and
   the bet then paid off. When that happens often, it reports the red team as too harsh.

Three things keep an optimistic explorer from sinking unlimited time into a path:

1. **Budgets are enforced.** `rlog.py round open --bet B03` refuses the round when the bet's granted
   rounds are spent, when a verdict is unanswered, or when the bet is closed.
2. **Kill criteria are binding.** They are fixed before the work and checked against facts.
3. **Hard cap.** No bet may use more than `max_rounds_per_bet` rounds (default 12) without the human's
   approval (`bets.py extend --by human:<name> --rounds N --reason "..."`).

`bets.py calibration` also compares the explorer's `--p` with how many bets paid off. If the explorer is
too optimistic, it says so; set tighter kill criteria and smaller budgets on the next bets.

## 4. A complete cycle

```bash
python $R/bets.py open B03 --title "Flag algebra bound" ... --p 0.25 --budget 4 --kill-if "..." --milestone "..."
python $R/rlog.py round open S04 --bet B03 --goal "SDP at n = 5" --hypothesis "probe: does the solver scale"
# ... attempts, round close; a second free round, round close ...
python $R/rlog.py round open S04 --bet B03 --goal "..."       # refused: the free rounds are spent
# the red-team subagent reviews in a fresh context:
python $R/bets.py review B03 --by red-team-s12 --verdict kill --p-fail 0.8 \
       --objection "the n = 5 bound is 0.31 and flag bounds usually improve by less than 0.01 per step of n" \
       --objection "the solver used 20 GB at n = 5; memory grows about 8x per step, so n = 7 needs 1.3 TB" \
       --objection "the known extremal construction is not a blow-up, so flag algebras may stall above it" \
       --test "run n = 6 with symmetry reduction: if the bound is not below 0.30, objection 1 stands" \
       --report redteam/RT004-B03.md
python $R/bets.py respond B03 --action probe --text "run the red team's own test: n = 6 with symmetry reduction"
python $R/rlog.py round open S04 --bet B03 --goal "n = 6 with symmetry reduction"   # allowed: one rebuttal probe
# ... the bound at n = 6 is 0.297 ...
python $R/bets.py review B03 --by red-team-s13 --verdict go --p-fail 0.55 \
       --objection "..." --objection "..." --objection "..." --test "..." \
       --relied-on "S04.R02.A1: rigorous bound 0.297 at n = 6, below 0.30" --report redteam/RT005-B03.md
```

## 4b. The third role: the synthesizer

The explorer and the red team argue about where to spend time. Neither looks across the results for the
statement that contains many of them. The synthesizer (the methodology and command team) does: it does no
small proofs, reads every step's results every `review_every` rounds, and lifts families of instances into
general claims and repeated work into one method or tool. Its proposals are ordinary open claims; the red
team judges whether proving them is worth the time, and the blue team checks that each really implies its
instances. Rules: `generalization.md` and `.claude/agents/synthesizer.md`.

## 5. Session start and end

- At session start, `state.py start` runs `bets.py check` and lists a blocked bet under Blockers in
  `STATE.md` (details: `bets.py status`). A bet that is blocked needs its next action (a review, a response
  or a close) before any other work on it.
- At the end of a step, close every bet on it (`paid`, `killed`, `parked` or `dropped`), each with a why
  and a lesson. Killed and parked bets appear in `log/dead-ends.md` through their rounds' attempts; give
  them a revive-if.

## Sources

- D. Kahneman and D. Lovallo, "Timid choices and bold forecasts: a cognitive perspective on risk
  taking", *Management Science* 39(1) (1993) 17–31, doi:10.1287/mnsc.39.1.17. The pair of errors (bold
  forecasts, timid choices) and the use of an outside view.
- G. Klein, "Performing a project premortem", *IEEE Engineering Management Review* (2008),
  doi:10.1109/emr.2008.4534313 (reprinted from *Harvard Business Review*, 2007). The red team's habit of
  assuming the plan has failed and explaining why.
