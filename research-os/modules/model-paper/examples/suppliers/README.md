# Worked example: three suppliers

Made-up suppliers and made-up sources (`example.com` addresses), built to show each check once.

## 1. The draft data sheet

`sheet-draft.csv` has the faults of a typical first draft. `datasheet.py check` (output in
`check-draft.txt`) finds them:

| Finding | What it means | Fix |
|---|---|---|
| S4 Supplier B accuracy from a blog | The number is second-hand | Take it from the leaderboard |
| S3 accuracy mixes v4 and v5 | B was measured on an older version | Use one version for all three |
| S1 Supplier C throughput has no source | Untraceable | Add the source |
| S2 compliance scores without notes | Rubric scores with no rubric | Write the rubric (Appendix B) and note the evidence per cell |

`sheet.csv` is the corrected sheet; it passes. `table.tex` is the table `datasheet.py table` writes from
it, with the rubric cells marked.

## 2. The decision audit

```
python ../../scripts/datasheet.py matrix sheet.csv -o matrix.csv
python ../../scripts/decision_audit.py run matrix.csv --cost Price --log Context \
       --weights weights.csv --rubric Compliance --claim-top "Supplier A"
```

Output in `audit.txt`. What each line becomes in the paper:

- **D1** Supplier A dominates B, and beats C on four of five criteria. Results section: "A is better than B
  on every criterion; the comparison that needs a model is A against C, which is cheaper."
- **D2** Equal weights and rank-sum give the same ranking. "The ranking does not depend on our weights; the
  weights matter only for the margin."
- **D3, D4** A wins under 98.6% of all weightings, and only loses its place when 46% of the weight moves,
  mostly to price. This replaces any "+-20% Monte Carlo, 100% stable" paragraph.
- **D6** The rubric criterion carries 20% of the weight; +-5 points on it does not change the top pick.
  Every table marks those cells.
