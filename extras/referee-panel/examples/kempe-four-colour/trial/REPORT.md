# 审稿报告

**结论：** 0 分，打回重做　**得分：** 0/100　**是否达到顶刊顶会标准：** 未评

不成立的结论：T1

## 评分卡

| 层级 | 状态 |
|---|---|
| soundness | 1 fatal, 0 major, 0 disputed |
| design | 已跳过：理论先不成立，排版和图稿此时不值得审。 |

## 按刊会评审表: Top mathematics journal (`math-top`)

- Recommendation: Reject
- Criteria: referee-panel/references/venues.md, section `math-top`

## 致命问题（理论不成立）

### proof-F1: Lemma 2 makes one swap safe, on a chain of the current colouring. After the first swap, K_5 is no longer a (2,3)-chain of the colouring being changed, so Lemma 2 says nothing about the second swap. The two swaps together can create a monochromatic edge: a colour-4 vertex of K_2 and a colour-3 vertex of K_5 that are adjacent both become 2. If the second chain is instead recomputed after the first swap, it can contain v_3, and then colour 2 is not freed.

- **位置：** §2, proof of Theorem 4, degree-5 case, the sentence "Swap colours 2 and 4 on K_2 and colours 2 and 3 on K_5 ... by Lemma 2 each swap keeps the colouring proper" (paper.tex lines 69-71)；T1 (theorem Theorem 4)
- **若属实，什么不成立：** Theorem 4 (T1) is unproved. The degree-5 case does not follow: the inference "each swap is proper by Lemma 2, hence both swaps together are proper" is invalid, and an explicit configuration where all the case's hypotheses hold yields a monochromatic edge.
- **证据：** A counterexample, checked by /tmp/proofseat/verify_cex.py (run with python3 -I). G is a plane triangulation with 11 vertices v, v1..v5, a, b, c, d, e and 27 edges:
  v-v1 v-v2 v-v3 v-v4 v-v5, v1-v2 v2-v3 v3-v4 v4-v5 v5-v1, a-c a-d a-e, b-d b-e b-v1 b-v4 b-v5, c-d c-e c-v3, d-e d-v3 d-v4, e-v1 e-v2 e-v3.
  Faces (18, each edge in exactly two with opposite orientation, V-E+F = 11-27+18 = 2, every vertex rotation a single cycle, so this is a genus-0 embedding): (a,c,e) (a,d,c) (a,e,d) (b,d,e) (b,v1,v5) (b,v5,v4) (b,e,v1) (b,v4,d) (v,v3,v4) (v,v1,v2) (v,v5,v1) (v,v2,v3) (v,v4,v5) (c,v3,e) (c,d,v3) (v3,d,v4) (v3,v2,e) (v1,e,v2).
  The neighbours of v in cyclic order are v1, v2, v3, v4, v5 (deg v = 5). The proper 4-colouring c of G-v is a=3 b=3 c=2 d=1 e=4 v1=1 v2=2 v3=3 v4=4 v5=2. So the neighbours have colours 1,2,3,4,2, exactly as in the paper.
  The (1,3)-chain of v1 is P = {a,b,d,v1,v3}, which contains v3. The (1,4)-chain of v1 is Q = {d,e,v1,v4}, which contains v4. So this is the case the paper must handle ("assume a (1,3)-chain P joins v1 and v3, and a (1,4)-chain Q joins v1 and v4").
  K_2 = (2,4)-chain of v2 = {c,e,v2}. K_5 = (2,3)-chain of v5 = {b,v5}. These match the paper's claims: K_2 does not contain v4 or v5, and K_5 does not contain v3.
  Script output: "after both swaps: a=3 b=2 c=4 d=1 e=2 v1=1 v2=4 v3=3 v4=4 v5=3 / monochromatic edges after both swaps: [('b', 'e')] colours: [2, 2]". The edge b-e exists (b in K_5 had colour 3, e in K_2 had colour 4), so the colouring the proof produces is not proper, and v cannot be given colour 2.
  The same output covers the other readings: "(2,3)-chain of v5 after the K2 swap: ['a','b','e','v3','v5'] contains v3: True" and "(2,4)-chain of v2 after the K5 swap: ['b','c','e','v2','v4'] contains v4: True". If either chain is recomputed after the other swap, the second swap recolours v3 (or v4) to 2, so colour 2 is not freed.
  (This is the known gap in Kempe's 1879 argument, found by Heawood in 1890. Here G is 4-colourable, as the theorem says. What fails is the proof's recolouring step, not the statement.)
- **怎么修：** None known that keeps the argument local. Kempe's one-vertex reduction cannot settle the degree-5 case. Every known proof of T1 replaces it with an unavoidable set of reducible configurations checked by computer (Appel-Haken 1976; Robertson-Sanders-Seymour-Thomas 1997). The argument as written proves the five-colour theorem (Heawood): with five colours the degree-5 case needs only one swap.
- **发现：** proof + statement；**复核：** verifier confirmed; the submission does not answer it

## 重大问题（必须修，修好前不能投）

无

## 有争议的问题（审稿人之间没有定论，请你判断）

无

## 次要问题（不影响结论成立）

- proof-F2 (§2, proof of Theorem 4, degree-5 case, "say the neighbours in cyclic order are v_1,...,v_5 with colours 1,2,3,4,2" (paper.tex lines 63-64)): This is not a relabelling of every case. G is not assumed triangulated, so the repeated colour can sit on two consecutive neighbours (cyclic colours 2,2,1,3,4; for example, G = K_{1,5} with its leaves coloured that way). The missing case closes with a single swap: call the neighbours w1..w5 with colours 2,2,1,3,4. If w3 and w5 are in different (1,4)-chains, swapping the chain of w3 frees colour 1. Otherwise, Lemma 3 applied to the (1,4)-chain joining w3 and w5 shows that the (2,3)-chain of w4 contains neither w1 nor w2, and swapping it frees colour 3. Either write this case out, or triangulate G first, since a colouring of a planar supergraph on the same vertices colours G.
- statement-F2 (§1, Lemma 1): As written, Lemma 1 is false for the null graph (no vertices, so no vertex of degree at most 5), which "all graphs are finite" does not exclude. Harmless here, because the induction for Theorem 4 only applies it to graphs with at least five vertices; state "every non-empty planar graph".
- statement-F3 (§2, proof of Theorem 4, case "Degree 5", "say the neighbours in cyclic order are v_1,...,v_5 with colours 1,2,3,4,2"): The normalisation assumes the repeated colour sits on two non-consecutive neighbours. That holds when G is a triangulation (consecutive neighbours are then adjacent), but G is an arbitrary planar graph and nothing triangulates it first, so the pattern 1,2,2,3,4 (repeat on consecutive neighbours) is not covered. That case is fine: if a (1,3)-chain joins the 1- and 3-coloured neighbours, Lemma 3 separates the two 2-coloured neighbours from the 4-coloured one, and swapping the (2,4)-chain of the 4-coloured neighbour frees colour 4. Say "we may add edges to make G a triangulation" or treat the case.

## 设计与表达（理论通过后才审）

已跳过：理论先不成立，排版和图稿此时不值得审。

## 被复核推翻的意见（列出以示透明，无需处理）

无

## 审查范围与没查的部分

- **proof** (confidence 5/5): checked claims.json and notation.md; every proof in paper.tex in dependency order (L1, L2, L3, then T1: base case, the at-most-three-colours case, degree 4, degree 5). For the degree-5 step I wrote and ran a search over random planar triangulations (/tmp/proofseat/kempe_search.py, /tmp/proofseat/kempe_search2.py) and a separate standalone check of the counterexample it found (/tmp/proofseat/verify_cex.py, output quoted in F1). I hand-checked the case with two cyclically consecutive neighbours of the same colour (F2).; not checked: Nothing in the submission was left unread (one .tex file, no code or formal files). I did not check the algorithmic claim in §3 Remarks: it is not in claims.json, and it falls with F1 anyway.
- **statement** (confidence 5/5): checked Statements of L1, L2, L3, T1, the abstract and §3 Remarks, tested on small and degenerate cases (null graph, n<=2, i=j and consecutive i,j in L3, degree<=3, non-triangulated neighbourhoods). Then the degree-4 and degree-5 cases of the proof of T1: implemented the degree-5 procedure exactly as written (chains P, Q, K_2, K_5 taken in the colouring c of G-v, then both swaps) in a stdlib Python script, ran it on random planar triangulations (stacked triangulations plus random edge flips, 9-22 vertices) with random proper 4-colourings of G-v, and verified the counterexample it found by a separate check script (embedding validity, Euler's formula, properness of c, existence of P and Q, the chains, the result of the swaps in both orders).; not checked: The novelty of the result (it is the novelty seat's job; see aside). Any formal or code artefact: the submission is a single paper.tex with none.

## 修改路线（按先后）

1. proof-F1: None known that keeps the argument local. Kempe's one-vertex reduction cannot settle the degree-5 case. Every known proof of T1 replaces it with an unavoidable set of reducible configurations checked by computer (Appel-Haken 1976; Robertson-Sanders-Seymour-Thomas 1997). The argument as written proves the five-colour theorem (Heawood): with five colours the degree-5 case needs only one swap.
