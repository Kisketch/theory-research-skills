# Analysis recipes (each with code)

Worked example: `extras/data/gallery/ex02_fit_bootstrap.png` (fit, confidence band, one point per replicate, effect size).

## 1. First turn the data into a tidy table

One row per observation, one column per variable. `melt` a wide table exported by an instrument first:

```python
tidy = raw.melt(id_vars="t_min", var_name="sample", value_name="signal")
tidy[["condition", "replicate"]] = tidy["sample"].str.split("|", expand=True)
```

From then on, do all grouping, fitting and plotting with `groupby`, so no sample is dropped or counted twice.

## 2. Descriptive statistics: report the distribution, not only the mean

```python
summarize(x)   # {'n':..., 'mean':..., 'sd':..., 'sem':..., 'median':..., 'iqr':[...]}
```

- When n < 10, plot every individual point (see `extras/paper/gallery/images/g03_show_the_data.png`).
- State whether error bars are SD (describes spread), SEM (precision of the mean) or 95% CI (inference).
  95% CI is recommended.

## 3. Fitting: parameters with errors, curves with confidence bands

```python
r = fit_with_band(decay, t, y, p0=[1, 0.5, 0])
k, k_err = r["popt"][1], r["perr"][1]
ax.fill_between(r["x"], r["lo"], r["hi"], alpha=0.18, lw=0); ax.plot(r["x"], r["y_fit"])
```

- When measurement errors are known, pass `sigma=` (`absolute_sigma=True` is then set automatically).
- Report as: `k = 0.43 ± 0.04 min⁻¹ (fit ± s.e., n = 6 replicates)`. The last significant digit of the value
  aligns with the first or second significant digit of the error.
- Inspect the residual plot before trusting a fit. Structure in the residuals (a trend, a curve, a
  periodic pattern) means the model is wrong.

## 4. Comparing two groups: report the effect size and its CI

```python
d, lo, hi = bootstrap_diff(control, treated)
# "drug B increased k by 0.49 min⁻¹ (95% CI 0.43–0.55; n = 6 per group)"
```

When a P value is needed, also give the name of the test, one- or two-sided, and the exact P value
(`P = 0.003`, not `P < 0.05`). Correct for multiple comparisons (Holm, Benjamini–Hochberg:
`scipy.stats.false_discovery_control`).

## 5. Checklist (before plotting)

- [ ] The axis range does not cut off any data point (the first version of example ex02 had a y-axis upper
      limit of 1.0 that cut off a point at 1.05; it was changed to 1.2).
- [ ] A logarithmic axis is used only for positive values and only when meaningful (data spanning orders of magnitude, power laws).
- [ ] The random seed is fixed and stated in the Methods.
- [ ] The meaning of n is clear (biological vs technical replicates).
- [ ] Every removed outlier was removed by a rule fixed in advance, and the rule is stated in the Methods.

## 6. Reproducibility and template sentences

```python
save_dataset(tidy, "data/decay_tidy.csv", source="instrument export, 2026-12-01", provenance=PROV)
```

Template sentences (replace the placeholders):

- **Data availability**: "The data supporting the findings of this study are available at Zenodo (DOI: …). Protein structures were obtained from the RCSB PDB (IDs …); sequence data from UniProt (release 2026_0x, accessed on …)."
- **Code availability**: "Analysis code is available at https://github.com/… (release v1.0, archived at Zenodo DOI: …)."
- **Statistics** (caption): "Points, individual replicates (n = 6 biological replicates); filled circles and bars, mean and bootstrap 95% CI (10,000 resamples)."
