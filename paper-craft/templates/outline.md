# Paper-modelling outline: <working title>

Fill in every section. Rules and completion criteria are in `references/writing/paper-modelling.md`. Leave no field blank: write "n/a" with a reason, or "unrecorded" where the research log has no entry.

## 0. Target
- Target journal:
- Fallback journals:
- Article type and length limit:
- Model papers (3–5 recent papers from the same journal, past year; for mathematics, also record the items in `references/journals/math-journals.md`, "What strong papers in these journals look like on the page"):
  | Paper | Section skeleton | Main result stated at | Proof overview section | How long proofs are split | Figures (count, types) |
  |---|---|---|---|---|---|
  | | | | | | |

## 1. One-sentence core claim
> 

(A finding, not an activity; at most 25 words.)

## 2. Claim tree
- C:
  - S1:
    - Evidence:
  - S2:
    - Evidence:
  - S3:
    - Evidence:
  - Limitations / objections:
    - L1: → Response:
    - L2: → Response:

(Mathematics: proof structure graph)
- Theorem A:
  - Prop:  ← Lemma:
  - Prop:  ← Lemma:
  - Hardest step:

## 3. Idea provenance
One row per key definition, lemma, proposition and theorem (every node of Section 2). Take the origin from the research log (`--origin` of the attempt); MUST NOT invent a motivation after the fact.

| Item (definition / lemma / theorem) | Where it came from (log ID) | How it will be told in the paper (motivation sentence) |
|---|---|---|
| e.g. Lemma 2.4 | e.g. `S03.R02.A1`: special case n = 3 computed by hand; pattern seen in figure `scratch/figures/sweep-n8.pdf` | e.g. "Computing the case n = 3 by hand suggests that the error term is always positive; Lemma 2.4 shows this in general." |
| | | |
| | | |

## 4. Figure storyboard
| Fig. | Claim | One-sentence takeaway for the reader | Panels | Type (result / derivation sequence / exploratory / schematic) | Steps shown | Data/script |
|---|---|---|---|---|---|---|
| Fig. 1 | | | | | | |
| Fig. 2 | | | | | | |
| Fig. 3 | | | | | | |
| Fig. 4 | | | | | | |
| Extended Data / SI | | | | | | |

- "Steps shown": for a derivation sequence, list the proof steps each panel shows (e.g. "a: Step 1; b: Step 2; c–d: Step 3"); for an exploratory figure, the attempt id that produced it; otherwise "n/a".
- Every hard step in the proof structure graph needs either a derivation-sequence row here or one sentence saying why a figure would not help.

## 5. Reader-path draft
- Title:
- Abstract (five steps):
  1. Background:
  2. Gap:
  3. This paper:
  4. Results:
  5. Significance:
- Final paragraph of the introduction:
- First sentence of the conclusion:

## 6. Anticipated referee comments
1. 
2. 
3. 

## 7. To do
- [ ] 
