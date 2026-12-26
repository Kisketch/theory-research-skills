import Mathlib

/-- Squares of primes greater than 3 are 1 modulo 3. -/
lemma sq_mod_three (p : ℕ) (hp : p.Prime) (h : 3 < p) : 3 ∣ p ^ 2 - 1 := by
  sorry

/-- Odd squares are 1 modulo 8. -/
lemma sq_mod_eight (p : ℕ) (hodd : Odd p) : 8 ∣ p ^ 2 - 1 := by
  obtain ⟨k, rfl⟩ := hodd
  have h2 : 2 ∣ k * (k + 1) := (Nat.even_mul_succ_self k).two_dvd
  obtain ⟨m, hm⟩ := h2
  refine ⟨m, ?_⟩
  have : (2 * k + 1) ^ 2 - 1 = 4 * (k * (k + 1)) := by
    rw [Nat.sub_eq_of_eq_add]; ring
  rw [this, hm]; ring

/-- The main theorem. -/
theorem prime_sq_mod24 (p : ℕ) (hp : p.Prime) (h : 3 < p) : 24 ∣ p ^ 2 - 1 := by
  have h3 := sq_mod_three p hp h
  have h8 := sq_mod_eight p (hp.odd_of_ne_two (by omega))
  have : Nat.Coprime 3 8 := by norm_num
  simpa using Nat.Coprime.mul_dvd_of_dvd_of_dvd this h3 h8
