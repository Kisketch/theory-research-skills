# Page layout: how a strong paper looks on the page

Open a paper in Annals, Inventiones or PRL and look at a page without reading it: short paragraphs, a few
displayed formulas with white space around them, each display introduced by a sentence and followed by
one, theorem statements that stand out, proofs divided into labelled steps, a figure near the argument it
illustrates. A typical machine-generated draft looks different at a glance: paragraphs of 300 words,
formulas run into the text one after another, or ten displays in a row with "hence" between them.

This file turns the first look into rules that can be checked. `<this skill>/modules/latex/scripts/texlint.py --layout`
checks most of them automatically. What to *say* in the added prose is in `exposition.md`.

## 1. The result block

Write every main result (theorem, proposition, key lemma, main formula of a physics paper) as a block of
five parts, in this order:

| # | Part | Length | Content |
|---|---|---|---|
| 1 | Context | 1–3 sentences | What the result is for, what question it answers, and (if recorded) where the idea came from |
| 2 | Displayed statement | The statement, with its main formula displayed and labelled | Every symbol defined in the statement or just before it; equality cases and constants explicit |
| 3 | Why it holds | 2–5 sentences, no displays | The idea of the proof in words (`exposition.md` §4) |
| 4 | Derivation | Named steps | Strategy sentence first, then `Step 1 (what it does)`, `Step 2 …`, each step = sentence + at most one short display + sentence |
| 5 | Remarks | Optional, one paragraph each | Sharpness, where the argument loses, how it was found, a variant, a pointer to a figure |

A physics or applied paper uses the same order, with "the main formula" instead of "the statement":
state the formula we derived, say in words why it holds (which physical or mathematical mechanism
produces it), then show the derivation, then remarks on its range of validity.

A full before/after example is `examples.md` §13.

The block is set in plain black text. A box or a light grey frame is allowed for the main theorem only,
and only where the journal allows it; never put the context, the proof idea or a remark in a coloured box
(`../design/paper-design.md` section 7b, rule D11).

## 2. Hard limits

These limits are not style preferences: a page that breaks them is hard to read whatever the content.
`texlint.py --layout` reports the rule name in brackets.

| Rule | Limit | What to do when exceeded |
|---|---|---|
| Paragraph length `[long-paragraph]` | ≤ 150 words; aim for 3–7 sentences | Split at the change of topic; each new paragraph starts with its own point |
| Displays in a row `[display-run]` | ≤ 3 displays without at least one full sentence (≥ 8 words) of prose between them | Insert the sentence that says what was just obtained or what comes next; or merge the displays into one `align` of ≤ 5 lines |
| Lines in one display `[long-display]` | ≤ 5 lines (prefer ≤ 4) | Split into named steps with prose between them; move routine algebra to an appendix and keep only the result |
| Lead-in `[no-lead-in]` | Every theorem-like environment has a prose sentence (≥ 8 words) just before it | Add the context sentence of the result block |
| Proof opening `[proof-opening]` | A proof starts with a sentence, not a display | Add the strategy sentence |
| Long proof `[proof-steps]` | A proof of more than ~300 words is divided into named steps or cases | Name the steps by what they achieve |
| Captions `[short-caption]` | ≥ 25 words and ≥ 2 sentences for any figure that is not a single self-explanatory plot | Write the caption in the order of `../figures/explanatory-figures.md` §5 |
| Figure references `[unreferenced-fig]` | Every figure has a `\label` and is referenced in the text | Reference it from the sentence or proof step it illustrates |
| Inline formulas | No inline formula with a fraction taller than `\tfrac`, a sum with limits, or more than ~25 characters of source | Display it, with a lead-in sentence |
| Numbering | Number only displays that are referenced | Use `\[ \]` or `\notag` for the others |

## 3. Breaking a long derivation

A derivation is a sequence of claims, each with a reason. On the page this becomes:

```
Sentence: what we are about to compute or compare, and why.
Display (≤ 4 lines, broken at relation signs, each non-obvious relation justified).
Sentence: what the display gives, in words, and the reason for any step not tagged.
```

Rules:

1. Break lines at relation signs (`=`, `≤`, `≥`) with `align`, one step per line.
2. Justify each non-obvious step once: either a tag over the relation sign
   (`\overset{\text{(2.3)}}{=}`) or a clause in the sentence after the display ("the inequality holds term
   by term because …"). Never both, never neither.
3. When the same manipulation is repeated, do it once in full, then say "similarly" with the result.
4. Move computations that a referee needs but a reader does not (a page of routine algebra, a case check)
   to an appendix, and state their result in the text with a pointer ("a direct computation, given in
   Appendix B, shows that …").
5. Annotate the formula that matters: a `\underbrace` naming a term ("boundary term"), or a sentence
   naming each term in the result ("the first term is the main contribution; the second is the error from
   the endpoints").

LaTeX details for all of this are in `../../../latex/references/math-and-theorems.md` §6.

## 4. Paragraphs

- The first sentence of a paragraph says what the paragraph establishes (`style.md`).
- One point per paragraph. If a paragraph has two "However"s or switches from motivation to computation,
  it is two paragraphs.
- A paragraph does not end in the middle of an argument; it ends when its point is made.
- Lists are for parallel items (hypotheses, cases, contributions), not for reasoning.

## 5. Model the layout on strong papers in the target journal

Before writing the body, look at how strong papers in the target journal lay out their pages.

1. Ask the user for 2–3 recent papers from the target journal that they consider well written, or take
   ones they have cited. If none are available, use the description in `../journals/<journal>.md`
   ("Aesthetics and highlights" section) and say that you did so.
2. For each paper, record in `outline.md` (do not copy text):
   - typical paragraph length (count words in three paragraphs);
   - how many displays appear per page and how they are introduced;
   - how theorems are introduced (a motivating sentence? a heading?) and whether "why it holds" or
     "idea of the proof" paragraphs appear;
   - how proofs are divided (Step 1, Claim, \paragraph, subsections);
   - where figures appear relative to the arguments they illustrate, and how long the captions are.
3. Adopt what is common to the papers; where they differ, follow the limits in §2.
4. Never state facts about these papers that you did not observe in them. If you could not open a paper,
   say so instead of describing it.

## 6. Procedure

1. Write the body in result blocks (§1).
2. Run `python ../../../latex/scripts/texlint.py --layout paper.tex` (paths relative to this file;
   from the module folder: `python ../latex/scripts/texlint.py --layout paper.tex`).
3. For each hit: fix it, or, where the rule does not apply (for example a commutative diagram counted as a
   display), leave a LaTeX comment `% layout: <reason>` next to it.
4. Look at the compiled PDF page by page at a zoom where text is unreadable. Every page should show white
   space around displays, paragraph breaks and at least one structural cue (a heading, a theorem, a step
   label or a figure). A page that is a uniform grey block, or a column of formulas, needs another pass.

## 7. Checklist

- [ ] Every main result is a result block: context → displayed statement → why it holds → named steps →
      remarks.
- [ ] `texlint.py --layout` reports nothing, or each remaining hit has a `% layout:` comment.
- [ ] No paragraph over 150 words; no run of more than 3 displays; no display over 5 lines.
- [ ] Every non-obvious step in a display is justified exactly once.
- [ ] Routine computations are in an appendix with their results stated in the text.
- [ ] Every figure is referenced from the argument it illustrates and has a caption of at least two
      sentences.
- [ ] The layout matches what is common in the target journal (§5), or the deviation is deliberate.
