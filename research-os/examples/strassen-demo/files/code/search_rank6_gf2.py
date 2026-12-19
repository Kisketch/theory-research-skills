"""S01.R02.A1: random local search for a rank-6 decomposition of the 2x2 matmul tensor over GF(2).
Bounded: --restarts restarts of --steps flips each, seed fixed. Finding nothing proves nothing."""
import argparse, random
from itertools import product

ap = argparse.ArgumentParser(); ap.add_argument("--rank", type=int, default=6)
ap.add_argument("--restarts", type=int, default=200); ap.add_argument("--steps", type=int, default=2000)
ap.add_argument("--seed", type=int, default=1); a = ap.parse_args()
T = [0] * 64
for i, j, k in product(range(2), repeat=3):
    T[16 * (2*i+k) + 4 * (2*k+j) + (2*i+j)] = 1

def residual(F):
    R = T[:]
    for u, v, w in F:
        for x, y, z in product(range(4), repeat=3):
            if u >> x & 1 and v >> y & 1 and w >> z & 1:
                R[16*x + 4*y + z] ^= 1
    return sum(R)

rng = random.Random(a.seed); best = 64; tried = 0
for _ in range(a.restarts):
    F = [[rng.randrange(1, 16) for _ in range(3)] for _ in range(a.rank)]
    cur = residual(F)
    for _ in range(a.steps):
        tried += 1
        r, s, bit = rng.randrange(a.rank), rng.randrange(3), 1 << rng.randrange(4)
        F[r][s] ^= bit
        if F[r][s] == 0:
            F[r][s] ^= bit; continue
        new = residual(F)
        if new <= cur:
            cur = new
        else:
            F[r][s] ^= bit
        if cur == 0:
            break
    best = min(best, cur)
    if cur == 0:
        print("FOUND", F); raise SystemExit(0)
print(f"rank {a.rank}: none found in {a.restarts} restarts x {a.steps} steps (seed {a.seed}); "
      f"best residual {best} nonzero entries; {tried} moves")
