# How many reviews a project needs, before and after

`measure.py` counts the fresh-context review sessions (blue team, independent review, red team, synthesizer,
librarian) that one sample project needs under the old review rules and under the new ones
(`research-os/references/review.md`). The project: 24 rounds in 4 steps, 3 bets, 9 lemmas, 3 theorems that
use 3 lemmas each, 2 computations, 3 claims that need fixes (one of them never converges), 2 own findings for
the methodology, a plan and a paper. Bet reviews come from running the real gate (`bets.allowance`) round by
round; the rest follows from the claim types each policy requires and from the cadences.

```
python extras/research-os/examples/review-load/measure.py
```

| Review sessions | Before | After |
|---|---|---|
| Red team on bets | 7 | 7 |
| Blue team and independent review (first reviews) | 26 | 7 |
| Blue-team re-reviews after fixes | 7 | 4 |
| Synthesizer | 6 | 2 |
| Librarian (curation) | 8 | 4 |
| Red team on plan, paper and methodology writes | 4 | 4 |
| **Total** | **58** | **28** |

Assumptions to keep in mind: before, each lemma was promoted on its own (an independent review and a blue
team each); the claim that never converged went through five fix rounds; curation always had items pending.
The bet reviews do not drop here, because the sample bets all ask for more rounds than the free ones; the
re-reviews are shorter (only what changed, one objection instead of three), which the count does not show.

What is still caught is checked by `tests/research-os/test_review.py`: a lemma in a bundle is still attacked
by a fresh blue team, a theorem still needs a second independent session, a claim restated after review loses
its evidence, a report with an open issue blocks promotion and does not count as an independent review, the
author cannot review a bundle of their own claims, and a stopped fix loop leaves the claim unpromoted.
