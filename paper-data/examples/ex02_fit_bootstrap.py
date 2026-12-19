"""Data -> tidy table -> model fit with uncertainty -> effect size -> figure + provenance.

The data are SYNTHETIC (generated below with a fixed seed) so the example runs offline;
swap `load_raw()` for your instrument export or an API call from fetch.py.

Pattern to copy:
  (a) every replicate drawn thin and grey, the fitted model with its 95% band on top,
      the condition that carries the claim in the accent colour;
  (b) one dot per replicate, mean with bootstrap 95% CI, and the effect size written as
      "difference [CI]" rather than a bare P value.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "scripts"), os.path.join(HERE, "..", "..", "paper-craft", "scripts")]
import numpy as np
import pandas as pd
import figstyle as fs
from analysis import fit_with_band, bootstrap_ci, bootstrap_diff, save_dataset

RNG = np.random.default_rng(20261216)
RATES = {"control": 0.42, "drug A": 0.55, "drug B": 0.83}   # ground truth of the simulation, 1/min


def load_raw() -> pd.DataFrame:
    """Wide table like an instrument export: one column per replicate."""
    t = np.linspace(0, 10, 26)
    cols = {"t_min": t}
    for cond, k in RATES.items():
        for r in range(6):
            kk = k * np.exp(RNG.normal(0, 0.08))
            cols[f"{cond}|rep{r + 1}"] = 1.0 * np.exp(-kk * t) + 0.03 + RNG.normal(0, 0.02, t.size)
    return pd.DataFrame(cols)


def decay(t, a, k, c):
    return a * np.exp(-k * t) + c


raw = load_raw()
tidy = raw.melt(id_vars="t_min", var_name="sample", value_name="signal")
tidy[["condition", "replicate"]] = tidy["sample"].str.split("|", expand=True)
tidy = tidy.drop(columns="sample")

# one fit per replicate -> table of rate constants
rows = []
for (cond, rep), g in tidy.groupby(["condition", "replicate"]):
    r = fit_with_band(decay, g.t_min.values, g.signal.values, p0=[1, 0.5, 0])
    rows.append({"condition": cond, "replicate": rep, "k_per_min": r["popt"][1], "k_se": r["perr"][1]})
rates = pd.DataFrame(rows)

out_dir = os.path.join(HERE, "output")
save_dataset(tidy, os.path.join(out_dir, "decay_tidy.csv"), source="synthetic (ex02_fit_bootstrap.py, seed 20261216)")
save_dataset(rates, os.path.join(out_dir, "decay_rates.csv"), source="fits of decay_tidy.csv")

# ---------------------------------------------------------------- figure
fs.use_journal("nature")
fig, (ax, bx) = fs.new_figure("double", 1, 2, height_mm=62, width_ratios=[1.35, 1])
colors = {"control": fs.GREY_DARK, "drug A": fs.EDITORIAL[0], "drug B": fs.EDITORIAL[1]}
for cond, g in tidy.groupby("condition"):
    for _, gr in g.groupby("replicate"):
        ax.plot(gr.t_min, gr.signal, color=colors[cond], lw=0.5, alpha=0.28)
    m = g.groupby("t_min").signal.mean()
    r = fit_with_band(decay, m.index.values, m.values, p0=[1, 0.5, 0])
    ax.fill_between(r["x"], r["lo"], r["hi"], color=colors[cond], alpha=0.18, lw=0)
    ax.plot(r["x"], r["y_fit"], color=colors[cond], lw=1.5)
ax.set_xlabel("Time (min)"); ax.set_ylabel("Normalized fluorescence")
ax.set_xlim(0, 10); ax.set_ylim(0, 1.1)
# coloured-text key in the empty corner (the curves cross too steeply for labels on the lines)
for j, cond in enumerate(["control", "drug A", "drug B"]):
    ax.text(7.0, 0.92 - 0.1 * j, cond, color=colors[cond], fontsize=7,
            fontweight="bold" if cond == "drug B" else "normal")
fs.despine(ax)

order = ["control", "drug A", "drug B"]
for i, cond in enumerate(order):
    k = rates.loc[rates.condition == cond, "k_per_min"].values
    jitter = RNG.uniform(-0.12, 0.12, k.size)
    bx.plot(np.full(k.size, i) + jitter, k, "o", ms=3.2, mfc="white", mec=colors[cond], mew=0.8)
    est, lo, hi = bootstrap_ci(k, rng=np.random.default_rng(i))
    bx.errorbar(i + 0.32, est, yerr=[[est - lo], [hi - est]], fmt="o", ms=4, color=colors[cond],
                capsize=0, lw=1.2)
bx.set_xticks(range(3), order); bx.set_xlim(-0.5, 2.7)
bx.set_ylabel(r"Decay rate $k$ (min$^{-1}$)"); bx.set_yticks(np.arange(0.4, 1.01, 0.2)); bx.set_ylim(0.3, 1.2)  # check: limits must not hide any replicate
d, dlo, dhi = bootstrap_diff(rates.loc[rates.condition == "control", "k_per_min"],
                             rates.loc[rates.condition == "drug B", "k_per_min"], rng=np.random.default_rng(7))
bx.annotate("", xy=(2.32, 1.11), xytext=(0.32, 1.11),
            arrowprops=dict(arrowstyle="-", lw=0.6, color=fs.GREY_DARK, shrinkA=0, shrinkB=0))
bx.text(1.32, 1.125, f"drug B $-$ control: +{d:.2f} [{dlo:.2f}, {dhi:.2f}] min$^{{-1}}$", ha="center", fontsize=6.5,
        color=fs.INK)
fs.despine(bx)

fs.label_panels(fig, [ax, bx])
fs.save(fig, "ex02_fit_bootstrap", formats=("png",), dpi=300, outdir=os.path.join(HERE, "..", "gallery"))
print(rates.groupby("condition").k_per_min.agg(["mean", "std"]).round(3))
print(f"drug B - control: {d:.3f} [{dlo:.3f}, {dhi:.3f}]")
print("\n".join(fs.report(fig)) or "report clean")
