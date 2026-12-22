# Exposition: showing how each result was found

A human-written research paper tells the reader why each object was introduced, what suggested each
lemma, and what the proof is going to do before it does it. A typical machine-written draft states
definition, lemma, proof, lemma, proof, with no reason given for any of them. Readers find the second kind
hard to follow even when every line is correct, and referees read it as a sign that the author does not
understand the result.

This file says what to add, where the material comes from, and how to word it. Page layout (how the added
text sits around the formulas) is in `layout.md`; figures that explain are in
`../figures/explanatory-figures.md`.

## 1. The one rule about honesty

Every statement about where an idea came from MUST be true and traceable:

- In a research-os project, the source is `log/provenance.md` (written by `rlog.py render` from the
  `--origin` and `--artifact` fields of attempts), `log/dead-ends.md`, and the round summaries in
  `log/LOG.md`.
- Otherwise, the source is the user: ask "How did you come up with Lemma 3?" and write down the answer.
- If no origin was recorded, write the step without a history. **Never invent a plausible story** ("we
  were inspired by …", "a natural idea is …" when it was not how the idea arose). A row marked
  "(not recorded)" in `provenance.md` means: no provenance sentence for that step.

A heuristic explanation ("one expects this because …") is not a provenance claim and needs no record, as
long as it is worded as a heuristic and not as history.

## 2. What every main result needs

For each theorem, proposition and key lemma, the text MUST contain the items marked "required"; the others
are added when the condition holds.

| Item | Where | Required? | Content |
|---|---|---|---|
| Motivation | 1–2 sentences before the statement | Required | Why one would want or expect this result: what it is used for, what question it answers, what simpler case it extends |
| Provenance | In the motivation, or a remark after the proof | When recorded | Where the idea came from: special case, computation, figure, analogy, failed method, reference |
| Why it holds | A short paragraph right after the statement | Required for theorems and key lemmas | The idea of the proof in words, 2–5 sentences, no new notation |
| Strategy sentence | First sentence of the proof | Required | "We argue by …", "The idea is to reduce to …" |
| Picture | A figure referenced from the proof | When the key step has a geometric, combinatorial or analytic picture | See `../figures/explanatory-figures.md` |
| Toy case | Before the general proof | When the proof is longer than about a page | The smallest non-trivial case, worked in full |
| Sharpness remark | After the proof | When known | Is the result optimal? Where does the argument lose? |
| "How we found this" remark | After the proof | When the route to the proof is instructive and recorded | The route, including a failed first attempt if it teaches something |

## 3. Kinds of provenance and how to word them

Each `--origin` in the log falls into one of these kinds. Use the wording pattern, filled with the actual
objects, numbers and references.

| Kind | Log origin looks like | Wording pattern in the paper |
|---|---|---|
| Special case | `special case n=2 of C012` | "The case n = 2 already shows the mechanism: … The general proof follows the same pattern." |
| Computation | `exact computation for n ≤ 7` | "Computing [quantity] exactly for n ≤ 7 gives [values] (Table 1), which suggested [statement]." |
| Figure | `pattern in scratch/figures/ratio-n1-10.png` | "Plotting [quantity] against [parameter] (Fig. 2a) shows [what is seen]; this led us to [statement]." |
| Analogy | `analogy with KM004 (Cauchy–Schwarz on weighted sums)` | "The argument is modelled on [the analogous result, cited]: there, …; here, [object] plays the role of [object]." |
| Generalization | `generalize C007: proof did not use symmetry` | "The proof of [earlier result] never used [hypothesis], which suggested that [general statement] holds." |
| Failure of another method | `failure of S02.R01.A2: error term always the boundary term` | "A direct application of [method] fails because [mechanism]. The obstruction suggests [new approach]." |
| Literature | `[Smith 2019, Lemma 3]` | "Our starting point is [Smith 2019, Lemma 3], which shows …; we need a version that …" |

Rules for the wording:

1. Name the concrete object: the value of n, the figure number, the cited lemma. "Numerical experiments
   suggested" with no numbers, no figure and no table is not acceptable.
2. Use "we" and the past tense for what happened ("we computed", "this led us to"), the present tense for
   mathematics ("the case n = 2 shows").
3. One provenance sentence per result is usually enough. More than three sentences of history belongs in a
   remark or in the introduction's "Where the idea comes from" paragraph.
4. A figure that gave an idea is redrawn for the paper and referenced (`../figures/explanatory-figures.md`
   §2); the provenance sentence points to it.

## 4. "Why it holds" paragraphs

Right after the displayed statement of a theorem or key lemma, before the proof, write a paragraph that a
reader could read instead of the proof and still understand why the result is true.

- 2–5 sentences, at most about 100 words.
- No new notation and no displayed formulas. Inline symbols already defined are fine.
- Say what the key comparison, identity, construction or invariant is, and why it gives the conclusion.
- Start it with "*Why it holds.*", "*Idea of the proof.*" or "The idea is …". Do not start with "Intuitively"
  unless what follows really is a heuristic and not the proof's idea.

Before:

> **Theorem 2.1.** … *Proof.* Let ε > 0 and choose δ = … [one page of estimates] □

After:

> **Theorem 2.1.** …
>
> *Idea of the proof.* The quantity is a sum of local contributions, one per vertex. Each contribution is
> small unless the vertex has a large neighbourhood, and large neighbourhoods are rare by Lemma 1.4.
> Summing the two kinds of vertices separately gives the bound.
>
> *Proof.* We split the vertices into those with small and large neighbourhoods (Step 1) …

## 5. Proof overviews and toy cases

For a proof longer than about a page, or a paper whose main proof takes a whole section:

1. Put a **proof overview** at the start of the section (or in the introduction for the main theorem):
   one paragraph per step, each naming the lemma that does it, plus a pointer to the proof-structure
   diagram or the derivation figure.
2. Work a **toy case** first when a small case shows the whole mechanism without the technicalities: the
   smallest n, the one-dimensional case, the case with an extra symmetry. Say explicitly which difficulty
   the toy case avoids and where the general proof deals with it.
3. Name the **main difficulty** ("The main difficulty is that the error terms do not telescope") and say
   which step handles it.

## 6. "How we found this" remarks

A remark after a proof may tell how the proof was found, when that route helps the reader understand or
reuse the method. Typical content, all taken from the log:

- the first approach that was tried and why it failed (from `log/dead-ends.md`, with its root cause);
- the special case or figure that showed the right approach;
- what had to change between the special case and the general proof.

Keep it to one paragraph. Title it plainly: "**Remark** (how the comparison was found)". Do not include a
history that does not teach anything about the mathematics.

## 7. Where the material goes in the paper

| Material | Location |
|---|---|
| Provenance of the main theorem | Introduction, paragraph "Where the idea comes from" (`math-writing.md` template ¶5) |
| Provenance of a lemma | Motivation sentence before the lemma |
| Heuristic for a main result | "Why it holds" paragraph, and the introduction's "Idea of the proof" |
| Toy case | Start of the section containing the general proof, or Section 2 |
| Failed routes | A remark after the proof, or the discussion |
| Exploratory figure | Introduction or the section of the result it suggested; caption says what it revealed |
| Derivation figure | Next to the proof it illustrates; the proof refers to its panels |

## 8. Procedure in P8

1. Run `rlog.py render` and open `log/provenance.md`.
2. For each node of the claim tree / proof-structure diagram in `outline.md`, copy the relevant origin
   rows (match by claim id, method or step). Mark nodes with "(not recorded)" rows.
3. Choose the kind (§3) and draft one provenance sentence per node that has a recorded origin.
4. Write the "why it holds" paragraph for each theorem and key lemma.
5. Decide which nodes get a toy case, a proof overview, a figure and a "how we found this" remark.
6. After writing, check every provenance sentence against its log row. A sentence with no row is deleted
   or rewritten as an explicit heuristic.

Worked examples: `examples.md` §13 (a proof rewritten into a result block, with a figure-based
provenance sentence) and §14 (a lemma with a provenance sentence taken from a log entry).

## 9. Checklist

- [ ] Every theorem, proposition and key lemma has a motivation sentence before it.
- [ ] Every theorem and key lemma has a "why it holds" paragraph of at most ~100 words, with no new
      notation.
- [ ] Every proof starts with a strategy sentence; the main difficulty is named.
- [ ] Every provenance sentence names a concrete object (n, figure, reference, method) and matches a row
      of `log/provenance.md` or something the user said.
- [ ] No provenance sentence exists for a step whose origin was "(not recorded)".
- [ ] Proofs longer than about a page have an overview or a toy case.
- [ ] The figure that suggested a result, if any, appears in the paper and is referenced.
