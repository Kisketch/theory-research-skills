#!/usr/bin/env python3
"""Ask the questions a referee asks of a ranking model before the paper claims anything about it.

A multi-criteria decision paper (AHP, entropy, CRITIC, TOPSIS, GRA, VIKOR and their combinations) can be
reproducible and still say nothing: the winner may beat every rival on almost every criterion, so any
weighting picks it; a "100% robust" Monte Carlo may only show that +-20% noise is too small to matter; with
three alternatives, min-max normalisation turns every benchmark column into the same column. This script
measures those things so the paper can report them honestly.

    decision_audit.py run matrix.csv --cost C7 [--log C6] [--weights w.csv | --weights "0.08,0.07,..."]
                      [--rubric C5,C8,C9] [--claim-top "Supplier A"] [--claim-ranking "A>B>C"]
                      [--scorer my_model.py:score] [--samples 20000] [--seed 0] [--json report.json]

matrix.csv: first column the alternatives, then one column per criterion, raw values (not normalised).
--weights: the paper's final weights (same order as the columns); default equal weights.
--scorer: the paper's own model, a function score(X, w, is_cost) -> array of scores (higher is better), where
X is the raw matrix after --log columns are replaced by log2. Default: weighted sum of shifted min-max scores
(0.1..1, cost columns reversed), which is what most of these papers use before their final stage.

Checks (FLAG = the paper must address it; NOTE = information to report):
  D1  dominance: an alternative at least as good on every criterion and better on one. Any monotone method
      ranks it above the one it dominates, so the method decides nothing for that pair. If the top pick
      dominates every rival, FLAG: the weighting machinery is not what makes the recommendation.
  D2  baselines: the ranking under equal weights, under rank-sum (Borda across criteria) and under the
      paper's weights with the default scorer. If they all agree with the model, NOTE: say so; a reader will
      ask why the extra machinery is there.
  D3  weight space: share of uniformly random weight vectors (Dirichlet(1)) under which each alternative
      comes first. A top pick that wins in >95% of all weightings makes a +-20% perturbation test empty:
      FLAG when the paper reports such a test as evidence of the method's robustness.
  D4  flip distance: the smallest share of total weight that must move (total variation) before the top pick
      changes. This is the honest robustness number; report it instead of "100% invariant".
  D5  redundancy: with m <= 4 alternatives, entropy and CRITIC weights are unstable (each min-max column has
      exactly one best and one worst value) - NOTE; criteria whose normalised columns correlate at |r| >= 0.99
      measure the same ordering - FLAG, they count one fact several times.
  D6  rubric weight: share of the total weight on author-assigned rubric criteria (--rubric), and how often
      the top pick survives +-delta points of noise on those cells (--rubric-delta, default 5).
  D7  claims: --claim-top / --claim-ranking (what the text recommends for this scenario) differ from what
      the scorer computes - FLAG: the recommendation contradicts the paper's own numbers.

Exit code 1 if anything is flagged. Standard library plus numpy.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np


def load_matrix(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.reader(f) if r and any(c.strip() for c in r)]
    head = [h.strip() for h in rows[0]]
    names = [r[0].strip() for r in rows[1:]]
    X = np.array([[float(c) for c in r[1:len(head)]] for r in rows[1:]], dtype=float)
    return names, head[1:], X


def parse_list(s):
    return [t.strip() for t in s.split(",") if t.strip()] if s else []


def load_weights(spec, crits):
    if not spec:
        return np.ones(len(crits)) / len(crits)
    p = Path(spec)
    if p.exists():
        vals = {}
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.reader(f):
                if len(r) >= 2:
                    try:
                        vals[r[0].strip()] = float(r[1])
                    except ValueError:
                        continue
        missing = [c for c in crits if c not in vals]
        if missing:
            sys.exit(f"weights file has no value for {', '.join(missing)}")
        w = np.array([vals[c] for c in crits])
    else:
        w = np.array([float(t) for t in parse_list(spec)])
    if len(w) != len(crits):
        sys.exit(f"{len(w)} weights for {len(crits)} criteria")
    if (w < 0).any() or w.sum() <= 0:
        sys.exit("weights must be non-negative and not all zero")
    return w / w.sum()


def shifted_minmax(Z, is_cost):
    R = np.empty_like(Z)
    for j in range(Z.shape[1]):
        c = Z[:, j]
        lo, hi = c.min(), c.max()
        if np.isclose(lo, hi):
            R[:, j] = 1.0
        elif is_cost[j]:
            R[:, j] = 0.1 + 0.9 * (hi - c) / (hi - lo)
        else:
            R[:, j] = 0.1 + 0.9 * (c - lo) / (hi - lo)
    return R


def saw(Z, w, is_cost):
    return shifted_minmax(Z, is_cost) @ w


def load_scorer(spec):
    if not spec:
        return saw, "weighted sum of shifted min-max scores"
    path, _, fn = spec.rpartition(":")
    if not path or not fn:
        sys.exit("--scorer must be FILE.py:FUNCTION")
    s = importlib.util.spec_from_file_location("user_scorer", path)
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    f = getattr(mod, fn)
    return (lambda Z, w, c: np.asarray(f(Z, w, c), dtype=float)), f"{Path(path).name}:{fn}"


def ranking(scores):
    return list(np.argsort(-scores, kind="stable"))


def dominates(a, b, is_cost):
    better = worse = False
    for x, y, c in zip(a, b, is_cost):
        if c:
            x, y = -x, -y
        if x > y + 1e-12:
            better = True
        elif x < y - 1e-12:
            worse = True
    return better and not worse


def flip_distance(score, Z, w0, is_cost, top, rng, samples):
    """Smallest total-variation move of the weights that changes the top pick (sampled, then refined)."""
    n = len(w0)
    best = None
    for _ in range(samples):
        v = rng.dirichlet(np.ones(n))
        if int(np.argmax(score(Z, v, is_cost))) == top:
            continue
        lo, hi = 0.0, 1.0                     # move along w0 -> v until the top changes
        for _ in range(30):
            mid = (lo + hi) / 2
            wm = (1 - mid) * w0 + mid * v
            if int(np.argmax(score(Z, wm, is_cost))) == top:
                lo = mid
            else:
                hi = mid
        wm = (1 - hi) * w0 + hi * v
        d = 0.5 * np.abs(wm - w0).sum()
        if best is None or d < best[0]:
            best = (d, wm)
    return best


def run(a):
    names, crits, X = load_matrix(a.matrix)
    m, n = X.shape
    cost, logc, rub = parse_list(a.cost), parse_list(a.log), parse_list(a.rubric)
    for c in cost + logc + rub:
        if c not in crits:
            sys.exit(f"unknown criterion {c!r}; columns are {', '.join(crits)}")
    is_cost = [c in cost for c in crits]
    Z = X.copy()
    for c in logc:
        j = crits.index(c)
        if (Z[:, j] <= 0).any():
            sys.exit(f"--log column {c} has values <= 0")
        Z[:, j] = np.log2(Z[:, j])
    w = load_weights(a.weights, crits)
    score, scorer_name = load_scorer(a.scorer)
    rng = np.random.default_rng(a.seed)
    flags, notes, rep = [], [], {"alternatives": names, "criteria": crits, "scorer": scorer_name}

    s_model = score(Z, w, is_cost)
    r_model = ranking(s_model)
    top = r_model[0]
    rep["model_scores"] = dict(zip(names, map(float, s_model)))
    rep["model_ranking"] = [names[i] for i in r_model]
    print(f"model ({scorer_name}): " + " > ".join(f"{names[i]} ({s_model[i]:.3f})" for i in r_model))

    # D1 dominance
    dom = [(i, k) for i in range(m) for k in range(m) if i != k and dominates(X[i], X[k], is_cost)]
    rep["dominance"] = [[names[i], names[k]] for i, k in dom]
    for i, k in dom:
        print(f"D1  {names[i]} dominates {names[k]} on the raw data: every monotone method ranks it higher")
    wins = {k: int(sum(1 for j in range(n) if (X[top, j] < X[k, j] if is_cost[j] else X[top, j] > X[k, j])))
            for k in range(m) if k != top}
    for k, c in wins.items():
        print(f"D1  {names[top]} is better than {names[k]} on {c} of {n} criteria")
    if m > 1 and all((top, k) in dom for k in range(m) if k != top):
        flags.append(f"D1  the top pick {names[top]} dominates every rival on the raw data: no weighting or "
                     "aggregation can change it. Say this plainly; the method only matters below the top")

    # D2 baselines
    base = {"equal weights": saw(Z, np.ones(n) / n, is_cost),
            "paper weights, weighted sum": saw(Z, w, is_cost)}
    ranks = np.zeros((m, n))
    for j in range(n):
        col = -Z[:, j] if is_cost[j] else Z[:, j]
        ranks[:, j] = np.argsort(np.argsort(col))          # 0 = worst
    base["rank-sum (Borda)"] = ranks.sum(1)
    rep["baselines"] = {}
    same_all = True
    for k, v in base.items():
        r = ranking(v)
        rep["baselines"][k] = [names[i] for i in r]
        agree = r == r_model
        same_all &= agree
        print(f"D2  {k}: " + " > ".join(names[i] for i in r) + ("   (same as the model)" if agree else
                                                                    "   (DIFFERENT from the model)"))
    if same_all:
        notes.append("D2  equal weights, rank-sum and a plain weighted sum give the model's full ranking: report "
                     "this, and justify the extra stages by something other than the ranking")

    # D3 weight space
    cnt = np.zeros(m)
    for _ in range(a.samples):
        cnt[int(np.argmax(score(Z, rng.dirichlet(np.ones(n)), is_cost)))] += 1
    share = cnt / a.samples
    rep["weight_space_top_share"] = dict(zip(names, map(float, share)))
    print("D3  share of all weightings (Dirichlet(1), %d samples) with each alternative first: " % a.samples
          + ", ".join(f"{names[i]} {share[i]:.1%}" for i in np.argsort(-share)))
    if share[top] > 0.95:
        flags.append(f"D3  {names[top]} comes first under {share[top]:.1%} of ALL weightings, so a +-20% "
                     "weight-perturbation test cannot fail here: do not present one as evidence for the method. "
                     "Report the D3 share and the D4 flip distance instead")

    # D4 flip distance
    fd = flip_distance(score, Z, w, is_cost, top, rng, min(a.samples, 4000)) if m > 1 else None
    if fd is None:
        rep["flip_distance"] = None
        print(f"D4  no sampled weighting changes the top pick: {names[top]} wins everywhere tried")
    else:
        d, wf = fd
        newtop = int(np.argmax(score(Z, wf, is_cost)))
        rep["flip_distance"] = float(d)
        rep["flip_weights"] = dict(zip(crits, map(float, wf)))
        moved = sorted(range(n), key=lambda j: -abs(wf[j] - w[j]))[:3]
        print(f"D4  the top pick changes ({names[top]} -> {names[newtop]}) once {d:.1%} of the total weight moves; "
              "largest moves: " + ", ".join(f"{crits[j]} {w[j]:.3f}->{wf[j]:.3f}" for j in moved))

    # D5 redundancy
    R = shifted_minmax(Z, is_cost)
    if m <= 4:
        notes.append(f"D5  only {m} alternatives: after min-max each column has one best and one worst value, so "
                     "entropy and CRITIC weights mostly measure where the middle value falls. Say so, or use "
                     "subjective weights only")
    if m >= 3:
        with np.errstate(invalid="ignore", divide="ignore"):
            C = np.corrcoef(R, rowvar=False)
        C = np.nan_to_num(C)
        seen, groups = set(), []
        for j in range(n):
            if j in seen:
                continue
            g = [k for k in range(n) if abs(C[j, k]) >= 0.99]
            if len(g) > 1:
                groups.append(g)
                seen.update(g)
        rep["redundant_groups"] = [[crits[k] for k in g] for g in groups]
        for g in groups:
            wsum = w[g].sum()
            flags.append(f"D5  {', '.join(crits[k] for k in g)} order the alternatives identically (|r| >= 0.99): "
                         f"together they carry {wsum:.1%} of the weight for one fact. Merge them or say why not")

    # D6 rubric
    if rub:
        idx = [crits.index(c) for c in rub]
        rw = w[idx].sum()
        keep = 0
        for _ in range(a.samples // 4 or 1):
            Zp = Z.copy()
            Zp[:, idx] += rng.uniform(-a.rubric_delta, a.rubric_delta, size=(m, len(idx)))
            keep += int(np.argmax(score(Zp, w, is_cost))) == top
        frac = keep / (a.samples // 4 or 1)
        rep["rubric_weight"], rep["rubric_top_kept"] = float(rw), float(frac)
        print(f"D6  rubric criteria {', '.join(rub)} carry {rw:.1%} of the weight; with +-{a.rubric_delta:g} points "
              f"of noise on those cells the top pick is unchanged in {frac:.1%} of trials")
        notes.append(f"D6  {rw:.0%} of the weight rests on author-assigned rubric scores: label those cells as "
                     "such in every table, never as 'verified', and publish the rubric")

    # D7 claims
    if a.claim_top:
        if a.claim_top not in names:
            sys.exit(f"--claim-top {a.claim_top!r} is not an alternative")
        if names[top] != a.claim_top:
            flags.append(f"D7  the text recommends {a.claim_top}, but the model's own scores put {names[top]} "
                         f"first ({s_model[top]:.4f} vs {s_model[names.index(a.claim_top)]:.4f})")
    if a.claim_ranking:
        cr = [t.strip() for t in a.claim_ranking.split(">")]
        if cr != [names[i] for i in r_model][:len(cr)]:
            flags.append(f"D7  the text states the ranking {' > '.join(cr)}, the model computes "
                         + " > ".join(names[i] for i in r_model))

    for t in notes:
        print("NOTE " + t)
    for t in flags:
        print("FLAG " + t)
    rep["flags"], rep["notes"] = flags, notes
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(flags)} flag(s), {len(notes)} note(s)")
    return 1 if flags else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("matrix")
    r.add_argument("--cost", default="")
    r.add_argument("--log", default="")
    r.add_argument("--weights", default="")
    r.add_argument("--rubric", default="")
    r.add_argument("--rubric-delta", type=float, default=5.0)
    r.add_argument("--claim-top", default="")
    r.add_argument("--claim-ranking", default="")
    r.add_argument("--scorer", default="")
    r.add_argument("--samples", type=int, default=20000)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--json", default="")
    a = p.parse_args(argv)
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
