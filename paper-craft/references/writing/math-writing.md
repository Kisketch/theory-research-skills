# Mathematical writing

This file covers mathematics-specific conventions. Two companion files are required reading for any
mathematics paper: `exposition.md` (motivation, "why it holds", where ideas came from) and `layout.md`
(the result block, limits on paragraphs and displays). This file does not repeat them.

## Core principles (drawn from Halmos 1970, Knuth et al. 1989 and Tao's writing advice, in our own words)

1. **Know what you want to say before writing.** Before writing, list: the main theorem, the key idea in one
   or two sentences, and the skeleton of the proof.
2. **Write for the reader.** Tell the reader *why* and *where we are going*, not only *how* and *what*.
   (Tao: a good paper explains the why and the where.) Concretely, every main result has the motivation
   sentence and "why it holds" paragraph required by `exposition.md`.
3. **Spiral.** Give a rough version first (a special case of the theorem, the idea of the proof, a picture),
   then the full version.
4. **Design the notation.** Notation is short, readable and consistent; similar objects get similar
   symbols; one letter never means two things; avoid subscripts on subscripts. Keep a notation table in
   `outline.md` and check every new symbol against it.
5. **Fewer symbols, more words.** No sentence starts with a symbol; ∀, ∃ and ⇒ are not used as English
   words in running text; displayed formulas are joined by words ("hence", "and since …, we obtain").
6. **The first sentence of every proof states its strategy.** For example "We argue by induction on n." or
   "The idea is to reduce to the case where …".
7. **Name the difficulty.** "The main difficulty is …", then say how the new idea gets around it.
8. **Be modular.** Lemmas hold and can be read on their own; long computations go to an appendix.
9. **Cut.** Unnecessary lemmas, routes that did not work and excessive generality are deleted or moved to
   a remark. A failed route that teaches something (from `log/dead-ends.md`) may be one short remark
   ("A natural first attempt is …; it fails because …").
10. **Draw the argument.** A mathematical paper whose key step is geometric, combinatorial or analytic
    with a visual meaning MUST include a figure of that step (`../figures/explanatory-figures.md`). Refer
    to it in the proof ("see Figure 2(b)").

## Introduction template (mathematics)

```
¶1 Context: what the problem is, who studied it, why it matters (2–5 sentences, with citations).
¶2 Known results: the best known bounds / partial results (cited precisely).
¶3 Main result:
    Theorem 1.1. … (precise statement; if needed, an informal statement first, then the formal one)
¶4 Comparison: what improves on known results; whether it is optimal; consequences (Corollary 1.2).
¶5 Where the idea comes from: the special case, computation, figure or analogy that led to it
   (from log/provenance.md; omit if not recorded; see exposition.md).
¶6 Idea of the proof: what is new, which step is hardest (1–3 paragraphs), with a pointer to Figure 1.
¶7 Organisation: Section 2 …; Section 3 …; Appendix A …
   Acknowledgements go at the end or in their own section.
```

`templates/latex/amsart-paper.tex` implements this template.

## Theorem environments (amsthm)

```latex
\theoremstyle{plain}      % italic body
\newtheorem{theorem}{Theorem}[section]
\newtheorem{proposition}[theorem]{Proposition}
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{corollary}[theorem]{Corollary}
\theoremstyle{definition} % upright body
\newtheorem{definition}[theorem]{Definition}
\newtheorem{example}[theorem]{Example}
\theoremstyle{remark}
\newtheorem{remark}[theorem]{Remark}
```

A shared counter makes "Lemma 3.4" easy to find. Main theorems may be lettered (Theorem A, B) to set them
apart.

## Typesetting details

- Write maps as `f\colon X\to Y`; use `\mid` in set-builder notation; define new operators with
  `\operatorname`.
- Use `\left( \right)` only where needed. Use `align` for multi-line formulas, never `eqnarray`.
- Cross-reference with `cleveref` (`\cref{lem:key}` produces "Lemma 3.4").
- Number only the equations that are referred to.
- A displayed formula ending a sentence takes a full stop; a formula is part of the sentence.
- Long derivations: see `layout.md` §3 and `../../../paper-latex/references/math-and-theorems.md` §6.

## Computational and formalised parts

- When a result depends on computation, state the computation as a precise proposition ("For every …, the
  following holds; this was verified by …").
- Explain why it is correct: why the search is exhaustive, how floating-point error is avoided (exact
  rational/integer arithmetic or interval arithmetic), and how it was independently checked (a second
  implementation, a certificate check).
- Formal proofs: list the theorem names in the Lean/Coq files and describe the trusted base.

## Common problems of non-native writers

- Use "obviously" and "it is easy to see" sparingly: if it is really obvious, it need not be said; if not,
  give the reason.
- Articles: "the" for an object already determined (the matrix M), "a" for a general object introduced for
  the first time.
- "Let … be …" introduces an object; "Suppose that …" introduces an assumption; "Then …" gives a conclusion.
- Tense: mathematical statements are in the present tense ("We prove", "Lemma 2 shows").

## Sources

- Halmos PR. How to write mathematics. *L'Enseignement Math.* 16 (1970), 123–152.
- Knuth DE, Larrabee T, Roberts PM. *Mathematical Writing*. MAA Notes 14 (1989).
- Tao T. Career advice (the writing part): https://www.math.ucla.edu/~tao/advice.html

## Examples

**Theorem statement** (finished comparison: `../../../paper-latex/gallery/ex06_math_layout.png`)

- Before: *Theorem 1. Let T be a tensor. Then rank(T) ≥ max(rank(T_A), rank(T_B)). Proof. Obvious.*
- After: *Theorem 1.1. Let T ∈ A ⊗ B ⊗ C. Then rank T ≥ max{rank T_A, rank T_B}, where T_A : A* → B ⊗ C is
  the flattening of T.* The proof gives a one-sentence idea: *A rank-one tensor has rank-one flattenings,
  and rank is subadditive.*

What changed: every symbol is defined in the theorem; rank is an upright operator; the proof does not say
"obvious" but gives a reason.

**Main-result paragraph of a mathematics introduction** (fictional)

> Our main result is the following.
> **Theorem A.** For every n ≥ 3, the border rank of T_n is at least 2n − 1.
> Theorem A improves the bound 2n − 3 of [7]. The new ingredient is a degeneration argument (Section 4)
> that reduces the problem to tensors with a torus action, where Koszul flattenings can be computed
> explicitly (Section 5).

A version of the same paragraph with idea provenance is in `examples.md` §14; a wall-of-formulas proof
rewritten into a result block is in `examples.md` §13.

**Proof-structure diagram**: `../../../paper-latex/gallery/ex04_proof_structure.png`. **Mathematical
figures** (tensor slices, a number line of rank bounds): `../../gallery/images/g08_math_tensor.png`; graph
theory: `../../gallery/images/g09_graph_theory.png`; a derivation storyboard:
`../../gallery/images/g15_derivation_storyboard.png`.
