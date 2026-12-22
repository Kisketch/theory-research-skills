"""analysis.py: small, dependable statistics helpers for paper figures.

    from analysis import bootstrap_ci, fit_with_band, summarize, save_dataset

Everything takes a seeded numpy Generator so results are reproducible; report the seed.
"""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


def bootstrap_ci(x, stat=np.mean, n_boot: int = 10_000, ci: float = 0.95, rng=None):
    """Percentile bootstrap CI of stat(x). Returns (estimate, low, high)."""
    rng = rng or np.random.default_rng(0)
    x = np.asarray(x)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    boots = np.apply_along_axis(stat, 1, x[idx])
    a = (1 - ci) / 2
    return float(stat(x)), float(np.quantile(boots, a)), float(np.quantile(boots, 1 - a))


def bootstrap_diff(x, y, stat=np.mean, n_boot: int = 10_000, ci: float = 0.95, rng=None):
    """Effect size stat(y) - stat(x) with a bootstrap CI: report this, not only a P value."""
    rng = rng or np.random.default_rng(0)
    x, y = np.asarray(x), np.asarray(y)
    bx = x[rng.integers(0, len(x), (n_boot, len(x)))]
    by = y[rng.integers(0, len(y), (n_boot, len(y)))]
    d = np.apply_along_axis(stat, 1, by) - np.apply_along_axis(stat, 1, bx)
    a = (1 - ci) / 2
    return float(stat(y) - stat(x)), float(np.quantile(d, a)), float(np.quantile(d, 1 - a))


def fit_with_band(f, x, y, p0, sigma=None, x_eval=None, ci: float = 0.95, n_draw: int = 2000, rng=None):
    """Least-squares fit via scipy.optimize.curve_fit, plus a confidence band for the curve
    obtained by sampling the parameter covariance. Returns dict with popt, perr, x, y_fit, lo, hi."""
    from scipy.optimize import curve_fit
    rng = rng or np.random.default_rng(0)
    popt, pcov = curve_fit(f, x, y, p0=p0, sigma=sigma, absolute_sigma=sigma is not None, maxfev=20000)
    x_eval = np.linspace(np.min(x), np.max(x), 300) if x_eval is None else x_eval
    draws = rng.multivariate_normal(popt, pcov, size=n_draw)
    curves = np.array([f(x_eval, *p) for p in draws])
    a = (1 - ci) / 2
    return {"popt": popt, "perr": np.sqrt(np.diag(pcov)), "x": x_eval, "y_fit": f(x_eval, *popt),
            "lo": np.quantile(curves, a, axis=0), "hi": np.quantile(curves, 1 - a, axis=0)}


def summarize(x) -> dict:
    """n, mean, SD, SEM, median, IQR: what a figure legend or Methods needs."""
    x = np.asarray(x, dtype=float)
    q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
    return {"n": int(x.size), "mean": float(x.mean()), "sd": float(x.std(ddof=1)),
            "sem": float(x.std(ddof=1) / np.sqrt(x.size)), "median": float(med),
            "iqr": [float(q1), float(q3)]}


def save_dataset(df, path, source: str, notes: str = "", provenance=None):
    """Save a pandas DataFrame as CSV plus a JSON sidecar with source, date, versions and hash,
    i.e. everything a Data availability statement and a reviewer need."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    import pandas, scipy
    meta = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows": int(len(df)), "columns": list(map(str, df.columns)), "source": source,
            "notes": notes, "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "numpy": np.__version__,
            "pandas": pandas.__version__, "scipy": scipy.__version__}
    if provenance is not None:
        meta["requests"] = provenance.records
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    return meta
