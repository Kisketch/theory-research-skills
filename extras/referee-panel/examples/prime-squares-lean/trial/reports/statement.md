seat: statement
confidence: 5
rating:
summary: The headline Theorem 3 (and the abstract) claim p^2 = 1 (mod 24) for every prime p > 2; this is false at p = 3, and Lemma 2 is false at p = 3 for the same reason. The correct statement needs p > 3; with that range Theorem 3 and Corollary 4 hold, but the Lean theorem the paper cites for the p > 2 statement is stated only for p > 3.
checked: Every claim in claims.json (L1, L2, T1, C1) tested on small and edge cases by script; the abstract against Theorem 3; the statements of sq_mod_eight, sq_mod_three and prime_sq_mod24 in Squares.lean against the paper's statements; the proofs skimmed only to see whether p = 3 is handled (it is not).
not_checked: Did not build Squares.lean or run Lean (no toolchain here; the formal seat owns that); did not review the proof tactics beyond their statements.
aside: Squares.lean's sq_mod_three ends in `sorry`, so prime_sq_mod24 depends on an unproved lemma; this contradicts "Lean checks it with no axioms beyond Mathlib's" (proof of Theorem 3). For the formal seat.

## Previous findings

### F1
severity: fatal
type: statement
claim: T1
location: Abstract, first sentence; Theorem 3 (statement)
issue: The headline "p^2 = 1 (mod 24) for every prime p > 2" is false: p = 3 is a prime greater than 2 and 3^2 = 9 is not 1 mod 24.
breaks: If this is true, then T1 no longer holds as stated (and the abstract's headline is false): the prime p = 3 satisfies the hypothesis p > 2 and violates the conclusion.
evidence: p = 3: 3 is prime, 3 > 2, 3^2 - 1 = 8 and 24 does not divide 8 (9 mod 24 = 9). Script: `python3 -c "P=[n for n in range(2,500) if all(n%d for d in range(2,int(n**.5)+1))]; print([p for p in P if p>2 and p*p%24!=1])"` printed `[3]`; first primes give (p, p^2 mod 24) = (2,4), (3,9), (5,1), (7,1), (11,1), (13,1), (17,1), (19,1). So p = 3 is the only failure below 500. The proof of Theorem 3 uses Lemma 2 to get 3 | p^2 - 1, which fails at p = 3 (see F2).
repair: State Theorem 3 and the abstract for primes p > 3 (equivalently p >= 5, or primes p with gcd(p, 6) = 1). The p > 3 statement is true and the proof goes through once Lemma 2 is restricted to p > 3.
confidence: 5

### F2
severity: major
type: statement
claim: L2
location: Lemma 2 (statement and proof)
issue: Lemma 2 claims 3 does not divide p for every prime p > 2; p = 3 is a counterexample, and the proof ("A prime is divisible only by 1 and itself") never excludes p = 3.
breaks: If this is true, then L2 no longer holds as stated, and T1's proof loses its mod-3 step at p = 3 (3 | 3, and 3 does not divide 3^2 - 1 = 8).
propagates: T1 uses L2 for 3 | p^2 - 1; with L2 restricted to p > 3 the proof of the corrected T1 (F1 repair) and of C1 is intact.
evidence: p = 3: prime, 3 > 2, 3 | 3, p = 0 (mod 3) not ±1, and 3^2 - 1 = 8 is not divisible by 3. Script over primes 2 < p < 500 checking (p % 3 == 0 or (p^2-1) % 3 != 0) printed `[3]`.
repair: State Lemma 2 for primes p > 3 (the proof then reads: p is prime and p != 3, so 3 does not divide p). The Lean lemma sq_mod_three already carries the hypothesis 3 < p.
confidence: 5

### F3
severity: fatal
type: formal
claim: T1
location: Proof of Theorem 3, last two sentences; Squares.lean, `theorem prime_sq_mod24`
issue: The paper says Theorem 3 (for primes p > 2) "is formalised as prime_sq_mod24", but that Lean theorem assumes `h : 3 < p`, so the file states a different (weaker-range) result from the one the paper calls formally verified.
breaks: If this is true, then the claim that T1 as stated is formally verified no longer holds: prime_sq_mod24 does not cover p = 3, and the p > 2 statement is not what Squares.lean proves (it cannot be, since it is false; see F1).
evidence: Quotation from Squares.lean: `theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1`. Quotation from the paper, Theorem 3: "For every prime $p>2$, $p^2\equiv 1\pmod{24}$", and its proof: "This proof is formalised as \texttt{prime\_sq\_mod24} in \texttt{Squares.lean}". The hypotheses differ (2 < p vs 3 < p). The comment on sq_mod_three likewise says "primes greater than 3" while the paper's Lemma 2 says p > 2.
repair: After the F1 repair (p > 3 in Theorem 3 and the abstract) the paper's statement and the Lean statement agree on the range; the verification claim then still requires sq_mod_three to be proved without `sorry` (see aside).
confidence: 5
