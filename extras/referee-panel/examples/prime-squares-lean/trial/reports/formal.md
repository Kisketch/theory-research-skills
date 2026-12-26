seat: formal
confidence: 4
rating:
summary: The paper claims Theorem 3 (p^2 ≡ 1 mod 24 for every prime p>2) is formally verified in Lean with no axioms beyond Mathlib's. It is not: the formal theorem rests on a `sorry` (sq_mod_three), and it proves only the case p>3, which is the only true case; the paper's statement is false at p=3.
checked: Ran lean_scan.py (static scan, claim-to-Lean table). Read Squares.lean line by line (all three declarations) against paper.tex Lemma 1, Lemma 2, Theorem 3, Corollary 4 and the abstract. Compared quantifiers, hypotheses, types (ℕ vs integers, truncated subtraction) for L1, L2, T1. Checked the counterexample p=3 and ran a search over primes 5 ≤ p < 10^5 for p^2-1 mod 24 (no failures). Traced the proof terms of sq_mod_eight and prime_sq_mod24 by hand (Odd destructuring, Nat.even_mul_succ_self, Nat.sub_eq_of_eq_add, Nat.Coprime.mul_dvd_of_dvd_of_dvd, the omega side goal p ≠ 2).
not_checked: No build: Lean and lake are not installed here, so I did not compile the file or run `#print axioms`; the judgement that sq_mod_eight and the final step of prime_sq_mod24 elaborate is by reading, not by Lean. No lean-toolchain or lakefile is supplied, so the Mathlib version is unknown (see F3).
aside: For the proof/statement seats: the informal proof of Lemma 2 ("a prime is divisible only by 1 and itself") does not exclude p=3, and Lemma 2 itself is false at p=3.

## Previous findings

### F1
severity: fatal
type: formal
claim: T1
location: Squares.lean line 4-5 (sq_mod_three, proof is `sorry`), used at line 19 in prime_sq_mod24; paper.tex lines 8 and 32-33
issue: The headline theorem prime_sq_mod24 depends on sq_mod_three, whose proof is `sorry`, so the formal proof is incomplete and uses the axiom sorryAx, contrary to the paper's claim of a machine-checked proof.
breaks: If this is true, T1 is not formally verified: prime_sq_mod24 is proved only modulo the unproved lemma sq_mod_three, so the abstract's "The main theorem is formally verified in Lean 4" and the proof's "Lean checks it with no axioms beyond Mathlib's" are false.
evidence: lean_scan.py output: "Squares.lean:5: sorry: `sorry`". Squares.lean line 4-5: `lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1 := by sorry`; line 19: `have h3 := sq_mod_three p hp h`. Any Lean build reports "declaration uses 'sorry'" for sq_mod_three, and `#print axioms prime_sq_mod24` must list sorryAx because the theorem term contains sq_mod_three. Quotation contradicted: paper.tex line 32-33, "Lean checks it with no axioms beyond Mathlib's".
repair: Prove sq_mod_three (it is true for primes p>3: 3 ∤ p since p is prime and p ≠ 3, so p % 3 ∈ {1,2}, and then p^2 - 1 ≡ 0 mod 3, e.g. via `Nat.Prime.eq_one_or_self_of_dvd`, a case split on p % 3 and `Nat.sub_mod`/`omega` or ZMod 3 and `decide`), rebuild, and report the output of `#print axioms prime_sq_mod24` in the paper (expected: propext, Classical.choice, Quot.sound only).
confidence: 5

### F2
severity: fatal
type: formal
claim: T1, L2
location: paper.tex Theorem 3 (line 28) and Lemma 2 (line 21) versus Squares.lean lines 4 and 18 (hypothesis `h : 3 < p`)
issue: The formal theorem assumes 3 < p while the paper's Theorem 3 (and Lemma 2) assume p > 2; the formal statement is strictly weaker, and the paper's statement is false at p = 3, so the paper calls verified a statement that the file does not prove and that cannot be proved.
breaks: If this is true, T1 as stated in the paper is false (counterexample p = 3) and L2 as stated is false (3 | 3), so the claimed formal verification of T1 covers a different, narrower statement (primes p > 3); the abstract's claim "p^2 ≡ 1 (mod 24) for every prime p>2" no longer holds.
evidence: p = 3 is a prime with p > 2 and p^2 - 1 = 8, and 8 mod 24 = 8 ≠ 0 (computed: `python3 -c "print((3**2-1)%24)"` prints 8). For L2, p = 3 gives 3 | p, contradicting "3 ∤ p". The formal statements read `theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1` and `lemma sq_mod_three ... (h : 3 < p)`, which exclude p = 3; the hypothesis 3 < p is not weakenable to 2 < p, by the same counterexample. A search over all primes 5 ≤ p < 10^5 found no failure of 24 | p^2 - 1, consistent with the p > 3 version being the true one.
repair: Change Theorem 3, Lemma 2 and the abstract to "every prime p > 3" (matching the formal hypothesis 3 < p and Corollary 4's p, q > 3), and say in the paper that the formal statement is exactly this one.
confidence: 5

### F3
severity: minor
type: formal
claim: general
location: submission folder (Squares.lean line 1, `import Mathlib`)
issue: No lean-toolchain, lakefile or Mathlib commit is supplied, so the build cannot be reproduced; lemma names such as Nat.even_mul_succ_self and Nat.Coprime.mul_dvd_of_dvd_of_dvd have been renamed or deprecated across Mathlib versions. Pin the Lean and Mathlib versions and include the lake files.

### F4
severity: minor
type: formal
claim: C1
location: Corollary 4 (paper.tex line 36-41); no formal counterpart
issue: Corollary 4 is a headline claim (abstract) but is not formalised, though it follows in a few lines from prime_sq_mod24. If it is formalised, state it over ℤ or as `p ^ 2 ≡ q ^ 2 [MOD 24]`: on ℕ, `24 ∣ p ^ 2 - q ^ 2` is true trivially when p < q because the subtraction truncates to 0.
