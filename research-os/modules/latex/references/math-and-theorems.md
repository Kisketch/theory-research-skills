# Equations and theorem layout

Outputs: `extras/latex/gallery/ex06_math_layout.png`, `extras/latex/gallery/ex04_proof_structure.png`.

## 1. Choosing the right environment

| Need | Use | Example |
|---|---|---|
| A single unnumbered equation | `\[ ... \]` | `\[ \rank T \ge \max\{\rank T_A, \rank T_B\} \]` |
| A single numbered equation | `equation` + `\label` | `\begin{equation} E = mc^2 \label{eq:emc} \end{equation}` |
| Several aligned lines | `align` | One `&` alignment point per line; `\notag` removes the number of a line |
| A multi-line derivation with one number | `equation` + `aligned` or `split` | Number only the final result of the derivation |
| A piecewise function | `cases` / `dcases` | `f(x)=\begin{cases} 1 & x>0\\ 0 & \text{otherwise}\end{cases}` |
| Breaking one long formula | `multline` | Break **before** a binary operator |

Number only equations that are referenced. Every numbered equation MUST be referenced in the text.

## 2. Theorem environments

- `plain` (italic body): Theorem, Lemma, Proposition, Corollary, Conjecture.
- `definition` (upright body): Definition, Example.
- `remark` (upright body, small heading): Remark, Note.
- Share one counter numbered within sections: `\newtheorem{lemma}[theorem]{Lemma}`. Readers can then find
  "Lemma 3.4" by its number alone.
- Write proofs in the `proof` environment, which adds the end-of-proof mark. When the proof ends with a
  displayed equation, put `\qedhere` at the end of that equation so the mark sits on its line.
- Precede every theorem-like environment with at least one sentence of prose that says what the statement
  is for (the lead-in sentence; `texlint.py --layout` checks this).

## 3. Writing example (Before → After)

```latex
% Before
\textbf{Theorem 1.} \textit{Let $T$ be a tensor. Then $rank(T) \geq ...$}
\textit{Proof.} Obvious. QED

% After
\begin{theorem}\label{thm:flat}
Let $T\in A\otimes B\otimes C$. Then $\rank T \ge \max\{\rank T_A,\ \rank T_B\}$,
where $T_A\colon A^{*}\to B\otimes C$ is the flattening of $T$.
\end{theorem}
\begin{proof}
A rank-one tensor has rank-one flattenings, and rank is subadditive.
\end{proof}
```

## 4. Notation conventions

- Sets `\mathbb{R}`; operators `\operatorname`; vectors `\bm{v}` (physics) or `v` (mathematics, depending on the journal).
- Definitions use `\coloneqq` (mathtools): `f(x) \coloneqq x^2`.
- Absolute values and norms use `\DeclarePairedDelimiter`: `\abs{x}`, `\norm{v}`; delimiter size is
  automatic with `\abs*{...}` or set manually.
- Do not write long English words inside formulas; when needed use `\text{...}`.
- Formulas inside sentences take punctuation: end a displayed equation with a period or comma.

## 5. Proof-structure diagram

Draw the claim tree of a mathematics paper (main theorem ← propositions ← lemmas ← known results) as a
TikZ dependency graph at the end of the introduction or in an appendix, so readers see at a glance how
the proof is assembled. Template: `../examples/ex04_proof_structure.tex` (red box = main result,
dashed boxes = cited known results).

## 6. Typesetting long derivations

The page-layout rules (when to stop displaying and return to prose, how a result block is ordered) are in
`../../paper/references/writing/layout.md`. This section gives the LaTeX for them.

1. **Break at relation signs with `align`.** Put the `&` before `=`, `\le`, `\ge`; each line carries one
   step. MUST NOT write a chain of five or more relations on a single line.
2. **At most about 4 lines per display.** After a display of ≤ ~4 lines, return to a sentence of prose
   that says what was obtained or what comes next, then open the next display.
3. **Justify every non-obvious step.** Either tag the relation sign, or name the reason in the sentence
   that follows the display. A step is non-obvious if a reader would need to look something up or
   compute on paper to confirm it.

   ```latex
   \begin{align}
     \norm{u}_{L^2}^2
       &\overset{\text{(2.3)}}{=} \sum_{k} \abs{\hat u_k}^2 \notag\\
       &\le \sum_{k} (1+k^2)\,\abs{\hat u_k}^2 = \norm{u}_{H^1}^2 . \label{eq:poinc}
   \end{align}
   The inequality holds term by term because $1+k^2 \ge 1$.
   ```

   Here the equality is justified by the tag (equation (2.3) is Parseval's identity) and the inequality
   by the sentence after the display.

   Use either the tag or the sentence for a given step, not both. For a reason longer than a few words,
   use the sentence.
4. **Name the steps of a long proof.** Open the proof with one sentence stating its strategy, then split
   it into named step paragraphs:

   ```latex
   \begin{proof}
   We reduce to the case $n=2$ and then induct on the degree.

   \textit{Step 1 (reduction).} ...

   \textit{Step 2 (base case).} ...

   \textit{Step 3 (induction).} ...
   \end{proof}
   ```

   Each step name says what the step achieves (reduction, base case, key estimate, conclusion), not just "Step 2".
5. **"Idea" remarks.** When the template allows it, put the heuristic behind a construction in a short
   remark before the formal argument: a `remark` environment titled Idea (`\begin{remark}[Idea]`), or an
   indented or boxed paragraph if the class supports framed boxes (for example `mdframed` or `tcolorbox`
   when the journal permits extra packages). If the journal class forbids extra packages, use a plain
   `\begin{remark}[Idea]` and nothing more.
