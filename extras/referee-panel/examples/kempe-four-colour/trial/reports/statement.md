seat: statement
confidence: 5
rating:
summary: The headline statement T1 (every planar graph is 4-colourable) is true as stated (it is the Four Colour Theorem), and L1-L3 are true up to a trivial edge case; but the degree-5 step of the proof of T1 fails on an explicit 18-vertex planar triangulation, so the paper does not prove T1.
checked: Statements of L1, L2, L3, T1, the abstract and §3 Remarks, tested on small and degenerate cases (null graph, n<=2, i=j and consecutive i,j in L3, degree<=3, non-triangulated neighbourhoods). Then the degree-4 and degree-5 cases of the proof of T1: implemented the degree-5 procedure exactly as written (chains P, Q, K_2, K_5 taken in the colouring c of G-v, then both swaps) in a stdlib Python script, ran it on random planar triangulations (stacked triangulations plus random edge flips, 9-22 vertices) with random proper 4-colourings of G-v, and verified the counterexample it found by a separate check script (embedding validity, Euler's formula, properness of c, existence of P and Q, the chains, the result of the swaps in both orders).
not_checked: The novelty of the result (it is the novelty seat's job; see aside). Any formal or code artefact: the submission is a single paper.tex with none.
aside: novelty seat: the argument is Kempe's 1879 proof, whose degree-5 gap was found by Heawood (1890); the known proofs of the theorem (Appel-Haken 1976/77, Robertson-Sanders-Seymour-Thomas 1997) need computer-checked reducible configurations.

### F1
severity: fatal
type: logic
claim: T1
location: §2, proof of Theorem 4, case "Degree 5", the sentence "Swap colours 2 and 4 on K_2 and colours 2 and 3 on K_5 ... by Lemma 2 each swap keeps the colouring proper"
issue: Lemma 2 applies to a chain of the current colouring; after the swap on K_2, the set K_5 (a (2,3)-chain of the old colouring c) is no longer a (2,3)-chain, because vertices of K_2 that had colour 4 now have colour 2 and can be adjacent to colour-3 vertices of K_5. The second swap can then create a monochromatic edge of colour 2. (K_2 and K_5 can also share colour-2 vertices, so "swap on both" is not even well defined.)
breaks: If this is true, then Theorem 4 (T1) is unproved: the degree-5 case does not follow, the induction fails, and the §3 Remark that the proof gives a polynomial-time colouring algorithm is unsupported. Lemmas 1-3 are not at fault; the failing inference is the double use of Lemma 2.
evidence: Counterexample (computed, every value below). G is the plane triangulation on vertices 0..17 with oriented faces
  (0,4,16)(0,5,6)(0,6,9)(1,5,12)(1,12,17)(2,10,12)(3,12,16)(3,14,17)(4,0,9)(5,0,15)(5,1,6)(5,15,12)(6,1,9)(7,8,17)(7,16,9)(8,7,9)(8,9,17)(9,1,17)(10,2,15)(10,13,12)(11,13,15)(11,15,16)(12,3,17)(12,11,16)(13,10,15)(13,11,12)(14,3,16)(14,16,17)(15,0,16)(15,2,12)(16,4,9)(16,7,17);
  every directed edge occurs in exactly one face and its reverse in another, V=18, E=48, F=32, V-E+F=2, so this is a valid spherical embedding of a planar graph.
  v=5 has degree 5, neighbours in cyclic order v_1..v_5 = 12,1,6,0,15.
  Colouring c of G-v, in the paper's labels: 0:4, 1:2, 2:3, 3:2, 4:2, 6:3, 7:2, 8:3, 9:1, 10:4, 11:4, 12:1, 13:3, 14:1, 15:2, 16:3, 17:4. It is proper on G-v, and the neighbours get 1,2,3,4,2 exactly as in the paper.
  The (1,3)-chain of v_1 contains v_3 (so P exists) and the (1,4)-chain of v_1 contains v_4 (so Q exists): we are in the paper's last sub-case.
  K_2 = (2,4)-chain of v_2 = {1,3,7,17}; it contains neither v_4 nor v_5, as the paper says. K_5 = (2,3)-chain of v_5 = {2,3,4,7,8,13,15,16}; it contains neither v_3 nor v_2, as the paper says. K_2 and K_5 share 3 and 7.
  After swapping 2<->4 on K_2, vertex 17 changes from 4 to 2. Vertices 8 and 16 lie in K_5 with colour 3 and are adjacent to 17 (edges 17-8 and 17-16 are in faces (8,9,17) and (14,16,17)). The swap 2<->3 on K_5 turns 8 and 16 into colour 2. Result: neighbours of v get 1,4,3,4,3 (colour 2 is "free"), but edges 8-17 and 16-17 are both coloured 2, so the colouring of G-v is not proper. Doing the two swaps in the other order gives the same two monochromatic edges.
  Commands (scripts in /tmp/stmt-work): python3 -I kempe.py 1 (random search, found at trial 1619, n=18) and python3 -I verify.py (prints: "c proper on G-v: True", "v3 in (1,4)-chain of v1 [paper (1,3)]: True", "v4 in (1,2)-chain of v1 [paper (1,4)]: True", "K2 & K5 = [3, 7]", "K2 then K5 : proper = False  monochromatic edges: [((8, 17), 3), ((16, 17), 3)]"; actual colours 1,3,4,2 are the paper's 1,2,3,4).
repair: None known that keeps the proof short. Swapping one chain and recomputing chains afterwards is the obvious local fix and is exactly what Kempe's argument cannot control (Heawood 1890). Every known proof of T1 replaces this step by an unavoidable set of reducible configurations checked by computer (Appel-Haken; Robertson-Sanders-Seymour-Thomas). The same argument does correctly prove the Five Colour Theorem (with a fifth colour the degree-5 case needs one swap), which is the strongest statement this proof supports.
confidence: 5

### F2
severity: minor
type: statement
claim: L1
location: §1, Lemma 1
issue: As written, Lemma 1 is false for the null graph (no vertices, so no vertex of degree at most 5), which "all graphs are finite" does not exclude. Harmless here, because the induction for Theorem 4 only applies it to graphs with at least five vertices; state "every non-empty planar graph".

### F3
severity: minor
type: logic
claim: T1
location: §2, proof of Theorem 4, case "Degree 5", "say the neighbours in cyclic order are v_1,...,v_5 with colours 1,2,3,4,2"
issue: The normalisation assumes the repeated colour sits on two non-consecutive neighbours. That holds when G is a triangulation (consecutive neighbours are then adjacent), but G is an arbitrary planar graph and nothing triangulates it first, so the pattern 1,2,2,3,4 (repeat on consecutive neighbours) is not covered. That case is fine: if a (1,3)-chain joins the 1- and 3-coloured neighbours, Lemma 3 separates the two 2-coloured neighbours from the 4-coloured one, and swapping the (2,4)-chain of the 4-coloured neighbour frees colour 4. Say "we may add edges to make G a triangulation" or treat the case.
