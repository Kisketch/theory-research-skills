# Section by section

Writing order: figures and captions → Results → Methods → Introduction → Discussion → Abstract → Title.
Write the Introduction after the Results because it must announce results that already exist in final form.

## Title
- State the **finding**, not the topic: "X drives Y in Z" beats "Study of X in Z".
- Nature / Science / Cell: short, specific, little jargon, no abbreviations.
- PRL: may be more technical, but it MUST still state one conclusion or name one clearly defined object.
- Mathematics: usually object + result, e.g. "The rank of … is …", "On the … conjecture". Avoid empty titles such as "Some remarks on …" unless the paper really is a set of remarks.

## Abstract (generic five steps; cut to the journal's length)
1. Background (1 sentence, broad).
2. Gap / question (1 sentence).
3. What this paper does ("Here we …") (1 sentence).
4. Main results, with the key numbers or the main theorem (2–3 sentences).
5. Significance (1 sentence).

Mathematics abstract: state the main result directly, with no citations and no undefined notation; then one sentence on what is new in the method and one on consequences.

## Introduction (funnel)

Write it as a line of thought (`line-of-thought.md` §1): the question, the obvious attempt and why it
fails, the clue, the idea, the result, with Figure 1 showing the failure and the clue on a small case. The
funnel below is how the context and the result read. `scripts/intro_audit.py` checks it.
- Paragraph 1: the big question and why it matters.
- Paragraphs 2–3: what is known and what is missing. Cite precisely and fairly; identify the gap without belittling earlier work.
- Final paragraph: "Here we show …" + a one-sentence summary of the main result + (long papers) the structure of the paper.
- Do not write a review in the introduction. Cite only work that locates this paper's contribution.
- **Where the main idea came from.** The introduction MUST contain at least one sentence saying how the key idea or method was arrived at: the analogy, special case, computation, figure, failed approach or prior paper that led to it (for example, "The construction was suggested by the pattern in the n ≤ 6 computations shown in Fig. 1"). Take it from the research log entry for that idea, not from memory. How to write such sentences, and where else they are required, is in `exposition.md`.
- Mathematics: the main theorem MUST be stated in the introduction (first or second page), followed by a proof overview that names the hard step and the section where it is handled.

## Results (experimental and computational papers)
- Each subsection corresponds to one supporting claim in the claim tree; its heading is a declarative sentence.
- The first sentence of each paragraph is its conclusion (topic sentence); the evidence follows.
- Report what was observed before what it means; label speculation as speculation.
- Every conclusion points to a figure: "(Fig. 2b)".
- Numbers carry uncertainties and units; statistical tests state the method, N and the P value (or confidence interval).

## Results and proofs (mathematical and theoretical papers)
Every main theorem, proposition and key lemma MUST be presented as a **result block**, in this order (full rules and limits in `layout.md`):

1. **Context sentence** — one or two sentences of prose before the statement: what the result is for and where it came from.
2. **Displayed statement** — the theorem environment, with the main formula displayed on its own line, not buried in a sentence.
3. **Why it holds** — a short paragraph (2–4 sentences) giving the idea of the proof in words, before any computation.
4. **Derivation in named steps** — the proof split into steps with headings such as "Step 1 (reduction to the symmetric case)." The proof's first sentence states the strategy; each step opens with a sentence saying what it establishes. Where a step is hard to see, add a derivation figure or say why none is useful (see `../figures/explanatory-figures.md`).
5. **Remarks** — sharpness, what fails without each hypothesis, and how the result is used later.

Bad: a theorem environment followed immediately by a ten-line chain of displayed equations with no words between them.
Good: "To control the tail we compare each term with a telescoping difference. **Proposition 3.1.** … *Idea.* … *Step 1 (comparison).* …" — the full worked example is in `examples.md` §13.

## Methods
- Standard: a peer can reproduce the work.
- One subsection per experimental or computational module; when citing an existing method, state exactly what was changed.
- List software versions, parameters, random seeds and hardware; deposit data and code in a public archive and write an availability statement.
- Cell uses the STAR Methods structure (Key Resources Table etc.).

## Discussion / Conclusion
- First paragraph: restate the core finding in one or two sentences (not a repetition of the detailed results).
- Middle: relation to existing work; mechanistic explanation; why alternative explanations fail.
- **Limitations**: write them yourself (Cell requires "Limitations of the study").
- End: broader significance and concrete next steps. "More work is needed" is not a next step; name the experiment, case or conjecture.

## Captions
- The first sentence is a title-style conclusion in bold: "**Fig. 2 | Strain tunes the band gap linearly.**" (Nature's vertical-bar format).
- Then describe each panel: **a**, … **b**, …
- State: the meaning of symbols and colors, the type of error bar, N, the statistical test, scale bars.
- A caption MUST be readable without the main text. It has at least two sentences and defines every symbol that appears in the figure.

## Acknowledgments, author contributions, competing interests, data availability, AI statement
- Author contributions may use the CRediT taxonomy.
- Data / code availability: give the repository and the DOI.
- AI use: disclose as the journal requires (see the end of `../journals/quick-specs.md`).

## Examples

Full Before → After examples for each section are in `examples.md`: title (§3), abstract (§4, including a mathematics abstract), final paragraph of the introduction (§5), results paragraph (§6), caption (§7), limitations (§10), proof laid out as a result block (§13), lemma with a provenance sentence (§14).

The shortest contrast (caption):

- Before: *Figure 2. EXAFS results. The red line is the sample.*
- After: ***Fig. 2 | Copper is atomically dispersed on N-doped carbon.** **a**, HAADF-STEM image; circles mark single Cu atoms. Scale bar, 2 nm. **b**, Cu K-edge EXAFS of the catalyst (red), Cu foil and CuO (grey).*
