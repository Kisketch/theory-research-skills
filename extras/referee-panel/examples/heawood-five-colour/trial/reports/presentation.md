seat: presentation
confidence: 4
rating: 2
summary: An exposition of Heawood's proof of the five colour theorem (T1) for Mathematics Magazine. The mathematics is standard and the soundness gate passed, but the paper does not yet read like an expository article of this venue: no introduction or history, the main definitions and two proofs are packed into one run-on paragraph, the key step (Lemma 3) is asserted without a picture or reason, and the only figure is unlabelled, uncaptioned and draws the chain crossing an edge.
checked: all of submission/paper.tex (abstract, §1 opening paragraph, Lemmas 1-3 with proofs, the TikZ figure, §2 Theorem 4 and its proof); claims.json; notation.md; verdict.json. Recomputed the figure's geometry from the TikZ source (positions of v, v_1..v_5 and the Bezier curve that `to[bend left=60]` draws from v_1 to v_3) with a short Python script, since LaTeX is not installed.
not_checked: The paper was not compiled (no LaTeX here), so rendered sizes, page breaks and whether the abstract placed in the preamble survives compilation are judged from the source and from the amsart conventions, not from a PDF. Correctness is not re-argued (gate passed).
aside: The novelty seat may want to weigh "Nothing here is new" against the venue: an expository article is expected to say what its exposition adds over textbook versions (e.g. Diestel, Wilson).

### F1
severity: presentation
type: presentation
claim: L3
location: §1, the figure after Lemma 3 (paper.tex lines 49-58)
issue: The only figure draws the (1,3)-chain as a single curved edge from v_1 to v_3 that crosses the edge v v_2, i.e. a non-plane picture exactly where the lemma is about planarity, and it omits what the lemma needs: the closed curve (v_1-path-v_3 plus vv_1, vv_3), v_2 and v_4 on opposite sides, and the blocked (2,4)-chain. Computation (positions from the source, TikZ bend semantics, control distance 0.3915 x chord): v at (0,0), v_2 at (1.902,0.618); the chain curve meets the ray v->v_2 at distance 1.585 from v (v_2 is at 2.0), so it cuts the drawn edge vv_2, and it passes 0.415 units (0.25 cm after scale=0.6) from v_2's centre, touching its node circle. The figure also has an empty `\caption{}`, no `\label`, is never referred to in the text, and is not centred. Change: redraw it as a two-panel figure keyed to the case split of Theorem 4: (a) the (1,3)-chain drawn as a dashed path through alternating 1/3 vertices that stays outside the wheel, with the region it closes off shaded and v_2 inside, v_4, v_5 outside; (b) a (2,4)-chain from v_2 stopped at the curve. Give it a caption that states what it shows, label it, and cite it in the proof of Lemma 3.

### F2
severity: presentation
type: presentation
location: §1, the figure (lines 51-53)
issue: The colours will not read in print: colours 1-4 are red!40, green!40, red!70!green!40 and green!70!red!40, two near-identical red-green mixtures whose greyscale values are almost equal and which are indistinguishable for red-green colour-blind readers; v is filled red although it is the vertex left uncoloured; labels are `\tiny` inside a picture scaled by 0.6, too small at print size. Change: label each neighbour with its colour number (v_k : k) instead of relying on fill, leave v unfilled, use one distinguishable pair (e.g. black/white or two greys) only for colours 1 and 3 versus 2 and 4, and use at least `\small` labels.

### F3
severity: presentation
type: presentation
claim: T1
location: start of the paper (abstract, then §1 "Notation and lemmas")
issue: There is no introduction. The main theorem first appears in §2 as "Theorem 4", after three lemmas whose purpose the reader has not been told; there is no history (Kempe's 1879 argument, Heawood's 1890 discovery of its flaw and his salvage of five colours, the link to the four colour theorem), which for an expository article in this venue is the point of the paper; and there is no overview saying that the whole proof is one idea, the Kempe-chain swap, with planarity used once, in Lemma 3. Change: add an introduction that states Theorem 4 in full on the first page, tells the Kempe/Heawood story in a few paragraphs, and gives a three-step proof outline (low degree vertex; swap a chain to free a colour; planarity forbids both chains at once), pointing to Lemma 3 as the key step.

### F4
severity: presentation
type: presentation
claim: L1, L2
location: §1, first paragraph (lines 14-23) and the proofs of Lemmas 1 and 2 (lines 28-37)
issue: The opening paragraph is one sentence that carries the definition of chains, the definition of the swap, the proof of Lemma 2, Euler's bound and the proof of Lemma 1, the role of the Jordan curve theorem, and (last) the definition of a plane graph; the proofs of Lemmas 1 and 2 then just say "See the paragraph above". A reader looking for the proof of either lemma has to dig it out of the middle of a definition. Change: keep only the definitions in the opening paragraph (graphs finite and simple, plane graph, (i,j)-chain, swap), and move each argument into the proof environment of its lemma.

### F5
severity: minor
type: presentation
claim: L1, L3
location: §1, line 20 (Euler's bound) and Lemma 3 (line 40, "in cyclic order")
issue: Two steps the stated readership (an undergraduate course) must reconstruct: |E| <= 3|V|-6 is said to follow from Euler's formula with no derivation (each face is bounded by at least three edges, so 2|E| >= 3F, combined with V-E+F=2 for a connected graph, and the disconnected case), and "neighbours in cyclic order" is never defined (the order in which the edges vv_k leave v in the drawing). Change: give the two-line derivation of the edge bound in the proof of Lemma 1, and define cyclic order where plane graphs are defined.

### F6
severity: minor
type: presentation
claim: L3
location: §1, proof of Lemma 3 (lines 44-46)
issue: The sentence "form a closed curve with v_2 on one side and v_4 on the other" is the one place planarity enters the whole proof, and it is asserted without reason. The reason is the cyclic order: the curve passes through v along vv_1 and vv_3, and the edges vv_2 and vv_4 leave v into different sides of it (vv_2 lies between vv_1 and vv_3 in the rotation, vv_4 does not). Change: add that sentence and refer to the figure of F1; also say explicitly that the curve is a simple closed curve (the path in the chain avoids v), so that the Jordan curve theorem applies.

### F7
severity: minor
type: citation
claim: general
location: whole paper (no bibliography); abstract (Heawood 1890); §1 (Euler's formula, Jordan curve theorem)
issue: The paper has no references at all. Heawood's 1890 paper is named in the abstract without a citation, Kempe 1879 is not mentioned though the method is his, and Euler's formula and the Jordan curve theorem are used without a source. Change: add a bibliography with at least P. J. Heawood, Map-colour theorem, Quart. J. Pure Appl. Math. 24 (1890); A. B. Kempe, On the geographical problem of the four colours, Amer. J. Math. 2 (1879); and a standard text for Euler's formula and the Jordan curve theorem (e.g. Diestel, Graph Theory), cited where each is used.

### F8
severity: presentation
type: presentation
location: §1, line 15 onward (notation chi_ij^(c)(x) and chi_ij^(c)[x<->])
issue: chi is the universal symbol for the chromatic number, so a colouring paper that uses it for a chain makes every reader stop; chi is further overloaded as chi_ij(x), chi_ij and plain chi, and the standard name "Kempe chain", under which readers know and search for this object, never appears. Change: call them Kempe chains, write K_ij(x) (or K_ij^c(x) when the colouring matters), and write the swapped colouring as c^{K} or c with a named operation, keeping one form throughout.

### F9
severity: presentation
type: presentation
claim: L2
location: §1, definition of chains and of the swap (lines 14-19)
issue: The two definitions the whole proof rests on come with no example. For a course readership a small worked example (a six- or seven-vertex graph, a proper colouring, one (1,3)-chain marked, and the colouring after the swap with the freed colour) shows at once why the swap stays proper and how it frees a colour at v. Change: add such an example with a small figure right after the definition, before Lemma 2.

### F10
severity: presentation
type: presentation
location: paper.tex lines 6-10 (abstract environment before \begin{document})
issue: The abstract is placed in the preamble. AMS classes expect it after \begin{document} and before \maketitle; in the preamble the typeset text may raise "Missing \begin{document}" or be lost (not compiled here, so unconfirmed). The paper also has no author or address block, which the venue requires. Change: move the abstract inside the document before \maketitle, add \author and \address, and compile to check.
