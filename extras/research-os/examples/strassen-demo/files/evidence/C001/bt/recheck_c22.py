"""Blue team's own recomputation for C001: plug random integer matrices (non-commuting is not needed
for this spot check, the symbolic check covers it) into Strassen's formulas and compare with A*B."""
import random
rng = random.Random(2026)
for _ in range(1000):
    a11, a12, a21, a22, b11, b12, b21, b22 = (rng.randint(-10**6, 10**6) for _ in range(8))
    M1=(a11+a22)*(b11+b22); M2=(a21+a22)*b11; M3=a11*(b12-b22); M4=a22*(b21-b11)
    M5=(a11+a12)*b22; M6=(a21-a11)*(b11+b12); M7=(a12-a22)*(b21+b22)
    assert (M1+M4-M5+M7, M3+M5, M2+M4, M1-M2+M3+M6) == (a11*b11+a12*b21, a11*b12+a12*b22, a21*b11+a22*b21, a21*b12+a22*b22)
print("PASS: 1000 random integer cases")
