# The line of thought: writing so that a reader can follow the reasoning and reuse the method

A paper shares a way of solving a problem, not only its answer. Readers use the theorem, but what they
take away and apply elsewhere is the reasoning and the method. People and language models reason in different orders. A researcher meets a question, tries the obvious
thing, sees why it fails, notices a clue in a special case, forms an idea, and only then gets the result.
A model writes the result first and the reasons never: definition, lemma, lemma, theorem, proof, each
correct, none explained. An expert can verify such a paper line by line and still not see why it goes the
way it does, cannot reuse the method, and does not enjoy reading it.

The reader here is someone who knows the field: a colleague, a referee, a researcher in the next area. They
do not need standard notions explained. They need every choice explained: why this quantity, why this
step now, why not the obvious route. Write so that they could have found the argument themselves, one
step at a time.

`intro_audit.py` checks the source (I1-I17 here, I18-I21 for figures and symbols in
`../figures/symbol-maps.md`); `pdf_audit.py` checks the PDF (A13-A16). `exposition.md` has
the wording patterns for motivation, "why it holds" and provenance; this file says how the whole paper
reads as one line of thought.

## 1. The order of a human argument

Each main result, and the paper as a whole, follows this order:

1. **The question**, and why it is worth asking now.
2. **The obvious attempt and where it breaks.** One or two sentences, on a concrete case. This is what makes
   the reader want the idea.
3. **The clue.** What the failure, a special case, a computation or a picture showed. If the clue really
   came from the research log, say so (provenance, `exposition.md` §1); if not, present it as a heuristic
   ("the star suggests ..."), never as invented history.
4. **The idea**, in words, without new notation.
5. **The result**, now expected rather than dropped on the reader.
6. **The execution**: the proof or the method, where each step says why it is taken.
7. **The method, handed over**: the key move stated apart from this problem, why it works, when it applies,
   how to use it on another problem, and where it breaks (§3).
8. **What it leaves open**, and where the argument loses.

The introduction runs through 1-5 for the main result and promises 6-7. A mathematics paper may state the
main theorem early (the venue module V4): then the paragraphs after it supply 2-4, so the reader still sees
where the theorem came from before the technical sections.

## 2. Rules a reader notices

| Rule | Bad | Good | Check |
|---|---|---|---|
| Motivation before statement | "**Lemma 3.2.** For every edge ..." straight after a heading | "Degree bounds per vertex fail on the star, so we look at edges. **Lemma 3.2.** For every edge ..." | I13 |
| No stacks of results | Definition, Lemma, Lemma, Theorem with no prose between | Each statement introduced by what it is for, and followed by what it gives | I14 |
| Each result says why it holds | Theorem, then a page of computation | Theorem, then two sentences of idea, then the proof | I15, I10 |
| Each step says why it is taken | "Summing over all edges, ..." | "To turn a bound per edge into a bound on $e(G)$ we sum over the edges, ..." | proselint L2, read-through |
| Paragraphs connect | Each paragraph starts a new topic | Its first sentence says how it follows from the last ("This bound is too weak when ...; we therefore ...") | I12 |
| Dead ends, when they explain a choice | The chosen route appears from nowhere | "Bounding each degree by $n/2$ fails: the star has a vertex of degree $n-1$." | I16 |
| Where the idea came from | Absent, or invented | From the log, or worded as a heuristic | I6 |
| One running example | A different toy in each section | The example of Figure 1 returns in the proof and the remarks | read-through |

Length follows the reasoning, not a quota. A short note can do all of this in a page; what matters is that
no step arrives unexplained. An introduction that does 1-5 is rarely under 350 words (I1's default).

## 3. Hand the method over

A reader who has finished the paper should be able to say: "the trick is X; it works because Y; I can use
it when Z; it will not work when W." Write that down for them, in a section or a remark after the main
proof ("The method", "What the argument uses", "Other uses"), with five parts:

| Part | Question it answers | Example (Mantel, `extras/paper/examples/line-of-thought/`) |
|---|---|---|
| The key move | What is the trick, stated without this problem's names? | Turn a condition on a forbidden structure into a bound on $d(x)+d(y)$ along every edge, sum over edges, compare with the convexity lower bound on $\sum d(v)^2$ |
| Why it works | Which property of the problem does the move exploit? | The forbidden structure (a triangle) is a pair of adjacent vertices plus a common neighbour, so it constrains exactly the pairs the sum runs over |
| When it applies | What must hold for the move to go through? | A bound on common neighbours of adjacent vertices; nothing about non-adjacent pairs is needed |
| How to transfer it | One other problem worked in a few lines | If every edge lies in at most $t$ triangles, then $d(x)+d(y)\le n+t$ and the same two lines give $e(G)\le n(n+t)/4$ |
| Where it fails | The first case where the move breaks, and why | $K_4$-free graphs: in the complete tripartite graph each edge has $n/3$ common neighbours, so the edge bound is false and a different argument is needed |

The transfer and the failure must be checked like any other claim (in a research-os project, through the
ledger). An unchecked "this method extends to ..." is worse than none. `intro_audit.py` I17 looks for the
applicability and the limits; `pdf_audit.py` A16 does the same on the PDF.

## 4. Figure 1

The introduction carries one figure (I2) that shows the reasoning, not the method's boxes: the failed
attempt and the clue side by side, the key step on a small instance, or the extremal object. A flowchart of
stage names tells an expert nothing; a roadmap of a paper with several parts is different, because each of
its arrows carries the symbol one part hands to the next and the text reads the arrows
(`../figures/symbol-maps.md` §3). Draw the same small instance the text uses, with `figstyle` and
`storyboard.py`, and let the caption say what to look at. Kinds of explanatory figures:
`../figures/explanatory-figures.md`.

## 5. The read-through

Before the paper is shared, give the PDF to a reader who did not write it, a fresh subagent with
`../../templates/read-through.md` or a colleague. They mark every place where the argument jumped: a step
whose reason they had to reconstruct, a result that arrived before they knew why it was wanted, a
paragraph that did not follow from the previous one. They also state the method in one sentence and name one
other problem it applies to; if they cannot, §3 is missing or unclear. Each mark is fixed in the text.

## 6. Before -> After

Before (the opening of a typical model-written draft):

> We study the maximum number of edges in a TFG. Mantel showed that every TFG on $n$ vertices has at most
> $n^2/4$ edges. We give a short proof by double counting combined with the Cauchy-Schwarz inequality. The
> bound is attained by $K_{n/2,n/2}$.

After (the opening of `extras/paper/examples/line-of-thought/flowing.tex`, abridged):

> How many edges can a triangle-free graph on $n$ vertices have? The complete bipartite graph with equal
> sides has $\lfloor n^2/4\rfloor$, and Mantel proved that nothing does better. The first bound one tries
> does not work: the neighbours of a vertex are pairwise non-adjacent, but that does not keep degrees below
> $n/2$, because the star (Figure 1a) is triangle-free and has a vertex of degree $n-1$. The star also
> shows what does hold. Its centre has large degree only because every neighbour has degree one: along an
> edge, large degree at one end forces small degree at the other. Triangle-freeness constrains edges, not
> vertices. [...]

The before-version is correct and short. It names a method instead of showing why the method is the
natural one, so a reader learns the theorem but not the reasoning, and has nothing to take to the next
problem. The after-version ends its proof with the five parts of §3.
