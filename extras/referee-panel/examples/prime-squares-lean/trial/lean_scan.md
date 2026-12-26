Static scan (lean_scan.py):

- 1 formal files
- Squares.lean:5: sorry: `sorry`

| claim | paper statement | formal name | formal statement |
|---|---|---|---|
| L1 | If p is an odd integer, then 8 \| p^2-1. | `sq_mod_eight` | `lemma sq_mod_eight (p : ℕ) (hodd : Odd p) : 8 ∣ p ^ 2 - 1` |
| L2 | If p is a prime with p>2, then 3 does not divide p, and hence p = ±1 (mod 3) and 3 \| p^2-1. | `sq_mod_three` | `lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1` |
| T1 | For every prime p>2, p^2 = 1 (mod 24). | `prime_sq_mod24` | `theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1` |

- headline claims with no formal counterpart: C1 (fine if the paper does not claim them as formalised)
