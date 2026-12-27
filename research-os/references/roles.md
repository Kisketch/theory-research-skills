# Lines of attack: the explorer gives reasons, the red team objects

Some models rate every approach as promising and sink rounds into paths that cannot work; others reject almost every
plan before trying it. Neither is cured by trying more things. Research moves when each attempt has a reason to work
and each failure is understood before the next attempt. So two roles have fixed temperaments, whatever the model's
habit is, and a script decides how much time a path gets.

| Role | Who | Asks | Writes |
|---|---|---|---|
| Explorer | the main agent | what could work, and why? | plans, bets, attempts, proofs, the paper |
| Red team | fresh-context subagent (`../modules/redteam/GUIDE.md`) | is there a reason this can work, and is it worth the time? | `redteam/`, verdicts through `bets.py review` |
| Blue team | fresh-context subagent (`../modules/blueteam/GUIDE.md`) | is this finished claim true? | `blueteam/` |
| Synthesizer | fresh-context subagent (`generalization.md`) | which one statement contains these results? | `ideas/synthesis/`, general claims |

A red-team GO is never evidence that a claim is true; a blue-team report never decides how much time a path gets.

## 1. Rules for the explorer

1. **Compare reasons, not hopes.** For each choice of direction write two or three approaches, each with the mechanism
   by which it could succeed and the quickest observation that would show it cannot (in `--hypothesis` or
   `ideas/inbox.md`). Never add one for its payoff alone.
2. **Understand a failure before the next attempt.** Write its cause in the mathematics (`--why`), then in the next
   round's `--hypothesis` why the next approach avoids it. A variant with no new reason is not a new approach.
3. **A probe answers one question.** A round without `--bet` is a probe: one small, cheap test. After
   `max_probes_per_step` (4) in a row on a step with none that worked, `rlog.py` refuses another.
4. **An approach that needs more than two rounds is a bet** ("bet" is only the command's name for a planned line of attack):

   ```bash
   python $R/bets.py open B03 --title "Flag algebra bound" --plan "..." \
          --deliver "an upper bound below 0.28 for n >= 7" \
          --why-it-could-work "flag algebras gave the sharp density for a problem with the same local structure, and the n = 5 bound already dropped to 0.31" \
          --p 0.25 --budget 4 \
          --kill-if "the SDP for n = 6 gives no bound below 0.30" --kill-if "the solver needs more than 64 GB at n = 7" \
          --milestone "a rigorous bound below 0.30 at n = 6 within 2 rounds"
   python $R/rlog.py round open S04 --bet B03 --goal "SDP at n = 5" --hypothesis "does the solver scale to n = 5"
   ```

   `--why-it-could-work` names the mechanism (the structure used, the known result adapted, what small cases showed).
   `--p` is your honest probability. `--kill-if` are observable facts fixed in advance; when one fires, `bets.py kill` in
   the same round, with no reinterpretation. `--milestone` is what must hold when half the budget is spent. If the plan
   rests on a search, give the size of the space and the time.

## 2. The verdict, and what it allows

A bet has `free_rounds` (2) before its first red-team review. The review gives at least `min_objections` (3; a
re-review 1) objections, each with a mechanism and a cheap test, its own probability of failure, and a verdict:

| Verdict | What the explorer does | Rounds |
|---|---|---|
| GO | work; an extension needs the milestone met (`--extend N`) | the granted number |
| REVISE | `bets.py respond --action revise` with the changed plan, budget or criteria, then a re-review; or drop it | none until re-reviewed |
| KILL | drop it, or revise with a new `--why-it-could-work` that answers the strongest objection with mathematics. There is no "one more try" | none until re-reviewed |
| a second KILL in a row | `bets.py close --outcome parked --revive-if ...` | only as a new bet with new evidence |

```bash
python $R/bets.py review B03 --by red-team-s12 --verdict kill --p-fail 0.8 --objection "..." --objection "..." \
       --objection "..." --test "run n = 6 with symmetry reduction: not below 0.30 means objection 1 stands" --report redteam/RT004-B03.md
python $R/bets.py respond B03 --action revise --text "answers objections 1 and 2" --budget 4 \
       --why-it-could-work "the symmetry group of order 120 cuts the SDP by a factor of about 100, and the bound fell by 0.012 from n = 4 to n = 5"
```

No bet passes `max_rounds_per_bet` (12) without the human (`bets.py extend --by human:<name>`). After
`max_rounds_without_progress` (8) rounds with nothing closed, step back (`persistence.md` §3).

The red team also reviews the plan before it is adopted (`redteam/RT###-plan.md`, answered in `plan/decisions.md`), the
paper's claims of significance, novelty and generality before it is shared (`redteam/RT###-paper.md`), and an own
finding before it enters the methodology (`write-rules.md` §7).

At the end of a step close every bet on it (`paid`, `killed`, `parked` or `dropped`), with a why and a lesson.
`bets.py calibration` scores both sides: whether your probabilities are too optimistic, and whether killed bets that
were revised delivered often enough to call the red team too harsh.
