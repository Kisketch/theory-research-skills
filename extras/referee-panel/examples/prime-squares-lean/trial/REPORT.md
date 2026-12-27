# 审稿报告

**结论：** 0 分，打回重做　**得分：** 0/100　**是否达到顶刊顶会标准：** 未评

不成立的结论：L2, T1

## 评分卡

| 层级 | 状态 |
|---|---|
| soundness | 3 fatal, 0 major, 0 disputed |
| design | 已跳过：理论先不成立，排版和图稿此时不值得审。 |

## 按刊会评审表: Top mathematics journal (`math-top`)

- Recommendation: Reject
- Criteria: referee-panel/references/venues.md, section `math-top`

## 致命问题（理论不成立）

### proof-F1: Lemma 2 claims 3 does not divide p for every prime p>2, which fails at p=3; Theorem 3 inherits the same range and is false at p=3.

- **位置：** Lemma 2 (statement and the first sentence of its proof), carried into Theorem 3 (statement and the step "by Lemma 2, 3 | p^2-1")；L2 (lemma Lemma 2), T1 (theorem Theorem 3)
- **若属实，什么不成立：** Theorem 3 (T1) is false as stated: p=3 is a counterexample. Lemma 2 (L2) is false at p=3, so the step in the proof of Theorem 3 that takes 3 | p^2-1 from Lemma 2 does not follow for p=3. Corollary 4 (C1) survives, since it only applies Theorem 3 to primes greater than 3.
- **证据：** Counterexample p=3: 3 is prime and 3>2; 3 | 3, which contradicts Lemma 2; 3^2-1 = 8 and 3 does not divide 8, which contradicts Lemma 2's last clause; 3^2 = 9 = 9 (mod 24), not 1, which contradicts Theorem 3. The proof's inference "a prime is divisible only by 1 and itself, hence 3 does not divide p" also needs p != 3, which the hypothesis p>2 does not give. I ran python3 over the primes 3..59: p^2 mod 24 is 9 for p=3 and 1 for every other prime in that range. For pairs of primes 5..499, 24 | p^2-q^2 holds in every case (consistent with C1).
- **怎么修：** Change the hypothesis of Lemma 2 and Theorem 3 (and the abstract) to p>3, equivalently p prime and p not in {2,3}. Then 3 does not divide p because p is prime and p != 3, the rest of both proofs is valid, and Corollary 4 goes through unchanged. This is also the hypothesis (3 < p) the Lean statements already use.
- **发现：** proof + statement；**复核：** verifier confirmed; the submission does not answer it — formal: Read paper.tex directly. Lemma 2 says "If $p$ is a prime with $p>2$, then $3\nmid p$, and hence ... $3\mid p^2-1$". Theorem 3 says "For every prime $p>2$, $p^2\equiv 1\pmod{24}$". The abstract repeats "for every prime $p>2$". p=3 meets the hypothesis (prime, 3>2). But 3 | 3, 3^2-1 = 8 and 3 does not divide 8, and 3^2 = 9, which is 9 mod 24, not 1. So Lemma 2 and Theorem 3 are both false at p=3. The proof of Lemma 2 ("A prime is divisible only by 1 and itself") gives 3 does not divide p only when p != 3, and nothing in the paper excludes p=3. Theorem 3's step "by Lemma 2, 3 | p^2-1" therefore fails at p=3.
- verifier suggested major, kept fatal: the headline as stated is false, and a false headline stays fatal however easy the repair

### formal-F1: The headline theorem prime_sq_mod24 depends on sq_mod_three, whose proof is `sorry`, so the formal proof is incomplete and uses the axiom sorryAx, contrary to the paper's claim of a machine-checked proof.

- **位置：** Squares.lean line 4-5 (sq_mod_three, proof is `sorry`), used at line 19 in prime_sq_mod24; paper.tex lines 8 and 32-33；T1 (theorem Theorem 3)
- **若属实，什么不成立：** If this is true, T1 is not formally verified: prime_sq_mod24 is proved only modulo the unproved lemma sq_mod_three, so the abstract's "The main theorem is formally verified in Lean 4" and the proof's "Lean checks it with no axioms beyond Mathlib's" are false.
- **证据：** lean_scan.py output: "Squares.lean:5: sorry: `sorry`". Squares.lean line 4-5: `lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1 := by sorry`; line 19: `have h3 := sq_mod_three p hp h`. Any Lean build reports "declaration uses 'sorry'" for sq_mod_three, and `#print axioms prime_sq_mod24` must list sorryAx because the theorem term contains sq_mod_three. Quotation contradicted: paper.tex line 32-33, "Lean checks it with no axioms beyond Mathlib's".
- **怎么修：** Prove sq_mod_three (it is true for primes p>3: 3 ∤ p since p is prime and p ≠ 3, so p % 3 ∈ {1,2}, and then p^2 - 1 ≡ 0 mod 3, e.g. via `Nat.Prime.eq_one_or_self_of_dvd`, a case split on p % 3 and `Nat.sub_mod`/`omega` or ZMod 3 and `decide`), rebuild, and report the output of `#print axioms prime_sq_mod24` in the paper (expected: propext, Classical.choice, Quot.sound only).
- **发现：** formal；**复核：** verifier confirmed; the submission does not answer it — proof: Read submission/Squares.lean myself. Line 4-5: `lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1 := by` followed by `sorry` on line 5; a grep for sorry/admit/axiom over the file finds exactly that one occurrence (line 5). Line 19 of prime_sq_mod24 is `have h3 := sq_mod_three p hp h`, and h3 is used on line 22 in `Nat.Coprime.mul_dvd_of_dvd_of_dvd this h3 h8`, so the proof term of the headline theorem refers to sq_mod_three; a `sorry` elaborates to `sorryAx`, which therefore appears in the axioms of prime_sq_mod24 (Lean is not installed here, so this is from reading the file, not from a build; the dependency is direct and not in doubt). The paper says at paper.tex line 8 "The main theorem is formally verified in Lean~4" and at lines 32-33 "Lean checks it with no axioms beyond Mathlib's"; both are false for the file as submitted. By references/severity.md this is fatal as written ("a claim the paper calls formally verified is not what the formal file proves"). The rest of the chain is fine: the lemma is true for primes p > 3 (I checked every prime 3 < p < 20000: 3 | p^2 - 1 in all cases), so the repair in the finding (prove the lemma, rebuild, report `#print axioms`) is short, but until it is done the formal-verification claim does not hold.

### formal-F2: The formal theorem assumes 3 < p while the paper's Theorem 3 (and Lemma 2) assume p > 2; the formal statement is strictly weaker, and the paper's statement is false at p = 3, so the paper calls verified a statement that the file does not prove and that cannot be proved.

- **位置：** paper.tex Theorem 3 (line 28) and Lemma 2 (line 21) versus Squares.lean lines 4 and 18 (hypothesis `h : 3 < p`)；T1 (theorem Theorem 3), L2 (lemma Lemma 2)
- **若属实，什么不成立：** If this is true, T1 as stated in the paper is false (counterexample p = 3) and L2 as stated is false (3 | 3), so the claimed formal verification of T1 covers a different, narrower statement (primes p > 3); the abstract's claim "p^2 ≡ 1 (mod 24) for every prime p>2" no longer holds.
- **证据：** p = 3 is a prime with p > 2 and p^2 - 1 = 8, and 8 mod 24 = 8 ≠ 0 (computed: `python3 -c "print((3**2-1)%24)"` prints 8). For L2, p = 3 gives 3 | p, contradicting "3 ∤ p". The formal statements read `theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1` and `lemma sq_mod_three ... (h : 3 < p)`, which exclude p = 3; the hypothesis 3 < p is not weakenable to 2 < p, by the same counterexample. A search over all primes 5 ≤ p < 10^5 found no failure of 24 | p^2 - 1, consistent with the p > 3 version being the true one.
- **怎么修：** Change Theorem 3, Lemma 2 and the abstract to "every prime p > 3" (matching the formal hypothesis 3 < p and Corollary 4's p, q > 3), and say in the paper that the formal statement is exactly this one.
- **发现：** formal + statement；**复核：** verifier confirmed; the submission does not answer it — proof: Read paper.tex and Squares.lean myself. paper.tex line 28 (Theorem 3): "For every prime $p>2$, $p^2\equiv 1\pmod{24}$"; line 21 (Lemma 2): "If $p$ is a prime with $p>2$, then $3\nmid p$ ..."; abstract line 7 repeats "every prime $p>2$". Squares.lean line 4 (sq_mod_three) and line 18 (prime_sq_mod24) both take `h : 3 < p`. Counterexample computed in Python: p = 3 is prime and > 2, 3^2 - 1 = 8, 8 mod 24 = 8 (and 8 mod 3 = 2), so Theorem 3 as stated is false; and 3 mod 3 = 0, so the first assertion of Lemma 2 ("3 ∤ p") is false at p = 3. A search over all primes 3 ≤ p < 20000 finds p = 3 as the only failure of 24 | p^2 - 1, so the true statement is the p > 3 one, which is what the Lean file states (with 3 < p the formal theorem is strictly narrower than the paper's and does not cover p = 3). The paper's proof of Lemma 2 ("A prime is divisible only by 1 and itself") never excludes p = 3, which is where the statement breaks. Corollary 4 (line 37) already assumes p, q > 3 and only needs the p > 3 version, so it survives. By references/severity.md this is fatal as written (headline claim false, and the claim called formally verified is not what the file proves); the repair, restating Theorem 3, Lemma 2 and the abstract for p > 3 and adding p ≠ 3 to Lemma 2's proof, is a local one.

## 重大问题（必须修，修好前不能投）

无

## 有争议的问题（审稿人之间没有定论，请你判断）

无

## 形式化文件

Static scan (lean_scan.py):

- 1 formal files
- Squares.lean:5: sorry: `sorry`

| claim | paper statement | formal name | formal statement |
|---|---|---|---|
| L1 | If p is an odd integer, then 8 \| p^2-1. | `sq_mod_eight` | `lemma sq_mod_eight (p : ℕ) (hodd : Odd p) : 8 ∣ p ^ 2 - 1` |
| L2 | If p is a prime with p>2, then 3 does not divide p, and hence p = ±1 (mod 3) and 3 \| p^2-1. | `sq_mod_three` | `lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1` |
| T1 | For every prime p>2, p^2 = 1 (mod 24). | `prime_sq_mod24` | `theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1` |

- headline claims with no formal counterpart: C1 (fine if the paper does not claim them as formalised)

- formal-F1 [fatal, confirmed]: The headline theorem prime_sq_mod24 depends on sq_mod_three, whose proof is `sorry`, so the formal proof is incomplete and uses the axiom sorryAx, contrary to the paper's claim of a machine-checked proof.
- formal-F2 [fatal, confirmed]: The formal theorem assumes 3 < p while the paper's Theorem 3 (and Lemma 2) assume p > 2; the formal statement is strictly weaker, and the paper's statement is false at p = 3, so the paper calls verified a statement that the file does not prove and that cannot be proved.

## 次要问题（不影响结论成立）

- formal-F3 (submission folder (Squares.lean line 1, `import Mathlib`)): No lean-toolchain, lakefile or Mathlib commit is supplied, so the build cannot be reproduced; lemma names such as Nat.even_mul_succ_self and Nat.Coprime.mul_dvd_of_dvd_of_dvd have been renamed or deprecated across Mathlib versions. Pin the Lean and Mathlib versions and include the lake files.
- formal-F4 (Corollary 4 (paper.tex line 36-41); no formal counterpart): Corollary 4 is a headline claim (abstract) but is not formalised, though it follows in a few lines from prime_sq_mod24. If it is formalised, state it over ℤ or as `p ^ 2 ≡ q ^ 2 [MOD 24]`: on ℕ, `24 ∣ p ^ 2 - q ^ 2` is true trivially when p < q because the subtraction truncates to 0.

## 设计与表达（理论通过后才审）

已跳过：理论先不成立，排版和图稿此时不值得审。

## 被复核推翻的意见（列出以示透明，无需处理）

无

## 审查范围与没查的部分

- **proof** (confidence 5/5): checked claims.json and notation.md; every proof in paper.tex in dependency order (Lemma 1, Lemma 2, Theorem 3, Corollary 4); tested each statement on small cases: p^2 mod 24 for all primes 3..59, and 24 | p^2-q^2 for all prime pairs 5..499.; not checked: Squares.lean was read only to see which hypotheses the formal statements use; checking whether it compiles and what it proves is the formal seat's job.
- **statement** (confidence 5/5): checked Every claim in claims.json (L1, L2, T1, C1) tested on small and edge cases by script; the abstract against Theorem 3; the statements of sq_mod_eight, sq_mod_three and prime_sq_mod24 in Squares.lean against the paper's statements; the proofs skimmed only to see whether p = 3 is handled (it is not).; not checked: Did not build Squares.lean or run Lean (no toolchain here; the formal seat owns that); did not review the proof tactics beyond their statements.
- **formal** (confidence 4/5): checked Ran lean_scan.py (static scan, claim-to-Lean table). Read Squares.lean line by line (all three declarations) against paper.tex Lemma 1, Lemma 2, Theorem 3, Corollary 4 and the abstract. Compared quantifiers, hypotheses, types (ℕ vs integers, truncated subtraction) for L1, L2, T1. Checked the counterexample p=3 and ran a search over primes 5 ≤ p < 10^5 for p^2-1 mod 24 (no failures). Traced the proof terms of sq_mod_eight and prime_sq_mod24 by hand (Odd destructuring, Nat.even_mul_succ_self, Nat.sub_eq_of_eq_add, Nat.Coprime.mul_dvd_of_dvd_of_dvd, the omega side goal p ≠ 2).; not checked: No build: Lean and lake are not installed here, so I did not compile the file or run `#print axioms`; the judgement that sq_mod_eight and the final step of prime_sq_mod24 elaborate is by reading, not by Lean. No lean-toolchain or lakefile is supplied, so the Mathlib version is unknown (see F3).

## 修改路线（按先后）

1. proof-F1: Change the hypothesis of Lemma 2 and Theorem 3 (and the abstract) to p>3, equivalently p prime and p not in {2,3}. Then 3 does not divide p because p is prime and p != 3, the rest of both proofs is valid, and Corollary 4 goes through unchanged. This is also the hypothesis (3 < p) the Lean statements already use.
2. formal-F1: Prove sq_mod_three (it is true for primes p>3: 3 ∤ p since p is prime and p ≠ 3, so p % 3 ∈ {1,2}, and then p^2 - 1 ≡ 0 mod 3, e.g. via `Nat.Prime.eq_one_or_self_of_dvd`, a case split on p % 3 and `Nat.sub_mod`/`omega` or ZMod 3 and `decide`), rebuild, and report the output of `#print axioms prime_sq_mod24` in the paper (expected: propext, Classical.choice, Quot.sound only).
3. formal-F2: Change Theorem 3, Lemma 2 and the abstract to "every prime p > 3" (matching the formal hypothesis 3 < p and Corollary 4's p, q > 3), and say in the paper that the formal statement is exactly this one.
