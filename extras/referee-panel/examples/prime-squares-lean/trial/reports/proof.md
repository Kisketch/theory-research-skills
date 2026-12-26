seat: proof
confidence: 5
rating:
summary: The paper claims p^2 = 1 (mod 24) for every prime p>2 and 24 | p^2-q^2 for primes p,q>3. Lemma 1 and Corollary 4 hold, but Lemma 2 and Theorem 3 are false at p=3 (3^2 = 9 mod 24); both hold once the hypothesis is p>3.
checked: claims.json and notation.md; every proof in paper.tex in dependency order (Lemma 1, Lemma 2, Theorem 3, Corollary 4); tested each statement on small cases: p^2 mod 24 for all primes 3..59, and 24 | p^2-q^2 for all prime pairs 5..499.
not_checked: Squares.lean was read only to see which hypotheses the formal statements use; checking whether it compiles and what it proves is the formal seat's job.
aside: (formal seat) In Squares.lean, sq_mod_three is proved by `sorry`, so the paper's line that Lean checks prime_sq_mod24 "with no axioms beyond Mathlib's" looks false; also the Lean theorem assumes 3 < p, not the paper's p > 2.

## Previous findings

### F1
severity: fatal
type: statement
claim: L2 T1
location: Lemma 2 (statement and the first sentence of its proof), carried into Theorem 3 (statement and the step "by Lemma 2, 3 | p^2-1")
issue: Lemma 2 claims 3 does not divide p for every prime p>2, which fails at p=3; Theorem 3 inherits the same range and is false at p=3.
breaks: Theorem 3 (T1) is false as stated: p=3 is a counterexample. Lemma 2 (L2) is false at p=3, so the step in the proof of Theorem 3 that takes 3 | p^2-1 from Lemma 2 does not follow for p=3. Corollary 4 (C1) survives, since it only applies Theorem 3 to primes greater than 3.
propagates: T1 (headline) cites Lemma 2 for the factor 3, and its stated range p>2 is exactly the range where Lemma 2 fails.
evidence: Counterexample p=3: 3 is prime and 3>2; 3 | 3, which contradicts Lemma 2; 3^2-1 = 8 and 3 does not divide 8, which contradicts Lemma 2's last clause; 3^2 = 9 = 9 (mod 24), not 1, which contradicts Theorem 3. The proof's inference "a prime is divisible only by 1 and itself, hence 3 does not divide p" also needs p != 3, which the hypothesis p>2 does not give. I ran python3 over the primes 3..59: p^2 mod 24 is 9 for p=3 and 1 for every other prime in that range. For pairs of primes 5..499, 24 | p^2-q^2 holds in every case (consistent with C1).
repair: Change the hypothesis of Lemma 2 and Theorem 3 (and the abstract) to p>3, equivalently p prime and p not in {2,3}. Then 3 does not divide p because p is prime and p != 3, the rest of both proofs is valid, and Corollary 4 goes through unchanged. This is also the hypothesis (3 < p) the Lean statements already use.
confidence: 5
