# Sentences and paragraphs

## Reader expectations (Gopen & Swan, 1990, "The Science of Scientific Writing", summarized in our own words)
1. **Keep the subject close to its verb.** The reader holds everything in suspense until the verb arrives. Move long modifiers after the verb or into a separate sentence.
2. **Old information first, new information last.** The start of a sentence (topic position) MUST carry something the previous sentence already mentioned; the end (stress position) carries the new item you want emphasized. Consecutive sentences then link without connective filler.
3. **One point of emphasis per sentence.** Put exactly one item you want stressed at the end of the sentence. If two items compete, split the sentence.
4. **Express actions as verbs.** Write "We measured", not "A measurement was performed"; write "X increases Y", not "X causes an increase in Y". Check: a noun ending in -tion, -ment or -ance that names an action someone performed SHOULD be rewritten as a verb.

## Paragraphing
- **One claim per paragraph.** The first sentence states that claim; the remaining sentences give the evidence, the argument or the qualification. The last sentence MAY lead into the next paragraph.
- **Length.** A typical paragraph has 3–7 sentences and at most about 150 words. A longer paragraph MUST be split where a second claim begins; if there is no second claim, cut repetition instead.
- **Split rather than run on.** When a paragraph covers two results, two cases or two steps of an argument, give each its own paragraph with its own first sentence. Never join independent claims with commas or "and" to keep them in one paragraph.
- **Displayed equations.** Rules for equations inside paragraphs (a lead-in sentence for every display, at most three displays in a row without connecting prose, named steps in long derivations) are in `layout.md`. This file covers the prose around them.

## Concision
- Delete "It is worth noting that"; replace "In order to" → "To" and "due to the fact that" → "because".
- Replace "significantly" and "dramatically" with a concrete number. Reserve "significant" for statistical significance.
- Define an abbreviation only if it appears at least 3 times; otherwise spell the term out. Avoid abbreviations in the abstract where possible.

## Strength of claims (hedging)
| Evidence | Wording |
|---|---|
| Direct proof / rigorous derivation | show, prove, demonstrate |
| Strong, consistent evidence | indicate, establish |
| Consistent with the hypothesis but not unique to it | suggest, is consistent with |
| Speculation | may, could, we speculate |

A claim MUST NOT be stronger than its evidence. It also MUST NOT be needlessly weaker: if every sentence says "may", the paper has no conclusion. Pick the row that matches the evidence for that specific claim.

## Tense
- What this paper did and observed: past tense ("We measured …").
- Figures, tables, general facts and mathematical statements: present tense ("Fig. 2 shows …"; "The rank is …").
- Earlier work: present perfect or past tense ("Previous studies have shown …").

## Person and voice
Nature, Science, Cell, APS and ACS all accept "we". Prefer the active voice. Use the passive only when the object matters more than who acted ("Samples were annealed at 400 °C").

## Common problems for non-native English writers
- **Articles.** A singular countable noun almost always needs "a" or "the": "a" at its first mention, "the" afterwards. Check every singular countable noun for an article.
- **Comma-joined sentences.** Several independent clauses joined only by commas (comma splices) are not correct English. Split them into separate sentences, or join them with a semicolon or a subordinate clause.
- **Topic-first openers.** Openings such as "For this problem, we …" or "About this method, …" can usually be deleted; start with the subject.
- **Repetition versus synonyms.** Repeating a technical term is correct. Replacing it with a synonym is wrong: a term MUST stay identical throughout the paper, or the reader assumes a second object.
- **"very", "much", "great".** Replace with a concrete number or delete.
- **Frequent errors.** "research" is uncountable (never "researches"); "evidence", "information" and "equipment" are uncountable; use "compared with" when stating differences; "so-called" signals doubt, so use it only if you mean that.

## Sources
- Gopen GD, Swan JA. The Science of Scientific Writing. *American Scientist* 78(6): 550–558 (1990).
- APS Journals Style Guide (see `../journals/aps-prl.md`).

## Examples (Before → After)

| Rule | Before | After |
|---|---|---|
| Subject close to verb | The catalyst, which was prepared by pyrolysing a Cu-doped zeolitic framework at 900 °C under argon for 2 h, shows high activity. | We prepared the catalyst by pyrolysing a Cu-doped framework (900 °C, Ar, 2 h). It is highly active. |
| Old information first, new last | Autophagy is blocked by loss of X. A shorter lifespan results from blocked autophagy. | Loss of X blocks autophagy. Blocked autophagy, in turn, shortens lifespan. |
| Actions as verbs | An increase in yield was observed upon the addition of base. | Adding base increased the yield. |
| Concrete numbers | The gap increases significantly with strain. | The gap increases by 42 meV per 1% strain. |
| One claim per paragraph | One 230-word paragraph that proves a lower bound, then gives a matching construction, then remarks on sharpness. | Three paragraphs opening with "The lower bound follows from …", "A matching construction shows …" and "The bound is sharp only when …". |

More examples (abstract, captions, introduction, limitations, response to reviewers, proof layout, idea provenance) are in `examples.md`.
