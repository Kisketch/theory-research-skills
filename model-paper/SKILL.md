---
name: model-paper
description: >-
  Applied mathematical modelling and decision-analysis papers: modelling-contest solutions (MCM/ICM,
  CUMCM and other "Problem A-F" contests), multi-criteria evaluations (AHP, entropy, CRITIC, TOPSIS, GRA,
  VIKOR and their hybrids), selection and ranking studies, forecasting and optimisation models built on
  public data. Gives a referee's checklist for such papers, a cell-by-cell data sheet (datasheet.py) that
  separates measured numbers from author-assigned rubric scores, a decision audit (decision_audit.py) that
  asks whether the method changes the answer and how robust the answer really is, and the rules for
  writing the results without overclaiming. Use whenever the paper's result is a model's output on data
  rather than a proved theorem, together with paper-craft for writing and figures.
license: Apache-2.0 (see LICENSE)
---

# Model paper

A theory paper is judged by its proofs. A modelling paper is judged by three questions a referee asks
within the first five minutes:

1. **Where does each number come from?** A table that mixes leaderboard scores, vendor prices, blog figures
   and scores the authors made up, under the title "verified", loses the reader at once.
2. **Does the method change the answer?** If the winner beats every rival on almost every criterion, any
   weighting picks it, and four stacked methods add length, not knowledge.
3. **Could the robustness test have failed?** "100% rank preservation under +-20% weight noise" means
   nothing when the winner comes first under 99% of all possible weightings.

The tools below answer these questions before the paper is written, so the paper can state the answers.

## Finish the job

Done means: the data sheet passes `datasheet.py check`, every FLAG of `decision_audit.py` is either fixed
or reported in the paper in plain words, the recommendation in the text is the one the model computes, and
the finished PDF passes `../paper-craft/scripts/pdf_audit.py check` with every reference verified. A list
of problems handed to the user is not the result; the corrected paper is. In a research-os project the
goal contract applies (`../research-os/references/persistence.md`).

## Procedure

1. **State the decision and who makes it** in one sentence, and what would change it. Write down the
   alternatives and why these and not others: a comparison of one current model with two older ones
   answers a question nobody asked. Include the obvious rivals of the same date and price class, or say
   why they are left out.
2. **Build the data sheet** (`data/sheet.csv`, one row per cell; format in `scripts/datasheet.py`).
   Each value gets a kind (`measured`, `official`, `derived`, `estimate`, `rubric`), a source, the version
   or settings under which it was measured, and the date it was read. Take measured numbers from the
   primary source (the benchmark's own leaderboard or paper, the supplier's documentation); an aggregator
   or blog is a lead to it, not a source. Run

       python scripts/datasheet.py check data/sheet.csv

   S3 (mixed versions within a criterion) means the column is not comparable: re-measure, take all values
   from one version, or drop the criterion.
3. **Write the rubric** for every rubric criterion before scoring: levels, what earns each level, and the
   evidence used per alternative. It goes in the paper (an appendix is fine). A rubric score without a
   published rubric is an opinion.
4. **Choose the simplest model that answers the question**, then add stages only when the audit shows that
   they change something. Read `references/mcdm-pitfalls.md` before using entropy or CRITIC weights with
   fewer than five alternatives, before calling anything a "Nash equilibrium", and before writing a
   proposition about the model.
5. **Audit the decision**:

       python scripts/datasheet.py matrix data/sheet.csv -o data/matrix.csv
       python scripts/decision_audit.py run data/matrix.csv --cost Price --log Context \
              --weights results/weights.csv --rubric Compliance,Ecosystem \
              --scorer code/model.py:score --claim-top "the alternative your text recommends"

   Run it once per scenario. Report in the paper: the dominance relations (D1), whether equal weights give
   the same ranking (D2), the share of weightings under which the winner wins (D3), the flip distance (D4),
   redundant criteria (D5) and the weight on rubric scores (D6). D7 (text contradicts the numbers) is never
   reported: it is fixed.
6. **Check every derived statement numerically.** A proposition about the model ("the combination
   minimises ...", "the ranking is invariant when ...") gets a script that computes both sides on the
   paper's data; in a research-os project it goes through the ledger like any other claim. A statement
   whose check fails is removed or corrected, not softened.
7. **Write** with `paper-craft`, following `references/writing.md`: headline numbers at the precision the
   data supports, "percentage points" for differences of percentages, no dashboard on page one, rubric
   cells marked in every table (`datasheet.py table` does this), robustness stated as D3 and D4, and the
   limits of the data in the abstract if they bound the conclusion. The paper reads as a line of thought
   (`../paper-craft/references/writing/line-of-thought.md`): the decision on one concrete case with Figure 1
   showing the trade-off (not the method's flowchart), why the obvious choice fails, the idea of the model,
   each modelling choice with its reason, and the method handed over (when it applies, how to apply it to
   other data step by step, when its answer should not be trusted). A model has many symbols: draw the
   symbol map (each quantity, whether it is data, fitted, assumed or derived, where its value comes from,
   what it feeds) before the model section and a roadmap of the sub-problems with the quantity each hands
   to the next on its arrow (`../paper-craft/references/figures/symbol-maps.md`, `symbol_map.py`). Before
   each result, the figure or table that shows it, read in the text first. Check with
   `python ../paper-craft/scripts/intro_audit.py paper.tex --practical` and
   `python ../paper-craft/scripts/symbol_map.py check symbols.toml paper.tex`.
8. **Audit the PDF** you will hand in or share:

       python ../paper-craft/scripts/pdf_audit.py check paper.pdf --records refs-verified.json

   Verify each reference with a lookup tool and store the result with `pdf_audit.py record`; A1 then
   catches an entry whose authors or title differ from the record. If the contest requires the code in
   an appendix, raise `--max-code-share` to what the rules demand, print only the model code (not figure
   styling), and keep A3 (no local paths or tool names) and A10 (the code computes every number the text
   attributes to it) at zero.

## Read when needed

| File | When |
|---|---|
| `references/mcdm-pitfalls.md` | Choosing weights, normalisation, aggregation and robustness tests; writing a proposition about the model |
| `references/writing.md` | Writing the summary, the results and the recommendation; Before -> After examples |
| `references/data.md` | Building the data sheet; what counts as a primary source; comparing models measured at different dates |
| `examples/suppliers/` | A complete small example: sheet, audits, and the paragraph each finding becomes |
