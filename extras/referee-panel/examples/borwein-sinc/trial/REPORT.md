# 审稿报告

**结论：** 0 分，打回重做　**得分：** 0/100　**是否达到顶刊顶会标准：** 未评

不成立的结论：N1, T1

## 评分卡

| 层级 | 状态 |
|---|---|
| soundness | 2 fatal, 0 major, 0 disputed |
| design | 已跳过：理论先不成立，排版和图稿此时不值得审。 |

## 按刊会评审表: Top mathematics journal (`math-top`)

- Recommendation: Reject
- Criteria: referee-panel/references/venues.md, section `math-top`

## 致命问题（理论不成立）

### proof-F1: The inference "terms decrease to 0, hence partial sums stay below 1" is invalid, and its conclusion is false: sum_{k=1}^7 1/(2k+1) = 1/3+1/5+...+1/15 = 1.0218 > 1 (the series diverges like (1/2) log n), so Lemma 2 does not apply for any n >= 7, and Theorem 3 is false for every n >= 7.

- **位置：** §2, proof of Theorem 3, lines 41-43 ("the terms decrease to 0, so the partial sums increase by ever smaller amounts and stay below 1")；T1 (theorem Theorem 3)
- **若属实，什么不成立：** If this is true, then T1 (Theorem 3, the headline) no longer holds: it is false for all n >= 7, not merely unproved; the abstract's claim "for every n >= 0" is false.
- **证据：** (1) Exact sums: sum_{k=1}^6 1/(2k+1) = 0.95513..., sum_{k=1}^7 1/(2k+1) = 1.02180... > 1, sum_{k=1}^8 = 1.0806, sum_{k=1}^9 = 1.1333. (2) Exact value from the paper's own Lemma 1: (B_1 * C)(0) = (1/2) P(|S_n| <= 1) with S_n as in `checked:`, so I_n = (pi/2) P(|S_n| <= 1). Since S_n has a density positive on (-s_n, s_n) with s_n = sum_{k=1}^n 1/(2k+1), P(|S_n| > 1) > 0 whenever s_n > 1, i.e. I_n < pi/2 for all n >= 7. Command `python3 -I /tmp/proofseat/exact.py` prints, for n = 7: I_7/(pi/2) = 467807924713440738696537864469/467807924720320453655260875000, I_7 = 1.57079632677179604650..., pi/2 - I_7 = 2.310057e-11; for n = 8: pi/2 - I_8 = 1.872449e-08; for n = 9: pi/2 - I_9 = 1.466714e-07; for n = 0..6 the ratio is exactly 1. (This agrees with the value of I_7 published by D. Borwein and J. M. Borwein, "Some remarkable properties of sinc and related integrals", Ramanujan J. 5 (2001).)
- **怎么修：** The correct statement is: I_n = pi/2 for 0 <= n <= 6, and I_n < pi/2 for every n >= 7, with I_n = (pi/2) P(|S_n| <= 1) giving the exact value. The proof given then works for n <= 6 (Lemma 2 applies since s_6 = 0.955 < 1). The title "An infinite family" cannot be kept with these factors; there is no repair of the infinite claim.
- **发现：** proof + computation；**复核：** verifier confirmed; the submission does not answer it

### proof-F2: Table 1 reports I_7 = 1.5707963267949 and Proposition 4 says it agrees with pi/2 to thirteen significant digits; the exact value I_7 = 1.570796326771796... differs from pi/2 = 1.570796326794897... in the 11th significant digit, so the n = 7 entry is not a correct value of I_7.

- **位置：** §2, Proposition 4 and Table 1, row n = 7; table.csv row 8；N1 (numerical Proposition 4 and Table 1)
- **若属实，什么不成立：** If this is true, then N1 (Proposition 4, a headline claim in the abstract) no longer holds: the n = 7 row contradicts the exact value, and the table cannot serve as confirmation of T1; it is consistent with T1 only because it is wrong where T1 is false.
- **证据：** Same exact computation as F1 (command `python3 -I /tmp/proofseat/exact.py`, output for n = 7: I_7 = 1.57079632677179604650, pi/2 - I_7 = 2.310057e-11). Rounded to 13 significant digits, I_7 = 1.570796326772 while pi/2 = 1.570796326795; the table's 1.5707963267949 matches pi/2, not I_7. Quotation: abstract, line 10, "confirm it numerically to thirteen digits for n <= 7".
- **怎么修：** Recompute the n = 7 row (an exact rational multiple of pi is available from Lemma 1, as above) and state that it differs from pi/2 by about 2.31e-11; restrict the confirmation claim to n <= 6, and supply the quadrature code and its error control.
- **发现：** proof + computation；**复核：** verifier confirmed; the submission does not answer it

## 重大问题（必须修，修好前不能投）

无

## 有争议的问题（审稿人之间没有定论，请你判断）

无

## 次要问题（不影响结论成立）

- proof-F3 (§1, proof of Lemma 2, line 31 ("C = B_{a_1}*...*B_{a_n} is a probability density")): For n = 0 (the case used by Theorem 3 at n = 0) the convolution C is empty, so it is the unit mass at 0, not a density; the conclusion is then just the Dirichlet integral int_0^inf sinc(a_0 x) dx = pi/(2 a_0), which is true, but the proof as written does not cover it and should say so (as the proof of Lemma 1 already does for its n = 0 case).
- computation-F3 (§2, Table 1 caption; table.csv column "method"): The quadrature that produced Table 1 is not provided (no code, software, tolerance or error estimate), so the table cannot be reproduced; supply the code and the error bound used for each row.

## 设计与表达（理论通过后才审）

已跳过：理论先不成立，排版和图稿此时不值得审。

## 被复核推翻的意见（列出以示透明，无需处理）

无

## 审查范围与没查的部分

- **proof** (confidence 5/5): checked Claims L1, L2, T1 (all proofs, line by line, in order L1 -> L2 -> T1), plus the n = 7 row of N1 checked against an exact evaluation. I computed I_n exactly for n = 0..9 with the paper's own Lemma 1: I_n = (pi/2) P(|S_n| <= 1), S_n = sum_{k=1}^n U_k, U_k uniform on [-1/(2k+1), 1/(2k+1)], the probability evaluated in exact rational arithmetic by the inclusion-exclusion formula for a sum of uniforms (script /tmp/proofseat/exact.py, run with python3 -I).; not checked: The method behind table.csv for n = 0..6 (no code or quadrature settings are supplied; that is the computation seat's job). I did not rerun any quadrature; my n = 7 value is exact, not numerical.
- **statement** (confidence 5/5): checked All four claims (L1, L2, T1, N1) tested on small and boundary cases n = 0..9; L1 at n = 0 (Dirichlet) and n = 1; L2 at equality a_0 = a_1+...+a_n; the partial sums sum_{k=1}^n 1/(2k+1) for n = 0..9; exact rational values of I_n/(pi/2) for n = 0..9 via the paper's own Lemma 1 (I_n = (pi/2) P(|U_1+...+U_n| <= 1), U_k uniform on [-1/(2k+1), 1/(2k+1)], CDF by inclusion-exclusion in exact fractions), script /tmp/stmt_work/borwein.py; Table 1 and table.csv compared against those values; abstract compared with Theorem 3 and Proposition 4.; not checked: The quadrature code that produced table.csv is not supplied, so I could not rerun it; I did not check the measure-theoretic details of the Fourier inversion in Lemma 1 beyond the cases above (proof seat).
- **computation** (confidence 5/5): checked claims T1, N1 (and L1, L2 as used for the exact computation); paper.tex all sections; table.csv all rows. Ran (scratch, /tmp/rp-scratch-borwein): exact.py, exact rational evaluation of I_n/pi = (B_{a_0}*...*B_{a_n})(0) for n = 0..8 via the closed form for the density of a sum of uniforms, sanity-checked on int_0^inf sinc^2 = pi/2 and int_0^inf sinc^3 = 3pi/8; quad.py, an independent float check (20-point Gauss-Legendre on [0,1000] with step 0.5, plus a rigorous tail bound) for n = 1, 6, 7; exact partial sums sum_{k=1}^n 1/(2k+1).; not checked: the authors' own quadrature ("adaptive quadrature with oscillation-aware splitting"): no code, tolerance or software is supplied, so it cannot be rerun.

## 修改路线（按先后）

1. proof-F1: The correct statement is: I_n = pi/2 for 0 <= n <= 6, and I_n < pi/2 for every n >= 7, with I_n = (pi/2) P(|S_n| <= 1) giving the exact value. The proof given then works for n <= 6 (Lemma 2 applies since s_6 = 0.955 < 1). The title "An infinite family" cannot be kept with these factors; there is no repair of the infinite claim.
2. proof-F2: Recompute the n = 7 row (an exact rational multiple of pi is available from Lemma 1, as above) and state that it differs from pi/2 by about 2.31e-11; restrict the confirmation claim to n <= 6, and supply the quadrature code and its error control.
