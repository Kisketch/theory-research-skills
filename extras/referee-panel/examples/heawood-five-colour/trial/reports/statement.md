seat: statement
confidence: 5
rating:
summary: The paper claims the five colour theorem (Theorem 4) with Heawood's Kempe-chain proof, and the abstract promises nothing beyond it. From this seat every statement holds: I found no counterexample to L1–L3 or T1. The only problems are three edge cases or tacit conventions that the wording does not exclude.
checked: All four claims (L1, L2, L3, T1), the definitions in §1, and whether the abstract matches the theorem. Small cases: |V| = 0, 1, 2, 3–5; c(x) outside {i,j}; v with more than five neighbours in Lemma 3; neighbours out of cyclic order. I wrote /tmp/statement-seat/check5.py, which runs the proof of Theorem 4 step by step on random plane graphs. The graphs are stacked triangulations, some with edge flips and some with random edges deleted, n = 6..60, 3000 graphs per seed. It picks a degree-5 vertex whenever one exists, so the chain cases actually run. It asserts Lemma 3's implication at every use and checks that the final colouring is proper. Command `python3 -I check5.py 1` (likewise seeds 2 and 3) printed `graphs 3000 {'case_free': 80120, 'case_13': 2493, 'case_24': 1329, 'lemma3_viol': 0}`. Seeds 2 and 3 gave the same picture (2485/1338 and 2504/1315 chain cases), with 0 violations and every colouring proper. Control run: check5_scrambled.py is the same script with v_3 and v_4 swapped, so the neighbours are out of cyclic order. It fails with `AssertionError: improper`. So the test does detect a broken Lemma 3, and the cyclic-order hypothesis really matters.
not_checked: I did not prove the Jordan-curve step of Lemma 3 from first principles. I checked the argument (the curve v–v_1–path–v_3–v separates the edges vv_2 and vv_4 at v; a plane v_2–v_4 path in G−v can meet the curve only at a vertex of colour 1 or 3) and the computation above. I did not check how it is drawn, the figure, or whether the citations are complete (other seats).
aside: The paper has no bibliography at all: Heawood (1890), Kempe (1879), Euler's formula and the Jordan curve theorem are all used or named without a reference. The empty figure caption is for the presentation seat.

### F1
severity: minor
type: statement
claim: L1
location: §1, Lemma 1 and its proof ("for |V| ≤ 2 every degree is at most 1")
issue: Lemma 1 is false for the null graph (|V| = 0), which has no vertex at all. Nothing in "All graphs are finite and simple" excludes it, and the proof covers |V| ≤ 2 as if every such graph had a vertex. Theorem 4 is unaffected, since Lemma 1 is applied only for |V| ≥ 6. Fix: state "every non-empty planar graph" or say that graphs have at least one vertex.
confidence: 5

### F2
severity: minor
type: statement
claim: L2
location: §1, definition of chi_ij^(c)(x) and Lemma 2
issue: chi_ij^(c)(x) is "the component containing x of the subgraph induced by colours i and j". It exists only when c(x) ∈ {i, j}, but neither the definition nor Lemma 2 requires this, so for c(x) ∉ {i, j} Lemma 2 speaks of an undefined object. Every use in Theorem 4 has c(x) ∈ {i, j} (x = v_1 with (i,j) = (1,3), and x = v_2 with (i,j) = (2,4)). Add "with c(x) ∈ {i, j}" to the definition.
confidence: 5

### F3
severity: minor
type: logic
claim: T1
location: §2, proof of Theorem 4 ("in cyclic order"; the appeal to Lemma 3)
issue: Theorem 4 is about planar graphs, but the proof uses "cyclic order" and Lemma 3, which is stated for a plane graph. A drawing of G has to be fixed, with G−v drawn as the restriction of that drawing, for "cyclic order" and Lemma 3 to make sense. The proof says neither; one sentence ("fix a plane drawing of G; G−v inherits it") closes this. I also checked that Lemma 3 stays true when v has other neighbours besides v_1..v_5, provided the cyclic order is the one these five have around v. The proof only uses degree exactly 5, so this is harmless.
confidence: 5
