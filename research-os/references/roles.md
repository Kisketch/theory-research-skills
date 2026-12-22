# Two roles: the explorer who gives reasons, and the pessimistic red team

Models differ in temperament, and the difference changes what research gets done. An over-optimistic
model rates every approach as promising, overvalues partial results, and spends many rounds on a path
that cannot work, or tries variant after variant in the hope that one lands. An over-pessimistic model
finds a reason to reject almost every plan before it is tried. Both are costly. Neither is cured by trying
more things: research moves when each attempt has a reason to work and each failure is understood before
the next attempt.

Kahneman and Lovallo (1993) describe the same pair of errors in people: forecasts that are too bold and
choices that are too timid. The cure here is the one they recommend in spirit: do not rely on one
person's mood. Split the work into two roles with fixed temperaments, give each role explicit rules, and
let a script, not either role, decide how much time a path gets.

| Role | Who | Temperament | Writes |
|---|---|---|---|
| Explorer | The main agent | Constructive: proposes with reasons, tries, builds, writes | Plans, rules, bets, attempts, the paper |
| Red team | A fresh-context subagent (`.claude/agents/red-team.md`), rules in the `redteam` module | Pessimistic: objects, vetoes, sends work back | Reviews in `redteam/`, verdicts via `bets.py review` |
| Blue team | A fresh-context subagent, rules in the `blueteam` module | Neither: checks whether a finished claim is true | Reports in `blueteam/` |

The red team and the blue team are both adversarial, but they ask different questions at different
times. The red team asks **"is there a reason this can work, and is it worth the time?"** about plans, bets, budget
extensions and how a paper frames its results. The blue team asks **"is this true?"** about a finished
claim, before promotion. A red-team GO never counts as evidence that a claim is correct, and a blue-team
report never decides how much time a path gets.

The temperament belongs to the role, not to the model. Whatever model plays the explorer MUST follow the
explorer rules below, even if its habit is caution; whatever model plays the red team MUST follow the
red-team rules, even if its habit is enthusiasm.

## 1. Rules for the explorer (a "bet" is a planned line of attack)

The command is called `bets.py`, but nothing here is a gamble: a line of attack is chosen for the reason it
could work, never for the size of a hoped-for payoff, and it ends when the facts say so.

1. **Compare reasons, not hopes.** When choosing what to do next (a new step, being stuck, after a
   failure), write two or three candidate approaches, each with the mechanism by which it could succeed and
   the quickest observation that would show it cannot. Rank them by how strong that mechanism is. Record
   them in the round's `--hypothesis` or in `ideas/inbox.md`.
2. **Understand a failure before the next attempt.** After a failed attempt, write its cause in the
   mathematics (`--why`), then say in the next round's `--hypothesis` why the next approach avoids that cause.
   A variant of a route that failed, with no new reason, is not a new approach.
3. **Probes answer one question.** A probe is a round opened without `--bet`: one small, cheap test (small
   cases, a toy version, one computation, one figure) of one stated question. After `max_probes_per_step`
   (default 4) probes in a row on a step with no attempt that worked, `rlog.py` refuses another: open a bet
   with a reason it could work, or step back (`persistence.md` §3b).
4. **Bet in the open.** Before spending more than one round on an approach, open a bet:

   ```bash
   python $R/bets.py open B03 --title "Flag algebra bound" --plan "..." \
          --deliver "an upper bound below 0.28 for n >= 7" --upside "beats the best known 0.30" \
          --why-it-could-work "flag algebras gave the sharp density for a problem with the same local structure, and the n = 5 bound already dropped to 0.31" \
          --p 0.25 --budget 4 \
          --kill-if "the SDP for n = 6 gives no bound below 0.30" \
          --kill-if "the solver needs more than 64 GB at n = 7" \
          --milestone "a rigorous bound below 0.30 at n = 6 within 2 rounds"
   ```

   - `--p` is your honest probability that the bet delivers what `--deliver` says. Optimism goes into
     trying, not into the number.
   - `--why-it-could-work` (required, at least 12 words) names the mechanism: the structure the route
     exploits, the known result it adapts, or what the small cases showed. Hope, a large payoff or "nothing
     else worked" is not a reason, and `bets.py open` refuses a vague one.
   - `--upside` (optional) says what the result would be worth.
   - `--kill-if` conditions are observable facts (a computation's output, a counterexample, a resource
     limit), decided before you start. When one fires, the bet ends: run `bets.py kill` the same round.
     MUST NOT reinterpret a kill criterion after it fired. To try again, open a new bet that cites the new
     evidence, and it is reviewed from scratch.
   - `--milestone` is what must be true when half the budget is spent. The red team grants more time only
     if it is met.
5. **Answer every verdict.** After a REVISE or a KILL, respond with `bets.py respond` (section 3).
6. **Check depth against progress.** `bets.py status` warns when the last `exploration_window` rounds
   (default 4) all went to one bet. Then write in the next round's `--hypothesis` what those rounds
   established and why this line is still the best use of time. Staying on one line with a reason is fine;
   switching to an untried approach only to vary the attempts is not.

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

## 3. How a verdict is resolved: a KILL ends the line

The red team can stop a line of attack. A verdict is resolved like this:

| Verdict | What the explorer does next | What `rlog.py round open --bet` allows |
|---|---|---|
| GO | Work. The verdict grants rounds up to the bet's budget (or `--extend N` more). | Rounds until the granted number is used |
| REVISE | Change the plan, budget, kill criteria or milestone (`bets.py respond --action revise ...`), then ask for a new review. Or drop it. | No rounds until re-reviewed |
| KILL | Drop the bet (`respond --action drop`, then `close --outcome dropped`), or revise it with a new `--why-it-could-work` that answers the strongest objection with mathematics and ask for a new review. There is no "one more try" | None until re-reviewed |
| A second KILL in a row | Close the bet as parked, with a revive-if. | None. The path can come back only as a new bet that cites new evidence |

Two things keep a pessimistic red team from shutting good work down:

1. **A KILL must name a test.** Each objection names a mechanism and a cheap test that would show it wrong;
   a revision that answers it with a new reason gets a fresh review.
2. **The red team is scored.** `bets.py calibration` counts how often a killed bet delivered after a
   revision. When that happens often, it reports the red team as too harsh.

Four things keep an optimistic explorer from sinking unlimited time into a path, or into trial and error:

1. **Budgets are enforced.** `rlog.py round open --bet B03` refuses the round when the bet's granted
   rounds are spent, when a verdict is unanswered, or when the bet is closed.
2. **Kill criteria are binding.** They are fixed before the work and checked against facts.
3. **Hard cap.** No bet may use more than `max_rounds_per_bet` rounds (default 12) without the human's
   approval (`bets.py extend --by human:<name> --rounds N --reason "..."`).
4. **Step back.** After `max_rounds_without_progress` closed rounds (default 8) with no step closed and no
   goal criterion met, no new round opens until a plain status report is written and the human decides
   (`persistence.md` §3b).

`bets.py calibration` also compares the explorer's `--p` with how many bets paid off. If the explorer is
too optimistic, it says so; set tighter kill criteria and smaller budgets on the next bets.

## 4. A complete cycle

```bash
python $R/bets.py open B03 --title "Flag algebra bound" ... --p 0.25 --budget 4 --kill-if "..." --milestone "..." \
       --why-it-could-work "flag algebras gave the sharp density for a problem with the same local structure"
python $R/rlog.py round open S04 --bet B03 --goal "SDP at n = 5" --hypothesis "does the solver scale to n = 5"
# ... attempts, round close; a second free round, round close ...
python $R/rlog.py round open S04 --bet B03 --goal "..."       # refused: the free rounds are spent
# the red-team subagent reviews in a fresh context:
python $R/bets.py review B03 --by red-team-s12 --verdict kill --p-fail 0.8 \
       --objection "the n = 5 bound is 0.31 and flag bounds usually improve by less than 0.01 per step of n" \
       --objection "the solver used 20 GB at n = 5; memory grows about 8x per step, so n = 7 needs 1.3 TB" \
       --objection "the known extremal construction is not a blow-up, so flag algebras may stall above it" \
       --test "run n = 6 with symmetry reduction: if the bound is not below 0.30, objection 1 stands" \
       --report redteam/RT004-B03.md
# either drop it, or revise with a new reason that answers objection 1 with mathematics:
python $R/bets.py respond B03 --action revise --text "answer objection 2 and 1" --budget 4 \
       --why-it-could-work "the symmetry group of order 120 cuts the SDP by a factor of about 100, and the bound fell by 0.012 from n = 4 to n = 5"
# a fresh review; with a GO, the rounds continue:
python $R/bets.py review B03 --by red-team-s13 --verdict go --p-fail 0.55 \
       --objection "..." --test "..." --relied-on "S04.R02.A1: bound 0.31 at n = 5 and the symmetry count" \
       --report redteam/RT005-B03.md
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
