# Paper modelling: from results to a story

"Modelling" here means: before drafting any prose, design the paper's argument, evidence, idea provenance and figures as a model that can be checked. What top-journal papers have in common is not elegant wording but a **structure that can be grasped at a glance**.

Work through Sections 1–6 in order; together they produce `outline.md`, whose completion criteria are in Section 7.

## 1. One-sentence core claim

Write one sentence that satisfies all of the following:

- It has a subject and a verb and states a **finding**, not **what was done**.
  - Bad: "We study the tensor rank of 3×3 matrix multiplication."
  - Good: "The tensor rank of 3×3 matrix multiplication is at least 20." (**A hypothetical example**, not a known result: the generally accepted lower bound is 19, Bläser 2003. Use the user's actual result.)
- A non-specialist who reads it knows "what changed": before, we did not know / we believed X; now we know Y.
- It is at most 25 English words.

This sentence will appear, in nearly the same form, in the title, the last one or two sentences of the abstract, the final paragraph of the introduction and the first sentence of the conclusion.

## 2. Claim tree

```
Core claim C
├── Supporting claim S1  ←  evidence E1a (experiment / computation / theorem), E1b
├── Supporting claim S2  ←  evidence E2a
└── Supporting claim S3  ←  evidence E3a, E3b
    └── Objection / limitation L3  ←  how we rule it out or acknowledge it
```

Check rules:

1. If you remove S, does C still stand? If it does, S is not necessary; move it to the supplementary material.
2. Does each E actually support its S, rather than merely relate to it?
3. Is each of the 2–3 objections a referee is most likely to raise answered by an L node?
4. Number of supporting claims: letter formats (PRL, Nature Letter style, JACS Communication) 2–3; full-length papers 3–5.

## 3. Idea provenance

For every node of the claim tree (and, in mathematics, every node of the proof structure graph in Section 6), record where the idea came from. The paper uses these entries for the motivation sentences required by `exposition.md` and `section-by-section.md`.

| Node | Where the idea came from | Research-log source | Used in the paper at |
|---|---|---|---|
| S1 / Lemma 2.4 | One of: analogy with X; special case of Y; generalization of Z; pattern in a computation or figure; failure of another approach; a cited paper | Attempt id (e.g. `S03.R02.A1`), its `--origin` field, and any figure listed in its `--artifact` | Sentence before Lemma 2.4; Remark 2.6 |

Rules:

- Copy the provenance from the research log (`rlog.py attempt … --origin`, see `../../../research-os/references/research-log.md`). MUST NOT invent a motivation after the fact. If the log has no `--origin` for a node, write "unrecorded" in the table and ask the user, or say plainly in the paper that the idea is presented without its history.
- If a node came from a failed approach, record which attempt failed and why; the failure is often the best explanation of why the final method is needed.
- If a node came from a figure (a plot, a small-case drawing, a GeoGebra or Desmos exploration), list that figure in Section 4 as an exploratory figure.

## 4. Figure storyboard

Top-journal papers are often "read through their figures". Many readers look only at the title, the abstract and the figures.

| Fig. | Claim | One-sentence takeaway for the reader | Panel plan | Figure type |
|---|---|---|---|---|
| Fig. 1 | Problem + overview of approach | "This is the problem; this is our idea" | a schematic; b preview of the key data | Schematic + one data panel |
| Fig. 2 | S1 | … | a–d | … |
| Fig. 3 | S2 | … | … | … |
| Fig. 4 | S3 / model | "The overall mechanism is as follows" | … | Mechanism schematic / phase diagram |

Rules:

- **One main figure = one claim.** If a figure tries to say two things, split it.
- Fig. 1 is often a concept figure or method overview (common in Nature, Cell and Science). In a physics letter, Fig. 1 is often "setup or model schematic + the first set of key data".
- Full-length biology and chemistry papers often end with a "working model / mechanism" figure (the last figure in Cell papers is often a model figure).
- Sketch every panel and its title on paper or slides first; write plotting code only after that.
- Supplementary figures (Extended Data / Supplementary) hold control experiments, robustness checks and complete data sets.

**Additional rows for mathematical and theoretical papers.** The storyboard MUST also contain:

1. **Derivation-sequence figures.** For each key mathematical step that is hard to see from the formulas alone (a construction, a change of variables, a degeneration, a combinatorial matching, a geometric reduction), plan one figure whose panels show the argument step by step: panel a is the starting configuration, each later panel shows the effect of one step of the proof, and the caption names the step ("Step 2 (fold the triangle along its median)") that each panel illustrates. Panels MUST show concrete objects (a specific small case, labelled points, actual coordinates) rather than abstract blobs. Design rules are in `../figures/explanatory-figures.md`; `../../scripts/storyboard.py` helps produce the panel sequence. If a hard step gets no figure, write in the storyboard one sentence explaining why a figure would not help.
2. **Exploratory figures.** List every figure from the research (parameter sweeps, plots of small cases, dynamic-geometry explorations) that led to a result, with the attempt id that produced it. Decide for each: main text (if it shows the reader why the result is plausible), supplementary material, or omitted (with the reason).

| Fig. | Step or claim it explains | Kind | Panels | Source in research log |
|---|---|---|---|---|
| Fig. 3 | Proposition 4.2, Steps 1–3 | Derivation sequence | a initial configuration; b after Step 1; c after Step 2; d conclusion of Step 3 | `S05.R01.A2` |
| Fig. S2 | Conjecture behind Theorem A | Exploratory | Values for n ≤ 8 with the conjectured formula overlaid | `S02.R03.A1`, artifact `scratch/figures/sweep-n8.pdf` |

## 5. Reader-path test

Extract the following five pieces and give them to a colleague; ask "what did this paper find?":

1. Title
2. Abstract
3. Final paragraph of the introduction
4. Fig. 1 and its caption
5. First paragraph of the conclusion

If each of the five lets the colleague state the core claim, the structure passes.

## 6. Paper skeletons by type

### Experimental / computational (physics, chemistry, biology)

- **IMRaD**: Introduction, Methods, Results, Discussion. Nature and Science put Methods at the end or in the supplementary material; Cell uses STAR Methods; PRL puts technical details in the End Matter or the supplementary material.
- Results subsection headings are **declarative conclusions** (common in Nature, Cell and Science), e.g. "Strain tunes the gap linearly", not "Strain dependence".

### Theoretical physics

- Introduction → model (Hamiltonian / action, assumptions stated explicitly) → method (analytical or numerical) → results (figures + physical picture) → experimentally testable predictions → conclusion.
- State the "physical picture" in one or two sentences of words; formulas alone are not enough.

### Mathematics

See `math-writing.md` and `layout.md`. Skeleton:

1. Introduction: background, **statement of the main theorem (on the first or second page)**, comparison with known results, where the main idea came from (Section 3 above), overview of the proof, structure of the paper.
2. Preliminaries and notation.
3. One section per part of the proof structure graph: each section proves one key proposition, laid out as a result block.
4. Proof of the main theorem (assembling the propositions).
5. Further questions / open problems.
6. Appendices: long computations; description of computer-assisted verification with a link to the code.

### Proof structure graph (the mathematical "claim tree")

```
Theorem A
├── Proposition 3.1 (reduction)          ← Lemma 2.4, Lemma 2.5
├── Proposition 4.2 (key estimate)       ← Lemma 4.1 ← known result [Ref]
└── Proposition 5.3 (combinatorics / computation) ← computer verification (Appendix B; code and data public)
```

Rules: each lemma is proved exactly once; lemmas appear in dependency order; the hard step is named in the introduction together with the section that handles it; each node has a provenance entry (Section 3) and, if it is a hard step, a derivation figure or a stated reason for none (Section 4).

Computer-assisted proofs (e.g. exhaustive search, SAT/ILP, formal proofs in Lean/Coq): the main text MUST state **which proposition was verified**, why the algorithm is correct, the size of the computation, and how to reproduce it (code repository, version, running time). Archive code and data publicly (e.g. Zenodo / GitHub release + DOI).

## 7. Output: outline.md

Use `templates/outline.md`. Modelling is complete when the outline contains:

- [ ] The one-sentence core claim
- [ ] The claim tree (or proof structure graph), with evidence for every node
- [ ] An idea-provenance entry for every node, each tied to a research-log attempt or marked "unrecorded"
- [ ] The figure storyboard, one takeaway sentence per figure, including derivation-sequence figures for hard steps and the list of exploratory figures
- [ ] 2–3 anticipated referee comments and the responses
- [ ] The target journal and fallback journals (with their length limits)

## Sources

- Mensh B, Kording K. Ten simple rules for structuring papers. *PLoS Comput Biol* 13(9): e1005619 (2017). doi:10.1371/journal.pcbi.1005619 — the "context–content–conclusion" structure and the "one central contribution per paper" idea in this file follow this article.
- Whitesides GM. Whitesides' Group: Writing a Paper. *Adv Mater* 16(15): 1375–1377 (2004). doi:10.1002/adma.200400767 — the practice of "outline first, with the figures as the skeleton" follows this article.

## Examples

A complete fictional study taken through "core claim → claim tree → figure storyboard" is in `examples.md` §§1–2; a lemma with a provenance sentence is in §14.
A compilable TikZ template for the proof structure graph of a mathematics paper: `../../../paper-latex/examples/ex04_proof_structure.tex`
(rendered: `../../../paper-latex/gallery/ex04_proof_structure.png`). To see how a main figure draws the claim tree, look at
`../../gallery/images/g02_hero_multipanel.png` (a schematic → b–e one supporting claim each).
