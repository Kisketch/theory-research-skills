# Language: rules a checker can enforce

`style.md` explains how a reader takes in a sentence (old information first, subject close to verb, the
stress position at the end). This page turns the commonest faults of mathematical prose, and of prose
written by a language model, into fifteen numbered rules and four rates. `<this skill>/modules/latex/scripts/proselint.py`
checks all of them:

```bash
python <this skill>/modules/latex/scripts/proselint.py paper.tex           # every hit with its line, then the rates
python <this skill>/modules/latex/scripts/proselint.py --stats paper.tex   # the rates only
```

A finished paper has **no hits and every rate under its limit**. A hit that is a false alarm (a quotation,
a term of art such as "robust statistics") gets a `% proselint: <reason>` comment on that line and stays.
Never satisfy the checker by swapping in a synonym of the flagged word: the rule is about the habit, and a
synonym keeps the habit. Rewrite the sentence so that it says something specific.

## Why these rules

Two kinds of fault make a paper hard to read and easy to distrust.

- **Mathematical prose faults** that every style guide for mathematicians lists: sentences that begin with
  a symbol, formulas that touch, logical symbols used as words, steps hidden behind "clearly". Knuth,
  Larrabee and Roberts (1989, section 1) and Halmos (1970) both give these rules; Higham (2020) collects
  them with many examples.
- **Padding and stock phrases.** Kobak et al. (2025) found that after the release of ChatGPT certain
  style words became far more frequent in biomedical abstracts than earlier trends predict, and Liang et
  al. (2024) estimated a rising share of LLM-modified sentences in papers on arXiv and in journals.
  Referees notice these words, and they read as text nobody thought about. The word list in
  `proselint.py` (rule L1) is our own selection of such words and phrases; neither paper publishes a list
  that we copied.
  L1 is a writing-quality rule: padded words say little, whoever wrote them. It is not a way to hide that AI
  helped. Use of AI tools is declared in the paper as the venue requires (`package_check.py` K9), whatever
  the prose looks like.

The numeric limits (40 words, 15 %, 3 per 1000 words) are this skill's editorial choices, set so that the
good papers we compared pass and padded drafts fail. They are not journal requirements.

## The rules

Each rule: what is flagged, why, and one Before → After.

### L1 stock-phrase: no padding phrases (limit 0)

Flagged: *delve, intricate, pivotal, crucial, vital, comprehensive, showcase, underscore, leverage, realm,
landscape, tapestry, paramount, noteworthy, plays a crucial role, it is worth noting, sheds light on, paves
the way, in conclusion, in summary, a wide range of, deeper understanding, ...* (full list in the script).

Why: each one replaces a specific statement with a generic one. "Plays a crucial role" never says what the
role is.

- Before: *Degree sums play a crucial role in extremal graph theory.*
- After: *Summing the degrees of the two ends of every edge gives the sum of the squared degrees, and this
  identity drives the proof of Mantel's theorem.*

### L2 hidden-gap: say why, not "clearly"

Flagged: *clearly, obviously, trivially, evidently, of course, needless to say, it is easy to see, one easily
checks, it is straightforward to verify.*

Why: the word tells the reader a step exists and withholds it. If the step is short, write it; if it is
routine, name the routine ("by induction on $n$", "expanding the square").

- Before: *Clearly, $e(G)\le n^2/4$.*
- After: *Dividing by $4e(G)/n$ gives $e(G)\le n^2/4$.*

### L3 symbol-start: never start a sentence with a symbol

Why: a capital letter marks the start of a sentence; a symbol hides it, and two sentences can run together.

- Before: *$G$ is triangle-free if no three vertices are pairwise adjacent.*
- After: *A graph $G$ is triangle-free if no three of its vertices are pairwise adjacent.*

### L4 touching-formulas: separate formulas by words

Flagged: two inline formulas separated only by a comma or a space.

- Before: *For $x\in V$, $d(x)\le n-1$.*
- After: *Every vertex $x$ has degree $d(x)\le n-1$.*

### L5 logic-in-prose: write the words, not $\forall$, $\exists$, $\Rightarrow$

Flagged: `\forall \exists \nexists \implies \iff \Rightarrow \Leftrightarrow \therefore \because` in running
text. Inside a displayed formula of logic they are fine.

- Before: *$\forall$ edge $xy$, $N(x)\cap N(y)=\emptyset$ $\Rightarrow$ the inequality holds.*
- After: *For every edge $xy$ the neighbourhoods $N(x)$ and $N(y)$ are disjoint, so $d(x)+d(y)\le n$.*

### L6 that-filler: drop "we have that"

Flagged: *we have that, we get that, we obtain that, it holds that, it follows that* (when a plain verb would do).

- Before: *We have that $\sum_v d(v)=2e$.*
- After: *Every edge has two ends, so $\sum_v d(v)=2e$.*

### L7 bare-this: "This" needs a noun

Flagged: a sentence that starts *This is / This shows / This implies / This gives / This means* with no noun
after "This".

- Before: *This shows that the bound is sharp.*
- After: *This construction shows that the bound is sharp.*

### L8 long-sentence: at most 40 words

A formula counts as one word. Why: past about 40 words the reader loses the subject before reaching the
verb's object (Gopen & Swan's reader expectations, `style.md`).

- Fix: split at the first "and", "which" or semicolon that starts a new claim.

### L9 intensifier: no *very, extremely, highly, significantly, quite, rather, indeed, truly*

Why: an intensifier asks the reader to feel more without telling them more. "Significantly" also means
something precise in statistics.

- Before: *The random graphs have significantly fewer edges than the bound.*
- After: *At $n=40$ the random graphs have $201$ to $221$ edges; the bound is $400$.*

### L10 self-praise: no *novel, elegant, remarkable, powerful, groundbreaking, unprecedented*

Why: the reader judges. A result is new if no reference contains it; say which references you checked.

- Before: *We present a novel and elegant proof of a very powerful result.*
- After: *We give the classical proof by double counting in three steps.*

### L11 informal: no contractions, *a lot of, huge, basically, actually, iff*

- Before: *It's our hope that ... a lot of readers*
- After: *We hope that ... many readers* (or delete the sentence).

### L12 same-opener: no three sentences in a row with the same first word

Why: "We ... We ... We ..." or "Moreover ... Moreover ..." reads as a list pretending to be a paragraph.
Either make it a real list or vary the structure: put the new information at the end of each sentence and
let the next sentence start from it (`style.md`).

### L13 uncited-known: "well known" needs a citation

Flagged: *it is well known that, it has been shown that, it is known that, classical result* with no `\cite`
in the same sentence. Why: what is well known to the author is often unknown to the reader, and the
referee will ask where.

### L14 future-self: present tense for the paper itself

Flagged: *we will show, will be proved, will be discussed*. The paper exists; it shows.

- Before: *In Section 3 we will prove the theorem.*
- After: *Section 3 proves the theorem.*

### L15 wordy: the short form

| Flagged | Write |
|---|---|
| in order to | to |
| due to the fact that | because |
| a number of | several, or the number |
| is able to / are able to / has the ability to | can |
| in the case that / where | if, when |
| for the purpose of | to, for |
| in spite of the fact that | although |
| it is possible that | may |
| the fact that | that, or rewrite |

## The rates

| Rate | Limit | Why |
|---|---|---|
| Sentences that open with a connective (*Moreover, Furthermore, Additionally, Thus, Hence, However, Also, Notably, ...*) | ≤ 15 % | A paragraph whose sentences follow from each other needs few signposts. A stack of "Moreover" is padding. |
| Em-dashes | ≤ 3 per 1000 words | Dashes interrupt the sentence; most can be a comma, a full stop or brackets. Heavy dash use is also a common marker of generated text. |
| "Note that" | ≤ 2 per 1000 words | If it matters, state it; "note that" adds nothing. |
| Stock phrases (L1) | 0 | See L1. |

## Rhythm

The checker sees one sentence at a time; a reader hears a paragraph. Beyond the rules:

- **Mean sentence length 14–24 words** in the body (`--stats` prints it). Below that the text sounds like
  notes; above it, like a legal document. Vary the length: a long sentence that sets up a construction,
  then a short one that states what it gives.
- **One claim per paragraph**, stated in its first sentence (`layout.md`); the rest of the paragraph
  supports it.
- **Each sentence starts from what the previous one ended with** (old → new, `style.md`). This, not
  "Moreover", is what makes prose flow.
- **Name objects the same way every time.** If it is a "triangle-free graph" in Section 1, it is not a
  "$K_3$-free graph" in Section 3 unless you say they are the same.
- **Concrete before abstract.** A number, an example or a picture in the first paragraph of a section
  (the Mantel sample opens with the complete bipartite graph before stating the theorem).

## Worked comparison

`extras/paper/examples/before-after/` holds the same short paper twice: a first draft as an unguided model writes it,
and the version that follows these rules. The numbers proselint reports for the two are in that folder's
README; the pages are shown in `gallery.md`.

## Sources

- P. R. Halmos, "How to write mathematics", L'Enseignement Mathématique 16 (1970), 123–152.
- D. E. Knuth, T. Larrabee and P. M. Roberts, *Mathematical Writing*, MAA Notes 14, Mathematical Association
  of America, 1989 (section 1, the list of rules from the course).
- N. J. Higham, *Handbook of Writing for the Mathematical Sciences*, 3rd ed., SIAM, 2020,
  doi:10.1137/1.9781611976106.
- G. D. Gopen and J. A. Swan, "The science of scientific writing", American Scientist 78 (1990), 550–558.
- D. Kobak, R. González-Márquez, E.-Á. Horvát and J. Lause, "Delving into LLM-assisted writing in
  biomedical publications through excess vocabulary", Science Advances (2025), doi:10.1126/sciadv.adt3813
  (arXiv:2406.07016).
- W. Liang et al., "Mapping the increasing use of LLMs in scientific papers", arXiv:2404.01268 (2024).
