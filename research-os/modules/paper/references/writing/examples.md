# Writing examples: a Before → After for each rule

All research content in this file is **fictional, invented to demonstrate the writing** (numbers, substances and conclusions are not real results; the elementary mathematics in §§13–14 is correct, but the research stories around it are invented).
Copy the structure and sentence patterns for your own content; never copy the facts. Each example ends with "What changed", so that a model imitating it picks up the point.

---

## 1. One-sentence core claim (see `paper-modelling.md` §1)

| Discipline | Before (says "what was done") | After (says "what was found") |
|---|---|---|
| Physics | We study transport in twisted bilayer WSe₂. | Twisted bilayer WSe₂ becomes a superconductor only when its flat band is half filled. |
| Chemistry | A new Cu catalyst for C–N coupling is reported. | A single-atom Cu catalyst couples aryl chlorides with amines at room temperature. |
| Biology | We investigated the role of gene X in ageing. | Loss of gene X in the gut shortens worm lifespan by blocking autophagy. |
| Mathematics | We consider lower bounds for the rank of tensors. | Every tensor in a specific family has border rank at least 2n − 1. |

What changed: the subject is the object of study and the verb is the result; one sentence of at most 25 words; a non-specialist can tell "what changed".

---

## 2. Claim tree and figure storyboard (complete example, fictional study)

Core claim C: *A single-atom Cu catalyst couples aryl chlorides with amines at room temperature.*

```
C
├── S1 Cu is present as single atoms              ← E1a aberration-corrected microscopy (HAADF-STEM)  E1b EXAFS shows no Cu–Cu peak
├── S2 Works on aryl chlorides at room temperature, broad scope ← E2a yield table for 32 substrates  E2b gram-scale run
├── S3 The reaction goes through a Cu(I)/Cu(III) cycle ← E3a in situ XAS  E3b DFT barriers
└── L  "Could nanoparticles be doing the work?"    ← hot-filtration and mercury-poisoning tests: activity unchanged (answers the objection to S1)
```

| Fig. | Claim | One-sentence takeaway | Panels |
|---|---|---|---|
| Fig. 1 | Problem + idea | Aryl chlorides are hard to activate; single-atom Cu can do it | a reaction scheme; b schematic of the catalyst structure (Blender, see the `blender` module) |
| Fig. 2 | S1 | Cu really is atomically dispersed | a microscopy; b EXAFS; c comparison with Cu foil and CuO |
| Fig. 3 | S2 | The substrate scope is broad | Substrate table (chemical structures + yields) |
| Fig. 4 | S3 | The mechanism is Cu(I)/Cu(III) | a in situ XAS; b DFT energy profile; c catalytic-cycle schematic |

---

## 3. Titles (see `section-by-section.md`)

| Before | After | What changed |
|---|---|---|
| Study of the superconductivity in twisted bilayer WSe₂ | Superconductivity at half filling in twisted bilayer WSe₂ | From topic to finding |
| A novel and efficient strategy for C–N coupling | Room-temperature C–N coupling of aryl chlorides on single-atom copper | Self-praise such as "novel" and "efficient" removed; the concrete condition and object named |
| Some results on tensor rank | Border rank lower bounds for symmetric tensors via Koszul flattenings | Mathematics title: object + result + method |

---

## 4. Abstract (five steps, Nature style, about 150 words; fictional)

> **[Background]** Forming C–N bonds from aryl chlorides, the cheapest aryl halides, usually requires palladium and temperatures above 100 °C.
> **[Gap]** Earth-abundant copper catalysts are cheaper, but they activate aryl chlorides poorly.
> **[This paper]** Here we show that isolated copper atoms anchored on nitrogen-doped carbon couple aryl chlorides with primary and secondary amines at 25 °C.
> **[Results]** Across 32 substrates the catalyst gives yields of 71–98%, and it keeps 95% of its activity after ten cycles. In situ X-ray absorption and density functional theory indicate a Cu(I)/Cu(III) cycle in which oxidative addition is lowered by 0.4 eV relative to copper nanoparticles.
> **[Significance]** These results suggest single-atom copper as a practical replacement for palladium in C–N coupling.

What changed: one or two sentences per bracketed step; the key numbers are in the abstract; "indicate / suggest" match the strength of the evidence (see the hedging table in `style.md`).

Mathematics abstract (fictional):

> We prove that the border rank of the n×n×n symmetric tensor T_n is at least 2n − 1 for all n ≥ 3, improving the previous bound of 2n − 3. The proof combines Koszul flattenings with a new degeneration argument for tensors with a large symmetry group. As a consequence, we determine the border rank of T_n exactly for n ≤ 5.

What changed: the first sentence is the main theorem; no citations and no undefined notation; one sentence on the method; one sentence on a consequence.

---

## 5. Final paragraph of the introduction (the "Here we …" paragraph)

Before:
> In this paper, we did a lot of experiments and DFT calculations to study the copper catalyst, and the results are very interesting and may have many applications.

After:
> Here we show that single copper atoms on nitrogen-doped carbon catalyse the amination of aryl chlorides at room temperature. We first establish the atomic dispersion of copper (Fig. 2), then map the substrate scope (Fig. 3), and finally identify a Cu(I)/Cu(III) cycle by in situ spectroscopy and calculations (Fig. 4).

What changed: the result is stated directly; the paper is previewed in figure order; "very interesting" and "many applications" removed.

---

## 6. Results paragraph (topic sentence first)

Before:
> We measured the EXAFS spectra of the catalyst, Cu foil and CuO. The spectra were fitted with Artemis. A peak at 1.5 Å appeared, and no peak at 2.2 Å was seen. This means that Cu is single atoms.

After:
> **Copper is atomically dispersed.** The Fourier-transformed EXAFS spectrum of the catalyst shows a single peak at 1.5 Å, assigned to Cu–N scattering, and no Cu–Cu peak at 2.2 Å, which dominates the spectrum of Cu foil (Fig. 2b). Fitting gives a Cu–N coordination number of 3.8 ± 0.4 (Supplementary Table 2).

What changed: the conclusion is the first sentence (and can serve as the subsection heading); the evidence follows; the figure is cited; the number has an uncertainty; the software name moved to Methods.

---

## 7. Caption (Nature vertical-bar format)

Before:
> Figure 2. EXAFS results. The red line is the sample. Error bars are shown.

After:
> **Fig. 2 | Copper is atomically dispersed on N-doped carbon.** **a**, Aberration-corrected HAADF-STEM image; bright dots are single Cu atoms (circles). Scale bar, 2 nm. **b**, Fourier-transformed Cu K-edge EXAFS of the catalyst (red), Cu foil and CuO (grey). **c**, Cu–N coordination numbers from fits; points are individual samples (n = 3), bars show mean ± s.d.

What changed: the first sentence is the conclusion; each panel is described separately; colors, scale bar, n and the meaning of the error bars are all stated; the caption can be read without the main text.
The matching figure rules are in `../figures/aesthetic-principles.md`; a finished example is `extras/paper/gallery/images/g02_hero_multipanel.png`.

---

## 8. Strength of claims (hedging)

| Evidence | Before | After |
|---|---|---|
| Correlation only | X causes Y. | X correlates with Y (r = 0.62, n = 40). |
| Intervention experiment | X may possibly perhaps affect Y. | Knocking down X reduced Y by 45% (95% CI 32–58%), indicating that X is required for Y. |
| Rigorous proof | We think the bound might hold. | We prove that the bound holds for all n ≥ 3. |

---

## 9. Concision and common problems for non-native writers

| Before | After | Problem |
|---|---|---|
| It is worth noting that the yield increased significantly. | The yield increased from 41% to 88%. | Filler; "significantly" is reserved for statistical significance |
| In order to study the mechanism, DFT calculations were performed by us. | To study the mechanism, we performed DFT calculations. | Redundancy + unnecessary passive |
| The researches show that the catalyst has very good stability. | Previous studies show that the catalyst retains 95% of its activity after ten cycles. | "research" is uncountable; "very good" → a number |
| For this problem, we use a method, the method is based on flattenings, it gives a bound. | We bound the rank using flattenings. | Comma-joined clauses (comma splice) |
| Compared to Pd, the Cu is cheaper. | Cu is about 1,000 times cheaper than Pd per mole. (fictional number) | Article misuse; a comparison needs a concrete figure |

---

## 10. Limitations in the discussion (Cell "Limitations of the study" style)

> Our experiments were performed in cultured cells and in worms; whether gene X regulates autophagy in the mammalian gut remains to be tested. In addition, our knockdown reduced X protein by about 70%, so residual X may mask milder phenotypes.

What changed: says concretely what was not done and why that could affect the conclusion; no empty phrases such as "more studies are needed".

---

## 11. Response to reviewers (see `../../templates/response-to-reviewers.md`)

Before:
> We disagree with the reviewer. Our data are clearly correct.

After:
> **Comment 2.3**: *The authors should exclude a contribution from Cu nanoparticles.*
> **Response**: We thank the reviewer for this important point. We performed two additional tests: a hot-filtration experiment and a mercury-poisoning experiment. In both, the activity was unchanged (new Supplementary Fig. 9), which argues against a nanoparticle contribution. We added this to the Results (p. 6, lines 140–148).

What changed: the comment is quoted; one sentence of thanks is enough; the response states what was done, the result, and the page and lines where the manuscript changed.

---

## 12. Opening of a cover letter (see `../../templates/cover-letter.md`)

> Dear Dr. [Editor],
> We submit our manuscript "Room-temperature C–N coupling of aryl chlorides on single-atom copper" for consideration as an Article in *[Journal]*. Aryl chlorides are the cheapest aryl halides, but coupling them usually requires palladium at high temperature. We show that isolated copper atoms do this at 25 °C with yields up to 98%, and we identify the mechanism by in situ spectroscopy. We believe these results will interest the broad readership of *[Journal]* because they offer a practical, earth-abundant alternative to palladium.

What changed: the first paragraph states the result and why it suits this journal; it does not repeat the whole abstract; no exaggeration.

---

## 13. A "wall of formulas" proof rewritten as a result block (see `layout.md`, `section-by-section.md`)

The mathematics is elementary and correct; the figure and the research story are fictional.

Before (as it appears in a typical machine-generated draft: one paragraph, formulas strung together with "so", "hence" and "and"):

> **Proposition 3.1.** For every n ≥ 1, ∑_{k=1}^{n} 1/k² ≤ 2 − 1/n.
> *Proof.* For k ≥ 2 we have k² > k(k−1) so 1/k² < 1/(k(k−1)) = 1/(k−1) − 1/k and hence ∑_{k=2}^{n} 1/k² < ∑_{k=2}^{n} (1/(k−1) − 1/k) = 1 − 1/n and adding the k = 1 term gives ∑_{k=1}^{n} 1/k² < 2 − 1/n for n ≥ 2 while for n = 1 both sides are 1 so the inequality holds for all n and letting n → ∞ the series converges with sum at most 2. □

After (LaTeX source):

```latex
To bound the partial sums of $\sum 1/k^2$ we compare each term with a
difference that telescopes. The comparison was suggested by plotting
$1/k^2$ next to $1/(k(k-1))$ for $2 \le k \le 10$ (Fig.~3): the second
sequence lies above the first, and its partial sums collapse to two terms.

\begin{proposition}\label{prop:square-sum}
For every integer $n \ge 1$,
\begin{equation}\label{eq:square-sum}
  \sum_{k=1}^{n} \frac{1}{k^2} \;\le\; 2 - \frac{1}{n},
\end{equation}
with equality if and only if $n = 1$.
\end{proposition}

\emph{Why it holds.} For $k \ge 2$ the term $1/k^2$ is smaller than
$1/(k(k-1))$, and $1/(k(k-1))$ is the difference of two consecutive terms
of the sequence $1/k$. A sum of such differences keeps only its first and
last terms, which produces the right-hand side of~\eqref{eq:square-sum}.

\begin{proof}
We compare with a telescoping sum (Step~1), evaluate that sum (Step~2)
and add the term $k = 1$ (Step~3).

\emph{Step 1 (comparison).} For $k \ge 2$ we have $k^2 > k(k-1) > 0$, hence
\begin{equation}\label{eq:compare}
  \frac{1}{k^2} \;<\; \frac{1}{k(k-1)} \;=\; \frac{1}{k-1} - \frac{1}{k}.
\end{equation}

\emph{Step 2 (telescoping).} Let $n \ge 2$. Summing~\eqref{eq:compare}
over $2 \le k \le n$, every intermediate term cancels:
\begin{equation}\label{eq:telescope}
  \sum_{k=2}^{n} \frac{1}{k^2}
  \;<\; \sum_{k=2}^{n} \Bigl(\frac{1}{k-1} - \frac{1}{k}\Bigr)
  \;=\; 1 - \frac{1}{n}.
\end{equation}

\emph{Step 3 (the term $k = 1$).} Adding $1/1^2 = 1$ to both sides
of~\eqref{eq:telescope} gives~\eqref{eq:square-sum} with strict inequality
for every $n \ge 2$. For $n = 1$ both sides of~\eqref{eq:square-sum} equal~$1$.
\end{proof}

\begin{remark}
Letting $n \to \infty$ shows that $\sum_{k \ge 1} 1/k^2$ converges and is
at most $2$. The bound is not sharp in the limit, since the sum equals
$\pi^2/6 \approx 1.645$. The comparison~\eqref{eq:compare} loses most at
$k = 2$, where $1/4$ is replaced by $1/2$; keeping the terms $k = 1, 2$
exactly and comparing from $k = 3$ on gives $\sum_{k=1}^{n} 1/k^2 < 7/4 - 1/n$
for $n \ge 3$.
\end{remark}
```

What changed:
- A **context sentence** before the statement says what the result is for and where the idea came from (a plot of the two sequences).
- The main inequality is **displayed and labelled**, not run into a sentence.
- A **"Why it holds"** paragraph gives the idea in words before any computation.
- The proof's **first sentence states the strategy**; the proof is split into **named steps**, each opening with what it does.
- Every display has a **lead-in phrase**, and no two displays follow each other without prose.
- The equality case is stated and checked separately (n = 1).
- A **remark** says how good the bound is and where the argument loses the most; this is the kind of observation that also tells a reader how to improve the result.

---

## 14. A bare lemma rewritten with a provenance sentence (see `exposition.md`)

The lemma is classical; the research story and the log entry are fictional.

Before:

> **Lemma 2.3.** Let x_1, …, x_n > 0. Then (x_1 + ⋯ + x_n)(1/x_1 + ⋯ + 1/x_n) ≥ n².
> *Proof.* Expand and use t + 1/t ≥ 2. □

After (LaTeX source):

```latex
The proof of Proposition~2.5 needs a lower bound for the product
$S(x)\,S(1/x)$, where $S(x) = x_1 + \dots + x_n$. We were led to the
following lemma by the case $n = 2$, where
\[
  (x_1 + x_2)\Bigl(\frac{1}{x_1} + \frac{1}{x_2}\Bigr)
  = 2 + \frac{x_1}{x_2} + \frac{x_2}{x_1} \;\ge\; 4,
\]
and by numerical minimization for $n = 3, 4, 5$, which each time returned
the value $n^2$ at $x_1 = \dots = x_n$. The case $n = 2$ also suggests the
proof: group the cross terms in reciprocal pairs.

\begin{lemma}\label{lem:pairing}
For all $x_1, \dots, x_n > 0$,
\begin{equation}\label{eq:pairing}
  \Bigl(\sum_{i=1}^{n} x_i\Bigr)\Bigl(\sum_{j=1}^{n} \frac{1}{x_j}\Bigr) \;\ge\; n^2,
\end{equation}
with equality if and only if $x_1 = \dots = x_n$.
\end{lemma}

\begin{proof}
Expanding the product gives the $n$ diagonal terms $x_i/x_i = 1$ and,
for each of the $\binom{n}{2}$ pairs $i < j$, the two terms
$x_i/x_j + x_j/x_i$. Since $t + 1/t \ge 2$ for $t > 0$, with equality
only at $t = 1$, each pair contributes at least $2$. Hence the product is
at least $n + 2\binom{n}{2} = n^2$, and equality forces $x_i = x_j$ for
every pair.
\end{proof}

\begin{remark}
Lemma~\ref{lem:pairing} also follows directly from the Cauchy--Schwarz
inequality applied to the vectors $(\sqrt{x_i})_i$ and $(1/\sqrt{x_i})_i$.
We give the pairing proof because the same grouping of cross terms is
used again in Section~4.
\end{remark}
```

Research-log source of the provenance sentence (fictional): attempt `S02.R01.A3`, `--origin "special case n = 2; numerical minimization for n = 3, 4, 5"`, `--artifact scratch/figures/min-n345.pdf`.

What changed:
- The sentence before the lemma says **why it is needed** (Proposition 2.5) and **where it came from**: a concrete special case and a concrete computation, both recorded in the research log, not "intuition".
- The provenance **explains the proof**: the n = 2 calculation already shows the pairing idea.
- The equality case is part of the statement.
- The remark **names the classical source** (Cauchy–Schwarz), so the reader is not misled into thinking the lemma is new, and says why the paper proves it anyway.
