"""C001 exact check (author: agent-A). Non-commutative symbols, so the identity holds over any ring."""
import sympy as sp

a11, a12, a21, a22, b11, b12, b21, b22 = sp.symbols("a11 a12 a21 a22 b11 b12 b21 b22", commutative=False)
M1 = (a11 + a22) * (b11 + b22)
M2 = (a21 + a22) * b11
M3 = a11 * (b12 - b22)
M4 = a22 * (b21 - b11)
M5 = (a11 + a12) * b22
M6 = (a21 - a11) * (b11 + b12)
M7 = (a12 - a22) * (b21 + b22)
got = {"c11": M1 + M4 - M5 + M7, "c12": M3 + M5, "c21": M2 + M4, "c22": M1 - M2 + M3 + M6}
want = {"c11": a11 * b11 + a12 * b21, "c12": a11 * b12 + a12 * b22,
        "c21": a21 * b11 + a22 * b21, "c22": a21 * b12 + a22 * b22}
ok = all(sp.expand(got[k] - want[k]) == 0 for k in want)
for k in want:
    print(k, "difference:", sp.expand(got[k] - want[k]))
print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
