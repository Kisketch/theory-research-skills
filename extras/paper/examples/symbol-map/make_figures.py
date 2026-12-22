"""Figures of the after version: the observation figure, the symbol map and the roadmap.

    python make_figures.py      # writes fig-observe.pdf, fig-symbols.pdf, fig-roadmap.pdf

The observation figure is simulated, and says so. Every fact the text reads off it is checked here: for each
R0 the epidemic peaks when S/N reaches 1/R0 (to within the step size), and the final susceptible share
s_inf solves s = exp(-R0 (1 - s)), so a curve that starts below 1/R0 never grows.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "..", "..", "..", "research-os", "modules", "paper", "scripts")
sys.path.insert(0, SCRIPTS)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import figstyle as fs  # noqa: E402
import storyboard as sb  # noqa: E402

D = 5.0                     # days infectious, so gamma = 0.2 per day
R0S = (1.5, 2.5, 4.0)
I0 = 1e-4                   # initial infected share


def sir(R0, i0=I0, dt=0.01, days=200):
    """Euler steps of s' = -R0 g s i, i' = R0 g s i - g i (shares of N). Returns t, s, i."""
    g = 1 / D
    s, i, t = 1 - i0, i0, 0.0
    T, S, I = [t], [s], [i]
    while t < days:
        ds = -R0 * g * s * i
        s, i, t = s + ds * dt, i + (-ds - g * i) * dt, t + dt
        T.append(t)
        S.append(s)
        I.append(i)
    return T, S, I


runs = {R0: sir(R0) for R0 in R0S}
for R0, (T, S, I) in runs.items():
    k = max(range(len(I)), key=I.__getitem__)
    assert abs(S[k] - 1 / R0) < 2e-3, (R0, S[k])                  # the peak sits at S/N = 1/R0
    s_inf = 0.0                                                 # iterate up to the root below 1
    for _ in range(200):
        s_inf = math.exp(-R0 * (1 - s_inf))
    assert abs(S[-1] - s_inf) < 5e-3, (R0, S[-1], s_inf)       # and ends at the final-size root
    print(f"R0={R0}: peak at S/N={S[k]:.3f} (1/R0={1 / R0:.3f}), peak I/N={I[k]:.3f}, final S/N={S[-1]:.3f}")
# a start below the threshold: with R0 = 2.5 and only 30% susceptible (S/N = 0.3 < 1/R0 = 0.4) the
# infected share only falls; in shares this is the same system with R0 replaced by 2.5 * 0.3 = 0.75
_, _, I_low = sir(2.5 * 0.3, i0=1e-2)
assert all(b <= a for a, b in zip(I_low, I_low[1:]))


def seir_peaks(R0=2.5, latent=3.0, dt=0.002, days=300):
    """SEIR in shares: returns (S/N at the peak of E+I, S/N at the peak of I, days from one to the other)."""
    g, sg = 1 / D, 1 / latent
    s, e, i, t = 1 - I0, 0.0, I0, 0.0
    best_ei, best_i = (0, 0, 0), (0, 0, 0)
    while t < days:
        new = R0 * g * s * i
        s, e, i, t = s - new * dt, e + (new - sg * e) * dt, i + (sg * e - g * i) * dt, t + dt
        best_ei = max(best_ei, (e + i, t, s))
        best_i = max(best_i, (i, t, s))
    return best_ei[2], best_i[2], best_i[1] - best_ei[1]


s_ei, s_i, lag = seir_peaks()
assert abs(s_ei - 1 / 2.5) < 2e-3 and s_i < s_ei and lag > 0       # Section 5: E+I peaks at 1/R0, I later
print(f"SEIR R0=2.5: E+I peaks at S/N={s_ei:.3f}, I peaks {lag:.1f} days later at S/N={s_i:.3f}")

fs.use_journal("math")
navy, red, amber, sky = fs.EDITORIAL
COL = dict(zip(R0S, (sky, navy, red)))
fig, (a0, a1) = sb.new_storyboard(["over time", "against S/N"], column="text", height_mm=58, wspace=0.36,
                                  label=False)
for R0, (T, S, I) in runs.items():
    a0.plot(T, I, color=COL[R0], lw=1.1)
    a1.plot(S, I, color=COL[R0], lw=1.1)
    k = max(range(len(I)), key=I.__getitem__)
    a1.axvline(1 / R0, color=COL[R0], lw=0.6, ls=(0, (3, 2)), zorder=0)
    a1.plot([S[k]], [I[k]], "o", ms=3.5, color=COL[R0])
    right = R0 == R0S[-1]                    # x is reversed: ha="right" puts a value left of its line
    a1.text(1 / R0 + (-0.015 if right else 0.015), 0.47, f"{1 / R0:.2f}", color=COL[R0],
            ha="left" if right else "right", va="center")
    a0.text(T[k] + 4, I[k] + 0.015, rf"$R_0 = {R0:g}$", color=COL[R0], ha="left", va="bottom")
a0.set_xlim(0, 160)
a0.set_xlabel("day")
a0.set_ylabel(r"infected share $I/N$")
a1.set_xlim(1.02, -0.02)                   # S/N falls as the epidemic runs, so read left to right in time
a1.set_xlabel(r"susceptible share $S/N$")
a1.set_ylabel(r"infected share $I/N$")
a1.set_ylim(0, 0.5)
for ax in (a0, a1):
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4])
a0.set_ylim(0, 0.5)
for ax in (a0, a1):
    fs.despine(ax)
j = fs.current()
fs.label_panels(fig, [a0, a1], labels=[j.label_fmt.format(c) + "  " + t + " (simulated)"
                                       for c, t in zip("ab", ["over time", "against $S/N$"])])
print(fs.save(fig, "fig-observe", formats=("pdf",), outdir=HERE))
plt.close(fig)

for cmd in (["draw", "spec.toml", "-o", "fig-symbols", "--column", "text"],
            ["roadmap", "roadmap.toml", "-o", "fig-roadmap"]):
    subprocess.run([sys.executable, os.path.join(SCRIPTS, "symbol_map.py")] + cmd, cwd=HERE, check=True)
