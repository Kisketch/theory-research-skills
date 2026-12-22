"""C001 independent implementation (author: agent-B). Different method: compare the sum of seven
rank-one tensors with the 2x2 matrix multiplication tensor, entry by entry, over the integers.
Index order: A = (a11, a12, a21, a22), B likewise, C likewise."""
from itertools import product

# (coefficients of the A factor, of the B factor, and of the C entries where the product is used)
U = [(1,0,0,1), (0,0,1,1), (1,0,0,0), (0,0,0,1), (1,1,0,0), (-1,0,1,0), (0,1,0,-1)]
V = [(1,0,0,1), (1,0,0,0), (0,1,0,-1), (-1,0,1,0), (0,0,0,1), (1,1,0,0), (0,0,1,1)]
W = [(1,0,0,1), (0,0,1,-1), (0,1,0,1), (1,0,1,0), (-1,1,0,0), (0,0,0,1), (1,0,0,0)]

def idx(i, j):
    return 2 * i + j

T = [[[0] * 4 for _ in range(4)] for _ in range(4)]   # T[a][b][c] = 1 iff a_ik b_kj contributes to c_ij
for i, j, k in product(range(2), repeat=3):
    T[idx(i, k)][idx(k, j)][idx(i, j)] = 1
S = [[[sum(U[r][a] * V[r][b] * W[r][c] for r in range(7)) for c in range(4)] for b in range(4)] for a in range(4)]
bad = [(a, b, c) for a in range(4) for b in range(4) for c in range(4) if S[a][b][c] != T[a][b][c]]
print(f"64 entries compared, {len(bad)} differ")
print("PASS" if not bad else f"FAIL at {bad[:5]}")
raise SystemExit(0 if not bad else 1)
