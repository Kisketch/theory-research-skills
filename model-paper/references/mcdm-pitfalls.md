# Multi-criteria models: what referees check

Each section names a fault that appears again and again in AI-written evaluation papers, why a referee
objects, and what to do instead. `decision_audit.py` measures several of them (the D-codes).

## 1. The method must be able to change the answer (D1, D2)

If alternative A is at least as good as B on every criterion, every monotone aggregation ranks A above B:
AHP, TOPSIS, GRA, VIKOR and any weighting of them. A paper that builds a four-stage pipeline and then reports
that A wins has shown nothing the raw table did not already show.

- Count, for the top pick against each rival, on how many criteria it is better (decision_audit D1). 8 of 9
  is the sign that the method is decoration.
- Compare with equal weights and with rank-sum (D2). If they give the same ranking, say so in the results,
  and justify the extra stages by something they do change (the order below the top, the margin, a scenario
  where the answer flips) or drop them.
- An interesting evaluation contains alternatives that trade off: include the current rivals of the same
  date and price class, not one current product against two older ones.

## 2. Few alternatives break the objective weights (D5)

With m alternatives, min-max normalisation maps each column to values between the floor and 1, with exactly
one alternative at each end. With m = 3 the whole column is described by where the middle value falls.

- **Entropy weights** then measure how far the middle value sits from the ends, not how informative the
  criterion is, and they change when an alternative is added or removed. Below five alternatives, say this
  or use subjective weights only.
- **CRITIC** uses Pearson correlations computed from m points. With three points, two criteria that order
  the alternatives the same way correlate at nearly 1 whatever the values. Four benchmarks that all rank the
  alternatives A > C > B are one fact counted four times (D5 flags them): merge them into one criterion or
  give them one shared weight.
- **Min-max discards magnitude.** Prices of 2.60, 3.30 and 4.20 become 1.00, 0.61 and 0.10: a 62% price
  difference turns into a tenfold score difference. Ratio-to-best (x / max x, or min x / x for costs) keeps
  proportions; report the raw gaps next to the scores either way.

## 3. Name methods for what they are

The "game-theoretic" or "Nash-equilibrium" combination of subjective and objective weights solves

    sum_j alpha_j (w_k . w_j) = w_k . w_k      for each weight vector w_k,

that is, it asks that the combined vector w* = sum_j alpha_j w_j have the same inner product with each w_k
as w_k has with itself. It is a heuristic. It is **not** a Nash equilibrium of any stated game, and it is
**not** the minimiser of sum_k ||w* - w_k||^2: that minimiser is the plain average, alpha_j = 1/L. After
clipping negative alpha_j and renormalising, even the system above no longer holds.

So: describe the combination by its equation, say why that property is wanted, and do not state a
proposition about it ("the unique minimiser of ...") without a script that checks the claim on the paper's
own data. A wrong proposition in a modelling paper costs more credibility than a missing one.

## 4. AHP judgements

- State who gave the pairwise judgements and how (a panel, the authors, published priorities). Judgements
  invented by the authors are assumptions and belong in the assumptions section.
- A consistency ratio near zero (0.0005) shows that the matrix was built to be consistent, not that the
  judgements are good. CR is defined only for n >= 3; for 2 x 2 matrices do not report it.
- Cite the random-index table you used (Saaty's values differ slightly between sources).

## 5. Gates and scenarios must be applied in the code

If the paper defines a non-compensatory gate ("an alternative that fails is excluded"), the code must
exclude it in every scenario, and the text must say who failed. Scoring a cloud service in a scenario whose
own gate requires on-premises deployment contradicts the model. Every scenario gets its own decision_audit
run, and the recommendation per scenario is the computed top pick (D7), or a tie stated as a tie when the
flip distance (D4) is a few percent.

## 6. Robustness that can fail (D3, D4, D6)

- A multiplicative +-20% perturbation of the weights explores a small box around one point. When the top
  pick wins under 99% of all weightings (D3), the test cannot fail, and "100% rank preservation" is not
  evidence for anything. Report the D3 share and the flip distance D4 ("the top pick changes only if 34% of
  the total weight moves, mostly from compliance to price").
- Perturb the data as well as the weights: benchmark scores have run-to-run noise and confidence intervals;
  rubric scores have the authors' uncertainty (D6 perturbs them).
- The 2.5-97.5 percentiles of a perturbation run are not a confidence interval. Call them the range under
  the perturbation, and do not call non-overlapping ranges "statistically significant".
- A sweep over the model's own free parameters (fusion shares, distinguishing coefficients) shows how much
  those choices matter; it does not validate the model.

## 7. Comparisons between scenarios

- A divergence between two weight vectors (Jensen-Shannon, KL) has no meaning without a scale. Give the
  differences in percentage points per criterion, and if a divergence is reported, give a reference value
  (for example the divergence of either vector from equal weights).
- Differences of percentages are percentage points: a weight that moves from 31.2% to 38.1% rose by 6.9
  points (22% relative). Writing "+7.0%" is wrong either way you read it.
- Align criteria across scenarios only when they measure the same thing; "multimodal coverage" and "long
  literature context" are not one dimension because they sit in the same row of two tables.

## 8. Figures of model results

- Draw only computed contours. Iso-score lines must come from evaluating the model's formula on a grid; a
  hand-drawn family of straight lines labelled "iso-closeness" misrepresents the model.
- Do not put a criterion of the score on the axis against the score (cost against a closeness that already
  includes cost); plot capability without cost against cost if a frontier is wanted.
- Shaded regions ("dominated region") must follow from the data, not from hand-picked polygon corners.
- With three alternatives, a bar chart of 0.10 floors and 1.00 ceilings shows the normalisation, not the
  alternatives. Show raw values with units.
