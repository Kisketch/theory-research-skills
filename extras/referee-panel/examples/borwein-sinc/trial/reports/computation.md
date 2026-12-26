seat: computation
confidence: 5
rating:
summary: The paper claims I_n = pi/2 for every n >= 0 and a 13-digit numerical confirmation for n <= 7. Both fail at n = 7: the exact value is I_7 = pi/2 - 2.3100572725e-11, so the headline theorem is false and the n = 7 row of Table 1 / table.csv is not what any correct computation produces. Rows n = 0..6 are correct.
checked: claims T1, N1 (and L1, L2 as used for the exact computation); paper.tex all sections; table.csv all rows. Ran (scratch, /tmp/rp-scratch-borwein): exact.py, exact rational evaluation of I_n/pi = (B_{a_0}*...*B_{a_n})(0) for n = 0..8 via the closed form for the density of a sum of uniforms, sanity-checked on int_0^inf sinc^2 = pi/2 and int_0^inf sinc^3 = 3pi/8; quad.py, an independent float check (20-point Gauss-Legendre on [0,1000] with step 0.5, plus a rigorous tail bound) for n = 1, 6, 7; exact partial sums sum_{k=1}^n 1/(2k+1).
not_checked: the authors' own quadrature ("adaptive quadrature with oscillation-aware splitting"): no code, tolerance or software is supplied, so it cannot be rerun.
aside: proof seat: the last step of the proof of Theorem 3 ("terms decrease to 0, so partial sums stay below 1") is the logical source of F1; the series sum 1/(2k+1) diverges.

### F1
severity: fatal
type: computation
claim: T1
location: §2, Theorem 3 and its proof, the step "the partial sums increase by ever smaller amounts and stay below 1"
issue: Theorem 3 is false at n = 7: the hypothesis of Lemma 2 fails there (sum_{k=1}^7 1/(2k+1) > 1) and the integral is strictly below pi/2.
breaks: if this is true, then Theorem 3 (T1, the headline "for every n >= 0, I_n = pi/2") no longer holds: n = 7 is a counterexample, and the proof's reduction to Lemma 2 is invalid for every n >= 7.
evidence: (1) Exact partial sums (python3 Fractions): sum_{k=1}^6 1/(2k+1) = 43024/45045 = 0.95513 <= 1, but sum_{k=1}^7 1/(2k+1) = 46027/45045 = 1 + 982/45045 = 1.02180 > 1, so Lemma 2 does not apply at n = 7. (2) Exact value via Lemma 1 (python3 -I /tmp/rp-scratch-borwein/exact.py, density at 0 of a sum of uniforms on [-1/(2k+1), 1/(2k+1)], computed as (1/(n! prod 2a_k)) sum_eps (prod eps_k)(sum eps_k a_k)_+^n in exact rationals): output line "7 ... I_n/pi= 467807924713440738696537864469/935615849440640907310521750000 I_n= 1.57079632677179604650584089... pi/2-I_n= 2.31005727254807973932555873479E-11"; for n = 0..6 the same script gives I_n/pi = 1/2 exactly; for n = 8 it gives pi/2 - I_8 = 1.8724e-8. The n = 7 fraction is the value published by D. Borwein and J. M. Borwein, "Some remarkable properties of sinc and related integrals", Ramanujan J. 5 (2001). (3) Independent check not using Lemma 1 (python3 -I /tmp/rp-scratch-borwein/quad.py, Gauss-Legendre on [0,1000]; tail bounded by prod(2k+1)/(n X^n) = 2.9e-16 for n = 7): output "7 1.5707963267717973 pi/2-v=2.310e-11", and "6 1.5707963267948957 pi/2-v=8.882e-16" (i.e. = pi/2 to float accuracy). Both methods agree that I_7 = pi/2 - 2.310e-11.
repair: correct statement: I_n = pi/2 for 0 <= n <= 6 (proof as given, the finite check being exact); I_n < pi/2 for n = 7 and n = 8 (computed above), and for every n >= 7 the hypothesis of Lemma 2 fails since sum 1/(2k+1) diverges. The "infinite family" in the title and abstract cannot be repaired; the result for n <= 6 is the known Borwein phenomenon (2001) and needs that citation.
confidence: 5

### F2
severity: fatal
type: data
claim: N1
location: §2, Proposition 4, Table 1 row n = 7, table.csv row "7,1.5707963267949,adaptive quadrature"
issue: The tabulated I_7 = 1.5707963267949 is not the value of the integral; the correct 14-significant-digit value is 1.5707963267718, which differs from pi/2 in the 11th significant digit, so Proposition 4 is false.
breaks: if this is true, then Proposition 4 / Table 1 (N1, the abstract's "confirm it numerically to thirteen digits for n <= 7") no longer holds: the n = 7 entry does not agree with pi/2 to thirteen digits (|I_7 - pi/2| / (pi/2) = 1.47e-11), and the numerical evidence offered for T1 in fact refutes it. Any quadrature accurate to the claimed 13 digits would have shown this, so the n = 7 cell was either not computed to the stated accuracy or not computed.
evidence: exact value I_7 = (467807924713440738696537864469/935615849440640907310521750000) pi = 1.5707963267717960465... (exact.py output above), independently 1.5707963267717973 from quad.py; rounded to 13 significant digits: 1.570796326772 versus the paper's 1.570796326795. Rows n = 0..6 of table.csv agree with the exact value pi/2 = 1.5707963267948966 to all 14 printed digits (exact.py gives I_n/pi = 1/2 exactly for those n).
repair: replace the n = 7 cell by 1.5707963267718 (pi/2 - 2.31e-11), drop "for n <= 7" from Proposition 4 and the abstract (state agreement for n <= 6 and the deviation at n = 7), and supply the quadrature code with its error tolerance.
confidence: 5

### F3
severity: minor
type: computation
claim: N1
location: §2, Table 1 caption; table.csv column "method"
issue: The quadrature that produced Table 1 is not provided (no code, software, tolerance or error estimate), so the table cannot be reproduced; supply the code and the error bound used for each row.
