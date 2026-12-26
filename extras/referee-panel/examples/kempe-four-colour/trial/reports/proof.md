seat: proof
confidence: 5
rating:
summary: The paper claims a short Kempe-chain proof that every planar graph is 4-colourable (T1). Lemmas L1-L3 hold, and so does the degree-4 case, but the degree-5 case swaps two Kempe chains at once and the result can be an improper colouring (an explicit 11-vertex counterexample is below). The proof of T1 therefore fails, and no local repair is known.
checked: claims.json and notation.md; every proof in paper.tex in dependency order (L1, L2, L3, then T1: base case, the at-most-three-colours case, degree 4, degree 5). For the degree-5 step I wrote and ran a search over random planar triangulations (/tmp/proofseat/kempe_search.py, /tmp/proofseat/kempe_search2.py) and a separate standalone check of the counterexample it found (/tmp/proofseat/verify_cex.py, output quoted in F1). I hand-checked the case with two cyclically consecutive neighbours of the same colour (F2).
not_checked: Nothing in the submission was left unread (one .tex file, no code or formal files). I did not check the algorithmic claim in §3 Remarks: it is not in claims.json, and it falls with F1 anyway.
aside: novelty: the degree-5 argument is Kempe's 1879 argument; Heawood (1890) showed it fails, and the theorem is known only through computer-assisted proofs (Appel-Haken 1976; Robertson-Sanders-Seymour-Thomas 1997). The statement seat may also want to look at the §3 claim of "a polynomial-time colouring algorithm", which rests on this same step.

## Previous findings

### F1
severity: fatal
type: logic
claim: T1
location: §2, proof of Theorem 4, degree-5 case, the sentence "Swap colours 2 and 4 on K_2 and colours 2 and 3 on K_5 ... by Lemma 2 each swap keeps the colouring proper" (paper.tex lines 69-71)
issue: Lemma 2 makes one swap safe, on a chain of the current colouring. After the first swap, K_5 is no longer a (2,3)-chain of the colouring being changed, so Lemma 2 says nothing about the second swap. The two swaps together can create a monochromatic edge: a colour-4 vertex of K_2 and a colour-3 vertex of K_5 that are adjacent both become 2. If the second chain is instead recomputed after the first swap, it can contain v_3, and then colour 2 is not freed.
breaks: Theorem 4 (T1) is unproved. The degree-5 case does not follow: the inference "each swap is proper by Lemma 2, hence both swaps together are proper" is invalid, and an explicit configuration where all the case's hypotheses hold yields a monochromatic edge.
evidence: A counterexample, checked by /tmp/proofseat/verify_cex.py (run with python3 -I). G is a plane triangulation with 11 vertices v, v1..v5, a, b, c, d, e and 27 edges:
  v-v1 v-v2 v-v3 v-v4 v-v5, v1-v2 v2-v3 v3-v4 v4-v5 v5-v1, a-c a-d a-e, b-d b-e b-v1 b-v4 b-v5, c-d c-e c-v3, d-e d-v3 d-v4, e-v1 e-v2 e-v3.
  Faces (18, each edge in exactly two with opposite orientation, V-E+F = 11-27+18 = 2, every vertex rotation a single cycle, so this is a genus-0 embedding): (a,c,e) (a,d,c) (a,e,d) (b,d,e) (b,v1,v5) (b,v5,v4) (b,e,v1) (b,v4,d) (v,v3,v4) (v,v1,v2) (v,v5,v1) (v,v2,v3) (v,v4,v5) (c,v3,e) (c,d,v3) (v3,d,v4) (v3,v2,e) (v1,e,v2).
  The neighbours of v in cyclic order are v1, v2, v3, v4, v5 (deg v = 5). The proper 4-colouring c of G-v is a=3 b=3 c=2 d=1 e=4 v1=1 v2=2 v3=3 v4=4 v5=2. So the neighbours have colours 1,2,3,4,2, exactly as in the paper.
  The (1,3)-chain of v1 is P = {a,b,d,v1,v3}, which contains v3. The (1,4)-chain of v1 is Q = {d,e,v1,v4}, which contains v4. So this is the case the paper must handle ("assume a (1,3)-chain P joins v1 and v3, and a (1,4)-chain Q joins v1 and v4").
  K_2 = (2,4)-chain of v2 = {c,e,v2}. K_5 = (2,3)-chain of v5 = {b,v5}. These match the paper's claims: K_2 does not contain v4 or v5, and K_5 does not contain v3.
  Script output: "after both swaps: a=3 b=2 c=4 d=1 e=2 v1=1 v2=4 v3=3 v4=4 v5=3 / monochromatic edges after both swaps: [('b', 'e')] colours: [2, 2]". The edge b-e exists (b in K_5 had colour 3, e in K_2 had colour 4), so the colouring the proof produces is not proper, and v cannot be given colour 2.
  The same output covers the other readings: "(2,3)-chain of v5 after the K2 swap: ['a','b','e','v3','v5'] contains v3: True" and "(2,4)-chain of v2 after the K5 swap: ['b','c','e','v2','v4'] contains v4: True". If either chain is recomputed after the other swap, the second swap recolours v3 (or v4) to 2, so colour 2 is not freed.
  (This is the known gap in Kempe's 1879 argument, found by Heawood in 1890. Here G is 4-colourable, as the theorem says. What fails is the proof's recolouring step, not the statement.)
repair: None known that keeps the argument local. Kempe's one-vertex reduction cannot settle the degree-5 case. Every known proof of T1 replaces it with an unavoidable set of reducible configurations checked by computer (Appel-Haken 1976; Robertson-Sanders-Seymour-Thomas 1997). The argument as written proves the five-colour theorem (Heawood): with five colours the degree-5 case needs only one swap.
confidence: 5

### F2
severity: minor
type: logic
claim: T1
location: §2, proof of Theorem 4, degree-5 case, "say the neighbours in cyclic order are v_1,...,v_5 with colours 1,2,3,4,2" (paper.tex lines 63-64)
issue: This is not a relabelling of every case. G is not assumed triangulated, so the repeated colour can sit on two consecutive neighbours (cyclic colours 2,2,1,3,4; for example, G = K_{1,5} with its leaves coloured that way). The missing case closes with a single swap: call the neighbours w1..w5 with colours 2,2,1,3,4. If w3 and w5 are in different (1,4)-chains, swapping the chain of w3 frees colour 1. Otherwise, Lemma 3 applied to the (1,4)-chain joining w3 and w5 shows that the (2,3)-chain of w4 contains neither w1 nor w2, and swapping it frees colour 3. Either write this case out, or triangulate G first, since a colouring of a planar supergraph on the same vertices colours G.
