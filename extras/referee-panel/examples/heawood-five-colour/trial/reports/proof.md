seat: proof
confidence: 5
rating:
summary: The paper gives Heawood's Kempe-chain proof that every planar graph is 5-colourable (T1) from a degree lemma (L1), the chain-swap lemma (L2) and a Jordan-curve separation lemma (L3). From this seat every proof holds; no fatal or major point. Three minor points: one step in L3 left to the reader, an undefined "cyclic order" with no drawing fixed in T1, and no references.
checked: Every claim in claims.json in dependency order (L1, L2, L3, then T1), every line of §1 (the opening paragraph and the proofs of Lemmas 1-3) and §2 (proof of Theorem 4). Checks: L1 degree-sum bound 2|E| <= 6|V|-12 < 6|V| for |V| >= 3, and the case |V| <= 2; L2 edges inside the chain, edges leaving it (the far vertex has a third colour, otherwise it would be in the chain) and edges away from it; L3 that the closed curve C = P + vv1 + vv3 is a cycle (v is not in G-v, so v is not on P), that v2 and v4 are not on C (colours 2 and 4 against 1 and 3), and that a v2-v4 path in G-v can meet C only at a vertex of P; T1 base case, that G-v is planar, the "missed colour" case, that a full set of five colours forces degree exactly 5 with distinct colours, and in both swap cases that the swap moves only v1 (resp. v2) among the neighbours of v and frees colour 1 (resp. 2).
not_checked: Nothing in scope left out. There is no code and no formal file in the submission; the figure was looked at only to compare it with Lemma 3.
aside: (presentation) The figure has an empty caption and fills v with the same red as v1, though v is uncoloured in G-v.

### F1
severity: minor
type: logic
claim: L3
location: §1, proof of Lemma 3, first sentence ("with v_2 on one side and v_4 on the other")
issue: The proof says v2 and v4 lie on opposite sides of C without the argument. It needs: (a) v2 and v4 are not on C, because C's vertices other than v have colours 1 or 3; (b) near v, the edges vv2 and vv4 leave v into the two different sectors cut out by vv1 and vv3, because the rotation at v is v1, v2, v3, v4, v5; (c) the edges vv2 and vv4 do not cross C, because the drawing is plane, so each endpoint lies on the side its edge enters. A careful reader can supply these steps, but this is the one place the proof uses the planarity hypothesis, and in an exposition for students it should be written out. The second sentence also uses, without saying so, that the v2-v4 path lies in G-v (it cannot pass through v) and that it meets C only at vertices.

### F2
severity: minor
type: statement
claim: L3, T1
location: §1, Lemma 3 statement ("in cyclic order"); §2, proof of Theorem 4, lines 3-4
issue: "Cyclic order" (the rotation of the edges at v in a fixed plane drawing) is never defined. Theorem 4 is about a planar graph, but its proof never fixes a plane drawing of G, and it needs one before "in cyclic order" means anything and before Lemma 3 (stated for a plane graph) can be applied. Fix: "Fix a plane drawing of G; G-v inherits it" at the start of the inductive step, and define cyclic order once in §1.

### F3
severity: minor
type: citation
claim: general
location: §1, opening paragraph; whole paper (no bibliography)
issue: The paper uses three results it does not prove and cites none of them: Euler's formula (and the derived bound |E| <= 3|V|-6 for simple planar graphs with |V| >= 3, which also holds for disconnected graphs; this is worth one sentence), the Jordan curve theorem, and Heawood 1890 itself, which the abstract names. Add a short reference list.
