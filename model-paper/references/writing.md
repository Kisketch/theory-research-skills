# Writing a modelling paper

Contest judges and referees read the summary, the main table and the recommendation, then look for a reason
to distrust them. Remove the reasons.

## The summary

One page at most. In order: the decision, the alternatives, the data and its standing (how much is
measured, how much is the authors' scoring), the model in one sentence, the answer with the margin, how
robust the answer is (D3, D4), and the main limit. No headline-number boxes above the summary: the numbers
belong in sentences that say what they mean.

Before: "We propose a Three-Layer Risk-Screened Integrated Evaluation Framework (RS-AHP-EW-TOPSIS-GRA)
unifying hard-constraint filtering, equilibrium-based subjective-objective weight fusion, and dual-space
distance-shape ranking."

After: "We rank three suppliers on five criteria. Four are published measurements; the fifth, compliance,
is a score we assigned on the rubric in Appendix B and carries 20% of the weight. Supplier A is better than
Supplier B on every criterion and better than Supplier C on four of five, so almost every weighting puts it
first; only when nearly half of the weight moves to price does C overtake it."

## The introduction

Judges, referees and practitioners read the introduction to see whether the modelling choices make sense and
whether they could use the method themselves. Write it as `../../paper-craft/references/writing/line-of-thought.md` says, with these
choices for a modelling paper:

- **Figure 1 shows the decision, not the method.** Three alternatives on the two criteria that trade off
  (price against quality, say), with the raw values written in, so the reader sees why the choice is not
  obvious. A flowchart of the model's stages explains no choice.
- **Work one small case by hand** before the general model: three alternatives, two criteria, one set of
  weights, the arithmetic written out. The general model then reads as "the same, for nine criteria".
- **Say why the obvious choice fails**: criteria that disagree, data of different quality, a constraint that
  rules options out. Each stage of the model is then introduced as the answer to one of these problems,
  not listed as a pipeline.
- **End with how to use it**: a numbered procedure a practitioner can follow with their own data, what
  inputs it needs, and when its answer should not be trusted (the D4 flip distance is the honest version).

## Results

- Precision follows the data: benchmark scores have one decimal and an uncertainty of about a point, so a
  composite of them has two significant digits. Write 0.74, not 0.7412; 100%, not 100.00%.
- One name per method. Define an acronym only if it is used three times or more.
- Bold is for headings and defined terms. A bold run-in label at the start of every paragraph makes the
  paper read as slides.
- Every number the text attributes to a computation is produced by the code the paper cites. A statistic
  the code does not compute (an imported, never-called function) is a fabricated number.

Before: "The ranking shows 100.00% stability across 10,000 Monte Carlo runs (Kendall's tau = 1.0000),
proving that the framework is fully robust to parameter choices."

After: "Supplier A comes first under 98.6% of uniformly random weightings; its lead disappears only if nearly
half of the total weight moves to price. The ranking therefore follows from the data, not from our
weights, and the weighting method adds little to it."

## Recommendations

The recommendation for each scenario is the computed top pick. When two alternatives are within the flip
distance of each other, say they are tied and name what would decide between them.

Before: "Route open academic work to Supplier B (C = 0.5841)." (when Supplier C scores 0.5967 in the same
scenario)

After: "In the open scenario C (0.60) and B (0.58) are tied: moving 1.3% of the weight reverses them. B is
the better choice if long context matters more than price; C otherwise."

## Code in the paper

Follow the contest's rules. If the code must be printed, print the model, not the figure styling, without
local paths, tool names or progress messages, and make sure it runs on its own. Otherwise cite a repository
and give the commit.

## Words that cost credibility

"proving", "complete stability", "fully robust", "verified" (for data that includes the authors' own
scores), "top-venue", "publication-grade", "state-of-the-art framework". `pdf_audit.py` (A4) finds them.
